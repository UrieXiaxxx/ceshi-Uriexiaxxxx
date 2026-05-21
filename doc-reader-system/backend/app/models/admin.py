"""
管理员模型
"""
from sqlalchemy import Column, String, SmallInteger, Integer
from .base import BaseModel


class Admin(BaseModel):
    """管理员表"""
    __tablename__ = 'admins'

    username = Column(String(50), nullable=False, unique=True, comment='账号')
    password = Column(String(255), nullable=True, comment='密码')
    name = Column(String(50), nullable=False, comment='姓名')
    department = Column(String(100), nullable=True, comment='部门')
    status = Column(SmallInteger, default=1, comment='状态：1-有效，0-失效')
    created_by = Column(Integer, nullable=True, comment='创建人ID')

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'name': self.name,
            'department': self.department,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }