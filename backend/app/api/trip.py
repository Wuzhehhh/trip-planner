"""行程规划 API 路由（Router Layer）：对外暴露的 HTTP 接口窗口。

核心职责：
1. 声明接口路径、请求方式（POST）、入参模型（TripPlanRequest）、出参模型（TripPlan）。
2. FastAPI 会自动用 Pydantic 校验前端传来的 JSON，不合规直接返回 422 报错。
3. 把服务层的异常翻译成标准的 HTTP 状态码（400 参数错误 / 500 服务端异常）。
"""

from fastapi import APIRouter, HTTPException

from app.models.schemas import TripPlan, TripPlanRequest
from app.services.trip_service import trip_service

# APIRouter 相当于“子菜单”，把所有行程相关的接口统一挂在 /api/trip 前缀下
router = APIRouter(prefix="/api/trip", tags=["行程规划"])


@router.post(
    "/plan",
    response_model=TripPlan,
    summary="生成智能旅行行程",
    description="输入目的地、日期与偏好，由多 Agent 并发查询高德景点/天气与推荐酒店，并编排完整行程。",
)
def create_trip_plan(request: TripPlanRequest) -> TripPlan:
    """行程规划核心接口。

    面试知识点：这里故意写成同步函数 `def` 而不是 `async def`！
    因为底层 planner.plan() 里是同步网络请求 + ThreadPoolExecutor；
    FastAPI 遇到普通 `def` 会自动放进后台线程池执行，不会卡住主事件循环。
    """
    try:
        return trip_service.generate_trip_plan(request)
    except ValueError as e:
        # 400 Bad Request：用户传的数据业务上不合理（如结束日期早于开始日期）
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        # 500 Internal Server Error：外部 API 或模型调用失败
        raise HTTPException(status_code=500, detail=f"行程生成失败：{e}") from e
