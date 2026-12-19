from celery import shared_task

from app.core.database import SessionLocal
from app.services.job_service import run_job as run_job_service

@shared_task(
    bind=True,
    name='automation.run_job',
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 5}
)
def run_job_task(self, job_id: int):
    db = SessionLocal()

    try:
        return run_job_service(job_id, db)
    finally:
        db.close()
