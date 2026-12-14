from fastapi import FastAPI, APIRouter

from app.core.exceptions import (
    UserNotFoundError,
    UserAlreadyExistsError,
    RoleNotFoundError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    DocumentNotFoundError,
    DocumentAlreadyExistsError,
    DocumentStateError,
    DocumentAccessDeniedError,
    ServerNotFoundError,
    ServerAccessDeniedError,
    ServerSelectionError,
    ScenarioNotFoundError,
    ScenarioStateError,
    JobStateError,
    JobAccessDeniedError,
    JobNotFoundError
)

from app.core.handlers import (
    generic_exception_handler,
    user_not_found_handler,
    user_already_exists_handler,
    role_not_found_handler,
    invalid_credentials_handler,
    invalid_refresh_token_handler,
    document_not_found_handler,
    document_already_exists_handler,
    document_state_error_handler,
    document_access_denied_error_handler,
    server_not_found_handler,
    server_access_denied_handler,
    server_selection_error_handler,
    scenario_not_found_handler,
    scenario_state_error_handler,
    job_state_error_handler,
    job_access_denied_error_handler,
    job_not_found_handler
)

from app.api.v1.routes import (
    user_router,
    role_router,
    auth_router,
    doc_router,
    server_router,
    scenario_router,
    automation_job_router,
    audit_router,
    act_router
)

def create_app():
    app = FastAPI()

    app.add_exception_handler(UserNotFoundError, user_not_found_handler)
    app.add_exception_handler(UserAlreadyExistsError, user_already_exists_handler)
    app.add_exception_handler(RoleNotFoundError, role_not_found_handler)
    app.add_exception_handler(InvalidCredentialsError, invalid_credentials_handler)
    app.add_exception_handler(InvalidRefreshTokenError, invalid_refresh_token_handler)
    app.add_exception_handler(DocumentNotFoundError, document_not_found_handler)
    app.add_exception_handler(DocumentAlreadyExistsError, document_already_exists_handler)
    app.add_exception_handler(DocumentStateError, document_state_error_handler)
    app.add_exception_handler(DocumentAccessDeniedError, document_access_denied_error_handler)
    app.add_exception_handler(ServerNotFoundError, server_not_found_handler)
    app.add_exception_handler(ServerAccessDeniedError, server_access_denied_handler)
    app.add_exception_handler(ServerSelectionError, server_selection_error_handler)
    app.add_exception_handler(ScenarioNotFoundError, scenario_not_found_handler)
    app.add_exception_handler(ScenarioStateError, scenario_state_error_handler)
    app.add_exception_handler(JobStateError, job_state_error_handler)
    app.add_exception_handler(JobAccessDeniedError, job_access_denied_error_handler)
    app.add_exception_handler(JobNotFoundError, job_not_found_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    api_v1 = APIRouter(prefix="/api/v1")

    @app.get('/')
    def root():
        return {'message': 'ハローエブリニャン'}

    api_v1.include_router(user_router)
    api_v1.include_router(role_router)
    api_v1.include_router(auth_router)
    api_v1.include_router(doc_router)
    api_v1.include_router(server_router)
    api_v1.include_router(scenario_router)
    api_v1.include_router(automation_job_router)
    api_v1.include_router(audit_router)
    api_v1.include_router(act_router)
    app.include_router(api_v1)

    return app