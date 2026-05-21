"""
系统管理路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.admin import Admin
from app.models.store import Store, Region
from app.models.employee import Employee
from app.models.log import HRSyncLog, OperationLog
from app.utils.auth import get_current_admin

router = APIRouter()


class AdminCreateRequest(BaseModel):
    username: str
    name: str
    department: str = None


class StoreCreateRequest(BaseModel):
    store_code: str
    store_name: str
    region_id: int = None


class StoreIdsRequest(BaseModel):
    store_ids: list


@router.get("/admins")
def list_admins(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                keyword: Optional[str] = None, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    query = db.query(Admin)
    if keyword:
        query = query.filter(Admin.name.ilike(f"%{keyword}%") | Admin.username.ilike(f"%{keyword}%"))
    query = query.order_by(Admin.created_at.desc())
    total = query.count()
    offset = (page - 1) * page_size
    admins = query.offset(offset).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [a.to_dict() for a in admins]}


@router.post("/admins")
def create_admin(request: AdminCreateRequest, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    existing = db.query(Admin).filter(Admin.username == request.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="该账号已是管理员")

    new_admin = Admin(username=request.username, name=request.name, department=request.department, status=1, created_by=admin.id)
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)
    return {"message": "管理员添加成功", "admin": new_admin.to_dict()}


@router.delete("/admins/{admin_id}")
def delete_admin(admin_id: int, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    if admin_id == admin.id:
        raise HTTPException(status_code=400, detail="不能删除自己")
    target = db.query(Admin).filter(Admin.id == admin_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="管理员不存在")
    target.status = 0
    db.commit()
    return {"message": "管理员已禁用"}


@router.get("/stores")
def list_stores(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                region_id: Optional[int] = None, keyword: Optional[str] = None,
                db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    query = db.query(Store)
    if region_id:
        query = query.filter(Store.region_id == region_id)
    if keyword:
        query = query.filter(Store.store_name.ilike(f"%{keyword}%") | Store.store_code.ilike(f"%{keyword}%"))
    query = query.order_by(Store.created_at.desc())
    total = query.count()
    offset = (page - 1) * page_size
    stores = query.offset(offset).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size,
            "items": [{"id": s.id, "store_code": s.store_code, "store_name": s.store_name,
                       "area_name": s.area_name, "piece_area": s.piece_area, "city": s.city,
                       "region_id": s.region_id, "status": s.status} for s in stores]}


@router.post("/stores")
def create_store(request: StoreCreateRequest, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    existing = db.query(Store).filter(Store.store_code == request.store_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="门店编码已存在")
    store = Store(store_code=request.store_code, store_name=request.store_name, region_id=request.region_id, status=1)
    db.add(store)
    db.commit()
    db.refresh(store)
    return {"message": "门店创建成功", "store": {"id": store.id}}


@router.get("/regions")
def list_regions(db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    regions = db.query(Region).order_by(Region.level, Region.region_code).all()
    region_map = {}
    tree = []
    for r in regions:
        node = {"id": r.id, "region_code": r.region_code, "region_name": r.region_name, "level": r.level, "parent_id": r.parent_id, "children": []}
        region_map[r.id] = node
    for r in regions:
        node = region_map[r.id]
        if r.parent_id and r.parent_id in region_map:
            region_map[r.parent_id]["children"].append(node)
        else:
            tree.append(node)
    return tree


@router.get("/employees")
def list_employees(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                   store_id: Optional[int] = None, keyword: Optional[str] = None,
                   db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    query = db.query(Employee).join(Store, Employee.store_id == Store.id, isouter=True)
    if store_id:
        query = query.filter(Employee.store_id == store_id)
    if keyword:
        query = query.filter(Employee.name.ilike(f"%{keyword}%") | Employee.employee_no.ilike(f"%{keyword}%"))
    query = query.order_by(Employee.created_at.desc())
    total = query.count()
    offset = (page - 1) * page_size
    employees = query.offset(offset).limit(page_size).all()

    items = []
    for e in employees:
        emp_dict = e.to_dict()
        if e.store:
            emp_dict['store_name'] = e.store.store_name
            emp_dict['area_name'] = e.store.area_name
            emp_dict['piece_area'] = e.store.piece_area
            emp_dict['city'] = e.store.city
        else:
            emp_dict['store_name'] = None
            emp_dict['area_name'] = None
            emp_dict['piece_area'] = None
            emp_dict['city'] = None
        items.append(emp_dict)

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.post("/hr-sync")
def trigger_hr_sync(db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    return {"message": "HR同步任务已触发", "status": "pending"}


@router.get("/store-filters")
def get_store_filters(db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    """获取门店筛选选项（大区、片区、城市）- 排除电商"""
    # 获取大区列表（排除电商）
    areas = db.query(Store.area_name).filter(
        Store.area_name != None,
        Store.area_name != '',
        Store.area_name != '电商',
        Store.status == 1
    ).distinct().all()
    area_list = [a[0] for a in areas if a[0]]

    # 获取片区列表（排除电商）
    pieces = db.query(Store.piece_area).filter(
        Store.piece_area != None,
        Store.piece_area != '',
        Store.area_name != '电商',
        Store.status == 1
    ).distinct().all()
    piece_list = [p[0] for p in pieces if p[0]]

    # 获取城市列表（排除电商）
    cities = db.query(Store.city).filter(
        Store.city != None,
        Store.city != '',
        Store.area_name != '电商',
        Store.status == 1
    ).distinct().all()
    city_list = [c[0] for c in cities if c[0]]

    return {
        "areas": sorted(area_list),
        "pieces": sorted(piece_list),
        "cities": sorted(city_list)
    }


@router.get("/stores/by-filter")
def get_stores_by_filter(
    area_name: Optional[str] = None,
    piece_area: Optional[str] = None,
    city: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    admin = Depends(get_current_admin)
):
    """按筛选条件获取门店列表（排除电商）"""
    query = db.query(Store).filter(Store.status == 1, Store.area_name != '电商')

    if area_name:
        query = query.filter(Store.area_name == area_name)
    if piece_area:
        query = query.filter(Store.piece_area == piece_area)
    if city:
        query = query.filter(Store.city == city)
    if keyword:
        query = query.filter(
            (Store.store_name.ilike(f"%{keyword}%")) |
            (Store.store_id.ilike(f"%{keyword}%"))
        )

    stores = query.order_by(Store.store_name).all()
    return {
        "total": len(stores),
        "items": [s.to_dict() for s in stores]
    }


@router.post("/stores/by-ids")
def get_stores_by_ids(request: StoreIdsRequest, db: Session = Depends(get_db), admin = Depends(get_current_admin)):
    """根据门店ID列表获取门店信息（排除电商）"""
    stores = db.query(Store).filter(
        Store.store_id.in_(request.store_ids),
        Store.status == 1,
        Store.area_name != '电商'
    ).all()
    return {
        "total": len(stores),
        "items": [s.to_dict() for s in stores]
    }