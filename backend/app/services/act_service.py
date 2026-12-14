from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models import ExecutionAct, User
from app.schemas.execution_act import ExecutionActResponse, ActServerResult


def _format_user_name(user: User | None) -> str | None:
    if user is None:
        return None

    full_name = f'{user.first_name or ""} {user.last_name or ""}'.strip()

    return full_name or user.username


def _truncate_description(text: str | None) -> str | None:
    if not text:
        return None

    description = text.strip()

    if len(description) > 200:
        description = f'{description[:200]}…'

    return description


def get_acts(
    db: Session,
    user: User
) -> list[ExecutionActResponse]:
    acts = db.scalars(
        select(ExecutionAct).order_by(ExecutionAct.id)
    ).all()

    responses: list[ExecutionActResponse] = []

    for act in acts:
        response = ExecutionActResponse.model_validate(act)

        if act.document is not None:
            response.document_title = act.document.title

        if act.creator is not None:
            response.author_name = _format_user_name(act.creator)

        if act.job is not None:
            job = act.job

            response.scenario_name = \
                job.scenario.name if job.scenario else None
            response.job_status = job.status

            for server_result in job.server_results:
                description = _truncate_description(
                    server_result.stderr or server_result.stdout
                )

                response.servers.append(
                    ActServerResult(
                        hostname=(
                            server_result.server.hostname
                            if server_result.server
                            else '—'
                        ),
                        result=server_result.status,
                        description=description
                    )
                )

        responses.append(response)

    return responses
