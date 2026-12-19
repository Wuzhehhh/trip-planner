"""三个干活的 Worker Agent（工作者层）。

设计思想（Orchestrator-Workers 多 Agent 架构）：
- 每个 Worker 只负责「一件事」，并且对外承诺统一的返回类型（阶段 1 的 Pydantic 模型）：
  1. AttractionAgent -> List[Attraction]（LLM 拆关键词 + 高德真实搜索）
  2. WeatherAgent    -> List[WeatherInfo]（城市转编码 + 高德真实天气）
  3. HotelAgent      -> List[Hotel]（LLM JSON Mode 生成 + Pydantic 校验）
- 好处（面试高频考点）：高内聚、低耦合。
  比如以后想把 HotelAgent 从“LLM 推荐”升级成“高德/携程真实接口”，
  只需要改 HotelAgent 这一个类，总管（Orchestrator）一行代码都不用动。
"""

import json
from typing import List

from app.agents.llm_client import LLMClient
from app.models.schemas import Attraction, Hotel, WeatherInfo
from app.tools.amap_tool import get_weather, search_attraction

# 高频城市 -> 高德 6 位城市编码（adcode）。
# 工程习惯「规则优先 + LLM 兜底」：常见城市直接查字典（0 延迟、0 Token 费用），
# 字典里没有的小众城市再问大模型，既省钱又快。
CITY_ADCODE_MAP = {
    "北京": "110000",
    "上海": "310000",
    "广州": "440100",
    "深圳": "440300",
    "杭州": "330100",
    "成都": "510100",
    "西安": "610100",
    "南京": "320100",
    "武汉": "420100",
    "重庆": "500000",
    "长沙": "430100",
    "厦门": "350200",
    "青岛": "370200",
    "苏州": "320500",
    "三亚": "460200",
    "大理": "532900",
    "丽江": "530700",
}


class AttractionAgent:
    """景点搜索专员：LLM 负责把「模糊偏好」变成「精准关键词」，高德工具负责查真实景点。"""

    def __init__(self, llm: LLMClient) -> None:
        # 依赖注入：外部把建好的 LLMClient 传进来，所有 Agent 共用一个客户端，避免重复创建
        self.llm = llm

    def _plan_keywords(self, city: str, preferences: str) -> List[str]:
        """用大模型把用户的自然语言偏好，拆成 2~3 个适合高德搜索的短关键词。"""
        system_prompt = (
            "你是旅游景点检索专家。请根据目的地城市和用户偏好，"
            "生成 3 个最适合在高德地图里搜索的简短景点关键词（如具体景区名或景点类型）。"
            '必须严格输出 JSON，格式为：{"keywords": ["关键词1", "关键词2", "关键词3"]}'
        )
        user_prompt = f"城市：{city}；用户偏好：{preferences or '经典必去景点'}"

        raw = self.llm.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
            json_mode=True,
        )
        try:
            data = json.loads(raw)
            keywords = data.get("keywords", [])
            if isinstance(keywords, list) and keywords:
                return [str(k).strip() for k in keywords[:3] if str(k).strip()]
        except json.JSONDecodeError:
            pass
        # 兜底：哪怕 JSON 解析异常，也保证至少能搜一次
        return ["景点"]

    def run(self, city: str, preferences: str = "") -> List[Attraction]:
        """执行景点检索：拆关键词 -> 调高德 API -> 按景点名去重。"""
        keywords = self._plan_keywords(city, preferences)
        print(f"  [景点专员] 生成搜索关键词：{keywords}")

        seen_names = set()
        results: List[Attraction] = []

        for kw in keywords:
            try:
                found = search_attraction(keyword=kw, city=city)
            except Exception as e:
                # 单个关键词请求失败不拖垮整体，打印日志后继续下一个
                print(f"  [景点专员] 搜索 '{kw}' 失败：{e}")
                continue

            for attr in found:
                if attr.name not in seen_names:
                    seen_names.add(attr.name)
                    results.append(attr)

        return results


class WeatherAgent:
    """天气查询专员：把中文城市名转成高德城市编码，再查实时天气。"""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def _resolve_city_code(self, city: str) -> str:
        """优先查本地映射表，查不到再用 LLM 兜底推断 6 位高德城市编码。"""
        clean_city = city.replace("市", "").strip()
        if clean_city in CITY_ADCODE_MAP:
            return CITY_ADCODE_MAP[clean_city]

        system_prompt = (
            "你是中国行政区划编码助手。请给出指定城市的高德 6 位行政区划代码（adcode）。"
            '必须严格输出 JSON，格式为：{"adcode": "110000"}'
        )
        raw = self.llm.chat(
            system_prompt=system_prompt,
            user_prompt=f"城市：{city}",
            temperature=0.0,
            json_mode=True,
        )
        try:
            return str(json.loads(raw).get("adcode", "")).strip()
        except json.JSONDecodeError:
            return ""

    def run(self, city: str) -> List[WeatherInfo]:
        """执行天气查询。"""
        adcode = self._resolve_city_code(city)
        print(f"  [天气专员] {city} -> 高德编码 {adcode}")
        if not adcode:
            return []

        try:
            return get_weather(adcode)
        except Exception as e:
            print(f"  [天气专员] 查询天气失败：{e}")
            return []


class HotelAgent:
    """酒店推荐专员：当前用 LLM（JSON Mode）生成候选酒店，并用 Pydantic Hotel 模型校验。"""

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(
        self,
        city: str,
        accommodation: str = "经济型",
        budget_level: str = "medium",
    ) -> List[Hotel]:
        """根据城市、住宿偏好和预算水平推荐 2~3 家候选酒店。"""
        system_prompt = (
            "你是酒店推荐专家。请根据目的地、住宿偏好和预算水平，推荐 3 家代表性酒店。\n"
            "必须严格输出 JSON，格式为：\n"
            '{"hotels": [{"name": "酒店名", "address": "大致区域/地址", '
            '"price_range": "300-450元/晚", "rating": "4.6", '
            '"distance": "距核心景区约2公里", "type": "舒适型", "estimated_cost": 380}]}\n'
            "注意：estimated_cost 必须是整数（元/晚）。"
        )
        user_prompt = f"城市：{city}；住宿类型：{accommodation}；预算水平：{budget_level}"

        raw = self.llm.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
            json_mode=True,
        )
        try:
            data = json.loads(raw)
            raw_hotels = data.get("hotels", [])
            # 用 Pydantic 的 Hotel(**item) 逐条校验，确保字段类型合法
            return [Hotel(**item) for item in raw_hotels]
        except Exception as e:
            print(f"  [酒店专员] 解析酒店结果失败：{e}")
            return []


if __name__ == "__main__":
    # 独立验收三个 Worker Agent，确保每个专员都能单独交出合格的数据
    llm = LLMClient()

    print("===== 1. 测试景点专员（AttractionAgent） =====")
    attractions = AttractionAgent(llm).run("北京", "历史文化")
    print(f"共找到 {len(attractions)} 个去重景点，前 3 个：")
    for a in attractions[:3]:
        print(f"  - {a.name} | {a.address} | ({a.location.longitude}, {a.location.latitude})")

    print("\n===== 2. 测试天气专员（WeatherAgent） =====")
    weathers = WeatherAgent(llm).run("北京")
    for w in weathers:
        print(f"  - {w.date} | {w.weather} | {w.temperature}°C | {w.wind}")

    print("\n===== 3. 测试酒店专员（HotelAgent） =====")
    hotels = HotelAgent(llm).run("北京", accommodation="经济型", budget_level="medium")
    for h in hotels:
        print(f"  - {h.name} | {h.price_range} | 约 {h.estimated_cost} 元/晚 | {h.address}")
