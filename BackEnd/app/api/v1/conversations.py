from fastapi import APIRouter

router = APIRouter()

@router.get("/conversations/{conversation_id}")
def get_conversations(conversation_id: str):
    return {
        "conversation_id": conversation_id,
        "messages": [
          {
            "role": "user",
            "content": "你好"
          },
          {
            "role": "assistant",
            "content": "你好，我是助手，有什么我可以帮助你的吗？"
          }
        ]
    }
