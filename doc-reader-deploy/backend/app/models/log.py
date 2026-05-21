"""
日志模型
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, SmallInteger, Numeric, ForeignKey, DateTime, JSON
from .base import BaseModel


class HRSyncLog(BaseModel):
    """HR同步日志表"""
    __tablename__ = 'hr_sync_logs'

    sync_time = Column(DateTime, default=datetime.utcnow, nullable=False, comment='同步时间')
    status = Column(String(20), nullable=False, comment='状态：success/failed')
    total_count = Column(Integer, default=0, comment='总记录数')
    new_count = Column(Integer, default=0, comment='新增员工数')
    transfer_count = Column(Integer, default=0, comment='调店员工数')
    resign_count = Column(Integer, default=0, comment='离职员工数')
    update_count = Column(Integer, default=0, comment='信息变更数')
    error_message = Column(Text, nullable=True, comment='错误信息')
    duration = Column(Numeric(10, 2), default=0, comment='耗时(秒)')

    # 状态常量
    STATUS_SUCCESS = 'success'
    STATUS_FAILED = 'failed'

    def to_dict(self):
        return {
            'id': self.id,
            'sync_time': self.sync_time.isoformat() if self.sync_time else None,
            'status': self.status,
            'total_count': self.total_count,
            'new_count': self.new_count,
            'transfer_count': self.transfer_count,
            'resign_count': self.resign_count,
            'update_count': self.update_count,
            'error_message': self.error_message,
            'duration': float(self.duration) if self.duration else 0
        }


class OperationLog(BaseModel):
    """操作日志表"""
    __tablename__ = 'operation_logs'

    operator_id = Column(Integer, nullable=False, comment='操作人ID')
    operator_type = Column(String(20), nullable=False, comment='操作人类型：admin/employee/system')
    module = Column(String(50), nullable=False, comment='模块：file/task/admin/hr')
    action = Column(String(50), nullable=False, comment='操作类型')
    target_type = Column(String(50), nullable=True, comment='对象类型')
    target_id = Column(Integer, nullable=True, comment='对象ID')
    detail = Column(JSON, nullable=True, comment='操作详情')
    ip_address = Column(String(50), nullable=True, comment='操作IP')

    # 操作人类型常量
    OPERATOR_ADMIN = 'admin'
    OPERATOR_EMPLOYEE = 'employee'
    OPERATOR_SYSTEM = 'system'

    # 模块常量
    MODULE_FILE = 'file'
    MODULE_TASK = 'task'
    MODULE_ADMIN = 'admin'
    MODULE_HR = 'hr'

    def to_dict(self):
        return {
            'id': self.id,
            'operator_id': self.operator_id,
            'operator_type': self.operator_type,
            'module': self.module,
            'action': self.action,
            'target_type': self.target_type,
            'target_id': self.target_id,
            'detail': self.detail,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }