"""
区域和门店模型
"""
from sqlalchemy import Column, String, SmallInteger, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship
from .base import BaseModel


class Region(BaseModel):
    """区域表"""
    __tablename__ = 'regions'

    region_code = Column(String(20), nullable=False, unique=True, comment='区域编码')
    region_name = Column(String(100), nullable=False, comment='区域名称')
    parent_id = Column(Integer, ForeignKey('regions.id'), nullable=True, comment='上级区域ID')
    level = Column(SmallInteger, default=1, comment='层级：1-大区，2-片区，3-城市')

    # 关联
    children = relationship("Region", backref="parent", remote_side="Region.id")
    stores = relationship("Store", back_populates="region")


class Store(BaseModel):
    """门店表"""
    __tablename__ = 'stores'

    store_id = Column(String(50), nullable=False, unique=True, comment='门店ID（主键）')
    store_code = Column(String(20), nullable=True, comment='门店编码')
    store_name = Column(String(100), nullable=False, comment='门店名称')

    # 区域信息
    area_name = Column(String(50), nullable=True, comment='大区名称')
    piece_area = Column(String(50), nullable=True, comment='片区名称')
    province = Column(String(50), nullable=True, comment='省份')
    city = Column(String(50), nullable=True, comment='城市')
    admin_region = Column(String(50), nullable=True, comment='行政区')

    # 门店详情
    store_address = Column(String(500), nullable=True, comment='门店地址')
    store_longitude = Column(Float, nullable=True, comment='经度')
    store_latitude = Column(Float, nullable=True, comment='纬度')
    store_level = Column(String(20), nullable=True, comment='门店等级')

    # 联系方式
    store_contact = Column(String(50), nullable=True, comment='联系电话')
    store_mail = Column(String(100), nullable=True, comment='门店邮箱')

    # 其他
    company_type = Column(SmallInteger, default=0, comment='公司类型：0-热风，1-畹町')
    main_status = Column(SmallInteger, default=1, comment='主状态：0-待开业，1-正常，2-已开业')
    status = Column(SmallInteger, default=1, comment='状态：1-有效，0-无效')

    # 关联
    region_id = Column(Integer, ForeignKey('regions.id'), nullable=True, comment='所属区域ID')
    region = relationship("Region", back_populates="stores")
    employees = relationship("Employee", back_populates="store")

    def to_dict(self):
        return {
            'id': self.id,
            'store_id': self.store_id,
            'store_code': self.store_code,
            'store_name': self.store_name,
            'area_name': self.area_name,
            'piece_area': self.piece_area,
            'province': self.province,
            'city': self.city,
            'admin_region': self.admin_region,
            'store_address': self.store_address,
            'store_level': self.store_level,
            'company_type': self.company_type,
            'main_status': self.main_status,
            'status': self.status
        }