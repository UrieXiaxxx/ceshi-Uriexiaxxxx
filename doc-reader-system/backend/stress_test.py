#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
压力测试脚本
模拟200家门店在5分钟内阅读405个任务
测试系统性能和统计报表计算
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
from app.models import Store, Employee, Task, TaskStore, ReadingRecord

# 测试参数
TOTAL_STORES = 200  # 参与测试的门店数
TOTAL_READS = 700   # 总阅读次数
TEST_DURATION = 60  # 测试持续时间(秒) = 1分钟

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
            'errors': self.errors[:5]  # 只显示前5个错误
        }

def get_test_data():
    """获取测试数据"""
    db = SessionLocal()
    try:
        # 获取有效门店
        stores = db.query(Store).filter(Store.status == 1).limit(TOTAL_STORES).all()
        store_ids = [s.id for s in stores]

        # 获取已下发的任务
        tasks = db.query(Task).filter(Task.status.in_(['active', 'expired'])).all()
        task_ids = [t.id for t in tasks]

        # 获取员工数据(用于模拟阅读)
        employees = db.query(Employee).filter(Employee.status == 1).all()
        emp_store_map = {}
        for emp in employees:
            if emp.store_id:
                if emp.store_id not in emp_store_map:
                    emp_store_map[emp.store_id] = []
                emp_store_map[emp.store_id].append(emp.id)

        return {
            'store_ids': store_ids,
            'task_ids': task_ids,
            'emp_store_map': emp_store_map,
            'stores': {s.id: s for s in stores},
            'tasks': {t.id: t for t in tasks}
        }
    finally:
        db.close()

def simulate_read(test_data, result, read_id):
    """模拟一次阅读操作"""
    try:
        start_time = time.time()

        # 随机选择门店和任务
        store_id = random.choice(test_data['store_ids'])
        task_id = random.choice(test_data['task_ids'])

        # 获取该门店的员工
        employees = test_data['emp_store_map'].get(store_id, [])
        if not employees:
            result.add_fail(f"No employee for store {store_id}")
            return

        employee_id = random.choice(employees)

        # 获取任务关联的文件
        task = test_data['tasks'].get(task_id)
        if not task:
            result.add_fail(f"Task {task_id} not found")
            return

        file_id = task.file_id

        db = SessionLocal()
        try:
            # 1. 检查任务门店关联是否存在
            task_store = db.query(TaskStore).filter(
                TaskStore.task_id == task_id,
                TaskStore.store_id == store_id
            ).first()

            if not task_store:
                # 如果不存在，创建关联(模拟任务下发到该门店)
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
            # 按间隔提交任务
            if i > 0:
                time.sleep(interval)
            future = executor.submit(simulate_read, test_data, result, i)
            futures.append(future)

        # 等待所有任务完成
        completed = 0
        for future in as_completed(futures):
            completed += 1
            if completed % 50 == 0:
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
        # 查询阅读记录总数
        total_records = db.query(ReadingRecord).count()
        print(f"阅读记录总数: {total_records}")

        # 查询任务统计
        tasks = db.query(Task).filter(Task.status.in_(['active', 'expired'])).all()
        total_read_count = sum(t.read_count or 0 for t in tasks)
        print(f"任务已读门店数总和: {total_read_count}")

        # 查询门店阅读状态
        read_stores = db.query(TaskStore).filter(TaskStore.is_read == 1).count()
        print(f"已读门店关联数: {read_stores}")

        # 计算阅读率
        print("\n各任务阅读率:")
        for task in tasks[:10]:  # 显示前10个任务
            if task.store_count and task.store_count > 0:
                rate = (task.read_count or 0) * 100 / task.store_count
                print(f"   任务'{task.name[:20]}...': {task.read_count}/{task.store_count} = {rate:.1f}%")

        print("\n" + "=" * 60)
        print("压力测试完成!")
        print("=" * 60)

    finally:
        db.close()

if __name__ == '__main__':
    run_stress_test()