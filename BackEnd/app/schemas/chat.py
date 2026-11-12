from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    # ... 表示必填字段
    message: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    model: str = Field(default="deepseek-chat", description="模型名称")
    temperature: float = Field(default=0.7, ge=0, le=2, description="温度")
    stream: bool = Field(default=False, description="是否流式输出")

    # 数据校验 放在 pydantic
    # 和
    # 业务校验 放在 services
    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        supported_models = ["deepseek-chat", "qwen-plus", "gpt-4o-mini"]

        if value not in supported_models:
            raise ValueError(f"不支持的模型：{value}")

        return value


class ChatResponse(BaseModel):
    answer: str = Field(..., description="AI 回答")
    model: str = Field(..., description="模型名称")