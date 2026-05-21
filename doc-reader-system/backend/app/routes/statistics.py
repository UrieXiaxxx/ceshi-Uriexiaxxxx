"""
统计分析路由 - 阅读率报表
"""
from datetime import datetime, timedelta
from typing import Optional, List
from urllib.parse import quote
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, case
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from app.database import get_db
from app.models.task import Task
from app.models.store import Store
from app.models.task_store import TaskStore
from app.utils.auth import get_current_admin, get_current_user

router = APIRouter()


def get_read_rate(total: int, read: int) -> float:
    """计算阅读率"""
    if total == 0:
        return 0.0
    return round(read / total * 100, 2)


def export_excel(headers: List[str], data: List[List], filename: str):
    """生成Excel文件"""
    wb = Workbook()
    ws = wb.active

    # 样式
    header_font = Font(bold=True, size=11, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    # 写入表头
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border

    # 写入数据
    for row_idx, row_data in enumerate(data, 2):
        for col_idx, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.alignment = center_align
            cell.border = thin_border

    # 设置列宽
    for col in range(1, len(headers) + 1):
        ws.column_dimensions[chr(64 + col)].width = 15

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    # URL编码文件名以支持中文
    encoded_filename = quote(filename)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"}
    )


# ==================== 1. 任务维度报表 ====================
@router.get("/by-task")
def get_statistics_by_task(
    task_id: Optional[int] = None,
    keyword: Optional[str] = None,
    publish_start: Optional[str] = None,
    publish_end: Optional[str] = None,
    deadline_start: Optional[str] = None,
    deadline_end: Optional[str] = None,
    sort_by: str = "publish_time",
    sort_order: str = "desc",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """任务维度阅读率报表"""
    query = db.query(Task).filter(Task.status.in_(['active', 'expired', 'revoked']))

    if task_id:
        query = query.filter(Task.id == task_id)
    if keyword:
        query = query.filter(Task.name.ilike(f"%{keyword}%"))
    if publish_start:
        query = query.filter(Task.published_at >= datetime.fromisoformat(publish_start))
    if publish_end:
        query = query.filter(Task.published_at <= datetime.fromisoformat(publish_end))
    if deadline_start:
        query = query.filter(Task.deadline >= datetime.fromisoformat(deadline_start))
    if deadline_end:
        query = query.filter(Task.deadline <= datetime.fromisoformat(deadline_end))

    # 排序
    sort_column = {
        "read_rate": Task.read_count,
        "publish_time": Task.published_at,
        "task_name": Task.name
    }.get(sort_by, Task.published_at)

    if sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    total = query.count()
    tasks = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for task in tasks:
        unread_count = task.store_count - task.read_count
        items.append({
            "task_id": task.id,
            "task_name": task.name,
            "publish_time": task.published_at.isoformat() if task.published_at else None,
            "deadline": task.deadline.isoformat() if task.deadline else None,
            "total_stores": task.store_count,
            "read_stores": task.read_count,
            "unread_stores": unread_count,
            "read_rate": get_read_rate(task.store_count, task.read_count)
        })

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/by-task/export")
def export_statistics_by_task(
    task_id: Optional[int] = None,
    keyword: Optional[str] = None,
    publish_start: Optional[str] = None,
    publish_end: Optional[str] = None,
    deadline_start: Optional[str] = None,
    deadline_end: Optional[str] = None,
    sort_by: str = "publish_time",
    sort_order: str = "desc",
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """导出任务维度报表"""
    query = db.query(Task).filter(Task.status.in_(['active', 'expired', 'revoked']))

    if task_id:
        query = query.filter(Task.id == task_id)
    if keyword:
        query = query.filter(Task.name.ilike(f"%{keyword}%"))
    if publish_start:
        query = query.filter(Task.published_at >= datetime.fromisoformat(publish_start))
    if publish_end:
        query = query.filter(Task.published_at <= datetime.fromisoformat(publish_end))
    if deadline_start:
        query = query.filter(Task.deadline >= datetime.fromisoformat(deadline_start))
    if deadline_end:
        query = query.filter(Task.deadline <= datetime.fromisoformat(deadline_end))

    # 排序
    sort_column = {
        "read_rate": Task.read_count,
        "publish_time": Task.published_at,
        "task_name": Task.name
    }.get(sort_by, Task.published_at)

    if sort_order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    tasks = query.limit(10000).all()

    headers = ["任务ID", "任务名称", "发布时间", "截止时间", "应阅读门店数", "已阅读门店数", "未阅读门店数", "阅读率"]
    data = []
    for task in tasks:
        publish_time = task.published_at.strftime('%Y-%m-%d %H:%M') if task.published_at else ""
        deadline = task.deadline.strftime('%Y-%m-%d %H:%M') if task.deadline else ""
        unread_count = task.store_count - task.read_count
        data.append([
            task.id,
            task.name,
            publish_time,
            deadline,
            task.store_count,
            task.read_count,
            unread_count,
            f"{get_read_rate(task.store_count, task.read_count)}%"
        ])

    return export_excel(headers, data, f"任务维度阅读率报表_{datetime.now().strftime('%Y%m%d')}.xlsx")


# ==================== 2. 门店维度报表 ====================
@router.get("/by-store")
def get_statistics_by_store(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    store_keyword: Optional[str] = None,
    is_read: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """门店维度阅读率报表"""
    query = db.query(TaskStore, Store, Task).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(Task.status.in_(['active', 'expired', 'revoked']))

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)
    if store_keyword:
        query = query.filter(or_(
            Store.store_code.ilike(f"%{store_keyword}%"),
            Store.store_name.ilike(f"%{store_keyword}%")
        ))
    if is_read is not None:
        query = query.filter(TaskStore.is_read == is_read)

    query = query.order_by(TaskStore.task_id, Store.store_name)

    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for ts, store, task in rows:
        items.append({
            "store_code": store.store_code,
            "store_name": store.store_name,
            "piece_area": store.piece_area,
            "area_name": store.area_name,
            "task_id": task.id,
            "task_name": task.name,
            "publish_time": task.published_at.isoformat() if task.published_at else None,
            "deadline": task.deadline.isoformat() if task.deadline else None,
            "is_read": ts.is_read,
            "read_time": ts.first_read_at.isoformat() if ts.first_read_at else None
        })

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/by-store/export")
def export_statistics_by_store(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    store_keyword: Optional[str] = None,
    is_read: Optional[int] = None,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """导出门店维度报表"""
    query = db.query(TaskStore, Store, Task).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(Task.status.in_(['active', 'expired', 'revoked']))

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)
    if store_keyword:
        query = query.filter(or_(
            Store.store_code.ilike(f"%{store_keyword}%"),
            Store.store_name.ilike(f"%{store_keyword}%")
        ))
    if is_read is not None:
        query = query.filter(TaskStore.is_read == is_read)

    rows = query.order_by(TaskStore.task_id, Store.store_name).limit(10000).all()

    headers = ["门店编码", "门店名称", "所属片区", "所属大区", "任务ID", "任务名称", "任务发布时间", "任务截止时间", "阅读状态", "阅读完成时间"]
    data = []
    for ts, store, task in rows:
        publish_time = task.published_at.strftime('%Y-%m-%d %H:%M') if task.published_at else ""
        deadline = task.deadline.strftime('%Y-%m-%d %H:%M') if task.deadline else ""
        read_time = ts.first_read_at.strftime('%Y-%m-%d %H:%M') if ts.first_read_at else ""
        data.append([
            store.store_code,
            store.store_name,
            store.piece_area,
            store.area_name,
            task.id,
            task.name,
            publish_time,
            deadline,
            "已阅读" if ts.is_read else "未阅读",
            read_time
        ])

    return export_excel(headers, data, f"门店维度阅读率报表_{datetime.now().strftime('%Y%m%d')}.xlsx")


# ==================== 3. 片区维度报表 ====================
@router.get("/by-piece")
def get_statistics_by_piece(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """片区维度阅读率报表 - 每个片区一行汇总数据"""
    # 按片区分组统计（不按任务分组，汇总所有任务）
    query = db.query(
        Store.piece_area,
        Store.area_name,
        func.count(TaskStore.id).label('total_stores'),
        func.sum(case((TaskStore.is_read == 1, 1), else_=0)).label('read_stores')
    ).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    ).group_by(
        Store.piece_area, Store.area_name
    )

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)

    query = query.order_by(Store.area_name, Store.piece_area)

    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for row in rows:
        total_stores = row.total_stores
        read_stores = row.read_stores or 0
        items.append({
            "piece_area": row.piece_area,
            "area_name": row.area_name,
            "total_stores": total_stores,
            "read_stores": read_stores,
            "unread_stores": total_stores - read_stores,
            "read_rate": get_read_rate(total_stores, read_stores)
        })

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/by-piece/export")
def export_statistics_by_piece(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """导出片区维度报表"""
    query = db.query(
        Store.piece_area,
        Store.area_name,
        func.count(TaskStore.id).label('total_stores'),
        func.sum(case((TaskStore.is_read == 1, 1), else_=0)).label('read_stores')
    ).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    ).group_by(
        Store.piece_area, Store.area_name
    )

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)

    rows = query.order_by(Store.area_name, Store.piece_area).all()

    headers = ["片区名称", "所属大区", "应阅读门店数", "已阅读门店数", "未阅读门店数", "阅读率"]
    data = []
    for row in rows:
        total_stores = row.total_stores
        read_stores = row.read_stores or 0
        data.append([
            row.piece_area,
            row.area_name,
            total_stores,
            read_stores,
            total_stores - read_stores,
            f"{get_read_rate(total_stores, read_stores)}%"
        ])

    return export_excel(headers, data, f"片区维度阅读率报表_{datetime.now().strftime('%Y%m%d')}.xlsx")


# ==================== 4. 大区维度报表 ====================
@router.get("/by-area")
def get_statistics_by_area(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """大区维度阅读率报表 - 每个大区一行汇总数据"""
    query = db.query(
        Store.area_name,
        func.count(TaskStore.id).label('total_stores'),
        func.sum(case((TaskStore.is_read == 1, 1), else_=0)).label('read_stores')
    ).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    ).group_by(
        Store.area_name
    )

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)

    query = query.order_by(Store.area_name)

    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for row in rows:
        total_stores = row.total_stores
        read_stores = row.read_stores or 0
        items.append({
            "area_name": row.area_name,
            "total_stores": total_stores,
            "read_stores": read_stores,
            "unread_stores": total_stores - read_stores,
            "read_rate": get_read_rate(total_stores, read_stores)
        })

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/by-area/export")
def export_statistics_by_area(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """导出大区维度报表"""
    query = db.query(
        Store.area_name,
        func.count(TaskStore.id).label('total_stores'),
        func.sum(case((TaskStore.is_read == 1, 1), else_=0)).label('read_stores')
    ).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    ).group_by(
        Store.area_name
    )

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)

    rows = query.order_by(Store.area_name).all()

    headers = ["大区名称", "应阅读门店数", "已阅读门店数", "未阅读门店数", "阅读率"]
    data = []
    for row in rows:
        total_stores = row.total_stores
        read_stores = row.read_stores or 0
        data.append([
            row.area_name,
            total_stores,
            read_stores,
            total_stores - read_stores,
            f"{get_read_rate(total_stores, read_stores)}%"
        ])

    return export_excel(headers, data, f"大区维度阅读率报表_{datetime.now().strftime('%Y%m%d')}.xlsx")


# ==================== 5. 时间维度报表 ====================
@router.get("/by-time")
def get_statistics_by_time(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    store_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    granularity: str = "day",  # day, week, month
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """时间维度阅读率报表（累计）"""
    # 查询TaskStore数据
    query = db.query(TaskStore).join(
        Task, TaskStore.task_id == Task.id
    ).join(
        Store, TaskStore.store_id == Store.id
    ).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    )

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)
    if store_id:
        query = query.filter(TaskStore.store_id == store_id)

    # 获取所有已读记录
    read_query = query.filter(TaskStore.is_read == 1, TaskStore.first_read_at.isnot(None))

    # 按时间分组 - MySQL 使用 DATE_FORMAT
    if granularity == "day":
        time_format = func.date_format(TaskStore.first_read_at, '%Y-%m-%d')
    elif granularity == "week":
        time_format = func.date_format(TaskStore.first_read_at, '%Y-%u')
    else:  # month
        time_format = func.date_format(TaskStore.first_read_at, '%Y-%m')

    # 统计每个时间点的阅读数
    read_stats = db.query(
        time_format.label('time_period'),
        func.count(TaskStore.id).label('read_count')
    ).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(
        TaskStore.is_read == 1,
        TaskStore.first_read_at.isnot(None),
        Task.status.in_(['active', 'expired', 'revoked'])
    )

    if task_id:
        read_stats = read_stats.filter(TaskStore.task_id == task_id)
    if area_name:
        read_stats = read_stats.filter(Store.area_name == area_name)
    if piece_area:
        read_stats = read_stats.filter(Store.piece_area == piece_area)
    if store_id:
        read_stats = read_stats.filter(TaskStore.store_id == store_id)
    if start_date:
        read_stats = read_stats.filter(TaskStore.first_read_at >= datetime.fromisoformat(start_date))
    if end_date:
        read_stats = read_stats.filter(TaskStore.first_read_at <= datetime.fromisoformat(end_date))

    read_stats = read_stats.group_by(time_format).order_by(time_format).all()

    # 计算累计
    total_stores = query.count()
    items = []
    cumulative_read = 0

    for stat in read_stats:
        cumulative_read += stat.read_count
        items.append({
            "time_period": stat.time_period,
            "cumulative_total": total_stores,
            "cumulative_read": cumulative_read,
            "cumulative_unread": total_stores - cumulative_read,
            "cumulative_rate": get_read_rate(total_stores, cumulative_read)
        })

    total = len(items)
    start = (page - 1) * page_size
    items = items[start:start + page_size]

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/by-time/export")
def export_statistics_by_time(
    task_id: Optional[int] = None,
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    store_id: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    granularity: str = "day",
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """导出时间维度报表"""
    # 基础查询
    query = db.query(TaskStore).join(
        Task, TaskStore.task_id == Task.id
    ).join(
        Store, TaskStore.store_id == Store.id
    ).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    )

    if task_id:
        query = query.filter(TaskStore.task_id == task_id)
    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)
    if store_id:
        query = query.filter(TaskStore.store_id == store_id)

    # 按时间分组 - MySQL 使用 DATE_FORMAT
    if granularity == "day":
        time_format = func.date_format(TaskStore.first_read_at, '%Y-%m-%d')
    elif granularity == "week":
        time_format = func.date_format(TaskStore.first_read_at, '%Y-%u')
    else:
        time_format = func.date_format(TaskStore.first_read_at, '%Y-%m')

    # 统计每个时间点的阅读数
    read_stats = db.query(
        time_format.label('time_period'),
        func.count(TaskStore.id).label('read_count')
    ).join(
        Store, TaskStore.store_id == Store.id
    ).join(
        Task, TaskStore.task_id == Task.id
    ).filter(
        TaskStore.is_read == 1,
        TaskStore.first_read_at.isnot(None),
        Task.status.in_(['active', 'expired', 'revoked'])
    )

    if task_id:
        read_stats = read_stats.filter(TaskStore.task_id == task_id)
    if area_name:
        read_stats = read_stats.filter(Store.area_name == area_name)
    if piece_area:
        read_stats = read_stats.filter(Store.piece_area == piece_area)
    if store_id:
        read_stats = read_stats.filter(TaskStore.store_id == store_id)
    if start_date:
        read_stats = read_stats.filter(TaskStore.first_read_at >= datetime.fromisoformat(start_date))
    if end_date:
        read_stats = read_stats.filter(TaskStore.first_read_at <= datetime.fromisoformat(end_date))

    read_stats = read_stats.group_by(time_format).order_by(time_format).all()

    # 计算累计
    total_stores = query.count()
    cumulative_read = 0

    headers = ["统计日期", "累计应阅读门店数", "累计已阅读门店数", "累计未阅读门店数", "累计阅读率"]
    data = []
    for stat in read_stats:
        cumulative_read += stat.read_count
        data.append([
            stat.time_period,
            total_stores,
            cumulative_read,
            total_stores - cumulative_read,
            f"{get_read_rate(total_stores, cumulative_read)}%"
        ])

    return export_excel(headers, data, f"时间维度阅读率报表_{datetime.now().strftime('%Y%m%d')}.xlsx")


# ==================== 筛选选项 ====================
@router.get("/filter-options")
def get_filter_options(db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    """获取筛选选项"""
    # 获取所有大区
    areas = [r[0] for r in db.query(Store.area_name).filter(
        Store.status == 1, Store.area_name.isnot(None)
    ).distinct().order_by(Store.area_name).all()]

    # 获取所有片区
    pieces = [r[0] for r in db.query(Store.piece_area).filter(
        Store.status == 1, Store.piece_area.isnot(None)
    ).distinct().order_by(Store.piece_area).all()]

    # 获取所有任务
    tasks = [{"id": t.id, "name": t.name} for t in db.query(Task).filter(
        Task.status.in_(['active', 'expired', 'revoked'])
    ).order_by(Task.id).all()]

    return {"areas": areas, "pieces": pieces, "tasks": tasks}


# ==================== 概览数据 ====================
@router.get("/overview")
def get_overview(db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    """获取概览数据（工作台）"""
    from app.models.file import File

    # 文件总数
    total_files = db.query(File).filter(File.status == 1).count()

    # 任务统计
    total_tasks = db.query(Task).filter(Task.status.in_(['active', 'expired', 'revoked'])).count()
    active_tasks = db.query(Task).filter(Task.status == 'active').count()

    # 计算平均阅读率
    tasks = db.query(Task).filter(
        Task.status.in_(['active', 'expired', 'revoked']),
        Task.store_count > 0
    ).all()

    total_read = sum(t.read_count for t in tasks)
    total_stores = sum(t.store_count for t in tasks)
    avg_read_rate = round(total_read / total_stores * 100, 2) if total_stores > 0 else 0

    return {
        "total_files": total_files,
        "total_tasks": total_tasks,
        "active_tasks": active_tasks,
        "avg_read_rate": avg_read_rate
    }