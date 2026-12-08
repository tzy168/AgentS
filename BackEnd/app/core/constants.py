"""
第 08 章｜core/constants.py —— 项目常量

【知识点：为什么要抽常量】
如果项目里到处写字符串：

    tags=["Health"]
    tags=["Chat"]

以后想改分组名，就得全局搜索替换，很容易漏。

抽成常量（枚举）以后：

    tags=[ApiTag.HEALTH]

好处：
1. 统一：同一个分组只有一个名字，不会出现 "chat" / "Chat" / "CHAT" 三种写法
2. 可维护：改名只改一处
3. 有提示：IDE 能自动补全，拼错会直接报错，而不是悄悄注册成一个新分组

【知识点：core 目录放什么】
core 放项目的"基础设施"，与具体业务无关：
配置（config）、常量（constants），后面还会加日志、异常、安全等。
"""

from enum import Enum


class ApiTag(str, Enum):
    """
    Swagger 文档里的接口分组名。

    继承 str 的原因：枚举成员本身就是一个字符串，
    FastAPI 注册 tags 时可以直接用，序列化成 JSON 时也是普通字符串。

    课后任务二：新增 Agent 模块时，在这里加一行 AGENTS 即可，
    然后在 app/api/v1/api.py 里注册。
    """

    HEALTH = "Health"
    CHAT = "Chat"
    CONVERSATIONS = "Conversations"
    MODELS = "Models"
    RAG = "RAG"
    AGENTS = "Agents"
    DEMO = "Demo"


# 模型名 -> 厂商 的前缀映射。
# 【知识点】这也是"抽常量"：不要在业务代码里写 if/elif 硬编码判断厂商，
# 而是集中放在一处。后面接入真实模型时，这里可以换成数据库或配置中心。
MODEL_PROVIDER_PREFIXES: dict[str, str] = {
    "deepseek": "deepseek",
    "qwen": "qwen",
    "gpt": "openai",
    "kimi": "kimi",
}
