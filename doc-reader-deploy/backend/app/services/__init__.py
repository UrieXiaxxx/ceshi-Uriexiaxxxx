"""
服务包
"""
from .file_service import file_service
from .task_service import task_service
from .hr_service import hr_service

__all__ = [
    'file_service',
    'task_service',
    'hr_service',
]