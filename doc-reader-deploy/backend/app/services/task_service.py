"""
任务服务层
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.task import Task
from app.models.file import File as FileModel
from app.models.store import Store
from app.models.task_store import TaskStore
from app.models.employee import Employee
from app.models.employee_task_permission import EmployeeTaskPermission
from app.models.reading_record import ReadingRecord


class TaskService:
    """任务服务"""

    @staticmethod
    async def get_store_ids(
        db: AsyncSession,
        scope_type: str,
        scope_data: dict
    ) -> List[int]:
        """根据下发范围获取门店ID列表"""
        if scope_type == Task.SCOPE_ALL:
            result = await db.execute(
                select(Store.id).where(Store.status == 1)
            )
            return [row[0] for row in result.all()]

        elif scope_type == Task.SCOPE_STORE:
            return scope_data.get("ids", [])

        elif scope_type == Task.SCOPE_REGION:
            region_ids = scope_data.get("ids", [])
            result = await db.execute(
                select(Store.id).where(
                    Store.region_id.in_(region_ids),
                    Store.status == 1
                )
            )
            return [row[0] for row in result.all()]

        return []

    @staticmethod
    async def publish_task(
        db: AsyncSession,
        task: Task,
        store_ids: List[int]
    ) -> int:
        """
        下发任务
        返回: 下发门店数量
        """
        # 更新任务状态
        task.status = Task.STATUS_ACTIVE
        task.published_at = datetime.utcnow()
        task.store_count = len(store_ids)

        # 创建任务门店关联
        for store_id in store_ids:
            task_store = TaskStore(
                task_id=task.id,
                store_id=store_id,
                is_read=0
            )
            db.add(task_store)

        # 为门店下的员工创建权限
        for store_id in store_ids:
            # 查询门店下的员工
            result = await db.execute(
                select(Employee).where(
                    Employee.store_id == store_id,
                    Employee.status == 1
                )
            )
            employees = result.scalars().all()

            for employee in employees:
                permission = EmployeeTaskPermission(
                    employee_id=employee.id,
                    task_id=task.id,
                    store_id=store_id
                )
                db.add(permission)

        await db.commit()
        return len(store_ids)

    @staticmethod
    async def revoke_task(
        db: AsyncSession,
        task: Task,
        reason: str,
        admin_id: int
    ) -> None:
        """撤回任务"""
        task.status = Task.STATUS_REVOKED
        task.revoke_reason = reason
        task.revoked_by = admin_id
        task.revoked_at = datetime.utcnow()

        await db.commit()

    @staticmethod
    async def record_reading(
        db: AsyncSession,
        task_id: int,
        file_id: int,
        store_id: int,
        employee_id: int,
        read_type: str,
        ip_address: str = None
    ) -> None:
        """
        记录阅读行为
        - 创建阅读记录
        - 更新门店阅读状态（首次阅读）
        - 更新任务阅读率（未到期任务）
        """
        # 创建阅读记录
        record = ReadingRecord(
            task_id=task_id,
            file_id=file_id,
            store_id=store_id,
            employee_id=employee_id,
            read_type=read_type,
            ip_address=ip_address
        )
        db.add(record)

        # 检查门店是否已读
        result = await db.execute(
            select(TaskStore).where(
                TaskStore.task_id == task_id,
                TaskStore.store_id == store_id
            )
        )
        task_store = result.scalar_one_or_none()

        if task_store and task_store.is_read == 0:
            # 首次阅读，更新门店状态
            task_store.is_read = 1
            task_store.first_read_at = datetime.utcnow()

            # 更新任务阅读数（仅未到期任务）
            result = await db.execute(
                select(Task).where(Task.id == task_id)
            )
            task = result.scalar_one_or_none()

            if task and task.status == Task.STATUS_ACTIVE:
                task.read_count += 1

        await db.commit()

    @staticmethod
    async def check_expired_tasks(db: AsyncSession) -> int:
        """
        检查并更新到期任务状态
        返回: 更新的任务数量
        """
        now = datetime.utcnow()

        result = await db.execute(
            select(Task).where(
                Task.status == Task.STATUS_ACTIVE,
                Task.deadline < now
            )
        )
        expired_tasks = result.scalars().all()

        for task in expired_tasks:
            task.status = Task.STATUS_EXPIRED

        await db.commit()
        return len(expired_tasks)

    @staticmethod
    async def assign_permission_to_new_employee(
        db: AsyncSession,
        employee: Employee
    ) -> int:
        """
        为新员工分配任务权限
        - 自动继承所属门店的所有历史任务
        返回: 分配的任务数量
        """
        if not employee.store_id:
            return 0

        # 查询门店的历史任务（未撤回、未作废）
        result = await db.execute(
            select(TaskStore).where(
                TaskStore.store_id == employee.store_id
            )
        )
        task_stores = result.scalars().all()

        count = 0
        for ts in task_stores:
            # 检查任务状态
            task_result = await db.execute(
                select(Task).where(Task.id == ts.task_id)
            )
            task = task_result.scalar_one_or_none()

            if task and task.status in [Task.STATUS_ACTIVE, Task.STATUS_EXPIRED]:
                # 检查是否已有权限
                perm_result = await db.execute(
                    select(EmployeeTaskPermission).where(
                        EmployeeTaskPermission.employee_id == employee.id,
                        EmployeeTaskPermission.task_id == task.id
                    )
                )
                if not perm_result.scalar_one_or_none():
                    permission = EmployeeTaskPermission(
                        employee_id=employee.id,
                        task_id=task.id,
                        store_id=employee.store_id
                    )
                    db.add(permission)
                    count += 1

        await db.commit()
        return count


task_service = TaskService()