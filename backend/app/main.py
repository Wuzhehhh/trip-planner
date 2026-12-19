"""FastAPI 应用总入口（餐厅大门）。

启动方式（在 backend 目录下运行）：
    uvicorn app.main:app --reload --port 8000

启动后访问：
- 交互式接口文档（Swagger UI）：http://127.0.0.1:8000/docs
- 健康检查接口：               http://127.0.0.1:8000/health
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.trip import router as trip_router
from app.tools.config import ToolConfig

app = FastAPI(
    title="Trip Planner · 智能旅行助手 API",
    description="基于多 Agent 协作与高德地图工具的智能旅行规划后端服务",
    version="0.4.0",
)

# 配置 CORS（跨域资源共享）：
# 浏览器的安全机制默认禁止「前端端口 5173」访问「后端端口 8000」，
# 加上这个中间件，明天的 Vue3 前端就能顺畅调用这里的接口。
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载业务路由
app.include_router(trip_router)


@app.get("/health", tags=["系统监控"], summary="健康检查")
def health_check() -> dict:
    """用于确认后端服务是否正常存活，以及关键 API Key 是否已配置。"""
    return {
        "status": "ok",
        "service": "trip-planner-backend",
        "keys_ready": ToolConfig.check_keys(),
    }
