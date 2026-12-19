from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.automation_jobs import (
    AutomationJobCreate,
    AutomationJobResponse,
    JobServerResultResponse
)
from app.services.job_service import (
    get_job as get_job_service,
    get_jobs as get_jobs_service,
    create_job as create_job_service,
    get_job_results as get_job_results_service
)
from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.core.exceptions import DocumentStateError
from app.tasks.automation_tasks import run_job_task

router = APIRouter(prefix='/automation-job', tags=['Job'])

@router.get('/{job_id}', response_model=AutomationJobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)) -> AutomationJobResponse:
    return get_job_service(job_id, db)

@router.get('/')
def get_jobs(db: Session = Depends(get_db)) -> list[AutomationJobResponse]:
    return get_jobs_service(db)

@router.post('/', response_model=AutomationJobResponse)
def create_job(
    data: AutomationJobCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> AutomationJobResponse:
    return create_job_service(data, db, current_user)

@router.post('/{job_id}/run', response_model=AutomationJobResponse)
def run_job(job_id: int, db: Session = Depends(get_db)) -> AutomationJobResponse:
    job = get_job_service(job_id, db)

    if job.status != 'pending':
        raise DocumentStateError

    run_job_task.delay(job_id)

    return AutomationJobResponse.model_validate(job)


@router.get('/{job_id}/results', response_model=list[JobServerResultResponse])
def get_job_results(
    job_id: int,
    db: Session = Depends(get_db)
) -> list[JobServerResultResponse]:
    return get_job_results_service(job_id, db)