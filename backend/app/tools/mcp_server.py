"""MCP Server：把高德工具注册成标准 MCP 工具，供 Agent 调用。

这是阶段 2 的最后一步：把 amap_tool.py 里的普通函数，
包装成 MCP 协议的标准工具（tool），让任何支持 MCP 的 Agent 能发现并调用。

用法（启动 server）：
    python -m app.tools.mcp_server
"""

from typing import Any

from mcp.server.fastmcp import FastMCP

from app.tools.amap_tool import search_attraction, get_weather

# 创建一个 MCP Server 实例，起名叫 "trip-planner"。
# FastMCP 是 mcp 1.x 提供的快速创建 Server 的类。
mcp = FastMCP("trip-planner")


def _to_json(obj: Any) -> str:
    """把 Pydantic 模型或列表转成 JSON 字符串。

    MCP 工具返回给 Agent 的必须是「文字」（JSON 字符串），
    因为大模型只能读文字，读不懂 Python 对象。
    """
    import json

    # 如果是列表，把每个元素转成字典；否则直接转。
    if isinstance(obj, list):
        # 列表推导式：把列表里的每个模型，都变成 dict（字典）
        data = [item.model_dump() for item in obj]
    else:
        data = obj.model_dump()

    # json.dumps 把 Python 字典/列表转成 JSON 字符串
    # ensure_ascii=False 让中文正常显示（不转成 \uXXXX）
    return json.dumps(data, ensure_ascii=False)


@mcp.tool()
def search_attractions(keyword: str, city: str) -> str:
    """搜索景点。参数 keyword 是关键词（如"故宫"），city 是城市（如"北京"）。"""
    # 调用 amap_tool 里的函数，拿到 Attraction 列表
    attractions = search_attraction(keyword, city)
    # 转成 JSON 字符串返回给 Agent
    return _to_json(attractions)


@mcp.tool()
def query_weather(city_code: str) -> str:
    """查询天气。参数 city_code 是高德城市编码（如北京="110000"）。"""
    weathers = get_weather(city_code)
    return _to_json(weathers)


if __name__ == "__main__":
    # 直接运行时，启动 MCP Server（用 stdio 方式，供 Agent 连接）
    mcp.run()
