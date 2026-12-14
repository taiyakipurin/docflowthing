from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.api.dependencies import get_current_user
from app.models.user import User
from app.schemas.execution_act import ExecutionActResponse
from app.services.act_service import get_acts as get_acts_service

router = APIRouter(prefix='/acts', tags=['Acts'])


@router.get('/', response_model=list[ExecutionActResponse])
def list_acts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_acts_service(db, current_user)
