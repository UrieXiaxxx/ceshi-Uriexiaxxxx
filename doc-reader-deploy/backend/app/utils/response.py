"""
响应工具函数
"""
from typing import Any, Optional
from pydantic import BaseModel


class ResponseModel(BaseModel):
    """统一响应模型"""
    code: int = 200
    message: str = "success"
    data: Optional[Any] = None


class PageResponseModel(BaseModel):
    """分页响应模型"""
    code: int = 200
    message: str = "success"
    total: int = 0
    page: int = 1
    page_size: int = 20
    items: list = []


def success(data: Any = None, message: str = "success") -> dict:
    """成功响应"""
    return {
        "code": 200,
        "message": message,
        "data": data
    }


def error(message: str, code: int = 400) -> dict:
    """错误响应"""
    return {
        "code": code,
        "message": message,
        "data": None
    }


def page_response(
    items: list,
    total: int,
    page: int = 1,
    page_size: int = 20,
    message: str = "success"
) -> dict:
    """分页响应"""
    return {
        "code": 200,
        "message": message,
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items
    }