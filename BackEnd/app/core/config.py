"""
第 08 章｜core/config.py —— 配置中心

【知识点：为什么不把配置写死在代码里】
Demo 写法：

    model = "deepseek-chat"          # 写死

企业项目的配置会随环境变化（本地 / 测试 / 生产），
写死以后换环境就要改代码，改代码就有改错的风险。

正确做法：
1. 配置写进 .env（不提交 Git）
2. 用 pydantic-settings 读取成 Settings 对象
3. 业务代码只 import settings，永远不直接读环境变量

【知识点：BaseSettings 的读取顺序】
环境变量 > .env 文件 > 代码里的默认值。
所以同名配置，环境变量优先级最高。

【知识点：list[str] 类型怎么从 .env 读】
需要写成 JSON 数组格式，例如：
    SUPPORTED_MODELS=["deepseek-chat","qwen-plus","gpt-4o-mini"]
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """项目配置类。字段名对应环境变量名（不区分大小写）。"""

    # env_file：指定从项目根目录的 .env 读取配置
    # extra="ignore"：.env 里多余的变量不报错，避免和别的工具冲突
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # ---------- 应用信息 ----------
    app_name: str = "AgentS API"
    app_version: str = "0.1.0"
    description: str = "Python + FastAPI + LLM + Agent 开发实战"

    # ---------- API 前缀 ----------
    # api_prefix：API 的大前缀（保留给以后做网关/多服务拼接）
    api_prefix: str = "/api"
    # api_v1_prefix：v1 版本的完整前缀。
    # 【知识点】API 版本管理：把版本写进前缀（/api/v1），
    # 以后加 v2 只需要多注册一个 api_v2_router，main.py 不用改。
    api_v1_prefix: str = "/api/v1"

    # ---------- 跨域 ----------
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ---------- 鉴权 ----------
    # 第 09 章：调用方 API Key。
    # 【知识点】现在放在 .env 里只是"基础版"，
    # 真实项目里 API Key 存数据库，支持多租户、过期时间、限流、吊销。
    api_key: str = "dev-api-key"

    # ---------- 模型 ----------
    # default_model：默认模型。改了它不用改代码，只改 .env。
    default_model: str = "deepseek-chat"
    # supported_models：允许前端传入的模型白名单。
    # 【知识点】接口校验、/models 接口都从这里读，
    # 避免"校验用一个列表、展示用另一个列表"这种对不上的坑。
    supported_models: list[str] = ["deepseek-chat", "qwen-plus", "gpt-4o-mini"]


# 【知识点：为什么要缓存】
# 每次调用 Settings() 都会重新解析一次 .env，而配置在整个进程生命周期里不会变。
# lru_cache 让 get_settings() 只真正执行一次，之后直接返回同一个对象。
@lru_cache
def get_settings() -> Settings:
    return Settings()


# 全局唯一的 settings 实例，其他模块直接 from app.core.config import settings 使用。
# 注意：get_settings() 有缓存，所以这里拿到的和别处拿到的是同一个对象。
settings = get_settings()
