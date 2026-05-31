# OpenAI-compatible Smoke 输出证据

> 本页解决：`make openai-compatible-smoke` 跑完以后，`.tmp/openai-compatible-smoke/` 里的文件应该怎么看。
> 读完能做：用 health、headers、response body、SSE、events 和 metrics 证明 adapter 契约仍然成立。
> 关联代码：`scripts/openai_compatible_smoke_test.sh`、`scripts/fake_openai_compatible_backend.py`、`projects/inference-service/src/inference_service/engines.py`。
> 验证命令：`PYTHON=.venv/bin/python make openai-compatible-smoke`。

这一页不是另一个 lab。  
Lab 负责带你跑命令；这一页负责回答跑完之后的工程问题：

> 我如何证明这次请求真的经过了 OpenAI-compatible adapter，而不是默认 mock engine？

答案不能只靠一句“命令通过了”。你需要把至少四类证据串起来：

- health 说明服务启动在 adapter 模式。
- response body 说明结果来自 fake upstream。
- `x-request-id` 说明这条请求可以被追踪。
- events 和 metrics 说明观测链路没有因为换 backend 而断。

## 先生成证据

命令：

```bash
PYTHON=.venv/bin/python make openai-compatible-smoke
```

成功后会生成：

```text
.tmp/openai-compatible-smoke/
  fake_backend_health.json
  inference_health.json
  inference_models.json
  non_stream_headers.txt
  non_stream_response.json
  stream_response.sse
  inference_metrics.prom
  non_stream_events.json
  stream_events.json
```

这些文件只应该当作本地运行证据，不应该直接提交到 Git。公开分享时可以摘录字段，但要保留上下文解释。

## 一眼判断是否跑对

最短检查：

```bash
cat .tmp/openai-compatible-smoke/inference_health.json
cat .tmp/openai-compatible-smoke/non_stream_response.json
cat .tmp/openai-compatible-smoke/non_stream_events.json
cat .tmp/openai-compatible-smoke/inference_metrics.prom
```

你要看到这四个信号：

| 信号 | 应该出现 | 说明 |
| --- | --- | --- |
| health | `"engine":"openai-compatible"` | inference-service 已切到 adapter |
| body | `"[fake-openai] adapter smoke"` | 响应来自 fake upstream |
| events | `"engines":["openai-compatible"]` | request timeline 记录了 adapter |
| metrics | `vllm_num_requests_total 2` | non-stream 和 stream 都被计数 |

如果四个信号缺任何一个，都不要把结论写成“adapter 跑通”。更准确的说法是：某个证据面还没有闭合，需要继续定位。

## Health 证据

文件：

```bash
cat .tmp/openai-compatible-smoke/inference_health.json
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

这能证明：

- 服务进程启动成功。
- public env 已经把 backend 切到 `openai-compatible`。
- upstream base URL 和 key 已经进入配置。

这不能证明：

- upstream 模型质量可用。
- key 在真实服务上有效。
- 生产 readiness 已经满足。

这里的关键工程判断是：health 只能证明“配置和进程状态”，不能证明“业务质量”。真实生产会把 liveness、readiness、model loaded、queue health 和 quota 检查拆开。

## Non-streaming 响应证据

文件：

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
  "object": "chat.completion",
  "model": "Qwen/Qwen2.5-0.5B-Instruct",
  "choices": [
    {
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

读这个输出时，不要只看 `content`。更完整的判断是：

| 字段 | 工程含义 |
| --- | --- |
| `HTTP/1.1 200 OK` | adapter happy path 成功 |
| `x-request-id` | 后续能查 timeline |
| `[fake-openai]` | 响应来自 fake upstream，而不是 mock engine |
| `usage` | token usage 被 adapter 保留下来 |

这类证据适合放进 PR 描述，但要加一句边界：这是本地 fake upstream，不代表真实模型质量。

## Streaming SSE 证据

文件：

```bash
cat .tmp/openai-compatible-smoke/stream_response.sse
```

示例：

```text
data: {"object": "chat.completion.chunk", "choices": [{"delta": {"role": "assistant"}}]}

data: {"object": "chat.completion.chunk", "choices": [{"delta": {"content": "[fake-openai] adapter stream"}}]}

data: {"object": "chat.completion.chunk", "choices": [{"delta": {}, "finish_reason": "stop"}]}

data: [DONE]
```

你要确认三件事：

- 输出是 `data:` 事件流，不是单个 JSON。
- 内容 chunk 带 `[fake-openai] adapter stream`。
- 最后有 `data: [DONE]`。

Streaming 的风险在于：一旦首个 chunk 发出，HTTP status 就不能再代表完整结果。真实生产排障要同时看 SSE error event、服务端 events、upstream 日志和客户端断连。

## Events 证据

文件：

```bash
cat .tmp/openai-compatible-smoke/non_stream_events.json
cat .tmp/openai-compatible-smoke/stream_events.json
```

示例：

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
    "engines": [
      "openai-compatible"
    ],
    "terminal_event_type": "request_success"
  }
}
```

这能证明：

- request id 可以把 header、body 和 timeline 串起来。
- 请求确实进入了 engine adapter。
- 终态是 `request_success`。

如果 response body 看起来成功，但 events 里没有 `openai-compatible`，说明证据链不完整。可能是你看错了输出目录、服务没重启、或请求打到了另一个端口。

## Metrics 证据

文件：

```bash
cat .tmp/openai-compatible-smoke/inference_metrics.prom
```

示例：

```text
vllm_num_requests_total 2
vllm_num_requests_successful_total 2
vllm_num_requests_failed_total 0
vllm_prompt_tokens_total 6
vllm_completion_tokens_total 14
vllm_num_tokens_total 20
```

这能证明：

- smoke 至少完成了两条请求路径：non-stream 和 stream。
- 成功计数和失败计数符合预期。
- usage 被折算进 token metrics。

这不能证明：

- latency 达到生产要求。
- label 设计足够生产化。
- token 统计和真实 tokenizer 完全一致。

当前项目保留 vLLM 风格指标名，是为了让学习者后续迁移 vLLM 时能对照理解。生产系统需要更严格地设计 histogram、model label、tenant label 和 SLO 聚合。

## 证据链复盘模板

把本次结果写成复盘时，可以用这个结构：

```text
命令：PYTHON=.venv/bin/python make openai-compatible-smoke
backend：fake OpenAI-compatible upstream
inference mode：openai-compatible
request id：req_openai_adapter_1 / req_openai_adapter_stream_1
我确认了：
- health 显示 adapter 模式
- non-stream body 来自 fake upstream
- streaming SSE 以 [DONE] 结束
- events 中 engine 是 openai-compatible
- metrics 中 request 和 token 计数变化
我还不能确认：
- 真实 vLLM/SGLang 性能
- 真实模型质量
- 生产级 readiness / retry / circuit breaker
下一步：
- 用同一套证据口径替换 fake upstream 为 vLLM 或 SGLang
```

这比“adapter smoke passed”更适合公开分享，因为它把事实、边界和下一步都写清楚了。

## 常见误读

| 误读 | 更准确的判断 |
| --- | --- |
| health healthy 就是生产可用 | health 只证明当前学习型配置可启动 |
| body 有内容就说明 adapter 成功 | 还要看 `[fake-openai]`、request id、events 和 metrics |
| streaming 有内容就够了 | 必须确认 `[DONE]` 或 error event |
| metrics 变了就说明质量好 | metrics 说明系统行为，不说明回答质量 |
| fake upstream 太假，没有价值 | fake upstream 的价值是固定契约，真实 backend 之后再替换 |

## 关联阅读

- [OpenAI-compatible Backend Lab](/07-hands-on-labs/07-openai-compatible-backend-lab)
- [OpenAI-compatible Backend Adapter](/12-production-migration/09-openai-compatible-backend-adapter)
- [vLLM Adapter 设计](/12-production-migration/05-vllm-adapter-design)
- [Prometheus Metrics 对照表](/12-production-migration/07-prometheus-metrics-map)
- [Serving 与 Gateway 输出证据](/13-output-gallery/01-serving-gateway-evidence)
