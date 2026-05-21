"""
门店数据同步脚本
从接口获取门店数据并同步到本地数据库
"""
import sys
import os
import urllib.request
import urllib.error
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine
from app.models.base import Base
from app.models.store import Store, Region


def sync_stores():
    """同步门店数据"""
    print("开始同步门店数据...")

    # 调用接口获取门店数据
    url = "http://apiworkwechat.ihotwind.cn/store/api/getStoreBaseInfo?sn=hwapi"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
    except Exception as e:
        print(f"获取门店数据失败: {e}")
        return

    if data.get('rspCode') != '1':
        print(f"接口返回错误: {data.get('rspMsg')}")
        return

    rows = data.get('rows', [])
    print(f"获取到 {len(rows)} 条门店数据")

    db = SessionLocal()
    try:
        # 筛选条件：companyType=1 且 mainStatus=1
        filtered_stores = [
            s for s in rows
            if s.get('companyType') == 1 and s.get('mainStatus') == 1
        ]
        print(f"筛选后有效门店: {len(filtered_stores)} 条")

        synced_count = 0
        for store_data in filtered_stores:
            store_id = store_data.get('storeId')
            if not store_id:
                # 如果storeId为空，跳过或用storeName作为标识
                continue

            # 检查是否已存在
            existing = db.query(Store).filter(Store.store_id == str(store_id)).first()

            if existing:
                # 更新现有记录
                existing.store_code = store_data.get('storeId')
                existing.store_name = store_data.get('storeName', '')
                existing.area_name = store_data.get('areaName', '')
                existing.piece_area = store_data.get('pieceArea', '')
                existing.province = store_data.get('province', '')
                existing.city = store_data.get('city', '')
                existing.admin_region = store_data.get('adminRegion', '')
                existing.store_address = store_data.get('storeAddress', '')
                existing.store_longitude = store_data.get('storeLongitude')
                existing.store_latitude = store_data.get('storeLatitude')
                existing.store_level = store_data.get('storeLevel', '')
                existing.store_contact = store_data.get('storeContact', '')
                existing.store_mail = store_data.get('storeMail', '')
                existing.company_type = store_data.get('companyType', 0)
                existing.main_status = store_data.get('mainStatus', 1)
            else:
                # 创建新记录
                new_store = Store(
                    store_id=str(store_id),
                    store_code=str(store_id),
                    store_name=store_data.get('storeName', ''),
                    area_name=store_data.get('areaName', ''),
                    piece_area=store_data.get('pieceArea', ''),
                    province=store_data.get('province', ''),
                    city=store_data.get('city', ''),
                    admin_region=store_data.get('adminRegion', ''),
                    store_address=store_data.get('storeAddress', ''),
                    store_longitude=store_data.get('storeLongitude'),
                    store_latitude=store_data.get('storeLatitude'),
                    store_level=store_data.get('storeLevel', ''),
                    store_contact=store_data.get('storeContact', ''),
                    store_mail=store_data.get('storeMail', ''),
                    company_type=store_data.get('companyType', 0),
                    main_status=store_data.get('mainStatus', 1),
                    status=1
                )
                db.add(new_store)
            synced_count += 1

        db.commit()
        print(f"同步完成，共处理 {synced_count} 条门店数据")

        # 统计大区信息
        areas = db.query(Store.area_name).distinct().all()
        print(f"大区数量: {len([a[0] for a in areas if a[0]])}")

    except Exception as e:
        print(f"同步失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def create_tables():
    """创建数据库表"""
    print("正在创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("数据库表创建完成！")


if __name__ == "__main__":
    create_tables()
    sync_stores()