"""高德地图工具：把高德的 HTTP 接口封装成可供 Agent 调用的函数。

这个文件里每个函数都是一次「发请求 → 解析 JSON → 转成我们的模型」的过程。
后续会被注册成 MCP 工具，让 Agent 能查真实的地点数据。
"""

from typing import List, Optional

import httpx

from app.models.schemas import Attraction, Location, WeatherInfo
from app.tools.config import ToolConfig

# 高德地点搜索接口的固定网址（这是个常量，不会变）
AMAP_PLACE_URL = "https://restapi.amap.com/v3/place/text"

# 高德天气查询接口的固定网址
AMAP_WEATHER_URL = "https://restapi.amap.com/v3/weather/weatherInfo"


def _poi_to_attraction(poi: dict) -> Attraction:
    """把高德返回的一个 POI 字典，转成我们的 Attraction 模型。

    参数 poi 是高德返回的一个景点，长得像这样：
    {
        "name": "故宫博物院",
        "location": "116.397029,39.917839",   # 经度,纬度 合在一起
        "address": "景山前街4号",
    }
    """
    # 第 1 步：拆坐标。
    # poi["location"] 是字符串 "116.397029,39.917839"
    # .split(",") 按逗号切开，得到 ["116.397029", "39.917839"]
    # 然后用「元组解包」：第 1 个给 lon_str（经度），第 2 个给 lat_str（纬度）
    lon_str, lat_str = poi["location"].split(",")
    lon_str = lon_str.strip()
    lat_str = lat_str.strip()

    # 第 2 步：把字符串转成数字（float），填进 Location 模型。
    # float(lon_str) 把 "116.397029" 变成真正的数字 116.397029
    location = Location(
        longitude=float(lon_str),
        latitude=float(lat_str),
    )

    # 第 3 步：构造 Attraction 模型并返回。
    # name / address 直接取 poi 里的值；location 用上面算好的。
    # visit_duration 高德不给，先用默认的 120 分钟（占位，后面再优化）。
    return Attraction(
        name=poi["name"],
        address=poi.get("address", ""),
        location=location,
        visit_duration=120,
    )


def search_attraction(keyword: str, city: str) -> List[Attraction]:
    """按关键词搜索景点，返回 Attraction 列表。

    参数：
        keyword: 搜索关键词，如 "故宫"
        city:    城市，如 "北京"

    返回：
        一个列表，里面是查到的景点（Attraction 对象）。
    """
    # 第 1 步：发 HTTP 请求给高德。
    # params 是「网址 ? 后面附加的参数」，高德靠这些参数知道你要查什么。
    resp = httpx.get(
        AMAP_PLACE_URL,
        params={
            "keywords": keyword,
            "city": city,
            "key": ToolConfig.amap_key(),   # 从 .env 读出来的 Key
            "offset": 5,                    # 最多返回 5 条
        },
        timeout=10.0,                       # 最多等 10 秒，防止卡死
    )
    resp.raise_for_status()                 # 如果请求失败（网络错误等），直接抛异常

    # 第 2 步：把返回的 JSON 转成 Python 字典。
    data = resp.json()

    # 第 3 步：从字典里取出景点列表。
    # 高德把结果放在 "pois" 这个键下面，用 data["pois"] 取出来。
    pois = data.get("pois", [])   # 如果没有 "pois"，就用空列表 []

    # 第 4 步：把每一个 POI 转成 Attraction 模型，收集进一个列表。
    # 这是「列表推导式」：遍历 pois，对每个 poi 调用 _poi_to_attraction。
    attractions = [_poi_to_attraction(poi) for poi in pois]

    # 第 5 步：把结果返回出去。
    return attractions


def get_weather(city_code: str) -> List[WeatherInfo]:
    """按城市编码查询天气，返回 WeatherInfo 列表。

    参数：
        city_code: 高德城市编码，如北京 = "110000"

    返回：
        一个列表，里面是天气信息（WeatherInfo 对象）。
    """
    # 第 1 步：发 HTTP 请求给高德天气接口。
    resp = httpx.get(
        AMAP_WEATHER_URL,
        params={
            "city": city_code,
            "key": ToolConfig.amap_key(),
        },
        timeout=10.0,
    )
    resp.raise_for_status()

    # 第 2 步：把返回的 JSON 转成字典，取出天气列表。
    # 天气数据放在 "lives" 键下面（和地点搜索的 "pois" 不同）。
    data = resp.json()
    lives = data.get("lives", [])

    # 第 3 步：遍历每个天气记录，转成 WeatherInfo 模型。
    result = []
    for live in lives:
        info = WeatherInfo(
            date=live.get("reporttime", ""),        # 日期：报告时间
            temperature=int(live["temperature"]),   # 温度："8" 字符串 → 整数 8
            weather=live.get("weather", ""),        # 天气状况："晴"
            wind=f"{live.get('winddirection', '')}{live.get('windpower', '')}",  # 风向+风力拼一起
            humidity=live.get("humidity", ""),      # 湿度："20"
        )
        result.append(info)   # 把转好的天气信息加进列表

    return result


if __name__ == "__main__":
    # 直接运行本文件时，执行下面这段（用于手动测试）。

    # 测试 1：查景点
    print("===== 景点搜索 =====")
    results = search_attraction("故宫", "北京")
    for attr in results:
        print(f"{attr.name} | {attr.address} | 经度{attr.location.longitude}, 纬度{attr.location.latitude}")

    # 测试 2：查天气
    print("\n===== 天气查询 =====")
    weathers = get_weather("110000")   # 110000 是北京的城市编码
    for w in weathers:
        print(f"{w.date} | {w.weather} | {w.temperature}°C | {w.wind} | 湿度{w.humidity}%")
