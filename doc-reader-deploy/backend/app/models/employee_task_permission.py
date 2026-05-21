"""
员工任务权限模型
"""
from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .base import BaseModel


class EmployeeTaskPermission(BaseModel):
    """员工任务权限表"""
    __tablename__ = 'employee_task_permissions'
    __table_args__ = (
        UniqueConstraint('employee_id', 'task_id', name='uq_employee_task'),
    )

    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False, comment='员工ID')
    task_id = Column(Integer, ForeignKey('tasks.id'), nullable=False, comment='任务ID')
    store_id = Column(Integer, ForeignKey('stores.id'), nullable=False, comment='门店ID')

    # 关联
    employee = relationship("Employee", back_populates="task_permissions")
    task = relationship("Task")
    store = relationship("Store")

    def to_dict(self):
        return {
            'id': self.id,
            'employee_id': self.employee_id,
            'task_id': self.task_id,
            'store_id': self.store_id
        }