import os
import json
from typing import Literal, cast

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL")
MODEL_NAME = os.getenv("MODEL_NAME")

if not API_KEY or not MODEL_NAME:
    raise RuntimeError("请检查 .env 中的 API Key 和模型名称")

# 将校验后的环境变量明确收窄为 str
MODEL_NAME = cast(str, MODEL_NAME)

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL or None
)

app = FastAPI(title="My First LLM Chatbot")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message]


@app.get("/")
def home():
    return {
        "message": "My First LLM Chatbot is running!"
    }


@app.post("/chat/stream")
def chat_stream(request: ChatRequest):

    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": "你是一个友好、专业的 AI 助手，请清晰地回答用户问题。",
        }
    ]

    for message in request.messages:
        if message.role == "user":
            messages.append({
                "role": "user",
                "content": message.content,
            })
        else:
            messages.append({
                "role": "assistant",
                "content": message.content,
            })

    def generate():

        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                stream=True,
            )

            for chunk in response:
                content = chunk.choices[0].delta.content

                if content:
                    yield (
                        "data: "
                        + json.dumps(
                            {"content": content},
                            ensure_ascii=False,
                        )
                        + "\n\n"
                    )

            yield "data: [DONE]\n\n"

        except Exception as e:
            error_data = json.dumps(
                {"error": str(e)},
                ensure_ascii=False,
            )
            yield f"data: {error_data}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
    )