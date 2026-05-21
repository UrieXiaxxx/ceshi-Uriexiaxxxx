# -*- coding: utf-8 -*-
"""
SQLite 到 MySQL 数据迁移脚本
"""
import sqlite3
import pymysql
import json
from datetime import datetime

# MySQL 连接配置
MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '',
    'charset': 'utf8mb4'
}

# SQLite 数据库路径
SQLITE_PATH = './doc_reader.db'

# MySQL 数据库名
MYSQL_DB = 'doc_reader'


def get_sqlite_connection():
    """获取SQLite连接"""
    return sqlite3.connect(SQLITE_PATH)


def get_mysql_connection():
    """获取MySQL连接"""
    return pymysql.connect(**MYSQL_CONFIG)


def create_database():
    """创建MySQL数据库和表"""
    print("正在创建MySQL数据库和表...")

    conn = get_mysql_connection()
    cursor = conn.cursor()

    # 读取建表脚本
    with open('./sql/mysql_schema.sql', 'r', encoding='utf-8') as f:
        sql_script = f.read()

    # 分割并执行每条SQL
    statements = sql_script.split(';')
    for stmt in statements:
        stmt = stmt.strip()
        if stmt and not stmt.startswith('--') and not stmt.startswith('CREATE USER') and not stmt.startswith('GRANT') and not stmt.startswith('FLUSH'):
            try:
                cursor.execute(stmt)
            except Exception as e:
                if 'already exists' not in str(e):
                    print(f"执行SQL出错: {str(e)[:100]}")

    conn.commit()
    cursor.close()
    conn.close()
    print("数据库和表创建完成")


def migrate_admins():
    """迁移管理员表"""
    print("正在迁移 admins 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("SELECT id, username, password, name, department, status, created_by, created_at, updated_at FROM admins")
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO admins (id, username, password, name, department, status, created_by, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE password = VALUES(password)
            """, row)
        except Exception as e:
            print(f"插入admins出错: {e}")

    mysql_conn.commit()
    print(f"admins 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_regions():
    """迁移区域表"""
    print("正在迁移 regions 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("SELECT id, region_code, region_name, parent_id, level, created_at, updated_at FROM regions")
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO regions (id, region_code, region_name, parent_id, level, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE region_name = VALUES(region_name)
            """, row)
        except Exception as e:
            print(f"插入regions出错: {e}")

    mysql_conn.commit()
    print(f"regions 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_stores():
    """迁移门店表"""
    print("正在迁移 stores 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, store_id, store_code, store_name, area_name, piece_area, province, city,
               admin_region, store_address, store_longitude, store_latitude, store_level,
               store_contact, store_mail, company_type, main_status, status, region_id, created_at, updated_at
        FROM stores
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO stores (id, store_id, store_code, store_name, area_name, piece_area, province, city,
                       admin_region, store_address, store_longitude, store_latitude, store_level,
                       store_contact, store_mail, company_type, main_status, status, region_id, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE store_name = VALUES(store_name)
            """, row)
        except Exception as e:
            print(f"插入stores出错: {e}")

    mysql_conn.commit()
    print(f"stores 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_employees():
    """迁移员工表"""
    print("正在迁移 employees 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, employee_no, name, post_name, store_id, status, hire_date, last_sync_at, created_at, updated_at
        FROM employees
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO employees (id, employee_no, name, post_name, store_id, status, hire_date, last_sync_at, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE name = VALUES(name)
            """, row)
        except Exception as e:
            print(f"插入employees出错: {e}")

    mysql_conn.commit()
    print(f"employees 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_files():
    """迁移文件表"""
    print("正在迁移 files 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, name, original_name, category, file_type, file_size, storage_path, encryption_key,
               status, void_reason, void_by, void_at, created_by, created_at, updated_at
        FROM files
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO files (id, name, original_name, category, file_type, file_size, storage_path, encryption_key,
                       status, void_reason, void_by, void_at, created_by, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE name = VALUES(name)
            """, row)
        except Exception as e:
            print(f"插入files出错: {e}")

    mysql_conn.commit()
    print(f"files 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_tasks():
    """迁移任务表"""
    print("正在迁移 tasks 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, name, category, file_id, deadline, status, scope_type, scope_data, store_count, read_count,
               revoke_reason, revoked_by, revoked_at, published_at, created_by, created_at, updated_at
        FROM tasks
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            # scope_data 需要转换为JSON
            row_data = list(row)
            if row_data[7]:  # scope_data
                if isinstance(row_data[7], str):
                    row_data[7] = row_data[7]
                else:
                    row_data[7] = json.dumps(row_data[7])

            mysql_cursor.execute("""
                INSERT INTO tasks (id, name, category, file_id, deadline, status, scope_type, scope_data, store_count, read_count,
                       revoke_reason, revoked_by, revoked_at, published_at, created_by, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE name = VALUES(name)
            """, row_data)
        except Exception as e:
            print(f"插入tasks出错: {e}")

    mysql_conn.commit()
    print(f"tasks 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_task_stores():
    """迁移任务门店关联表"""
    print("正在迁移 task_stores 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, task_id, store_id, is_read, first_read_at, created_at, updated_at
        FROM task_stores
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO task_stores (id, task_id, store_id, is_read, first_read_at, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE is_read = VALUES(is_read)
            """, row)
        except Exception as e:
            if 'Duplicate entry' not in str(e):
                print(f"插入task_stores出错: {e}")

    mysql_conn.commit()
    print(f"task_stores 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_reading_records():
    """迁移阅读记录表"""
    print("正在迁移 reading_records 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, task_id, file_id, store_id, employee_id, read_type, read_at, ip_address, user_agent, created_at, updated_at
        FROM reading_records
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO reading_records (id, task_id, file_id, store_id, employee_id, read_type, read_at, ip_address, user_agent, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, row)
        except Exception as e:
            print(f"插入reading_records出错: {e}")

    mysql_conn.commit()
    print(f"reading_records 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_employee_task_permissions():
    """迁移员工任务权限表"""
    print("正在迁移 employee_task_permissions 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, employee_id, task_id, store_id, created_at, updated_at
        FROM employee_task_permissions
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO employee_task_permissions (id, employee_id, task_id, store_id, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE store_id = VALUES(store_id)
            """, row)
        except Exception as e:
            if 'Duplicate entry' not in str(e):
                print(f"插入employee_task_permissions出错: {e}")

    mysql_conn.commit()
    print(f"employee_task_permissions 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_hr_sync_logs():
    """迁移HR同步日志表"""
    print("正在迁移 hr_sync_logs 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, sync_time, status, total_count, new_count, transfer_count, resign_count, update_count, error_message, duration, created_at, updated_at
        FROM hr_sync_logs
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            mysql_cursor.execute("""
                INSERT INTO hr_sync_logs (id, sync_time, status, total_count, new_count, transfer_count, resign_count, update_count, error_message, duration, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, row)
        except Exception as e:
            print(f"插入hr_sync_logs出错: {e}")

    mysql_conn.commit()
    print(f"hr_sync_logs 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def migrate_operation_logs():
    """迁移操作日志表"""
    print("正在迁移 operation_logs 表...")

    sqlite_conn = get_sqlite_connection()
    sqlite_cursor = sqlite_conn.cursor()

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    sqlite_cursor.execute("""
        SELECT id, operator_id, operator_type, module, action, target_type, target_id, detail, ip_address, created_at, updated_at
        FROM operation_logs
    """)
    rows = sqlite_cursor.fetchall()

    for row in rows:
        try:
            row_data = list(row)
            # detail 需要转换为JSON
            if row_data[7]:
                if isinstance(row_data[7], str):
                    row_data[7] = row_data[7]
                else:
                    row_data[7] = json.dumps(row_data[7])

            mysql_cursor.execute("""
                INSERT INTO operation_logs (id, operator_id, operator_type, module, action, target_type, target_id, detail, ip_address, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, row_data)
        except Exception as e:
            print(f"插入operation_logs出错: {e}")

    mysql_conn.commit()
    print(f"operation_logs 表迁移完成，共 {len(rows)} 条记录")

    sqlite_cursor.close()
    sqlite_conn.close()
    mysql_cursor.close()
    mysql_conn.close()


def reset_auto_increment():
    """重置自增ID"""
    print("正在重置自增ID...")

    mysql_conn = pymysql.connect(**MYSQL_CONFIG, database=MYSQL_DB)
    mysql_cursor = mysql_conn.cursor()

    tables = ['admins', 'regions', 'stores', 'employees', 'files', 'tasks',
              'task_stores', 'reading_records', 'employee_task_permissions',
              'hr_sync_logs', 'operation_logs']

    for table in tables:
        try:
            mysql_cursor.execute(f"SELECT MAX(id) FROM {table}")
            max_id = mysql_cursor.fetchone()[0]
            if max_id:
                mysql_cursor.execute(f"ALTER TABLE {table} AUTO_INCREMENT = {max_id + 1}")
        except Exception as e:
            print(f"重置{table}自增ID出错: {e}")

    mysql_conn.commit()
    print("自增ID重置完成")

    mysql_cursor.close()
    mysql_conn.close()


def main():
    """主函数"""
    print("=" * 60)
    print("SQLite 到 MySQL 数据迁移")
    print("=" * 60)

    try:
        # 1. 创建数据库和表
        create_database()

        # 2. 按依赖顺序迁移数据
        migrate_admins()
        migrate_regions()
        migrate_stores()
        migrate_employees()
        migrate_files()
        migrate_tasks()
        migrate_task_stores()
        migrate_reading_records()
        migrate_employee_task_permissions()
        migrate_hr_sync_logs()
        migrate_operation_logs()

        # 3. 重置自增ID
        reset_auto_increment()

        print("=" * 60)
        print("数据迁移完成！")
        print("=" * 60)

    except Exception as e:
        print(f"迁移失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()