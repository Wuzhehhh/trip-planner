"""行程规划服务层（Service Layer）：连接「HTTP 接口层」和「多 Agent 层」的业务经理。

为什么要多这一层，而不是在 api/trip.py 里直接调用 TripPlannerAgent？
1. 职责清晰：api/ 只管 HTTP 收发与状态码；services/ 管业务规则（日期校验、天数限制、
   后续加缓存或存数据库都放这里）；agents/ 只管多 Agent 协作。
2. 懒加载单例：第一次真正请求时才初始化 TripPlannerAgent，避免启动服务时
   因为环境变量还没配好就直接崩溃，也避免每次请求都重复新建客户端。
"""

from datetime import date

from app.agents.planner import TripPlannerAgent
from app.models.schemas import TripPlan, TripPlanRequest

# 限制单次最多规划 7 天，避免生成过长 JSON 导致超时或 Token 费用飙升
MAX_TRIP_DAYS = 7


class TripService:
    """行程规划业务服务。"""

    def __init__(self) -> None:
        self._planner: TripPlannerAgent | None = None

    def _get_planner(self) -> TripPlannerAgent:
        """懒加载获取 TripPlannerAgent 单例。"""
        if self._planner is None:
            self._planner = TripPlannerAgent()
        return self._planner

    def _validate_dates(self, start_str: str, end_str: str) -> None:
        """业务规则校验：检查日期格式、先后顺序、以及是否超过最大天数。"""
        try:
            start = date.fromisoformat(start_str)
            end = date.fromisoformat(end_str)
        except ValueError as e:
            raise ValueError("日期格式必须为 YYYY-MM-DD（例如 2026-12-20）") from e

        if end < start:
            raise ValueError("结束日期不能早于开始日期")

        days = (end - start).days + 1
        if days > MAX_TRIP_DAYS:
            raise ValueError(f"单次最多支持规划 {MAX_TRIP_DAYS} 天行程，当前为 {days} 天")

    def generate_trip_plan(self, request: TripPlanRequest) -> TripPlan:
        """执行完整业务流程：校验业务规则 -> 调用多 Agent 编排 -> 返回 TripPlan。"""
        if not request.city.strip():
            raise ValueError("目的地城市不能为空")

        self._validate_dates(request.start_date, request.end_date)

        planner = self._get_planner()
        return planner.plan(request)


# 模块级单例，供路由层直接复用
trip_service = TripService()
