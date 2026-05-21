#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
压力测试脚本 - 100家门店1000次请求
"""

import os
import sys
import time
import random
import threading
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import statistics

from app.database import SessionLocal
from app.models import Store, Employee, Task, TaskStore, ReadingRecord, File
from sqlalchemy import func

# 测试参数
TOTAL_STORES = 100   # 参与测试的门店数
TOTAL_READS = 1000   # 总阅读次数
TEST_DURATION = 60   # 测试持续时间(秒) = 1分钟

class StressTestResult:
    """测试结果收集"""
    def __init__(self):
        self.success_count = 0
        self.fail_count = 0
        self.response_times = []
        self.errors = []
        self.lock = threading.Lock()

    def add_success(self, response_time):
        with self.lock:
            self.success_count += 1
            self.response_times.append(response_time)

    def add_fail(self, error):
        with self.lock:
            self.fail_count += 1
            self.errors.append(str(error))

    def get_stats(self):
        if not self.response_times:
            return {}
        return {
            'success': self.success_count,
            'fail': self.fail_count,
            'avg_time': statistics.mean(self.response_times),
            'min_time': min(self.response_times),
            'max_time': max(self.response_times),
            'p95_time': statistics.quantiles(self.response_times, n=20)[18] if len(self.response_times) > 20 else max(self.response_times),
            'errors': self.errors[:5]
        }

def get_test_data():
    """获取测试数据"""
    db = SessionLocal()
    try:
        # 获取有员工的门店
        stores_with_employees = db.query(
            Store.id, Store.store_name
        ).join(Employee, Store.id == Employee.store_id).filter(
            Store.status == 1,
            Employee.status == 1
        ).group_by(Store.id).having(func.count(Employee.id) > 0).limit(TOTAL_STORES).all()

        store_ids = [s.id for s in stores_with_employees]

        # 获取门店的员工
        emp_store_map = {}
        for store_id in store_ids:
            employees = db.query(Employee).filter(
                Employee.store_id == store_id,
                Employee.status == 1
            ).all()
            emp_store_map[store_id] = [e.id for e in employees]

        # 获取活跃任务
        tasks = db.query(Task).filter(Task.status == 'active').all()
        task_ids = [t.id for t in tasks]

        # 获取文件
        files = db.query(File).filter(File.status == 1).all()
        file_ids = [f.id for f in files]

        return {
            'store_ids': store_ids,
            'task_ids': task_ids,
            'file_ids': file_ids,
            'emp_store_map': emp_store_map,
            'tasks': {t.id: t for t in tasks}
        }
    finally:
        db.close()

def simulate_read(test_data, result, read_id):
    """模拟一次阅读操作"""
    try:
        start_time = time.time()

        # 随机选择门店
        store_id = random.choice(test_data['store_ids'])

        # 获取该门店的员工
        employees = test_data['emp_store_map'].get(store_id, [])
        if not employees:
            result.add_fail(f"No employee for store {store_id}")
            return

        employee_id = random.choice(employees)

        # 随机选择任务
        if test_data['task_ids']:
            task_id = random.choice(test_data['task_ids'])
            task = test_data['tasks'].get(task_id)
            file_id = task.file_id if task else random.choice(test_data['file_ids'])
        else:
            result.add_fail("No active tasks")
            return

        db = SessionLocal()
        try:
            # 1. 检查任务门店关联是否存在
            from sqlalchemy import func
            task_store = db.query(TaskStore).filter(
                TaskStore.task_id == task_id,
                TaskStore.store_id == store_id
            ).first()

            if not task_store:
                # 如果不存在，创建关联
                task_store = TaskStore(
                    task_id=task_id,
                    store_id=store_id,
                    is_read=0
                )
                db.add(task_store)
                db.commit()
                db.refresh(task_store)

            # 2. 创建阅读记录
            read_record = ReadingRecord(
                task_id=task_id,
                file_id=file_id,
                store_id=store_id,
                employee_id=employee_id,
                read_type=random.choice(['preview', 'download']),
                read_at=datetime.now()
            )
            db.add(read_record)

            # 3. 更新门店阅读状态
            if task_store.is_read == 0:
                task_store.is_read = 1
                task_store.first_read_at = datetime.now()

                # 4. 更新任务统计
                task = test_data['tasks'].get(task_id)
                if task:
                    task.read_count = (task.read_count or 0) + 1

            db.commit()

            response_time = time.time() - start_time
            result.add_success(response_time)

        except Exception as e:
            db.rollback()
            result.add_fail(e)
        finally:
            db.close()

    except Exception as e:
        result.add_fail(e)

def run_stress_test():
    """运行压力测试"""
    from sqlalchemy import func

    print("=" * 60)
    print("门店文件阅读任务管理系统 - 压力测试")
    print("=" * 60)
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"测试参数: {TOTAL_STORES}家门店, {TOTAL_READS}次阅读, {TEST_DURATION}秒")
    print("-" * 60)

    # 获取测试数据
    print("\n[1/4] 获取测试数据...")
    test_data = get_test_data()
    print(f"   可用门店: {len(test_data['store_ids'])} 家")
    print(f"   可用任务: {len(test_data['task_ids'])} 个")
    print(f"   可用文件: {len(test_data['file_ids'])} 个")
    print(f"   有员工的门店: {len(test_data['emp_store_map'])} 家")

    if not test_data['store_ids'] or not test_data['task_ids']:
        print("错误: 没有足够的测试数据!")
        return

    # 初始化结果收集器
    result = StressTestResult()

    # 计算每秒请求数
    requests_per_second = TOTAL_READS / TEST_DURATION
    interval = 1.0 / requests_per_second

    print(f"\n[2/4] 开始压力测试...")
    print(f"   目标QPS: {requests_per_second:.2f} 请求/秒")
    print(f"   请求间隔: {interval:.3f} 秒")
    print("-" * 60)

    # 开始测试
    test_start = time.time()

    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = []
        for i in range(TOTAL_READS):
            if i > 0:
                time.sleep(interval)
            future = executor.submit(simulate_read, test_data, result, i)
            futures.append(future)

        # 等待所有任务完成
        completed = 0
        for future in as_completed(futures):
            completed += 1
            if completed % 100 == 0:
                print(f"   进度: {completed}/{TOTAL_READS} ({completed*100//TOTAL_READS}%)")

    test_end = time.time()
    actual_duration = test_end - test_start

    # 统计结果
    print("\n" + "=" * 60)
    print("[3/4] 压力测试结果")
    print("=" * 60)

    stats = result.get_stats()
    print(f"测试耗时: {actual_duration:.2f} 秒")
    print(f"成功请求: {stats['success']}")
    print(f"失败请求: {stats['fail']}")
    print(f"成功率: {stats['success']*100/TOTAL_READS:.1f}%")
    print(f"\n响应时间统计:")
    print(f"   平均: {stats['avg_time']*1000:.2f} ms")
    print(f"   最小: {stats['min_time']*1000:.2f} ms")
    print(f"   最大: {stats['max_time']*1000:.2f} ms")
    print(f"   P95: {stats['p95_time']*1000:.2f} ms")
    print(f"\n实际QPS: {stats['success']/actual_duration:.2f} 请求/秒")

    if stats['errors']:
        print(f"\n错误示例:")
        for err in stats['errors']:
            print(f"   - {err}")

    # 验证统计数据
    print("\n" + "=" * 60)
    print("[4/4] 验证统计数据")
    print("=" * 60)

    db = SessionLocal()
    try:
        total_records = db.query(ReadingRecord).count()
        print(f"阅读记录总数: {total_records}")

        read_stores = db.query(TaskStore).filter(TaskStore.is_read == 1).count()
        print(f"已读门店关联数: {read_stores}")

        print("\n" + "=" * 60)
        print("压力测试完成!")
        print("=" * 60)

    finally:
        db.close()

if __name__ == '__main__':
    run_stress_test()