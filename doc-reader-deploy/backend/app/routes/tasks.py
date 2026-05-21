"""
任务管理路由
"""
from datetime import datetime
from typing import List, Optional
from urllib.parse import quote
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from app.database import get_db
from app.models.task import Task
from app.models.file import File as FileModel
from app.models.store import Store
from app.models.task_store import TaskStore
from app.utils.auth import get_current_admin, get_current_user

router = APIRouter()


class TaskCreateRequest(BaseModel):
    name: str
    category: str  # 任务分类
    file_id: int
    deadline: str  # 字符串格式日期
    scope_type: str
    scope_data: List[int] = []


class TaskRevokeRequest(BaseModel):
    reason: str = None


def parse_datetime(date_str: str) -> datetime:
    """解析日期字符串"""
    formats = [
        '%Y-%m-%dT%H:%M:%S.%fZ',
        '%Y-%m-%dT%H:%M:%SZ',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d'
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f'无效的日期格式: {date_str}')


@router.get("")
def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    query = db.query(Task)

    if current_user["user_type"] == "employee":
        query = query.filter(Task.status.in_([Task.STATUS_ACTIVE, Task.STATUS_EXPIRED]))

    if status:
        query = query.filter(Task.status == status)
    if category:
        query = query.filter(Task.category == category)
    if keyword:
        query = query.filter(Task.name.ilike(f"%{keyword}%"))

    query = query.order_by(Task.created_at.desc())
    total = query.count()
    offset = (page - 1) * page_size
    tasks = query.offset(offset).limit(page_size).all()

    # 构建返回数据，包含文件信息
    items = []
    for task in tasks:
        task_dict = task.to_dict()
        # 获取关联文件信息
        file = db.query(FileModel).filter(FileModel.id == task.file_id).first()
        task_dict["file"] = file.to_dict() if file else None
        items.append(task_dict)

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("")
def create_task(request: TaskCreateRequest, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    # 解析日期
    try:
        deadline = parse_datetime(request.deadline)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # 验证分类
    valid_categories = [Task.CATEGORY_COMPANY_POLICY, Task.CATEGORY_PRODUCT_TRAINING, Task.CATEGORY_ACTIVITY_NOTICE]
    if request.category not in valid_categories:
        raise HTTPException(status_code=400, detail="无效的任务分类")

    # 验证文件
    file = db.query(FileModel).filter(FileModel.id == request.file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="文件不存在")
    if file.status != FileModel.STATUS_VALID:
        raise HTTPException(status_code=400, detail="文件已作废")

    # 验证文件分类与任务分类一致
    if file.category != request.category:
        raise HTTPException(status_code=400, detail="文件分类与任务分类不一致")

    if deadline <= datetime.utcnow():
        raise HTTPException(status_code=400, detail="截止时间必须大于当前时间")

    task = Task(name=request.name, category=request.category, file_id=request.file_id, deadline=deadline,
                status=Task.STATUS_DRAFT, scope_type=request.scope_type,
                scope_data={"ids": request.scope_data}, created_by=admin.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"message": "任务创建成功", "task": task.to_dict()}


@router.post("/{task_id}/publish")
def publish_task(task_id: int, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != Task.STATUS_DRAFT:
        raise HTTPException(status_code=400, detail="只有草稿状态的任务可以下发")

    store_ids = _get_store_ids(db, task.scope_type, task.scope_data)
    if not store_ids:
        raise HTTPException(status_code=400, detail="未选择下发的门店")

    task.status = Task.STATUS_ACTIVE
    task.published_at = datetime.utcnow()
    task.store_count = len(store_ids)

    for store_id in store_ids:
        db.add(TaskStore(task_id=task.id, store_id=store_id, is_read=0))
    db.commit()
    return {"message": "任务下发成功", "task": task.to_dict(), "store_count": len(store_ids)}


@router.post("/{task_id}/revoke")
def revoke_task(task_id: int, request: TaskRevokeRequest, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status not in [Task.STATUS_ACTIVE, Task.STATUS_EXPIRED]:
        raise HTTPException(status_code=400, detail="只能撤回进行中或已到期的任务")

    task.status = Task.STATUS_REVOKED
    task.revoke_reason = request.reason
    task.revoked_by = admin.id
    task.revoked_at = datetime.utcnow()
    db.commit()
    return {"message": "任务已撤回", "task": task.to_dict()}


@router.get("/{task_id}")
def get_task(task_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if current_user["user_type"] == "employee" and task.status not in [Task.STATUS_ACTIVE, Task.STATUS_EXPIRED]:
        raise HTTPException(status_code=403, detail="无权访问此任务")

    file = db.query(FileModel).filter(FileModel.id == task.file_id).first()
    task_dict = task.to_dict()
    task_dict["file"] = file.to_dict() if file else None
    return task_dict


@router.get("/{task_id}/stores")
def get_task_stores(task_id: int, is_read: Optional[int] = None, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    query = db.query(TaskStore, Store).join(Store, TaskStore.store_id == Store.id).filter(TaskStore.task_id == task_id)
    if is_read is not None:
        query = query.filter(TaskStore.is_read == is_read)

    items = [{"store_id": s.id, "store_code": s.store_code, "store_name": s.store_name,
              "area_name": s.area_name, "piece_area": s.piece_area, "city": s.city,
              "is_read": ts.is_read, "first_read_at": ts.first_read_at.isoformat() if ts.first_read_at else None}
             for ts, s in query.all()]
    return {"task_id": task_id, "total": len(items), "items": items}


@router.get("/{task_id}/stores/export")
def export_task_stores(task_id: int, is_read: Optional[int] = None, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    """导出任务明细数据到Excel"""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 查询任务门店数据
    query = db.query(TaskStore, Store).join(Store, TaskStore.store_id == Store.id).filter(TaskStore.task_id == task_id)
    if is_read is not None:
        query = query.filter(TaskStore.is_read == is_read)

    results = query.all()

    # 创建Excel工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "任务明细"

    # 设置样式
    header_font = Font(bold=True, size=12)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font_white = Font(bold=True, size=12, color="FFFFFF")
    center_alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # 写入标题行
    headers = ["序号", "门店编码", "门店名称", "区域", "片区", "城市", "阅读状态", "首次阅读时间"]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font_white
        cell.fill = header_fill
        cell.alignment = center_alignment
        cell.border = thin_border

    # 写入数据
    for row, (ts, s) in enumerate(results, 2):
        ws.cell(row=row, column=1, value=row-1).border = thin_border
        ws.cell(row=row, column=2, value=s.store_code or "").border = thin_border
        ws.cell(row=row, column=3, value=s.store_name or "").border = thin_border
        ws.cell(row=row, column=4, value=s.area_name or "").border = thin_border
        ws.cell(row=row, column=5, value=s.piece_area or "").border = thin_border
        ws.cell(row=row, column=6, value=s.city or "").border = thin_border
        ws.cell(row=row, column=7, value="已读" if ts.is_read == 1 else "未读").border = thin_border
        ws.cell(row=row, column=8, value=ts.first_read_at.strftime("%Y-%m-%d %H:%M:%S") if ts.first_read_at else "").border = thin_border

        # 设置对齐
        for col in range(1, 9):
            ws.cell(row=row, column=col).alignment = center_alignment

    # 设置列宽
    column_widths = [8, 15, 25, 12, 12, 12, 12, 20]
    for i, width in enumerate(column_widths, 1):
        ws.column_dimensions[chr(64 + i)].width = width

    # 保存到BytesIO
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    # 生成文件名
    filename = f"任务明细_{task.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    encoded_filename = quote(filename)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"}
    )


def _get_store_ids(db: Session, scope_type: str, scope_data: dict) -> List[int]:
    if scope_type == Task.SCOPE_ALL:
        # 排除电商门店
        return [s[0] for s in db.query(Store.id).filter(
            Store.status == 1,
            Store.area_name != '电商'
        ).all()]
    elif scope_type == Task.SCOPE_STORE:
        return scope_data.get("ids", [])
    elif scope_type == Task.SCOPE_REGION:
        # 排除电商门店
        return [s[0] for s in db.query(Store.id).filter(
            Store.region_id.in_(scope_data.get("ids", [])),
            Store.status == 1,
            Store.area_name != '电商'
        ).all()]
    return []


@router.get("/files/by-category")
def get_files_by_category(
    category: str = Query(..., description="任务分类"),
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """根据任务分类获取可选文件列表"""
    files = db.query(FileModel).filter(
        FileModel.category == category,
        FileModel.status == FileModel.STATUS_VALID
    ).order_by(FileModel.created_at.desc()).all()

    return {
        "items": [{
            "id": f.id,
            "name": f.name,
            "file_type": f.file_type,
            "file_size": f.file_size,
            "created_at": f.created_at.isoformat() if f.created_at else None
        } for f in files]
    }


def sync_task_statistics(db: Session, task_id: int = None) -> dict:
    """
    同步任务统计数据
    - 更新 store_count 为实际的门店关联数
    - 更新 read_count 为实际的已读门店数
    返回: 更新的任务数量和详情
    """
    from sqlalchemy import func

    if task_id:
        tasks = db.query(Task).filter(Task.id == task_id).all()
    else:
        tasks = db.query(Task).all()

    updated = []
    for task in tasks:
        # 计算实际的门店数
        actual_store_count = db.query(TaskStore).filter(
            TaskStore.task_id == task.id
        ).count()

        # 计算实际的已读门店数
        actual_read_count = db.query(TaskStore).filter(
            TaskStore.task_id == task.id,
            TaskStore.is_read == 1
        ).count()

        # 更新任务统计
        old_store_count = task.store_count
        old_read_count = task.read_count

        task.store_count = actual_store_count
        task.read_count = actual_read_count

        if old_store_count != actual_store_count or old_read_count != actual_read_count:
            updated.append({
                "task_id": task.id,
                "task_name": task.name,
                "store_count": {"old": old_store_count, "new": actual_store_count},
                "read_count": {"old": old_read_count, "new": actual_read_count}
            })

    db.commit()
    return {"updated_count": len(updated), "tasks": updated}


@router.post("/sync-statistics")
def sync_statistics(
    task_id: Optional[int] = Query(None, description="任务ID，不传则同步所有任务"),
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """
    同步任务统计数据（管理员）
    - 修复 store_count 和 read_count 不一致的问题
    """
    result = sync_task_statistics(db, task_id)
    return {"message": "统计数据同步完成", **result}