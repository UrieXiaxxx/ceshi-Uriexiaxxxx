"""
HR系统对接服务层
"""
import httpx
from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import settings
from app.models.employee import Employee
from app.models.store import Store
from app.models.log import HRSyncLog
from app.services.task_service import TaskService


class HRService:
    """HR系统对接服务"""

    def __init__(self):
        self.api_url = settings.HR_API_URL
        self.api_key = settings.HR_API_KEY

    async def fetch_employees(self) -> tuple[bool, List[dict], str]:
        """
        从HR系统获取员工数据
        返回: (是否成功, 员工列表, 错误信息)
        """
        if not self.api_url:
            # 开发环境返回模拟数据
            return True, self._get_mock_data(), ""

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_url}/employees",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    timeout=30
                )

                if response.status_code == 200:
                    return True, response.json().get("data", []), ""
                else:
                    return False, [], f"API返回错误: {response.status_code}"

        except Exception as e:
            return False, [], str(e)

    async def sync_employees(
        self,
        db: AsyncSession
    ) -> HRSyncLog:
        """
        同步员工数据
        - 新增员工：创建记录，分配权限
        - 调店员工：更新门店，重新分配权限
        - 离职员工：更新状态
        """
        start_time = datetime.utcnow()
        sync_log = HRSyncLog(
            sync_time=start_time,
            status=HRSyncLog.STATUS_SUCCESS
        )

        try:
            # 获取HR数据
            success, employees_data, error = await self.fetch_employees()

            if not success:
                sync_log.status = HRSyncLog.STATUS_FAILED
                sync_log.error_message = error
                db.add(sync_log)
                await db.commit()
                return sync_log

            sync_log.total_count = len(employees_data)

            for emp_data in employees_data:
                employee_no = emp_data.get("employee_no")
                name = emp_data.get("name")
                store_code = emp_data.get("store_code")
                status = emp_data.get("status", 1)  # 1-在职, 0-离职

                # 查询门店
                store_id = None
                if store_code:
                    store_result = await db.execute(
                        select(Store).where(Store.store_code == store_code)
                    )
                    store = store_result.scalar_one_or_none()
                    if store:
                        store_id = store.id

                # 查询员工是否存在
                result = await db.execute(
                    select(Employee).where(Employee.employee_no == employee_no)
                )
                employee = result.scalar_one_or_none()

                if status == 0:
                    # 离职员工
                    if employee:
                        employee.status = 0
                        sync_log.resign_count += 1

                elif employee:
                    # 已有员工，检查是否调店
                    if employee.store_id != store_id:
                        old_store_id = employee.store_id
                        employee.store_id = store_id
                        sync_log.transfer_count += 1

                        # 重新分配权限
                        await self._reassign_permissions(db, employee, old_store_id, store_id)
                    else:
                        sync_log.update_count += 1

                else:
                    # 新员工
                    employee = Employee(
                        employee_no=employee_no,
                        name=name,
                        store_id=store_id,
                        status=1,
                        last_sync_at=datetime.utcnow().isoformat()
                    )
                    db.add(employee)
                    await db.flush()  # 获取ID

                    sync_log.new_count += 1

                    # 为新员工分配权限
                    if store_id:
                        count = await TaskService.assign_permission_to_new_employee(db, employee)

            await db.commit()

        except Exception as e:
            sync_log.status = HRSyncLog.STATUS_FAILED
            sync_log.error_message = str(e)

        # 计算耗时
        end_time = datetime.utcnow()
        sync_log.duration = (end_time - start_time).total_seconds()

        db.add(sync_log)
        await db.commit()

        return sync_log

    async def _reassign_permissions(
        self,
        db: AsyncSession,
        employee: Employee,
        old_store_id: int,
        new_store_id: int
    ) -> None:
        """重新分配员工权限（调店）"""
        # TODO: 删除旧门店的权限，添加新门店的权限
        pass

    def _get_mock_data(self) -> List[dict]:
        """开发环境模拟数据"""
        return [
            {
                "employee_no": "E001",
                "name": "张三",
                "store_code": "S001",
                "status": 1
            },
            {
                "employee_no": "E002",
                "name": "李四",
                "store_code": "S002",
                "status": 1
            }
        ]


hr_service = HRService()