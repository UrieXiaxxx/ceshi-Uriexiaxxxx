"""
数据库初始化和测试数据生成脚本
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
from app.database import engine, SessionLocal
from app.models.base import Base
from app.models.admin import Admin
from app.models.employee import Employee
from app.models.store import Store, Region
from app.models.file import File as FileModel
from app.models.task import Task
from app.models.task_store import TaskStore
from app.models.employee_task_permission import EmployeeTaskPermission
from app.models.reading_record import ReadingRecord


def create_tables():
    """创建所有表"""
    print("正在创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("数据库表创建完成！")


def create_test_data():
    """创建测试数据"""
    db = SessionLocal()
    try:
        # 检查是否已有数据
        if db.query(Admin).count() > 0:
            print("测试数据已存在，跳过创建")
            return

        print("正在创建测试数据...")

        # 1. 创建区域
        regions = []
        region_data = [
            ("R001", "华北区", None, 1),
            ("R002", "华东区", None, 1),
            ("R003", "华南区", None, 1),
            ("R004", "北京省区", 1, 2),
            ("R005", "上海省区", 2, 2),
            ("R006", "广东省区", 3, 2),
        ]
        for code, name, parent_id, level in region_data:
            region = Region(
                region_code=code,
                region_name=name,
                parent_id=parent_id,
                level=level
            )
            db.add(region)
            regions.append(region)
        db.commit()

        # 2. 创建门店
        stores = []
        store_data = [
            ("S001", "北京朝阳店", 4),
            ("S002", "北京海淀店", 4),
            ("S003", "北京西城店", 4),
            ("S004", "上海浦东店", 5),
            ("S005", "上海静安店", 5),
            ("S006", "广州天河店", 6),
            ("S007", "深圳福田店", 6),
            ("S008", "深圳南山店", 6),
        ]
        for code, name, region_id in store_data:
            store = Store(
                store_code=code,
                store_name=name,
                region_id=region_id,
                status=1
            )
            db.add(store)
            stores.append(store)
        db.commit()

        # 3. 创建管理员
        admins = []
        admin_data = [
            ("admin", "系统管理员", "技术部"),
            ("manager1", "张经理", "运营部"),
            ("manager2", "李经理", "人力资源部"),
        ]
        for username, name, dept in admin_data:
            admin = Admin(
                username=username,
                name=name,
                department=dept,
                status=1
            )
            db.add(admin)
            admins.append(admin)
        db.commit()

        # 4. 创建员工
        employees = []
        employee_data = [
            ("E001", "王小明", 1),  # 北京朝阳店
            ("E002", "李小红", 1),  # 北京朝阳店
            ("E003", "张小华", 2),  # 北京海淀店
            ("E004", "刘小芳", 3),  # 北京西城店
            ("E005", "陈小强", 4),  # 上海浦东店
            ("E006", "赵小美", 5),  # 上海静安店
            ("E007", "周小刚", 6),  # 广州天河店
            ("E008", "吴小丽", 7),  # 深圳福田店
            ("E009", "郑小龙", 8),  # 深圳南山店
            ("E010", "孙小燕", 1),  # 北京朝阳店
        ]
        for emp_no, name, store_id in employee_data:
            employee = Employee(
                employee_no=emp_no,
                name=name,
                store_id=store_id,
                status=1,
                hire_date=datetime.now().date() - timedelta(days=30)
            )
            db.add(employee)
            employees.append(employee)
        db.commit()

        # 5. 创建文件
        files = []
        file_data = [
            ("2024年度工作总结报告", "work_summary_2024.pdf", "company_policy", "pdf", 1024000),
            ("新产品培训手册V2.0", "product_training_v2.pptx", "product_training", "pptx", 5120000),
            ("门店运营规范指南", "store_operation_guide.docx", "company_policy", "docx", 2048000),
            ("春节促销活动方案", "spring_promotion.pptx", "activity_notice", "pptx", 3072000),
            ("员工手册2024版", "employee_handbook.pdf", "company_policy", "pdf", 1536000),
            ("新品上市培训资料", "new_product_training.pptx", "product_training", "pptx", 4096000),
        ]
        for name, orig_name, category, file_type, size in file_data:
            file = FileModel(
                name=name,
                original_name=orig_name,
                category=category,
                file_type=file_type,
                file_size=size,
                storage_path=f"2024/01/{orig_name}",
                status=1,
                created_by=1
            )
            db.add(file)
            files.append(file)
        db.commit()

        # 6. 创建任务
        tasks = []
        task_data = [
            ("2024年度工作总结学习", 1, datetime.now() + timedelta(days=7), "active", "all", {}),
            ("新产品培训任务", 2, datetime.now() + timedelta(days=14), "active", "region", {"ids": [4, 5]}),
            ("门店运营规范学习", 3, datetime.now() - timedelta(days=1), "expired", "all", {}),
            ("春节促销活动通知", 4, datetime.now() + timedelta(days=30), "active", "all", {}),
            ("员工手册阅读任务", 5, datetime.now() - timedelta(days=10), "expired", "all", {}),
        ]
        for name, file_id, deadline, status, scope_type, scope_data in task_data:
            task = Task(
                name=name,
                file_id=file_id,
                deadline=deadline,
                status=status,
                scope_type=scope_type,
                scope_data=scope_data,
                created_by=1
            )
            db.add(task)
            tasks.append(task)
        db.commit()

        # 7. 创建任务门店关联（任务1下发到所有门店）
        for store in stores:
            task_store = TaskStore(
                task_id=1,  # 2024年度工作总结学习
                store_id=store.id,
                is_read=1 if store.id in [1, 2, 4] else 0,  # 前3个门店已读
                first_read_at=datetime.now() - timedelta(days=1) if store.id in [1, 2, 4] else None
            )
            db.add(task_store)

        # 任务4下发到所有门店
        for store in stores:
            task_store = TaskStore(
                task_id=4,  # 春节促销活动通知
                store_id=store.id,
                is_read=0
            )
            db.add(task_store)
        db.commit()

        # 8. 创建员工任务权限
        for emp in employees:
            # 给员工分配任务1的权限
            permission = EmployeeTaskPermission(
                employee_id=emp.id,
                task_id=1,
                store_id=emp.store_id
            )
            db.add(permission)
            # 给员工分配任务4的权限
            permission2 = EmployeeTaskPermission(
                employee_id=emp.id,
                task_id=4,
                store_id=emp.store_id
            )
            db.add(permission2)
        db.commit()

        # 9. 创建阅读记录
        reading_data = [
            (1, 1, 1, 1),  # 员工1阅读任务1
            (1, 1, 2, 2),  # 员工2阅读任务1
            (1, 1, 4, 4),  # 员工5阅读任务1
        ]
        for task_id, file_id, employee_id, store_id in reading_data:
            record = ReadingRecord(
                task_id=task_id,
                file_id=file_id,
                store_id=store_id,
                employee_id=employee_id,
                read_type="preview",
                read_at=datetime.now() - timedelta(hours=2)
            )
            db.add(record)
        db.commit()

        # 更新任务统计
        task1 = db.query(Task).filter(Task.id == 1).first()
        if task1:
            task1.store_count = len(stores)
            task1.read_count = 3
            task1.published_at = datetime.now() - timedelta(days=2)
            db.commit()

        task4 = db.query(Task).filter(Task.id == 4).first()
        if task4:
            task4.store_count = len(stores)
            task4.read_count = 0
            task4.published_at = datetime.now() - timedelta(days=1)
            db.commit()

        print("测试数据创建完成！")
        print(f"- 区域: {len(regions)} 个")
        print(f"- 门店: {len(stores)} 个")
        print(f"- 管理员: {len(admins)} 个")
        print(f"- 员工: {len(employees)} 个")
        print(f"- 文件: {len(files)} 个")
        print(f"- 任务: {len(tasks)} 个")

    except Exception as e:
        print(f"创建测试数据失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    create_tables()
    create_test_data()