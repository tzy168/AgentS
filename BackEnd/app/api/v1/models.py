"""
第 08 章｜23｜Models Router —— 模型列表接口

【知识点：为什么要提供 /models 接口】
前端要渲染"模型下拉框"，如果模型列表写死在前端，
后端一换模型前端就不同步。

工程化做法：后端提供配置能力，前端动态渲染。
前端请求 GET /api/v1/models 拿到列表即可，后端改了 .env 前端自动跟着变。

【知识点：模型列表的唯一数据源】
这里和 ChatRequest 的模型校验都读 settings.supported_models，
保证"能选的模型"和"校验通过的模型"永远是同一份，不会对不上。
"""

from fastapi import APIRouter

from app.core.config import settings
from app.core.constants import MODEL_PROVIDER_PREFIXES
from app.schemas.model import ModelInfo, ModelListResponse

router = APIRouter()


def resolve_provider(model_name: str) -> str:
    """
    按模型名前缀推断厂商。

    【知识点】这只是一个临时实现：真实项目里厂商信息应该来自
    模型配置表或配置中心，而不是靠名字猜。
    放在这里是为了演示"Router 只做组装，不写业务规则"。
    """
    for prefix, provider in MODEL_PROVIDER_PREFIXES.items():
        if model_name.startswith(prefix):
            return provider

    return "unknown"


# 【知识点】Router 只做三件事：接收请求 -> 调用 Service/读取配置 -> 返回响应
@router.get("/models", response_model=ModelListResponse)
def get_models() -> ModelListResponse:
    return ModelListResponse(
        models=[
            ModelInfo(
                name=name,
                provider=resolve_provider(name),
                support_stream=True,
            )
            for name in settings.supported_models
        ]
    )
