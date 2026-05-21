"""
员工模型
"""
from datetime import date
from sqlalchemy import Column, String, SmallInteger, Integer, ForeignKey, Date
from sqlalchemy.orm import relationship
from .base import BaseModel


class Employee(BaseModel):
    """员工表"""
    __tablename__ = 'employees'

    employee_no = Column(String(20), nullable=False, unique=True, comment='工号')
    name = Column(String(50), nullable=False, comment='姓名')
    post_name = Column(String(50), nullable=True, comment='职位')
    store_id = Column(Integer, ForeignKey('stores.id'), nullable=True, comment='所属门店ID')
    status = Column(SmallInteger, default=1, comment='状态：1-在职，0-离职')
    hire_date = Column(Date, nullable=True, comment='入职日期')
    last_sync_at = Column(String(50), nullable=True, comment='最后同步时间')

    # 关联
    store = relationship("Store", back_populates="employees")
    reading_records = relationship("ReadingRecord", back_populates="employee")
    task_permissions = relationship("EmployeeTaskPermission", back_populates="employee")

    def to_dict(self):
        return {
            'id': self.id,
            'employee_no': self.employee_no,
            'name': self.name,
            'post_name': self.post_name,
            'store_id': self.store_id,
            'status': self.status,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
        }