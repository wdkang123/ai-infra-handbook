#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterator
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

DEFAULT_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"

app = FastAPI(title="AI Infra fake OpenAI-compatible backend")


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = DEFAULT_MODEL
    messages: list[ChatMessage] = Field(default_factory=list)
    temperature: float = 0.0
    max_tokens: int = 128
    stream: bool = False


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "healthy",
        "backend": "fake-openai-compatible",
        "model": DEFAULT_MODEL,
    }


@app.get("/v1/models")
def list_models() -> dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {
                "id": DEFAULT_MODEL,
                "object": "model",
                "owned_by": "ai-infra-handbook",
            }
        ],
    }


@app.post("/v1/chat/completions", response_model=None)
def create_chat_completion(request: ChatCompletionRequest):
    if request.model != DEFAULT_MODEL:
        return error_response(404, "model_not_found", f"Model not found: {request.model}")
    content = build_completion_content(request.messages)
    if request.stream:
        return StreamingResponse(
            stream_completion(request.model, content),
            media_type="text/event-stream",
        )
    return JSONResponse(
        {
            "id": "chatcmpl-fake-openai-compatible",
            "object": "chat.completion",
            "model": request.model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": build_usage(request.messages, content),
        }
    )


def build_completion_content(messages: list[ChatMessage]) -> str:
    prompt = next((message.content for message in reversed(messages) if message.role == "user"), "")
    return f"[fake-openai] {prompt}"


def stream_completion(model: str, content: str) -> Iterator[str]:
    chunks = [
        {
            "id": "chatcmpl-fake-openai-compatible",
            "object": "chat.completion.chunk",
            "model": model,
            "choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}],
        },
        {
            "id": "chatcmpl-fake-openai-compatible",
            "object": "chat.completion.chunk",
            "model": model,
            "choices": [{"index": 0, "delta": {"content": content}, "finish_reason": None}],
        },
        {
            "id": "chatcmpl-fake-openai-compatible",
            "object": "chat.completion.chunk",
            "model": model,
            "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
        },
    ]
    for chunk in chunks:
        yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
    yield "data: [DONE]\n\n"


def build_usage(messages: list[ChatMessage], content: str) -> dict[str, int]:
    prompt_tokens = sum(estimate_token_count(message.content) + 1 for message in messages)
    completion_tokens = estimate_token_count(content)
    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
    }


def estimate_token_count(text: str) -> int:
    if not text:
        return 0
    return max(1, len(re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)))


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "message": message,
                "type": "invalid_request_error",
                "code": code,
            }
        },
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a local fake OpenAI-compatible backend for adapter labs.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18001)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    uvicorn.run(app, host=args.host, port=args.port, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
