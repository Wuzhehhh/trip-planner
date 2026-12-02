"""验证 Pydantic 数据模型。

重点验证：
1. 正常的嵌套模型构建
2. 温度字符串自动转整数（field_validator）
3. 类型错误会被拦截
4. 范围校验（经纬度越界、评分越界）
"""

import sys
import os

# 让脚本能 import app 包（从 backend 目录运行时生效）
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.models.schemas import (
    Location,
    Attraction,
    WeatherInfo,
    DayPlan,
    Budget,
    TripPlan,
    TripPlanRequest,
)


def test_nested_model():
    print("=== 1. 嵌套模型构建 ===")
    attraction = Attraction(
        name="故宫",
        address="北京市东城区景山前街4号",
        location=Location(longitude=116.397128, latitude=39.916527),
        visit_duration=180,
        ticket_price=60,
    )
    print(f"景点: {attraction.name}")
    print(f"经度: {attraction.location.longitude}")
    print(f"门票: {attraction.ticket_price} 元")
    print()


def test_weather_validator():
    print("=== 2. 温度字符串自动转整数 ===")
    w = WeatherInfo(date="2026-01-01", temperature="16°C", weather="晴")
    print(f"原始输入 '16°C' -> 解析为 {w.temperature}（类型 {type(w.temperature).__name__}）")

    w2 = WeatherInfo(date="2026-01-02", temperature="-3℃", weather="雪")
    print(f"原始输入 '-3℃' -> 解析为 {w2.temperature}")
    print()


def test_type_coercion():
    print("=== 3. 类型宽松转换（Pydantic 默认行为）===")
    # Pydantic 2 默认做「宽松转换」：字符串 "60" 能转成 int 60
    a = Attraction(
        name="测试",
        address="某地",
        location=Location(longitude=116.0, latitude=39.0),
        visit_duration=60,
        ticket_price="60",  # 传字符串，会被自动转成 int
    )
    print(f"传入字符串 '60' -> 自动转为 {a.ticket_price}（类型 {type(a.ticket_price).__name__}）")

    # 但「转不了的」字符串会被拦截
    try:
        Attraction(
            name="测试", address="某地",
            location=Location(longitude=116.0, latitude=39.0),
            visit_duration=60,
            ticket_price="六十元",  # 无法转成数字
        )
        print("❌ 没有拦截（不应该发生）")
    except Exception as e:
        print(f"✅ 无法转换的字符串被拦截: {type(e).__name__}")
    print()


def test_range_validation():
    print("=== 4. 范围校验 ===")
    try:
        Location(longitude=200, latitude=39.0)  # 经度越界
        print("❌ 没有拦截（不应该发生）")
    except Exception as e:
        print(f"✅ 经度越界被拦截")

    try:
        Attraction(
            name="测试", address="某地",
            location=Location(longitude=116.0, latitude=39.0),
            visit_duration=60, rating=6.5,  # 评分越界（>5）
        )
        print("❌ 评分越界没拦截")
    except Exception as e:
        print(f"✅ 评分越界被拦截")
    print()


def test_full_trip_plan():
    print("=== 5. 完整 TripPlan 构建 ===")
    plan = TripPlan(
        city="北京",
        start_date="2026-01-01",
        end_date="2026-01-03",
        days=[
            DayPlan(
                date="2026-01-01",
                attractions=[Attraction(
                    name="故宫", address="景山前街4号",
                    location=Location(longitude=116.397, latitude=39.916),
                    visit_duration=180, ticket_price=60,
                )],
            )
        ],
        weather_info=[WeatherInfo(date="2026-01-01", temperature="5°C", weather="晴")],
        budget=Budget(total_attractions=60, total_hotels=600, total_meals=300, total_transportation=100, total=1060),
    )
    print(f"城市: {plan.city}")
    print(f"天数: {len(plan.days)} 天")
    print(f"总预算: {plan.budget.total} 元")
    print()

    print("=== 6. JSON 序列化（前端将收到这个格式）===")
    print(plan.model_dump_json(indent=2)[:400])


if __name__ == "__main__":
    test_nested_model()
    test_weather_validator()
    test_type_coercion()
    test_range_validation()
    test_full_trip_plan()
    print("\n全部验证完成！")
