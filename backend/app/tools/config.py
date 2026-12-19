"""工具配置：从 .env 读取各平台 API Key。

这是纯工具类，负责把敏感信息从环境变量里读出来，
避免把 Key 硬编码进业务代码里。
"""

import os

from dotenv import load_dotenv

# 加载 backend/.env（如果存在）。框架约定：由调用方决定是否加载。
load_dotenv()


class ToolConfig:
    """集中管理所有外部 API 的 Key。"""

    @staticmethod
    def amap_key() -> str:
        """高德地图 Web 服务 Key。"""
        return os.getenv("AMAP_KEY", "")

    @staticmethod
    def unsplash_access_key() -> str:
        """Unsplash Access Key。"""
        return os.getenv("UNSPLASH_ACCESS_KEY", "")

    @staticmethod
    def deepseek_api_key() -> str:
        """DeepSeek API Key。"""
        return os.getenv("DEEPSEEK_API_KEY", "")

    @staticmethod
    def deepseek_base_url() -> str:
        """DeepSeek API 基础地址（兼容 OpenAI SDK）。"""
        return os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

    @staticmethod
    def deepseek_model() -> str:
        """DeepSeek 默认模型名。"""
        return os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    @staticmethod
    def check_keys() -> dict:
        """检查各 Key 是否已配置，返回状态字典（方便调试）。"""
        return {
            "amap": bool(ToolConfig.amap_key()),
            "unsplash": bool(ToolConfig.unsplash_access_key()),
            "deepseek": bool(ToolConfig.deepseek_api_key()),
        }
