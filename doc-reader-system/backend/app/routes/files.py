"""
文件管理路由
"""
import os
import uuid
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.file import File as FileModel
from app.models.admin import Admin
from app.models.task import Task
from app.models.task_store import TaskStore
from app.models.reading_record import ReadingRecord
from app.models.employee import Employee
from app.utils.auth import get_current_admin, get_current_user, get_user_by_token
from app.config import settings

router = APIRouter()


@router.get("")
def list_files(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    status: Optional[int] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    获取文件列表
    - 管理员：查看所有文件
    - 员工：仅查看有权限的文件
    """
    user = current_user["user"]
    user_type = current_user["user_type"]

    query = db.query(FileModel)

    # 员工只能看到有效文件
    if user_type == "employee":
        query = query.filter(FileModel.status == FileModel.STATUS_VALID)
    else:
        # 管理员可按状态筛选
        if status is not None:
            query = query.filter(FileModel.status == status)

    # 分类筛选
    if category:
        query = query.filter(FileModel.category == category)

    # 关键词搜索
    if keyword:
        query = query.filter(FileModel.name.ilike(f"%{keyword}%"))

    # 按创建时间倒序
    query = query.order_by(FileModel.created_at.desc())

    # 统计总数
    total = query.count()

    # 分页
    offset = (page - 1) * page_size
    files = query.offset(offset).limit(page_size).all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [f.to_dict() for f in files]
    }


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    category: str = Form(..., description="文件分类"),
    name: Optional[str] = Form(None, description="文件名称"),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    """
    上传文件
    - 仅管理员可操作
    - 支持 PPT/PDF/Word 格式
    - 单文件最大 20MB
    """
    # 验证文件类型
    file_ext = file.filename.rsplit('.', 1)[-1].lower()
    if file_ext not in settings.ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型，仅支持: {', '.join(settings.ALLOWED_FILE_TYPES)}"
        )

    # 读取文件内容
    content = await file.read()
    file_size = len(content)

    # 验证文件大小
    if file_size > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"文件大小超过限制（最大 {settings.MAX_FILE_SIZE // 1024 // 1024}MB）"
        )

    # 生成存储路径
    today = datetime.now().strftime("%Y/%m/%d")
    file_name = f"{uuid.uuid4().hex}.{file_ext}"
    relative_path = f"{today}/{file_name}"
    full_path = os.path.join(settings.STORAGE_PATH, relative_path)

    # 确保目录存在
    os.makedirs(os.path.dirname(full_path), exist_ok=True)

    # 保存文件
    with open(full_path, 'wb') as f:
        f.write(content)

    # 创建数据库记录
    new_file = FileModel(
        name=name or file.filename,
        original_name=file.filename,
        category=category,
        file_type=file_ext,
        file_size=file_size,
        storage_path=relative_path,
        created_by=admin.id
    )

    db.add(new_file)
    db.commit()
    db.refresh(new_file)

    return {
        "message": "文件上传成功",
        "file": new_file.to_dict()
    }


@router.get("/{file_id}")
def get_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """获取文件详情"""
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")

    # 检查权限（员工只能查看有效文件）
    user_type = current_user["user_type"]
    if user_type == "employee" and file.status != FileModel.STATUS_VALID:
        raise HTTPException(status_code=403, detail="无权访问此文件")

    return file.to_dict()


@router.get("/{file_id}/download")
def download_file(
    file_id: int,
    task_id: Optional[int] = Query(None, description="任务ID"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_user_by_token)
):
    """
    下载/预览文件
    - 返回文件流，浏览器会根据Content-Type决定预览或下载
    - 如果传递task_id，会记录阅读行为
    """
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")

    # 检查权限（员工只能查看有效文件）
    user_type = current_user["user_type"]
    user = current_user["user"]
    if user_type == "employee" and file.status != FileModel.STATUS_VALID:
        raise HTTPException(status_code=403, detail="无权访问此文件")

    # 记录阅读行为（员工且有task_id）
    if user_type == "employee" and task_id:
        record_reading(db, task_id, file_id, user)

    # 构建文件完整路径
    full_path = os.path.join(settings.STORAGE_PATH, file.storage_path)

    if not os.path.exists(full_path):
        # 如果文件不存在，返回模拟数据（演示模式）
        # 在实际环境中应该返回404
        raise HTTPException(status_code=404, detail="文件不存在")

    # 根据文件类型设置Content-Type
    content_types = {
        "pdf": "application/pdf",
        "ppt": "application/vnd.ms-powerpoint",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "doc": "application/msword",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    }
    content_type = content_types.get(file.file_type, "application/octet-stream")

    return FileResponse(
        path=full_path,
        filename=file.original_name,
        media_type=content_type
    )


def record_reading(db: Session, task_id: int, file_id: int, employee: Employee):
    """记录阅读行为"""
    from datetime import datetime

    # 获取员工门店ID
    store_id = employee.store_id
    if not store_id:
        return

    # 检查任务是否存在
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        return

    # 检查门店是否在任务范围内
    task_store = db.query(TaskStore).filter(
        TaskStore.task_id == task_id,
        TaskStore.store_id == store_id
    ).first()

    if not task_store:
        return

    # 创建阅读记录（每次阅读都记录）
    new_record = ReadingRecord(
        task_id=task_id,
        file_id=file_id,
        store_id=store_id,
        employee_id=employee.id,
        read_type=ReadingRecord.TYPE_PREVIEW
    )
    db.add(new_record)

    # 检查是否首次阅读（门店维度）
    if task_store.is_read == 0:
        # 首次阅读，更新门店状态和任务统计
        task_store.is_read = 1
        task_store.first_read_at = datetime.utcnow()

        # 更新任务的已读门店数
        task.read_count = (task.read_count or 0) + 1

    db.commit()


@router.delete("/{file_id}")
def void_file(
    file_id: int,
    reason: str = Query(None, description="作废原因"),
    db: Session = Depends(get_db),
    admin: Admin = Depends(get_current_admin)
):
    """
    作废文件
    - 仅管理员可操作
    - 作废后所有关联任务不可见
    """
    file = db.query(FileModel).filter(FileModel.id == file_id).first()

    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")

    if file.status == FileModel.STATUS_VOID:
        raise HTTPException(status_code=400, detail="文件已作废")

    # 更新文件状态
    file.status = FileModel.STATUS_VOID
    file.void_reason = reason
    file.void_by = admin.id
    file.void_at = datetime.utcnow().isoformat()

    db.commit()

    return {
        "message": "文件已作废",
        "file": file.to_dict()
    }