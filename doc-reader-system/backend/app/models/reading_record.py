"""
阅读记录模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from .base import BaseModel


class ReadingRecord(BaseModel):
    """阅读记录表"""
    __tablename__ = 'reading_records'

    task_id = Column(Integer, ForeignKey('tasks.id'), nullable=False, comment='任务ID')
    file_id = Column(Integer, ForeignKey('files.id'), nullable=False, comment='文件ID')
    store_id = Column(Integer, ForeignKey('stores.id'), nullable=False, comment='门店ID')
    employee_id = Column(Integer, ForeignKey('employees.id'), nullable=False, comment='员工ID')
    read_type = Column(String(20), nullable=False, comment='阅读类型：preview/download')
    read_at = Column(DateTime, default=datetime.utcnow, nullable=False, comment='阅读时间')
    ip_address = Column(String(50), nullable=True, comment='阅读IP')
    user_agent = Column(String(500), nullable=True, comment='客户端信息')

    # 关联
    task = relationship("Task")
    file = relationship("File")
    store = relationship("Store")
    employee = relationship("Employee", back_populates="reading_records")

    # 阅读类型常量
    TYPE_PREVIEW = 'preview'
    TYPE_DOWNLOAD = 'download'

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'file_id': self.file_id,
            'store_id': self.store_id,
            'employee_id': self.employee_id,
            'read_type': self.read_type,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'ip_address': self.ip_address
        }