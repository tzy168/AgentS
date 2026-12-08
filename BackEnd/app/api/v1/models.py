"""
第 09 章｜28｜Models Router —— 仅管理员可访问

【知识点：依赖返回值 vs 只校验不返回】
- 只想校验：写在 Router 级 dependencies，接口拿不到返回值
- 想使用返回值：写在函数参数里，例如这里的 current_user

模型列表属于"运营/管理"信息，这里要求管理员。
接口里不写任何角色判断，只声明"我需要管理员"。
"""

from fastapi import APIRouter, Depends

from app.core.config import settings
from app.core.constants import MODEL_PROVIDER_PREFIXES
from app.dependencies.auth import require_admin
from app.schemas.model import ModelInfo, ModelListResponse
from app.schemas.user import CurrentUser

router = APIRouter()


def resolve_provider(model_name: str) -> str:
    """
    按模型名前缀推断厂商。

    【知识点】这只是一个临时实现：真实项目里厂商信息应该来自
    模型配置表或配置中心，而不是靠名字猜。
    """
    for prefix, provider in MODEL_PROVIDER_PREFIXES.items():
        if model_name.startswith(prefix):
            return provider

    return "unknown"


@router.get("/models", response_model=ModelListResponse)
def get_models(
    current_user: CurrentUser = Depends(require_admin),
) -> ModelListResponse:
    # 【知识点】current_user 这里只是"拿到返回值"的演示，
    # 真实项目可用于记录"谁查看了模型配置"的审计日志。
    _ = current_user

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
