"""
数据库连接配置 - SQL Server
"""
import pymssql
from app.config import settings
from contextlib import contextmanager


def get_connection():
    """获取数据库连接"""
    return pymssql.connect(
        server=settings.DB_SERVER,
        database=settings.DB_DATABASE,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        charset='utf8'
    )


@contextmanager
def get_db():
    """数据库连接上下文管理器"""
    conn = get_connection()
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def test_connection():
    """测试数据库连接"""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False