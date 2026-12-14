from .users import router as user_router
from .roles import router as role_router
from .auth import router as auth_router
from .docs import router as doc_router
from .server import router as server_router
from .scenario import router as scenario_router
from .job import router as automation_job_router
from .audit import router as audit_router
from .act import router as act_router

__all__ = [
    'user_router',
    'role_router',
    'auth_router',
    'doc_router',
    'server_router',
    'scenario_router',
    'automation_job_router',
    'audit_router',
    'act_router'
]
