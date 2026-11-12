import time
from datetime import datetime

from openai import OpenAI, RateLimitError

from config import KIMI_API_BASE, KIMI_API_KEY

MODEL = "kimi-k3.1-pro"


def getTime():
    """
    获取当前时间
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


tools = [
    {
        "type": "function",
        "function": {
            "name": "getTime",
            "description": "获取当前时间",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

available_functions = {"getTime": getTime}

client = OpenAI(
    api_key=KIMI_API_KEY,
    base_url=KIMI_API_BASE,
)

system_prompt = {
    "role": "system",
    "content": "你是一个专业的助手，你的任务是回答用户的问题。",
}


def request_completion(messages, retries=3):
    """请求模型，遇到 429 限流时等待后重试"""
    for attempt in range(retries):
        try:
            return client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=tools,
            )
        except RateLimitError:
            if attempt == retries - 1:
                raise
            print("触发限流（账户限制 3 次/分钟），等待 20 秒后重试……")
            time.sleep(20)


def main():
    history = [system_prompt]
    turn = 0
    while True:
        user = input("用户： ").strip()
        if not user:
            break
        history.append({"role": "user", "content": user})

        message = request_completion(history).choices[0].message
        if message.tool_calls:
            history.append(message.model_dump(exclude_none=True))
            for tool_call in message.tool_calls:
                function = available_functions.get(tool_call.function.name)
                result = (
                    function() if function else f"未知工具：{tool_call.function.name}"
                )
                history.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(result),
                    }
                )
            message = request_completion(history).choices[0].message

        print(f"助手：{message.content}")
        history.append({"role": "assistant", "content": message.content})
        turn += 1

    print(f"对话轮数：{turn}")


if __name__ == "__main__":
    main()
