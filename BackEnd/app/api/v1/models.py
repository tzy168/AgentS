from fastapi import APIRouter

router = APIRouter()

@router.get("/models")
def get_models():
    return ["deepseek-v4-pro",'deepseek-v4-flash','kimi-k3.1-pro']
