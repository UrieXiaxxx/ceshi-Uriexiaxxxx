# -*- coding: utf-8 -*-
"""
门店和员工数据定时同步脚本 - MySQL版本
支持增量更新：对比差异，执行新增、修改、删除操作
"""
import sys
import os
import json
import time
from datetime import datetime

# 使用 .env 文件中的数据库配置

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import urllib.request
import urllib.error

from app.database import SessionLocal
from app.models.store import Store
from app.models.employee import Employee
from app.models.task_store import TaskStore
from app.models.reading_record import ReadingRecord
from app.models.employee_task_permission import EmployeeTaskPermission


def fetch_stores_from_api():
    """从接口获取门店数据"""
    url = "http://apiworkwechat.ihotwind.cn/store/api/getStoreBaseInfo?sn=hwapi"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data.get('rspCode') != '1':
                print(f"门店接口返回错误: {data.get('rspMsg')}")
                return None
            # 筛选畹町门店 (companyType=1 且 mainStatus=1)
            return [s for s in data.get('rows', [])
                    if s.get('companyType') == 1 and s.get('mainStatus') == 1]
    except Exception as e:
        print(f"获取门店数据失败: {e}")
        return None


def fetch_employees_by_store(store_name, page_no=1, page_size=100):
    """从HR接口获取员工数据"""
    url = "https://auth.ihotwind.cn/auth/open/findWdhrEmp"
    payload = json.dumps({
        "pageNo": page_no,
        "pageSize": page_size,
        "query": {"orgName": store_name}
    }, ensure_ascii=False).encode('utf-8')

    req = urllib.request.Request(
        url, data=payload,
        headers={'Content-Type': 'application/json; charset=utf-8'},
        method='POST'
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data.get('code') == 200:
                return data.get('data', {}).get('list', [])
    except Exception as e:
        print(f"获取员工数据失败: {e}")
    return []


def sync_stores_incremental(db):
    """增量同步门店数据"""
    print("\n" + "=" * 60)
    print("开始同步门店数据...")
    print("=" * 60)

    # 获取接口数据
    api_stores = fetch_stores_from_api()
    if api_stores is None:
        return 0, 0, 0

    print(f"接口返回门店: {len(api_stores)} 条")

    # 获取现有数据
    existing_stores = {s.store_id: s for s in db.query(Store).all()}
    print(f"数据库现有门店: {len(existing_stores)} 条")

    # 构建接口门店ID集合
    api_store_ids = {str(s.get('storeId')) for s in api_stores if s.get('storeId')}

    added = 0
    updated = 0
    deleted = 0

    # 处理新增和修改
    for store_data in api_stores:
        store_id = str(store_data.get('storeId'))
        if not store_id:
            continue

        if store_id in existing_stores:
            # 检查是否需要更新
            existing = existing_stores[store_id]
            need_update = False

            if existing.store_name != store_data.get('storeName', ''):
                need_update = True
            if existing.area_name != store_data.get('areaName', ''):
                need_update = True
            if existing.piece_area != store_data.get('pieceArea', ''):
                need_update = True
            if existing.city != store_data.get('city', ''):
                need_update = True
            if existing.store_address != store_data.get('storeAddress', ''):
                need_update = True

            if need_update:
                existing.store_code = str(store_id)
                existing.store_name = store_data.get('storeName', '')
                existing.area_name = store_data.get('areaName', '')
                existing.piece_area = store_data.get('pieceArea', '')
                existing.province = store_data.get('province', '')
                existing.city = store_data.get('city', '')
                existing.admin_region = store_data.get('adminRegion', '')
                existing.store_address = store_data.get('storeAddress', '')
                existing.store_longitude = store_data.get('storeLongitude')
                existing.store_latitude = store_data.get('storeLatitude')
                existing.store_level = store_data.get('storeLevel', '')
                existing.store_contact = store_data.get('storeContact', '')
                existing.store_mail = store_data.get('storeMail', '')
                existing.main_status = store_data.get('mainStatus', 1)
                updated += 1
        else:
            # 新增门店
            new_store = Store(
                store_id=store_id,
                store_code=str(store_id),
                store_name=store_data.get('storeName', ''),
                area_name=store_data.get('areaName', ''),
                piece_area=store_data.get('pieceArea', ''),
                province=store_data.get('province', ''),
                city=store_data.get('city', ''),
                admin_region=store_data.get('adminRegion', ''),
                store_address=store_data.get('storeAddress', ''),
                store_longitude=store_data.get('storeLongitude'),
                store_latitude=store_data.get('storeLatitude'),
                store_level=store_data.get('storeLevel', ''),
                store_contact=store_data.get('storeContact', ''),
                store_mail=store_data.get('storeMail', ''),
                company_type=store_data.get('companyType', 1),
                main_status=store_data.get('mainStatus', 1),
                status=1
            )
            db.add(new_store)
            added += 1

    # 处理删除（接口中没有但数据库中存在的门店）
    stores_to_delete = set(existing_stores.keys()) - api_store_ids
    if stores_to_delete:
        for store_id in stores_to_delete:
            store = existing_stores[store_id]
            # 检查是否有关联数据
            has_employees = db.query(Employee).filter(Employee.store_id == store.id).count() > 0
            has_tasks = db.query(TaskStore).filter(TaskStore.store_id == store.id).count() > 0

            if has_employees or has_tasks:
                # 有关联数据，标记为无效而不是删除
                store.status = 0
                print(f"  门店 {store.store_name} 已标记为无效（有关联数据）")
            else:
                # 无关联数据，直接删除
                db.delete(store)
                deleted += 1
                print(f"  门店 {store.store_name} 已删除")

    db.commit()

    print(f"门店同步完成: 新增 {added}, 更新 {updated}, 删除 {deleted}")
    return added, updated, deleted


def sync_employees_incremental(db):
    """增量同步员工数据"""
    print("\n" + "=" * 60)
    print("开始同步员工数据...")
    print("=" * 60)

    # 获取所有有效门店（排除电商）
    stores = db.query(Store).filter(
        Store.status == 1,
        Store.area_name != '电商'
    ).all()

    print(f"需要同步的门店: {len(stores)} 家")

    # 获取现有员工数据
    existing_employees = {e.employee_no: e for e in db.query(Employee).all()}
    print(f"数据库现有员工: {len(existing_employees)} 条")

    # 从接口获取所有员工
    api_employees = {}  # {工号: {信息}}

    for i, store in enumerate(stores, 1):
        print(f"[{i}/{len(stores)}] 同步门店: {store.store_name}")

        emp_list = fetch_employees_by_store(store.store_name)

        for emp_data in emp_list:
            emp_no = emp_data.get('empNo')
            if not emp_no:
                continue

            api_employees[emp_no] = {
                'name': emp_data.get('empName', ''),
                'post_name': emp_data.get('postName', ''),
                'store_id': store.id,
                'status': 1
            }

        time.sleep(0.1)  # 避免请求过快

    print(f"接口返回员工: {len(api_employees)} 条")

    added = 0
    updated = 0
    deleted = 0

    # 处理新增和修改
    for emp_no, emp_info in api_employees.items():
        if emp_no in existing_employees:
            # 检查是否需要更新
            existing = existing_employees[emp_no]
            need_update = False

            if existing.name != emp_info['name']:
                need_update = True
            if existing.post_name != emp_info['post_name']:
                need_update = True
            if existing.store_id != emp_info['store_id']:
                need_update = True
            if existing.status != emp_info['status']:
                need_update = True

            if need_update:
                existing.name = emp_info['name']
                existing.post_name = emp_info['post_name']
                existing.store_id = emp_info['store_id']
                existing.status = emp_info['status']
                existing.last_sync_at = datetime.now().isoformat()
                updated += 1
        else:
            # 新增员工
            new_emp = Employee(
                employee_no=emp_no,
                name=emp_info['name'],
                post_name=emp_info['post_name'],
                store_id=emp_info['store_id'],
                status=emp_info['status'],
                last_sync_at=datetime.now().isoformat()
            )
            db.add(new_emp)
            added += 1

    # 处理删除（接口中没有但数据库中存在的员工 -> 标记为离职）
    employees_to_remove = set(existing_employees.keys()) - set(api_employees.keys())
    if employees_to_remove:
        for emp_no in employees_to_remove:
            existing = existing_employees[emp_no]
            if existing.status == 1:  # 只更新状态为在职的
                existing.status = 0  # 标记为离职
                existing.last_sync_at = datetime.now().isoformat()
                deleted += 1

    db.commit()

    print(f"员工同步完成: 新增 {added}, 更新 {updated}, 离职 {deleted}")
    return added, updated, deleted


def main():
    """主函数"""
    print("\n" + "#" * 60)
    print(f"# 数据同步任务开始 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("#" * 60)

    db = SessionLocal()

    try:
        # 同步门店
        store_added, store_updated, store_deleted = sync_stores_incremental(db)

        # 同步员工
        emp_added, emp_updated, emp_deleted = sync_employees_incremental(db)

        # 输出汇总
        print("\n" + "=" * 60)
        print("同步任务完成汇总")
        print("=" * 60)
        print(f"门店: 新增 {store_added}, 更新 {store_updated}, 删除 {store_deleted}")
        print(f"员工: 新增 {emp_added}, 更新 {emp_updated}, 离职 {emp_deleted}")
        print("=" * 60)

        # 最终统计
        store_count = db.query(Store).filter(Store.status == 1).count()
        emp_count = db.query(Employee).filter(Employee.status == 1).count()
        print(f"当前有效数据: 门店 {store_count} 家, 员工 {emp_count} 人")

    except Exception as e:
        print(f"同步失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()

    print(f"\n# 同步任务结束 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("#" * 60)


if __name__ == "__main__":
    main()