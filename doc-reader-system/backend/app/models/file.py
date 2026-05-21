"""
文件模型
"""
from datetime import datetime
from sqlalchemy import Column, String, SmallInteger, Integer, BigInteger, Text, ForeignKey
from sqlalchemy.orm import relationship
from .base import BaseModel


class File(BaseModel):
    """文件表"""
    __tablename__ = 'files'

    name = Column(String(200), nullable=False, comment='文件名称')
    original_name = Column(String(200), nullable=False, comment='原始文件名')
    category = Column(String(50), nullable=False, comment='分类：company_policy/product_training/activity_notice')
    file_type = Column(String(20), nullable=False, comment='文件类型：ppt/pptx/pdf/doc/docx')
    file_size = Column(BigInteger, nullable=False, comment='文件大小(字节)')
    storage_path = Column(String(500), nullable=False, comment='存储路径')
    encryption_key = Column(String(100), nullable=True, comment='加密密钥')
    status = Column(SmallInteger, default=1, comment='状态：1-有效，2-作废')
    void_reason = Column(String(500), nullable=True, comment='作废原因')
    void_by = Column(Integer, ForeignKey('admins.id'), nullable=True, comment='作废人ID')
    void_at = Column(String(50), nullable=True, comment='作废时间')
    created_by = Column(Integer, ForeignKey('admins.id'), nullable=False, comment='创建人ID')

    # 关联
    tasks = relationship("Task", back_populates="file")

    # 常量定义
    STATUS_VALID = 1
    STATUS_VOID = 2

    CATEGORY_COMPANY_POLICY = 'company_policy'
    CATEGORY_PRODUCT_TRAINING = 'product_training'
    CATEGORY_ACTIVITY_NOTICE = 'activity_notice'

    FILE_TYPES = ['ppt', 'pptx', 'pdf', 'doc', 'docx']
    MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'original_name': self.original_name,
            'category': self.category,
            'file_type': self.file_type,
            'file_size': self.file_size,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }