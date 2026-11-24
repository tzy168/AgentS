from fastapi import APIRouter

from app.schemas.model import ModelInfo, ModelListResponse

router = APIRouter()


@router.get("/models")
def get_models() -> ModelListResponse:
    return ModelListResponse(
        models=[
            ModelInfo(name="deepseek-v4-pro", provider="deepseek", support_stream=True),
            ModelInfo(
                name="deepseek-v4-flash", provider="deepseek", support_stream=True
            ),
            ModelInfo(name="kimi-k3.1-pro", provider="kimi", support_stream=True),
        ]
    )
