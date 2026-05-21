"""
路由包
"""
from .auth import router as auth_router
from .files import router as files_router
from .tasks import router as tasks_router
from .statistics import router as statistics_router
from .admin import router as admin_router

__all__ = [
    'auth_router',
    'files_router',
    'tasks_router',
    'statistics_router',
    'admin_router',
]