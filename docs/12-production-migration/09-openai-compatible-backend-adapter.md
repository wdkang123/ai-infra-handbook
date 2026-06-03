# OpenAI-compatible Backend Adapter

> 本页解决：如何在保留默认 mock quickstart 的前提下，接入真实 OpenAI-compatible endpoint。
> 读完能做：用环境变量切换 backend，理解 health/config check、chat completion、streaming、events 和 metrics 的保留边界。
> 关联代码：`projects/inference-service/src/inference_service/engines.py`、`projects/inference-service/src/inference_service/config.py`、`projects/inference-service/scripts/serve.sh`、`scripts/openai_compatible_smoke_test.sh`。
> 验证命令：`PYTHON=.venv/bin/python make openai-compatible-smoke`。

默认 quickstart 仍然使用 mock engine。这样做不是偷懒，而是为了保证外部读者 clone 后不需要 GPU、不需要真实 key、不需要外部网络，也能跑通 request id、events、metrics、eval report、manifest 和 evidence packet。

真实 backend 是进阶路径。它的目标是让读者把同一套学习契约接到 vLLM、SGLang、LiteLLM proxy、OpenAI-compatible 本地服务或托管 endpoint，而不是重写 gateway、eval 和 evidence。

## 环境变量

最小切换方式：

```bash
INFERENCE_BACKEND=openai-compatible \
OPENAI_COMPATIBLE_BASE_URL=http://localhost:8001/v1 \
OPENAI_COMPATIBLE_API_KEY=local-dev-key \
OPENAI_COMPATIBLE_MODEL=Qwen/Qwen2.5-0.5B-Instruct \
OPENAI_COMPATIBLE_TIMEOUT_SECONDS=30 \
PYTHON=.venv/bin/python make inference-serve
```

变量含义：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `INFERENCE_BACKEND` | `mock` | `mock` 或 `openai-compatible`，v0.2 推荐入口 |
| `OPENAI_COMPATIBLE_BASE_URL` | 空 | 真实 backend 的 `/v1` base URL |
| `OPENAI_COMPATIBLE_API_KEY` | 空 | 可选，发送到 upstream 的 Bearer token |
| `OPENAI_COMPATIBLE_MODEL` | `Qwen/Qwen2.5-0.5B-Instruct` | 对外暴露和转发给 upstream 的模型名 |
| `OPENAI_COMPATIBLE_TIMEOUT_SECONDS` | `30` | adapter 请求 upstream 的超时时间 |

仍然兼容已有的 `INFERENCE_ENGINE__TYPE`、`INFERENCE_ENGINE__BASE_URL` 等配置，也保留旧的 `AI_INFRA_BACKEND` 和 `MODEL`。如果新旧变量同时存在，推荐的新变量优先。

## Health / config check

启动后先查：

```bash
curl -s http://localhost:8000/health
```

示例：

```json
{
  "status": "healthy",
  "engine": "openai-compatible",
  "model": "Qwen/Qwen2.5-0.5B-Instruct",
  "gpu_available": false,
  "upstream_base_url_configured": true,
  "api_key_configured": true
}
```

这个 health 只说明 adapter 配置完整、服务进程能启动。它不承诺 upstream 模型质量，也不代表生产就绪。生产系统会继续做模型列表校验、warmup、quota、timeout、circuit breaker 和独立 readiness probe。

## Non-streaming chat completion

```bash
curl -sD - -X POST http://localhost:8000/v1/chat/completions \
  -H 'X-Request-ID: req_real_backend_1' \
  -H 'Content-Type: application/json' \
  -d '{"model":"Qwen/Qwen2.5-0.5B-Instruct","messages":[{"role":"user","content":"hello from adapter"}]}'
```

adapter 会把请求转发到：

```text
{OPENAI_COMPATIBLE_BASE_URL}/chat/completions
```

并保留本项目自己的：

- `x-request-id`
- inference events
- inference metrics
- OpenAI-compatible response shape

如果 upstream 返回 `500`、连接失败或响应结构异常，inference-service 会把它映射成结构化 `502`，并在 events 里记录 `engine_error`。如果 upstream 返回 `401/403`，adapter 会记录为 `upstream_authentication_failed`；如果请求超时，会记录为 `upstream_timeout`。错误消息只保留错误类别和 HTTP 状态，不回显 API key。

## Streaming

如果 upstream 支持 SSE streaming，可以请求：

```bash
curl -sN -X POST http://localhost:8000/v1/chat/completions \
  -H 'X-Request-ID: req_real_backend_stream_1' \
  -H 'Content-Type: application/json' \
  -d '{"model":"Qwen/Qwen2.5-0.5B-Instruct","messages":[{"role":"user","content":"stream hello"}],"stream":true}'
```

当前 adapter 会读取 upstream 的 `data:` chunk，并转换为本项目统一的 `chat.completion.chunk`。如果 upstream 在首 chunk 后中断，HTTP status 已经无法改成 `502`，所以本项目会发送 SSE error event，再发送 `[DONE]`，同时 metrics 记录失败。

## 保留 mock 默认路径

不要把真实 backend 设成默认。默认 mock 的工程价值是：

- CI 稳定，不依赖外部服务。
- 新读者 15 分钟内能跑通。
- failure case 可以可控复现。
- eval、finetune、evidence packet 不会因为真实模型波动而不可比。

真实 backend 应该用于进阶 lab 和迁移验证。它进入主线之前，必须先补失败案例：连接失败、模型不存在、stream 中断、usage 缺失、timeout、rate limit。

## 当前实现的边界

| 能力 | 当前状态 | 生产系统差距 |
| --- | --- | --- |
| backend switch | `INFERENCE_BACKEND=mock|openai-compatible` | 多 backend pool、灰度和动态配置 |
| auth to upstream | Bearer token | key rotation、secret manager、per-tenant key |
| non-streaming | 已转发并映射 usage | 更完整错误 taxonomy 和 retry 策略 |
| streaming | 最小 SSE 透传 | backpressure、partial usage、client disconnect |
| events | 保留 request id 和 engine error | trace/span、upstream latency breakdown |
| metrics | 保留当前学习型 counters | Prometheus labels、histogram、SLO |
| timeout | `OPENAI_COMPATIBLE_TIMEOUT_SECONDS` | connect/read/write timeout、retry budget、circuit breaker |

## 验证路径

mock 路径必须永远先过：

```bash
PYTHON=.venv/bin/python make quickstart
PYTHON=.venv/bin/python make infra-check
```

adapter 单元测试：

```bash
PYTHON=.venv/bin/python make inference-test
```

不依赖真实 API key 的本地 adapter smoke：

```bash
PYTHON=.venv/bin/python make openai-compatible-smoke
```

这条命令会启动一个 fake OpenAI-compatible upstream，再把 `inference-service` 切到 adapter 模式，验证 health、model list、non-streaming、streaming、request id、events 和 metrics。输出证据会写到 `.tmp/openai-compatible-smoke/`。

手动真实 backend 验证：

```bash
INFERENCE_BACKEND=openai-compatible \
OPENAI_COMPATIBLE_BASE_URL=http://localhost:8001/v1 \
OPENAI_COMPATIBLE_API_KEY=local-dev-key \
OPENAI_COMPATIBLE_MODEL=Qwen/Qwen2.5-0.5B-Instruct \
OPENAI_COMPATIBLE_TIMEOUT_SECONDS=30 \
PYTHON=.venv/bin/python make inference-serve
```

如果跑完 `make openai-compatible-smoke` 后再执行 `make infra-evidence`，证据包会加入 `openai_compatible` section，并在 `Release Review Summary` 中保留默认路径的发版判断。OpenAI-compatible evidence 是进阶证据，不会让默认 Quickstart 变成必须依赖真实 key。

继续阅读：

- [One Request Journey](/00-overview/16-one-request-journey)
- [OpenAI-compatible Backend Lab](/07-hands-on-labs/07-openai-compatible-backend-lab)
- [OpenAI-compatible Smoke 输出证据](/13-output-gallery/08-openai-compatible-smoke-evidence)
- [vLLM Adapter 设计](/12-production-migration/05-vllm-adapter-design)
- [SGLang 迁移对比](/12-production-migration/08-sglang-migration-notes)
- [Prometheus Metrics 对照表](/12-production-migration/07-prometheus-metrics-map)
