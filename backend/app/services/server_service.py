from sqlalchemy.orm import Session
from sqlalchemy import select

from app.schemas.server import ServerResponse, ServerCreate, ServerUpdate
from app.models import Server, User
from app.core.exceptions import ServerNotFoundError, ServerAccessDeniedError
from app.services.audit_service import add_audit_log

def get_servers(db: Session, user: User) -> list[ServerResponse]:
    servers = db.scalars(
        select(Server) .order_by(Server.id)
    ).all()

    return [ServerResponse.model_validate(server) for server in servers]

def get_server(db: Session, server_id: int, user: User) -> ServerResponse:
    server = db.scalar(
        select(Server).where(Server.id == server_id)
    )

    if server is None:
        raise ServerNotFoundError

    return ServerResponse.model_validate(server)

def create_server(db: Session, data: ServerCreate, user: User) -> ServerResponse:
    server = Server(**data.model_dump())

    try:
        db.add(server)

        add_audit_log(
            db,
            action='server_created',
            entity_type='Server',
            entity_id=server.id,
            details={'description': server.description or ''},
            user_id=user.id
        )

        db.commit()
        db.refresh(server)
    except Exception:
        db.rollback()
        raise

    return ServerResponse.model_validate(server)

def update_server(db: Session, server_id: int, data: ServerUpdate, user: User) -> ServerResponse:
    server = db.scalar(
        select(Server).where(Server.id == server_id)
    )

    if server is None:
        raise ServerNotFoundError

    update_data = data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(server, key, value)

    try:
        add_audit_log(
            db,
            action='server_updated',
            entity_type='Server',
            entity_id=server.id,
            details={'changed_fields': sorted(update_data.keys())},
            user_id=user.id
        )

        db.add(server)
        db.commit()
        db.refresh(server)
    except Exception:
        db.rollback()
        raise

    return ServerResponse.model_validate(server)

def delete_server(db: Session, server_id: int, user: User) -> ServerResponse:
    server = db.scalar(
        select(Server).where(Server.id == server_id)
    )

    if server is None:
        raise ServerNotFoundError

    response = ServerResponse.model_validate(server)

    try:
        add_audit_log(
            db,
            action='server_deleted',
            entity_type='Server',
            entity_id=server.id,
            details={'hostname': server.hostname},
            user_id=user.id
        )

        for job_result in list(server.job_results):
            db.delete(job_result)

        for document in list(server.documents):
            document.servers.remove(server)

        db.delete(server)
        db.commit()
    except Exception:
        raise

    return response



