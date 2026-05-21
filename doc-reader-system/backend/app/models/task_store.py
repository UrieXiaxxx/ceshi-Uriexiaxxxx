"""
任务门店关联模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, SmallInteger, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from .base import BaseModel


class TaskStore(BaseModel):
    """任务门店关联表"""
    __tablename__ = 'task_stores'
    __table_args__ = (
        UniqueConstraint('task_id', 'store_id', name='uq_task_store'),
    )

    task_id = Column(Integer, ForeignKey('tasks.id'), nullable=False, comment='任务ID')
    store_id = Column(Integer, ForeignKey('stores.id'), nullable=False, comment='门店ID')
    is_read = Column(SmallInteger, default=0, comment='是否已读：0-未读，1-已读')
    first_read_at = Column(DateTime, nullable=True, comment='首次阅读时间')

    # 关联
    task = relationship("Task", back_populates="task_stores")
    store = relationship("Store")

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'store_id': self.store_id,
            'is_read': self.is_read,
            'first_read_at': self.first_read_at.isoformat() if self.first_read_at else None
        }