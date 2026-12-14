from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime, timezone

from app.models import (
    AutomationJob,
    ExecutionAct,
    InfrastructureDocument,
    AutomationScenario,
    JobServerResult,
    Server, User)
from app.schemas.automation_jobs import AutomationJobCreate, AutomationJobResponse
from app.core.exceptions import (
    JobNotFoundError,
    DocumentNotFoundError,
    ScenarioNotFoundError,
    ScenarioStateError,
    DocumentAccessDeniedError,
    DocumentStateError,
    ServerSelectionError
)
from app.services.ansible_service import ANSIBLE_DIR, build_inventory, run_playbook
from app.services.audit_service import add_audit_log


def _generate_act_file_path(db: Session) -> str:
    now = datetime.now(timezone.utc)

    prefix = f'execution-acts/{now.year}/{now.month:02d}/act-'

    similar_count = len(
        db.scalars(
            select(ExecutionAct).where(
                ExecutionAct.file_path.like(f'{prefix}%')
            )
        ).all()
    )

    return f'{prefix}{similar_count + 1:03d}.pdf'


def _create_execution_act(job: AutomationJob, db: Session) -> None:
    execution_act = ExecutionAct(
        document_id=job.document_id,
        job_id=job.id,
        generated_by=job.launched_by,
        file_path=_generate_act_file_path(db)
    )

    db.add(execution_act)

    add_audit_log(
        db,
        action='execution_act_created',
        entity_type='ExecutionAct',
        entity_id=None,
        details={
            'document': job.document.title if job.document else None,
            'job_status': job.status
        },
        user_id=job.launched_by
    )


def get_job(job_id: int, db: Session):
    job = db.scalar(
        select(AutomationJob).where(
            AutomationJob.id == job_id
        )
    )

    if job is None:
        raise JobNotFoundError

    return job

def get_jobs(db: Session) -> list[AutomationJobResponse]:
    jobs = db.scalars(
        select(AutomationJob).order_by(AutomationJob.id)
    ).all()

    return [AutomationJobResponse.model_validate(job) for job in jobs]

def create_job(
    data: AutomationJobCreate,
    db: Session,
    current_user: User
) -> AutomationJobResponse:
    document = db.scalar(
        select(InfrastructureDocument).where(
            InfrastructureDocument.id == data.document_id
        )
    )

    if document is None:
        raise DocumentNotFoundError
    if not document.approved_at:
        raise DocumentStateError

    available_servers = document.servers or db.scalars(
        select(Server)
    ).all()

    payload = data.model_dump()
    server_ids = payload.pop('server_ids', None) or []

    if server_ids:
        target_servers = [
            server for server in available_servers
            if server.id in set(server_ids)
        ]

        if not target_servers:
            raise ServerSelectionError
    else:
        target_servers = list(available_servers)

    scenario = db.scalar(
        select(AutomationScenario).where(
            AutomationScenario.id == data.scenario_id
        )
    )

    if scenario is None:
        raise ScenarioNotFoundError

    if not scenario.is_active:
        raise ScenarioStateError

    try:

        job = AutomationJob(**payload, launched_by=current_user.id)

        db.add(job)
        db.flush()

        for server in target_servers:
            result = JobServerResult(
                job_id=job.id,
                server_id=server.id,
                status='pending'
            )

            db.add(result)

        add_audit_log(
            db,
            action='automation_created',
            entity_type='AutomationJob',
            entity_id=job.id,
            details={
                'scenario': scenario.name,
                'servers': [server.hostname for server in target_servers]
            },
            user_id=current_user.id
        )

        db.commit()
        db.refresh(job)
    except Exception:
        db.rollback()
        raise

    return AutomationJobResponse.model_validate(job)
#!note: INTEGRATE ANSIBLE IN THE POST REQUEST
#!note: create job server results notes

def run_job(job_id: int, db: Session):
    job = get_job(job_id, db)

    if job.status != 'pending':
        raise DocumentStateError

    if not job.server_results:
        raise ScenarioStateError

    inventory = build_inventory([
        result.server for result in job.server_results
    ])

    playbook = ANSIBLE_DIR / job.scenario.playbook_path

    if not playbook.exists():
        fallback_playbook = ANSIBLE_DIR / 'project' / 'playbooks' / playbook.name

        if fallback_playbook.exists():
            playbook = fallback_playbook

    try:
        now = datetime.now(timezone.utc)

        job.status = 'running'
        job.started_at = now

        for server_result in job.server_results:
            server_result.status = 'running'
            server_result.started_at = now

        add_audit_log(
            db,
            action='automation_started',
            entity_type='AutomationJob',
            entity_id=job.id,
            details={'scenario': job.scenario.name},
            user_id=job.launched_by
        )

        db.commit()

        result = run_playbook(playbook=str(playbook), inventory=inventory)

        for server_result in job.server_results:
            hostname = server_result.server.hostname

            server_data = result['servers'].get(hostname)

            if server_data is None:
                server_result.status = 'failed'
                server_result.stdout = ''
                server_result.stderr = 'Ansible did not return a result for this host.'
            else:
                server_result.status = server_data['status']
                server_result.stdout = server_data['stdout']
                server_result.stderr = server_data['stderr']

            server_result.finished_at = datetime.now(timezone.utc)

        job.status = (
            'completed' if result['status'] == 'successful' else 'failed'
        )

        job.finished_at = datetime.now(timezone.utc)

        _create_execution_act(job, db)

        for server_result in job.server_results:
            add_audit_log(
                db,
                action=(
                    'automation_completed'
                    if server_result.status == 'success'
                    else 'automation_failed'
                ),
                entity_type='AutomationJob',
                entity_id=job.id,
                details={
                    'scenario': job.scenario.name,
                    'server': server_result.server.hostname,
                    'status': server_result.status
                },
                user_id=job.launched_by
            )

        db.commit()
        db.refresh(job)

    except Exception as exc:
        db.rollback()

        job = get_job(job_id, db)
        job.status = 'failed'
        job.finished_at = datetime.now(timezone.utc)

        _create_execution_act(job, db)

        for server_result in job.server_results:
            if server_result.status == 'running':
                server_result.status = 'failed'
                server_result.finished_at = datetime.now(timezone.utc)

        add_audit_log(
            db,
            action='automation_failed',
            entity_type='AutomationJob',
            entity_id=job.id,
            details={'description': str(exc)},
            user_id=job.launched_by
        )

        db.commit()
        raise

    finally:
        from pathlib import Path

        Path(inventory).unlink(missing_ok=True)

    return AutomationJobResponse.model_validate(job)

def get_job_results(job_id: int, db: Session):
    job = get_job(job_id, db)

    return job.server_results
















