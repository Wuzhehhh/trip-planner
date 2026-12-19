"""行程规划编排者（Orchestrator Agent）：多 Agent 系统的总指挥。

这个文件回答了阶段 3 最核心的架构问题：
1. 谁决定执行顺序？
   -> 由总管的 Python 代码做「确定性编排」：景点/天气/酒店三个专员互不依赖，
      用 ThreadPoolExecutor 并发派发（同时干活，大幅降低总耗时）。
2. 原始数据有噪音怎么办？（比如高德搜“故宫”会把“检票处、午门”也带出来）
   -> 总管大模型充当「质检员 + 规划师」：在 Prompt 里要求过滤子点位、
      严格保留真实经纬度（防幻觉）、结合天气排日程、算清预算。
3. 大模型偶尔漏字段/格式错怎么办？
   -> 用 Pydantic 的 TripPlan.model_validate_json() 做强校验；
      一旦校验失败，把报错信息喂回给大模型「自我修正重试」（Self-Correction）。
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from typing import List

from pydantic import ValidationError

from app.agents.llm_client import LLMClient
from app.agents.workers import AttractionAgent, HotelAgent, WeatherAgent
from app.models.schemas import (
    Attraction,
    Hotel,
    TripPlan,
    TripPlanRequest,
    WeatherInfo,
)

# 给总管大模型的系统提示词：明确角色、规则、防幻觉约束、以及严格的 JSON 输出模板
PLANNER_SYSTEM_PROMPT = """你是一位资深的中文旅行规划总管（Orchestrator）。
你的任务是综合「景点专员、天气专员、酒店专员」收集到的真实资料，为用户编排一份合理、详细、可落地的旅行计划。

必须严格遵守以下规则：
1. 【过滤噪音】候选景点中可能包含“检票处、售票处、大门、停车场”等子点位，请只挑选真正适合游玩的主景点。
2. 【防止幻觉】选用的景点必须尽量保留候选数据中的真实 address 和 location（longitude/latitude），不要瞎编坐标。
3. 【结合天气】根据实时天气情况，在 overall_suggestions 和每日 note 中给出实用的穿衣与出行建议。
4. 【预算闭环】budget.total 必须等于 total_attractions + total_hotels + total_meals + total_transportation。
5. 【严格 JSON】必须只输出合法 JSON，字段名和类型必须完全匹配下面模板（visit_duration 必须为正整数分钟，temperature 为整数，所有费用为非负整数）：

{
  "city": "北京",
  "start_date": "2026-12-20",
  "end_date": "2026-12-21",
  "days": [
    {
      "date": "2026-12-20",
      "attractions": [
        {
          "name": "故宫博物院",
          "address": "景山前街4号",
          "location": {"longitude": 116.397029, "latitude": 39.917839},
          "visit_duration": 180,
          "description": "明清皇家宫殿，建议提前预约上午入园",
          "category": "历史文化",
          "rating": 4.9,
          "ticket_price": 60
        }
      ],
      "meals": [
        {
          "type": "lunch",
          "name": "四季民福烤鸭（故宫店）",
          "address": "南池子大街",
          "description": "北京特色烤鸭",
          "estimated_cost": 150
        }
      ],
      "hotel": {
        "name": "如家酒店(北京前门大栅栏店)",
        "address": "西城区大栅栏西街",
        "price_range": "280-380元/晚",
        "rating": "4.5",
        "distance": "距天安门约1.5公里",
        "type": "经济型",
        "estimated_cost": 330
      },
      "transportation": "地铁1号线 + 步行",
      "note": "气温较低注意保暖，故宫周一闭馆请确认开放时间"
    }
  ],
  "weather_info": [
    {
      "date": "2026-12-20",
      "temperature": -1,
      "weather": "晴",
      "wind": "西北≤3",
      "humidity": "20"
    }
  ],
  "overall_suggestions": "整体行程建议...",
  "budget": {
    "total_attractions": 120,
    "total_hotels": 330,
    "total_meals": 300,
    "total_transportation": 50,
    "total": 800
  }
}
"""


class TripPlannerAgent:
    """行程规划总管（Orchestrator）：调度 3 个 Worker -> 汇总上下文 -> 生成并校验 TripPlan。"""

    def __init__(self, llm: LLMClient | None = None) -> None:
        # 共用同一个 LLMClient，通过依赖注入传给 3 个专员
        self.llm = llm or LLMClient()
        self.attraction_agent = AttractionAgent(self.llm)
        self.weather_agent = WeatherAgent(self.llm)
        self.hotel_agent = HotelAgent(self.llm)

    def _gather_info_concurrently(
        self, request: TripPlanRequest
    ) -> tuple[List[Attraction], List[WeatherInfo], List[Hotel]]:
        """并发调用三个互不依赖的 Worker Agent，缩短整体等待时间。"""
        with ThreadPoolExecutor(max_workers=3) as executor:
            f_attr = executor.submit(
                self.attraction_agent.run, request.city, request.preferences
            )
            f_weather = executor.submit(self.weather_agent.run, request.city)
            f_hotel = executor.submit(
                self.hotel_agent.run,
                request.city,
                request.accommodation,
                request.budget_level,
            )
            return f_attr.result(), f_weather.result(), f_hotel.result()

    def _build_user_prompt(
        self,
        request: TripPlanRequest,
        attractions: List[Attraction],
        weathers: List[WeatherInfo],
        hotels: List[Hotel],
    ) -> str:
        """上下文工程（Context Engineering）：把用户需求 + 三个专员的原始成果拼成清晰素材。"""
        # 用 Pydantic 的 model_dump() 转成干净的字典再序列化为 JSON，方便大模型阅读
        attr_data = [a.model_dump() for a in attractions[:12]]  # 最多喂 12 个，控制 Token 成本
        weather_data = [w.model_dump() for w in weathers]
        hotel_data = [h.model_dump() for h in hotels]

        return (
            f"【用户行程需求】\n"
            f"- 目的地：{request.city}\n"
            f"- 日期：{request.start_date} 至 {request.end_date}\n"
            f"- 兴趣偏好：{request.preferences or '经典必去'}\n"
            f"- 预算水平：{request.budget_level}\n"
            f"- 交通方式：{request.transportation}\n"
            f"- 住宿偏好：{request.accommodation}\n\n"
            f"【景点专员查到的真实候选景点（高德 API）】\n"
            f"{json.dumps(attr_data, ensure_ascii=False)}\n\n"
            f"【天气专员查到的实时天气（高德 API）】\n"
            f"{json.dumps(weather_data, ensure_ascii=False)}\n\n"
            f"【酒店专员推荐的候选酒店】\n"
            f"{json.dumps(hotel_data, ensure_ascii=False)}\n\n"
            f"请根据以上素材，生成覆盖 {request.start_date} 到 {request.end_date} 每一天的完整 TripPlan JSON。"
        )

    def plan(self, request: TripPlanRequest, max_retries: int = 1) -> TripPlan:
        """主入口：输入 TripPlanRequest，输出通过 Pydantic 校验的 TripPlan。"""
        t0 = time.time()
        print(f"=== [总管] 开始规划 {request.city} 行程（{request.start_date} ~ {request.end_date}） ===")

        # 第 1 步：并发派发 3 个专员搜集资料
        print("[总管] 正在并发调度：景点专员 / 天气专员 / 酒店专员 ...")
        attractions, weathers, hotels = self._gather_info_concurrently(request)
        print(
            f"[总管] 资料收集完成（耗时 {time.time() - t0:.1f}s）："
            f"景点 {len(attractions)} 个、天气 {len(weathers)} 条、酒店 {len(hotels)} 家"
        )

        # 第 2 步：组装上下文 Prompt
        user_prompt = self._build_user_prompt(request, attractions, weathers, hotels)

        # 第 3 步：调用总管大模型生成 JSON + Pydantic 校验 + 失败自动修正重试
        last_error: Exception | None = None
        for attempt in range(max_retries + 1):
            print(f"[总管] 正在编排完整行程（第 {attempt + 1} 次生成）...")
            raw_json = self.llm.chat(
                system_prompt=PLANNER_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                temperature=0.2,
                json_mode=True,
            )
            try:
                trip_plan = TripPlan.model_validate_json(raw_json)
                # 保底：如果大模型没把真实天气写进去，把高德查到的天气补上
                if not trip_plan.weather_info and weathers:
                    trip_plan.weather_info = weathers
                print(f"=== [总管] 行程规划成功！总耗时 {time.time() - t0:.1f}s ===")
                return trip_plan
            except ValidationError as e:
                last_error = e
                print(f"[总管] JSON 校验未通过，准备把报错喂回模型自动修正：{e.error_count()} 处错误")
                # 把报错原因追加到 user_prompt，让模型针对性修复（Self-Correction）
                user_prompt += (
                    f"\n\n【上次输出校验失败，请修正以下字段错误后重新输出完整 JSON】\n{e}"
                )

        raise RuntimeError(f"行程生成失败（已重试 {max_retries} 次）：{last_error}")


if __name__ == "__main__":
    # 端到端测试：输入一个真实的 TripPlanRequest，看多 Agent 协作输出完整 TripPlan
    req = TripPlanRequest(
        city="北京",
        start_date="2026-12-20",
        end_date="2026-12-21",
        preferences="历史文化、地道美食",
        budget_level="medium",
        transportation="地铁+步行",
        accommodation="经济型",
    )

    planner = TripPlannerAgent()
    result = planner.plan(req)

    print("\n================ 最终 TripPlan 摘要 ================")
    print(f"城市：{result.city}（{result.start_date} ~ {result.end_date}）")
    print(f"整体建议：{result.overall_suggestions}")
    if result.budget:
        print(
            f"预估总预算：{result.budget.total} 元"
            f"（门票 {result.budget.total_attractions} + 酒店 {result.budget.total_hotels}"
            f" + 餐饮 {result.budget.total_meals} + 交通 {result.budget.total_transportation}）"
        )
    for day in result.days:
        attr_names = [a.name for a in day.attractions]
        meal_names = [f"{m.type}:{m.name}" for m in day.meals]
        hotel_name = day.hotel.name if day.hotel else "无"
        print(f"\n📅 {day.date}")
        print(f"  景点：{', '.join(attr_names)}")
        print(f"  餐饮：{', '.join(meal_names)}")
        print(f"  酒店：{hotel_name}")
        print(f"  交通：{day.transportation}")
        print(f"  备注：{day.note}")
