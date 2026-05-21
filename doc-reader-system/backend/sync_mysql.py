# -*- coding: utf-8 -*-
"""
员工数据同步脚本 - MySQL版本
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


def fetch_employees_by_store(store_name, page_no=1, page_size=100):
    """根据门店名称从HR接口获取员工数据"""
    url = "https://auth.ihotwind.cn/auth/open/findWdhrEmp"

    payload = json.dumps({
        "pageNo": page_no,
        "pageSize": page_size,
        "query": {
            "orgName": store_name
        }
    }, ensure_ascii=False).encode('utf-8')

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            'Content-Type': 'application/json; charset=utf-8'
        },
        method='POST'
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data
    except Exception as e:
        return None


def sync_employees():
    """同步员工数据到MySQL"""
    print("开始同步员工数据到MySQL...")
    print("=" * 60)

    db = SessionLocal()

    # 清空现有员工数据
    print("清空现有员工数据...")
    db.query(Employee).delete()
    db.commit()

    try:
        # 获取所有有效门店（排除电商）
        stores = db.query(Store).filter(
            Store.status == 1,
            Store.area_name != '电商'
        ).all()

        print(f"共 {len(stores)} 家门店需要同步员工")
        print("=" * 60)

        total_employees = 0
        new_employees = 0
        updated_employees = 0
        active_employees = 0

        # 使用字典存储所有员工，避免重复工号
        all_employees = {}

        for i, store in enumerate(stores, 1):
            store_name = store.store_name
            print(f"[{i}/{len(stores)}] 同步门店: {store_name}")

            # 调用HR接口获取员工
            result = fetch_employees_by_store(store_name)

            if not result or result.get('code') != 200:
                print(f"  接口返回错误或无数据")
                continue

            data = result.get('data', {})
            employee_list = data.get('list', [])
            total_count = data.get('total', 0)

            print(f"  获取到 {total_count} 条员工记录")

            # 处理员工数据
            for emp_data in employee_list:
                emp_no = emp_data.get('empNo')
                if not emp_no:
                    continue

                emp_name = emp_data.get('empName')
                post_name = emp_data.get('postName', '')
                status = 1  # HR接口返回的人员均为在职

                # 如果工号已存在，更新门店ID
                if emp_no in all_employees:
                    all_employees[emp_no]['store_id'] = store.id
                else:
                    all_employees[emp_no] = {
                        'name': emp_name,
                        'post_name': post_name,
                        'store_id': store.id,
                        'status': status
                    }

            # 避免请求过快
            time.sleep(0.15)

        print("=" * 60)
        print("开始写入MySQL数据库...")

        # 批量插入员工数据
        for emp_no, emp_info in all_employees.items():
            existing = db.query(Employee).filter(Employee.employee_no == emp_no).first()

            if existing:
                existing.name = emp_info['name']
                existing.post_name = emp_info['post_name']
                existing.store_id = emp_info['store_id']
                existing.status = emp_info['status']
                existing.last_sync_at = datetime.now().isoformat()
                updated_employees += 1
            else:
                new_emp = Employee(
                    employee_no=emp_no,
                    name=emp_info['name'],
                    post_name=emp_info['post_name'],
                    store_id=emp_info['store_id'],
                    status=emp_info['status'],
                    last_sync_at=datetime.now().isoformat()
                )
                db.add(new_emp)
                new_employees += 1

            if emp_info['status'] == 1:
                active_employees += 1

            total_employees += 1

            # 每500条提交一次
            if total_employees % 500 == 0:
                db.commit()
                print(f"  已提交 {total_employees} 条员工记录")

        # 最后提交
        db.commit()

        print("=" * 60)
        print(f"同步完成!")
        print(f"处理门店: {len(stores)} 家")
        print(f"总员工数: {total_employees} 人")
        print(f"新增员工: {new_employees} 人")
        print(f"更新员工: {updated_employees} 人")
        print(f"在职员工: {active_employees} 人")

    except Exception as e:
        print(f"同步失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    sync_employees()