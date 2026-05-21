"""
FastAPI 应用入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import test_connection

# 创建应用实例
app = FastAPI(
    title=settings.APP_NAME,
    description="开票采购明细数据导入系统 API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    """应用启动"""
    print(f"Starting {settings.APP_NAME}")
    if test_connection():
        print("Database connection successful")
    else:
        print("Database connection failed!")


@app.get("/")
def root():
    """根路径"""
    return {
        "message": f"欢迎使用 {settings.APP_NAME}",
        "docs": "/api/docs"
    }


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "healthy", "app": settings.APP_NAME}


# 注册路由
from app.routes.upload import router as upload_router
app.include_router(upload_router, prefix="/api/import", tags=["数据导入"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.APP_DEBUG
    )