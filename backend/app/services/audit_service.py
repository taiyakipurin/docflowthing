from sqlalchemy.orm import Session
from sqlalchemy import select

from app.schemas.audit_log import AuditLogResponse
from app.models import (
    AuditLog,
    AutomationJob,
    InfrastructureDocument,
    Server,
    User
)


def add_audit_log(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
    details: dict | None = None,
    user_id: int | None = None
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {}
    )

    db.add(entry)

    return entry


def _build_entity_titles(db: Session) -> dict[str, dict[int, str]]:
    titles = {
        'InfrastructureDocument': {},
        'AutomationJob': {},
        'Server': {}
    }

    for document in db.scalars(
        select(InfrastructureDocument)
    ).all():
        titles['InfrastructureDocument'][document.id] = document.title

    for job in db.scalars(
        select(AutomationJob)
    ).all():
        if job.document_id in titles['InfrastructureDocument']:
            titles['AutomationJob'][job.id] = \
                titles['InfrastructureDocument'][job.document_id]
        elif job.scenario and job.scenario.name:
            titles['AutomationJob'][job.id] = job.scenario.name

    for server in db.scalars(
        select(Server)
    ).all():
        titles['Server'][server.id] = server.hostname

    return titles


def _resolve_entity_title(
    entity_type: str,
    entity_id: int | None,
    titles_by_entity: dict[str, dict[int, str]]
) -> str | None:
    if entity_id is None:
        return None

    return titles_by_entity.get(entity_type, {}).get(entity_id)


def _format_actor_name(user: User | None) -> str | None:
    if user is None:
        return None

    full_name = f'{user.first_name or ""} {user.last_name or ""}'.strip()

    return full_name or user.username


def get_audit_logs(db: Session) -> list[AuditLogResponse]:
    audit_logs = db.scalars(
        select(AuditLog).order_by(AuditLog.created_at)
    ).all()

    titles_by_entity = _build_entity_titles(db)

    responses = []

    for audit_log in audit_logs:
        response = AuditLogResponse.model_validate(audit_log)

        if audit_log.user_id is not None:
            user = db.scalar(
                select(User).where(User.id == audit_log.user_id)
            )
            response.actor_name = _format_actor_name(user)

        response.entity_title = _resolve_entity_title(
            audit_log.entity_type,
            audit_log.entity_id,
            titles_by_entity
        )

        responses.append(response)

    return responses
