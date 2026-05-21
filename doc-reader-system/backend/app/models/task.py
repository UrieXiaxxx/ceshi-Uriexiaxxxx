"""
任务模型
"""
from datetime import datetime
from sqlalchemy import Column, String, SmallInteger, Integer, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from .base import BaseModel


class Task(BaseModel):
    """任务表"""
    __tablename__ = 'tasks'

    name = Column(String(200), nullable=False, comment='任务名称')
    category = Column(String(50), nullable=False, comment='分类：company_policy/product_training/activity_notice')
    file_id = Column(Integer, ForeignKey('files.id'), nullable=False, comment='关联文件ID')
    deadline = Column(DateTime, nullable=False, comment='截止时间')
    status = Column(String(20), default='draft', comment='状态：draft/active/expired/revoked/voided')
    scope_type = Column(String(20), nullable=True, comment='下发范围类型：all/store/region')
    scope_data = Column(JSON, nullable=True, comment='下发范围数据')
    store_count = Column(Integer, default=0, comment='下发门店数')
    read_count = Column(Integer, default=0, comment='已读门店数')
    revoke_reason = Column(String(500), nullable=True, comment='撤回原因')
    revoked_by = Column(Integer, ForeignKey('admins.id'), nullable=True, comment='撤回人ID')
    revoked_at = Column(DateTime, nullable=True, comment='撤回时间')
    published_at = Column(DateTime, nullable=True, comment='下发时间')
    created_by = Column(Integer, ForeignKey('admins.id'), nullable=False, comment='创建人ID')

    # 关联
    file = relationship("File", back_populates="tasks")
    task_stores = relationship("TaskStore", back_populates="task", cascade="all, delete-orphan")

    # 状态常量
    STATUS_DRAFT = 'draft'          # 草稿
    STATUS_ACTIVE = 'active'        # 进行中
    STATUS_EXPIRED = 'expired'      # 已到期
    STATUS_REVOKED = 'revoked'      # 已撤回
    STATUS_VOIDED = 'voided'        # 已作废

    # 范围类型常量
    SCOPE_ALL = 'all'               # 全部门店
    SCOPE_STORE = 'store'           # 指定门店
    SCOPE_REGION = 'region'         # 按区域

    # 分类常量
    CATEGORY_COMPANY_POLICY = 'company_policy'
    CATEGORY_PRODUCT_TRAINING = 'product_training'
    CATEGORY_ACTIVITY_NOTICE = 'activity_notice'

    @property
    def read_rate(self):
        """计算阅读率"""
        if self.store_count == 0:
            return 0
        return round(self.read_count / self.store_count * 100, 2)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'file_id': self.file_id,
            'deadline': self.deadline.isoformat() if self.deadline else None,
            'status': self.status,
            'scope_type': self.scope_type,
            'store_count': self.store_count,
            'read_count': self.read_count,
            'read_rate': self.read_rate,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }