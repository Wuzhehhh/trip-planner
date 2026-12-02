"""Pydantic 数据模型：前后端的数据契约。

设计原则（教材 13.2.4）：自底向上。
从最基本的 Location 开始，逐步组合成 Attraction / Meal / Hotel，
再到 DayPlan / Budget / TripPlan 顶层结构。

这些模型同时被：
- 后端：FastAPI 用它做请求/响应校验 + 自动生成 OpenAPI 文档
- 前端：TypeScript 定义对应的 interface（数据结构一一对应）
"""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class Location(BaseModel):
    """经纬度坐标。"""

    longitude: float = Field(..., description="经度", ge=-180, le=180)
    latitude: float = Field(..., description="纬度", ge=-90, le=90)


class Attraction(BaseModel):
    """景点信息。"""

    name: str = Field(..., description="景点名称")
    address: str = Field(..., description="地址")
    location: Location = Field(..., description="经纬度坐标")
    visit_duration: int = Field(..., description="建议游玩时长（分钟）", gt=0)
    description: str = Field(default="", description="景点描述")
    category: str = Field(default="景点", description="景点分类")
    rating: Optional[float] = Field(default=None, ge=0, le=5, description="评分")
    image_url: Optional[str] = Field(default=None, description="图片 URL")
    ticket_price: int = Field(default=0, ge=0, description="门票价格（元）")


class Meal(BaseModel):
    """餐饮信息。"""

    type: str = Field(..., description="餐食类型：breakfast/lunch/dinner/snack")
    name: str = Field(..., description="餐食名称")
    address: Optional[str] = Field(default=None, description="地址")
    location: Optional[Location] = Field(default=None, description="经纬度坐标")
    description: Optional[str] = Field(default=None, description="描述")
    estimated_cost: int = Field(default=0, ge=0, description="预估费用（元）")


class Hotel(BaseModel):
    """酒店信息。"""

    name: str = Field(..., description="酒店名称")
    address: str = Field(default="", description="酒店地址")
    location: Optional[Location] = Field(default=None, description="酒店位置")
    price_range: str = Field(default="", description="价格区间")
    rating: str = Field(default="", description="评分")
    distance: str = Field(default="", description="距景点距离")
    type: str = Field(default="", description="酒店类型")
    estimated_cost: int = Field(default=0, ge=0, description="预估费用（元/晚）")


class WeatherInfo(BaseModel):
    """天气信息。"""

    date: str = Field(..., description="日期")
    temperature: int = Field(..., description="温度（摄氏度）")
    weather: str = Field(default="", description="天气状况")
    wind: str = Field(default="", description="风力")
    humidity: str = Field(default="", description="湿度")

    @field_validator("temperature", mode="before")
    @classmethod
    def parse_temperature(cls, v):
        """解析温度字符串："16°C" / "16℃" -> 16（整数）。

        高德天气 API 返回的温度是带单位的字符串，这里统一转成整数，
        避免在业务代码里到处手动处理格式。
        """
        if isinstance(v, str):
            v = v.replace("°C", "").replace("℃", "").strip()
            try:
                return int(float(v))
            except ValueError:
                return 0  # 容错：解析失败返回 0
        return v


class DayPlan(BaseModel):
    """单日行程。"""

    date: str = Field(..., description="日期")
    attractions: List[Attraction] = Field(default_factory=list, description="当日景点列表")
    meals: List[Meal] = Field(default_factory=list, description="当日餐饮")
    hotel: Optional[Hotel] = Field(default=None, description="当日酒店")
    transportation: str = Field(default="", description="当日交通安排")
    note: str = Field(default="", description="当日备注")


class Budget(BaseModel):
    """预算信息。"""

    total_attractions: int = Field(default=0, ge=0, description="门票总费用")
    total_hotels: int = Field(default=0, ge=0, description="酒店总费用")
    total_meals: int = Field(default=0, ge=0, description="餐饮总费用")
    total_transportation: int = Field(default=0, ge=0, description="交通总费用")
    total: int = Field(default=0, ge=0, description="总费用")


class TripPlan(BaseModel):
    """完整旅行计划（顶层模型）。"""

    city: str = Field(..., description="目的地城市")
    start_date: str = Field(..., description="开始日期")
    end_date: str = Field(..., description="结束日期")
    days: List[DayPlan] = Field(default_factory=list, description="每日行程")
    weather_info: List[WeatherInfo] = Field(default_factory=list, description="天气信息")
    overall_suggestions: str = Field(default="", description="整体建议")
    budget: Optional[Budget] = Field(default=None, description="预算信息")


class TripPlanRequest(BaseModel):
    """用户提交的行程规划请求（前端表单数据）。"""

    city: str = Field(..., description="目的地城市")
    start_date: str = Field(..., description="开始日期（YYYY-MM-DD）")
    end_date: str = Field(..., description="结束日期（YYYY-MM-DD）")
    preferences: str = Field(default="", description="偏好（如：历史文化、美食）")
    budget_level: str = Field(default="medium", description="预算水平：low/medium/high")
    transportation: str = Field(default="公共交通", description="交通方式")
    accommodation: str = Field(default="经济型", description="住宿类型")
