# OpenAI-compatible Backend Lab

> 本页解决：不用真实 API key、不依赖 GPU，也能验证 OpenAI-compatible backend adapter 的转发、streaming、events 和 metrics 契约。
> 读完能做：启动一个本地 fake upstream，切换 `inference-service` 到 `openai-compatible` 模式，检查 non-stream、stream、request id、events、metrics 和证据文件。
> 关联代码：`scripts/fake_openai_compatible_backend.py`、`scripts/openai_compatible_smoke_test.sh`、`projects/inference-service/src/inference_service/engines.py`、`projects/inference-service/src/inference_service/config.py`。
> 验证命令：`PYTHON=.venv/bin/python make openai-compatible-smoke`。

这个 lab 的目的不是证明“项目已经能接任意生产模型”。它验证的是更基础、也更重要的一层：当 mock engine 被替换成 OpenAI-compatible upstream 时，学习项目原本依赖的证据链还在不在。

也就是说，你要确认：

- `/health` 能看出当前 backend 是 `openai-compatible`。
- `/v1/models` 仍然返回项目配置的模型。
- non-streaming chat completion 能透过 adapter 拿到 upstream 响应。
- streaming SSE 能透传 chunk 和 `[DONE]`。
- `x-request-id`、events、metrics 没有因为换 backend 而丢失。
- 所有输出都能落到 `.tmp/openai-compatible-smoke/` 里，后续可以复盘。

这件事看起来小，但它是后续 vLLM / SGLang 迁移的第一块地基。真实迁移前，先用一个可控 fake upstream 把契约固定下来，比直接拿真实模型调试更稳。真实模型会带来网络、鉴权、模型波动和 GPU 资源问题；这些问题应该在契约验证之后再处理。

## 本 Lab 会启动什么

命令会临时启动两个本地服务：

```text
fake OpenAI-compatible backend : http://localhost:18001
inference-service adapter mode : http://localhost:18000
```

fake backend 提供：

- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`
- streaming SSE 响应

`inference-service` 会用这些环境变量接入它：

```bash
INFERENCE_BACKEND=openai-compatible
OPENAI_COMPATIBLE_BASE_URL=http://localhost:18001/v1
OPENAI_COMPATIBLE_API_KEY=local-dev-key
OPENAI_COMPATIBLE_MODEL=Qwen/Qwen2.5-0.5B-Instruct
OPENAI_COMPATIBLE_TIMEOUT_SECONDS=10
```

这里的 `OPENAI_COMPATIBLE_API_KEY` 是本地假 key，只用于验证 header 和配置路径。不要把真实 key 写进仓库，也不要把 `.env` 提交到 GitHub。旧的 `AI_INFRA_BACKEND` 和 `MODEL` 仍然兼容，但新贡献优先使用上面这组 v0.2 变量。

## Step 1：运行 smoke

命令：

```bash
PYTHON=.venv/bin/python make openai-compatible-smoke
```

预期输出：

```text
[PASS] OC-00 fake backend health
[PASS] OC-01 inference health uses adapter
[PASS] OC-02 inference health has upstream config
[PASS] OC-03 inference model list
[PASS] OC-04 non-stream status
[PASS] OC-05 non-stream body from fake backend
[PASS] OC-06 request id header preserved
[PASS] OC-07 streaming body from fake backend
[PASS] OC-08 streaming done marker
[PASS] OC-09 metrics request counter
[PASS] OC-10 metrics token counter
[PASS] OC-11 non-stream event timeline
[PASS] OC-12 stream event timeline
OpenAI-compatible smoke evidence written to ./.tmp/openai-compatible-smoke
```

这个输出说明了什么：

- `OC-00` 到 `OC-03` 说明 fake upstream 和 adapter 配置都启动成功。
- `OC-04` 到 `OC-08` 说明 non-stream 和 stream 两条请求路径都能通过 adapter。
- `OC-09` 到 `OC-12` 说明可观测性没有丢：metrics 和 events 仍然能追到同一条请求。

如果这里只看到 `make: *** [openai-compatible-smoke] Error 1`，不要急着改代码。先看日志：

```bash
tail -n 80 /tmp/ai-infra-fake-openai-compatible.log
tail -n 80 /tmp/ai-infra-openai-compatible-inference.log
```

这两个日志分别回答“fake upstream 是否启动”和“inference-service 是否接上 upstream”。

## Step 2：检查 health

命令：

```bash
cat .tmp/openai-compatible-smoke/inference_health.json
```

示例输出：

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

这个输出说明了什么：

- `engine` 已经从默认 `mock` 切到了 `openai-compatible`。
- `upstream_base_url_configured` 说明 base URL 进入了配置层。
- `api_key_configured` 只说明 key 存在，不说明 key 一定有效。
- `gpu_available: false` 是正常的，因为这个 lab 不跑真实 GPU backend。

生产系统里，health 通常还会拆成 liveness 和 readiness：进程活着是一件事，upstream 模型可用、队列健康、配额正常是另一件事。本项目现在只做学习型配置检查。

## Step 3：检查 non-streaming 响应

命令：

```bash
cat .tmp/openai-compatible-smoke/non_stream_headers.txt
cat .tmp/openai-compatible-smoke/non_stream_response.json
```

示例 header：

```text
HTTP/1.1 200 OK
x-request-id: req_openai_adapter_1
content-type: application/json
```

示例 body：

```json
{
  "id": "chatcmpl-mock-001",
  "object": "chat.completion",
  "model": "Qwen/Qwen2.5-0.5B-Instruct",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "[fake-openai] adapter smoke"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 3,
    "completion_tokens": 7,
    "total_tokens": 10
  }
}
```

这个输出说明了什么：

- HTTP status 是 `200`，说明 adapter 没有把请求挡在本地。
- `x-request-id` 被保留下来，后面能用它查 events。
- 响应内容带有 `[fake-openai]` 前缀，说明结果来自 fake upstream，而不是 mock engine。
- `usage` 被保留，后续 metrics 和 eval report 才有 token 口径。

一个常见误解是：只要 body 像 OpenAI response，就说明 adapter 成功了。实际上还要同时看 header、events 和 metrics。否则可能只是本地 mock 返回了一个相似 JSON。

## Step 4：检查 streaming SSE

命令：

```bash
cat .tmp/openai-compatible-smoke/stream_response.sse
```

示例输出：

```text
data: {"object": "chat.completion.chunk", "choices": [{"delta": {"role": "assistant"}}]}

data: {"object": "chat.completion.chunk", "choices": [{"delta": {"content": "[fake-openai] adapter stream"}}]}

data: {"object": "chat.completion.chunk", "choices": [{"delta": {}, "finish_reason": "stop"}]}

data: [DONE]
```

这个输出说明了什么：

- streaming 不是一个普通 JSON 文件，而是一串 `data:` 事件。
- `[fake-openai] adapter stream` 证明 chunk 来自 upstream。
- `[DONE]` 是客户端判断流结束的关键标记。

生产系统里，streaming 最容易出问题的不是 happy path，而是首个 chunk 发出之后 upstream 中断。那时 HTTP status 已经发给客户端，不能再改成 `502`。更真实的实现需要在 SSE 里发 error event，同时记录 metrics、trace 和 partial output。

## Step 5：用 request id 查 events

命令：

```bash
cat .tmp/openai-compatible-smoke/non_stream_events.json
```

示例输出：

```json
{
  "timeline": {
    "request_id": "req_openai_adapter_1",
    "event_count": 3,
    "event_types": [
      "request_received",
      "engine_generate_start",
      "request_success"
    ],
    "requested_models": [
      "Qwen/Qwen2.5-0.5B-Instruct"
    ],
    "engines": [
      "openai-compatible"
    ],
    "terminal_event_type": "request_success"
  }
}
```

这个输出说明了什么：

- `request_id` 能把 header 和事件时间线连起来。
- `engine_generate_start` 说明请求进入了 engine adapter。
- `engines: ["openai-compatible"]` 说明这次不是 mock path。
- `terminal_event_type: request_success` 是本次请求的终态。

如果事件里没有 `engine_generate_start`，问题可能在 API 校验层或模型选择层。  
如果有 `engine_generate_start` 但终态是 `engine_error`，问题更可能在 upstream 连接、响应结构或超时上。

## Step 6：检查 metrics

命令：

```bash
cat .tmp/openai-compatible-smoke/inference_metrics.prom
```

示例输出：

```text
vllm_num_requests_total 2
vllm_num_requests_successful_total 2
vllm_num_requests_failed_total 0
vllm_prompt_tokens_total 6
vllm_completion_tokens_total 14
vllm_num_tokens_total 20
```

这个输出说明了什么：

- 两次请求都被计入 request counter：一次 non-stream，一次 stream。
- failed counter 是 `0`，说明 smoke 的 happy path 没有触发 adapter 错误。
- token counter 沿用了项目当前的 Prometheus 口径，为后续 vLLM metrics 对齐留了观察入口。

这里有一个工程取舍：当前项目用 vLLM 风格指标名，方便后续迁移和教学对照；但真实生产系统会更谨慎地设计 label、histogram、tenant 维度和 SLO 聚合，避免指标爆炸。

## 常见失败排查

| 现象 | 优先检查 | 常见原因 | 修复方式 |
| --- | --- | --- | --- |
| `OC-00 fake backend health` 失败 | `/tmp/ai-infra-fake-openai-compatible.log` | 18001 端口被占用，或虚拟环境缺依赖 | 换端口：`OPENAI_COMPATIBLE_SMOKE_BACKEND_PORT=18101 make openai-compatible-smoke` |
| `OC-01 inference health uses adapter` 失败 | `/tmp/ai-infra-openai-compatible-inference.log` | `INFERENCE_BACKEND` 没进入服务进程，或启动脚本覆盖配置 | 检查 `scripts/openai_compatible_smoke_test.sh` 里的 env 传递 |
| `OC-03 inference model list` 失败 | `.tmp/openai-compatible-smoke/inference_models.json` | `OPENAI_COMPATIBLE_MODEL` 和 fake backend 暴露模型不一致 | 保持 `OPENAI_COMPATIBLE_MODEL=Qwen/Qwen2.5-0.5B-Instruct` 或同步 fake backend |
| non-stream 返回非 200 | `non_stream_headers.txt`、`non_stream_response.json` | 请求 JSON、模型名、upstream 连接异常 | 用 request id 查 `non_stream_events.json`，确认是否是 `engine_error` |
| stream 没有 `[DONE]` | `stream_response.sse` | upstream stream 中断或 adapter 没完成结束事件 | 查 `stream_events.json` 和 inference log |
| metrics 没有 token counter | `inference_metrics.prom` | adapter 未解析 usage，或请求没成功 | 先确认 response body 里是否有 `usage` |
| 日志出现 `upstream_authentication_failed` | inference log、events timeline | key 无效、header 被代理清理、base URL 指到错误服务 | 先用 fake backend 验证路径，再检查真实 endpoint 的鉴权要求 |
| 日志出现 `upstream_timeout` | inference log、events timeline | upstream 没响应、模型冷启动、timeout 过短 | 临时调大 `OPENAI_COMPATIBLE_TIMEOUT_SECONDS`，再拆 connect/read timeout |

如果两个端口都被占用，可以同时改：

```bash
OPENAI_COMPATIBLE_SMOKE_INFERENCE_PORT=18100 \
OPENAI_COMPATIBLE_SMOKE_BACKEND_PORT=18101 \
PYTHON=.venv/bin/python make openai-compatible-smoke
```

## 学习型实现 vs 生产系统差距

这个 lab 故意用 fake upstream，因为它适合固定契约。但生产迁移还需要补这些能力：

| 主题 | 当前 lab | 生产系统需要 |
| --- | --- | --- |
| upstream | 本地 fake 服务 | vLLM / SGLang / 托管 endpoint / 多实例 pool |
| key | 本地假 key | secret manager、key rotation、per-tenant key |
| health | 配置存在性检查 | readiness、warmup、model loaded、queue health |
| timeout | smoke happy path | connect/read/write timeout、retry、circuit breaker |
| streaming | 最小 SSE 透传 | backpressure、client disconnect、partial error |
| metrics | 学习型 counter | latency histogram、tenant/model labels、SLO |
| trace | request events | OpenTelemetry span、GenAI semantic conventions 版本映射 |

所以完成这个 lab 后，不要把结论写成“项目已经生产可用”。更准确的结论是：

```text
OpenAI-compatible adapter 的本地契约已可复现验证；
默认 mock 路径仍保留；
后续可以把 fake upstream 替换成 vLLM/SGLang，并用同一套 events/metrics/evidence 口径比较差异。
```

## 推荐复盘问题

完成后请回答这几个问题：

1. 你如何证明本次响应来自 fake OpenAI-compatible upstream，而不是默认 mock engine？
2. `x-request-id` 在 header、events、证据文件之间起了什么作用？
3. 如果 non-stream 成功但 streaming 失败，你会先查哪三个文件？
4. 为什么真实 backend 不能成为默认 quickstart 路径？
5. 把 fake upstream 换成 vLLM 时，最先应该保留哪些接口和指标？

## 下一步

- 先读 [OpenAI-compatible Backend Adapter](/12-production-migration/09-openai-compatible-backend-adapter)，理解配置和实现边界。
- 再读 [vLLM Adapter 设计](/12-production-migration/05-vllm-adapter-design)，看真实 serving runtime 如何接入。
- 对照 [Prometheus Metrics 对照表](/12-production-migration/07-prometheus-metrics-map)，理解当前指标和 vLLM 指标的关系。
- 如果要练失败路径，进入 [失败案例 Playbook](/11-case-studies/06-failure-case-playbook)。
- 如果要把输出整理给别人看，进入 [OpenAI-compatible Smoke 输出证据](/13-output-gallery/08-openai-compatible-smoke-evidence)。
