from fastapi import Request
from fastapi.responses import JSONResponse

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
    JobStateError,
    JobNotFoundError,
    JobAccessDeniedError,
    ScenarioStateError
)

#users
async def user_not_found_handler(
        request: Request,
        exc: UserNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={'detail': 'User not found'}
    )

async def user_already_exists_handler(
        request: Request,
        exc: UserAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={'detail': 'User already exists'}
    )

async def role_not_found_handler(
        request: Request,
        exc: RoleNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={'detail': 'Role not found'}
    )

#auth
async def invalid_credentials_handler(
        request: Request,
        exc: InvalidCredentialsError
) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={'detail': 'Invalid credentials'}
    )

async def invalid_refresh_token_handler(
        request: Request,
        exc: InvalidRefreshTokenError
) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={'detail': 'Invalid refresh token'}
    )

#documents
async def document_not_found_handler(
        request: Request,
        exc: DocumentNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={'detail': 'Document not found'}
    )

async def document_already_exists_handler(
        request: Request,
        exc: DocumentAlreadyExistsError
):
    return JSONResponse(
        status_code=409,
        content={'detail': 'Document already exists'}
    )

async def document_state_error_handler(
        request: Request,
        exc: DocumentStateError
):
    return JSONResponse(
        status_code=400,
        content={'detail': 'Document state error'}
    )

async def document_access_denied_error_handler(
        request: Request,
        exc: DocumentAccessDeniedError
):
    return JSONResponse(
        status_code=401,
        content={'detail': 'Document access denied'}
    )

#servers
async def server_not_found_handler(
        request: Request,
        exc: ServerNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={'detail': 'Server not found'}
    )

async def server_access_denied_handler(
        request: Request,
        exc: ServerAccessDeniedError
):
    return JSONResponse(
        status_code=401,
        content={'detail': 'Server access denied'}
    )

async def server_selection_error_handler(
        request: Request,
        exc: ServerSelectionError
):
    return JSONResponse(
        status_code=400,
        content={'detail': 'Selected servers are not available for this document'}
    )

#scenarios
async def scenario_not_found_handler(
    request: Request,
    exc: ScenarioNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={'detail': 'Scenario not found'}
    )
async def scenario_state_error_handler(
    request: Request,
    exc: ScenarioStateError
):
    return JSONResponse(
        status_code=400,
        content={'detail': 'Scenario state error'}
    )

#automation jobs
async def job_state_error_handler(
        request: Request,
        exc: JobStateError
):
    return JSONResponse(
        status_code=400,
        content={'detail': 'Job state error'}
    )

async def job_access_denied_error_handler(
        request: Request,
        exc: JobAccessDeniedError
):
    return JSONResponse(
        status_code=401,
        content={'detail': 'Job access denied'}
    )

async def job_not_found_handler(
        request: Request,
        exc: JobNotFoundError
):
    return JSONResponse(
        status_code=404,
        content={'detail': 'Job not found'}
    )

#generic
async def generic_exception_handler(
        request: Request,
        exc: Exception
) -> JSONResponse:
    status_code = getattr(exc, 'status_code', 500)

    return JSONResponse(
        status_code=status_code if isinstance(status_code, int) and 100 <= status_code <= 599 else 500,
        content={'detail': str(exc) or 'Internal server error'}
    )

