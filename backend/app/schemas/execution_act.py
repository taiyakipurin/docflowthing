from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime

class ActServerResult(BaseModel):
    hostname: str
    result: str
    description: str | None = None

class ExecutionActCreate(BaseModel):
    document_id: int
    job_id: int | None = None
    file_path: str

class ExecutionActResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    document_id: int
    job_id: int | None
    generated_by: int
    created_at: datetime
    file_path: str
    document_title: str | None = None
    author_name: str | None = None
    scenario_name: str | None = None
    job_status: str | None = None
    servers: list[ActServerResult] = Field(default_factory=list)
