"""
第 09 章｜23｜LLM Provider 依赖

【知识点：为什么 Provider 要用依赖注入】
支持多模型以后，接口不应该关心"具体是哪个厂商、怎么初始化 SDK"。
接口只声明："我需要一个能 chat 的 Provider"。

至于是 DeepSeek、Qwen 还是 Mock，由依赖函数根据配置决定。
这样：
1. 换模型 / 加厂商，只改依赖层
2. 测试时可以直接替换成假的 Provider，不花钱、不联网
3. 接口层代码长期保持干净
"""

from app.core.config import settings
from app.services.llm_provider import LLMProvider, build_provider


async def get_llm_provider() -> LLMProvider:
    """
    提供 LLM Provider 实例。

    【知识点】依赖不一定是"全局单例"，也可以是"每个请求一个"。
    这里按请求创建，正好符合"不同请求可能选不同模型"的需求。
    如果后期要复用连接，可以在本函数内部做缓存，接口层依然不用改。
    """
    return build_provider(settings.default_model)
