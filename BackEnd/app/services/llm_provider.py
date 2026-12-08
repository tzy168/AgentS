"""
第 09 章｜23｜LLM Provider 抽象与模拟实现

【知识点：面向接口编程】
上层只依赖 LLMProvider 这个"能力约定"（有 name、有 chat 方法），
不依赖具体厂商 SDK。

后面接真实模型时，在这里新增：

    class DeepSeekProvider(LLMProvider): ...
    class QwenProvider(LLMProvider): ...

然后在 build_provider 里按模型名返回对应实现。
接口层、Service 层一行都不用改。
"""

from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """LLM 提供方抽象。"""

    name: str

    @abstractmethod
    async def chat(self, messages: list[dict[str, str]]) -> str:
        """给定消息列表，返回模型回答文本。"""
        raise NotImplementedError


class MockLLMProvider(LLMProvider):
    """模拟 Provider：不联网、不花钱，用来把链路跑通。"""

    def __init__(self, model: str) -> None:
        self.name = model

    async def chat(self, messages: list[dict[str, str]]) -> str:
        # 取最后一条消息模拟"回答"
        question = messages[-1]["content"] if messages else ""
        return f"（{self.name}）这是模拟回答：你问的是「{question}」。"


def build_provider(model: str) -> LLMProvider:
    """
    按模型名创建 Provider。

    【知识点】现在只有 Mock 一种实现，
    后面在这里加 if/elif 或注册表分发到不同厂商即可。
    注册表写法更好：{前缀: Provider 类}，避免 if 越堆越长。
    """
    return MockLLMProvider(model=model)
