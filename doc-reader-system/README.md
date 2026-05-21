# 门店文件阅读任务管理系统

## 项目简介

一套文件阅读任务管理系统，支持管理员上传指定类型文件、按规则下发阅读任务至门店同事，实时统计文件/门店阅读率。

## 技术栈

### 后端
- Python 3.14
- FastAPI
- SQLAlchemy
- PostgreSQL 18
- Redis (可选)

### 前端
- Vue 3
- Element Plus
- Axios

## 项目结构

```
doc-reader-system/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── main.py            # 入口文件
│   │   ├── config.py          # 配置文件
│   │   ├── database.py        # 数据库连接
│   │   ├── models/            # 数据模型
│   │   ├── routes/            # API路由
│   │   ├── services/          # 业务逻辑
│   │   ├── utils/             # 工具函数
│   │   └── tasks/             # 定时任务
│   ├── alembic/               # 数据库迁移
│   ├── uploads/               # 文件存储
│   ├── requirements.txt       # Python依赖
│   └── .env                   # 环境变量
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── views/             # 页面组件
│   │   ├── components/        # 公共组件
│   │   ├── api/               # API接口
│   │   ├── stores/            # 状态管理
│   │   ├── router/            # 路由配置
│   │   └── assets/            # 静态资源
│   ├── package.json
│   └── vite.config.js
└── docs/                       # 文档
```

## 快速开始

### 后端启动

```bash
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

## 相关文档

- 需求文档位于 `tongzhi/` 目录下
- [V1版本测试报告](docs/test-report-v1.md)
- [版本迭代记录](docs/CHANGELOG.md)