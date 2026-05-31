from __future__ import annotations

from fastapi.testclient import TestClient

from scripts.fake_openai_compatible_backend import app


def test_fake_backend_lists_models() -> None:
    client = TestClient(app)

    response = client.get("/v1/models")

    assert response.status_code == 200
    assert response.json()["data"][0]["id"] == "Qwen/Qwen2.5-0.5B-Instruct"


def test_fake_backend_returns_openai_compatible_completion() -> None:
    client = TestClient(app)

    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "Qwen/Qwen2.5-0.5B-Instruct",
            "messages": [{"role": "user", "content": "adapter lab"}],
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["object"] == "chat.completion"
    assert payload["choices"][0]["message"]["content"] == "[fake-openai] adapter lab"
    assert payload["usage"]["total_tokens"] > 0


def test_fake_backend_streams_sse_chunks() -> None:
    client = TestClient(app)

    with client.stream(
        "POST",
        "/v1/chat/completions",
        json={
            "model": "Qwen/Qwen2.5-0.5B-Instruct",
            "messages": [{"role": "user", "content": "stream adapter"}],
            "stream": True,
        },
    ) as response:
        body = response.read().decode()

    assert response.status_code == 200
    assert "data:" in body
    assert "chat.completion.chunk" in body
    assert "stream adapter" in body
    assert "data: [DONE]" in body


def test_fake_backend_rejects_unknown_model() -> None:
    client = TestClient(app)

    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "unknown-model",
            "messages": [{"role": "user", "content": "hello"}],
        },
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "model_not_found"
