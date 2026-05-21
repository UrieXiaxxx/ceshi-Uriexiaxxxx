"""
应用配置
"""
from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置类"""

    # 应用配置
    APP_NAME: str = "门店文件阅读任务管理系统"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_SECRET_KEY: str = "secret-key"

    # 服务配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # 数据库配置 - MySQL
    DATABASE_URL: str = "mysql+pymysql://root@localhost:3306/doc_reader"

    # Redis配置
    REDIS_URL: Optional[str] = None

    # JWT配置
    JWT_SECRET: str = "jwt-secret"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 2

    # 文件存储配置
    STORAGE_PATH: str = "./uploads/files"
    TEMP_PATH: str = "./uploads/temp"
    MAX_FILE_SIZE: int = 20 * 1024 * 1024  # 20MB
    ENCRYPTION_KEY: str = "encryption-key-32-bytes-long!!!!"

    # HR系统配置
    HR_API_URL: Optional[str] = None
    HR_API_KEY: Optional[str] = None
    HR_API_SECRET: Optional[str] = None
    HR_SYNC_CRON: str = "0 2 * * *"

    # 企微配置
    QYWX_CORP_ID: Optional[str] = None
    QYWX_AGENT_ID: Optional[str] = None
    QYWX_SECRET: Optional[str] = None

    # 授权中心配置
    AUTH_CENTER_URL: Optional[str] = None
    AUTH_CENTER_API_KEY: Optional[str] = None

    # 允许的文件类型
    ALLOWED_FILE_TYPES: list = ["ppt", "pptx", "pdf", "doc", "docx"]

    # 文件分类
    FILE_CATEGORIES: dict = {
        "company_policy": "公司制度",
        "product_training": "产品培训",
        "activity_notice": "活动通知"
    }

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


settings = get_settings()