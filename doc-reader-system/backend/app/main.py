"""
应用入口文件
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import settings
from app.database import init_db, close_db


# 创建应用实例
app = FastAPI(
    title=settings.APP_NAME,
    description="门店文件阅读任务管理系统API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应配置具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    """应用启动事件"""
    logger.info(f"启动 {settings.APP_NAME}")
    init_db()
    logger.info("数据库初始化完成")


@app.on_event("shutdown")
def shutdown_event():
    """应用关闭事件"""
    close_db()
    logger.info("应用已关闭")


# 健康检查
@app.get("/health")
def health_check():
    """健康检查接口"""
    return {"status": "healthy", "app": settings.APP_NAME}


# API根路径
@app.get("/")
def root():
    """根路径"""
    return {
        "message": f"欢迎访问 {settings.APP_NAME}",
        "docs": "/api/docs"
    }


# 注册路由
from app.routes import auth_router, files_router, tasks_router, statistics_router, admin_router

app.include_router(auth_router, prefix="/api/auth", tags=["认证"])
app.include_router(files_router, prefix="/api/files", tags=["文件管理"])
app.include_router(tasks_router, prefix="/api/tasks", tags=["任务管理"])
app.include_router(statistics_router, prefix="/api/statistics", tags=["统计分析"])
app.include_router(admin_router, prefix="/api/admin", tags=["系统管理"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.APP_DEBUG
    )