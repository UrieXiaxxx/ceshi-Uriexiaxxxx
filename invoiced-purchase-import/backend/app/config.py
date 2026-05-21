"""
应用配置
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置类"""
    # 数据库配置
    DB_SERVER: str = "10.0.17.177"
    DB_DATABASE: str = "wd_fillin_sys"
    DB_USER: str = "n_app_invoiced01"
    DB_PASSWORD: str = "akjo9ia8aUba"

    # 应用配置
    APP_NAME: str = "开票采购明细导入系统"
    APP_DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8001

    # 文件配置
    UPLOAD_PATH: str = "./uploads"
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    ALLOWED_EXTENSIONS: list = ["xlsx", "xls", "csv"]

    # 导入配置
    BATCH_SIZE: int = 2000  # 批量插入每批行数

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


settings = get_settings()