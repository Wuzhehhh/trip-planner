"""LLM 客户端封装：给所有 Agent 提供统一的「大脑调用入口」。

为什么要单独封装这一层，而不是在每个 Agent 里直接调用 OpenAI()？
1. 统一入口：后面 4 个 Agent 都要调大模型，收口到这里，以后加超时、打印耗时、
   统计 Token 或切换模型，只需要改这一个文件。
2. 隔离细节：Agent 只需要传「系统提示词 + 用户输入」，拿到「模型回复文本」即可，
   不需要关心底层 SDK 的消息格式长什么样。
"""

from openai import OpenAI

from app.tools.config import ToolConfig


class LLMClient:
    """封装 DeepSeek（OpenAI 兼容协议）的调用客户端。"""

    def __init__(self) -> None:
        api_key = ToolConfig.deepseek_api_key()
        if not api_key:
            raise ValueError("未配置 DEEPSEEK_API_KEY，请检查 backend/.env")

        self.client = OpenAI(
            api_key=api_key,
            base_url=ToolConfig.deepseek_base_url(),
        )
        self.model = ToolConfig.deepseek_model()

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        json_mode: bool = False,
    ) -> str:
        """向大模型发一次对话请求，返回模型回复的纯文本。

        参数：
            system_prompt: 系统提示词（给 AI 定人设和规则，如“你是专业旅行规划师”）
            user_prompt:   用户本次的具体任务/问题
            temperature:   随机性（0 越稳定严谨，1 越有创意；结构化输出建议 0.2~0.3）
            json_mode:     是否强制模型只输出合法的 JSON 字符串
                           （True 时需要在参数里加 response_format={"type": "json_object"}）
        """
        # 第 1 步：组装对话消息（大模型接口固定吃 role + content 结构）
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        # 第 2 步：准备请求参数；只有开启 json_mode 时才附加 response_format
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        # 第 3 步：字典解包传参，真正向 DeepSeek 发起 HTTP 请求
        response = self.client.chat.completions.create(**kwargs)

        # 第 4 步：从返回结果里取出第 1 条回复的文本内容（防止为 None）
        content = response.choices[0].message.content
        return content or ""


if __name__ == "__main__":
    # 手动自检：跑通「普通对话」和「JSON 模式」两个测试
    client = LLMClient()

    print("===== 测试 1：普通对话 =====")
    reply = client.chat(
        system_prompt="你是一个简洁的助手，只用一句话回答问题。",
        user_prompt="你好，用一句话介绍北京故宫。",
    )
    print(reply)

    print("\n===== 测试 2：JSON 模式 =====")
    json_reply = client.chat(
        system_prompt='你是一个数据助手，必须只输出 JSON，包含 city 和 highlights（数组）两个字段。',
        user_prompt="列出北京 2 个必去景点。",
        temperature=0.2,
        json_mode=True,
    )
    print(json_reply)
