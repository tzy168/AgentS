"""
第 09 章｜Health Router

【知识点：06｜第一个 Depends 示例】
health 接口本身不需要业务依赖，这里注入一个 source 用来说明最基础的用法：

    source: str = Depends(get_request_source)

FastAPI 先执行 get_request_source，把返回值赋给 source，然后才执行 health。
"""

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies.request import get_request_source

router = APIRouter()


@router.get("/health")
async def health(source: str = Depends(get_request_source)) -> dict[str, str]:
    return {
        "status": "ok",
        "service": "ai-agent-course",
        "version": "0.1.0",
        "source": source,
    }


@router.get("/error-demo")
async def error_demo():
    raise HTTPException(status_code=400, detail="这是一个错误示例")
