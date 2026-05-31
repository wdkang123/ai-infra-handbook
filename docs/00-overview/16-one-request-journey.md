# One Request Journey

> 本页解决：一条 LLM 请求如何穿过这个最小 AI Infra 系统。
> 读完能做：用一个 request id 串起 gateway、inference、events、metrics、eval、manifest 和 evidence packet。
> 关联代码：`projects/ai-gateway`、`projects/inference-service`、`projects/eval-module`、`projects/finetune-demo`、`scripts/build_evidence_packet.py`。
> 验证命令：`PYTHON=.venv/bin/python make quickstart`。

很多 AI Infra 文章会直接从 vLLM、SGLang、Kubernetes 或 tracing 开始讲。这个项目故意先反过来：只追一条请求，看它在哪里被鉴权、路由、执行、记录、评估和复盘。只要这条链路能被解释清楚，后面替换真实后端才有抓手。

## 先跑出一条请求

先按 [15 分钟 Quickstart](/quickstart/15-minute-demo) 启动本地服务，然后发一条带 request id 的请求：

```bash
curl -sD - -X POST http://localhost:8080/v1/chat/completions \
  -H 'Authorization: Bearer dev-gateway-key-1' \
  -H 'X-Request-ID: req_journey_001' \
  -H 'Content-Type: application/json' \
  -d '{"model":"vllm-local","messages":[{"role":"user","content":"用一句话解释 request id 为什么重要。"}]}'
```

成功时你应该先看到 HTTP 头：

```text
HTTP/1.1 200 OK
x-request-id: req_journey_001
x-upstream-model: vllm-local
x-cache: bypass
```

响应体是 OpenAI-compatible 风格：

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
        "content": "[mock] inference-service received: 用一句话解释 request id 为什么重要。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 9,
    "completion_tokens": 13,
    "total_tokens": 22
  }
}
```

这个输出说明三件事：gateway 没有吞掉 request id；外部模型名 `vllm-local` 被路由到了当前学习型 inference-service；usage 字段虽然来自 mock 估算，但它已经给后续 eval、成本和证据包留下了统一形状。

## 1. 用户发送请求

调用方只知道两个契约：

- 对外模型名：`vllm-local`
- 请求追踪 id：`X-Request-ID: req_journey_001`

工程判断：这个项目把 request id 放在最前面，是因为没有 request id 时，后面的 events、metrics、eval report 和 evidence packet 很难讲成一个故事。生产系统会把它接到 trace id、日志字段、调用方 id、tenant id；这里先保留最小可读路径。

## 2. Gateway 做治理

`ai-gateway` 会先做几件事：

| 步骤 | 本项目如何做 | 读者要观察什么 |
| --- | --- | --- |
| 鉴权 | 检查 `Authorization: Bearer dev-gateway-key-1` | 缺失时返回 `401` |
| 路由 | 把 `vllm-local` 映射到 upstream target | unknown model 返回 `404` |
| 限流 | 用学习型 in-memory 计数 | 超限时返回 `429` |
| request id | 保留传入 id，缺失时生成 | 响应头是否有 `x-request-id` |
| upstream health | `/health` 聚合 upstream 状态 | upstream down 时看 fallback / 502 |

这一步的真实价值不是“代理请求”，而是把平台决策变成证据。成功响应里 `x-upstream-model`、`x-cache`、`x-request-id` 都是排障入口。

## 3. Inference Service 执行请求

`inference-service` 接到 gateway 转发后，会进入 `/v1/chat/completions`。默认 quickstart 使用 mock engine，它不加载真实模型权重，但会保留这些生产迁移时不能丢的接口：

- `/health`
- `/v1/models`
- `/v1/chat/completions`
- `stream=true`
- `/events`
- `/metrics`

如果请求是 streaming，服务会返回 SSE chunk；如果是普通请求，会返回一次性 JSON。无论哪种路径，服务都会更新 metrics，并把 `request_received`、`engine_generate_start`、`request_success` 或 `engine_error` 写入 events。

## 4. Events 还原时间线

用 request id 查 gateway 时间线：

```bash
curl -s http://localhost:8080/events/requests/req_journey_001
```

示例输出：

```json
{
  "timeline": {
    "request_id": "req_journey_001",
    "event_count": 3,
    "event_types": [
      "request_received",
      "upstream_attempt",
      "request_success"
    ],
    "terminal_event_type": "request_success",
    "requested_models": ["vllm-local"],
    "upstream_models": ["vllm-local"],
    "duration_seconds": 0.042
  }
}
```

这个输出说明：请求进入了 gateway，gateway 选择了 upstream，并且最后以成功结束。如果这里出现 `upstream_error`、`fallback_used` 或 `request_failed`，下一步就应该去 [失败案例手册](/11-case-studies/06-failure-case-playbook) 对照复现。

## 5. Metrics 暴露服务信号

查 gateway metrics：

```bash
curl -s http://localhost:8080/metrics
```

你应该能看到类似片段：

```text
ai_gateway_requests_total 1
ai_gateway_upstream_requests_total 1
ai_gateway_upstream_errors_total 0
ai_gateway_fallback_attempts_total 0
```

查 inference metrics：

```bash
curl -s http://localhost:8000/metrics
```

片段示例：

```text
vllm_num_requests_total 1
vllm_num_requests_successful_total 1
vllm_prompt_tokens_total 9
vllm_completion_tokens_total 13
```

学习型实现里这些指标是 in-memory 计数，重启会清空；生产系统会接 Prometheus scrape、持久化 dashboard、SLO 和告警。这里先让你学会指标和事件如何互相解释：events 解释单次请求，metrics 解释一段时间内是否聚集。

## 6. Eval 把输出变成发布判断

`eval-module` 不关心 gateway 内部怎么路由，它只需要一个 OpenAI-compatible backend URL 和 model。smoke 流程会运行 eval，并在 `.tmp/smoke/eval/` 下生成 compare report、sample analysis 和 recommendation。

你可以直接打开：

```bash
cat .tmp/smoke/eval/compare.md
```

关键不是分数本身，而是 recommendation：

```json
{
  "recommendation": "review",
  "reasons": [
    "candidate changed eval settings",
    "metric accuracy delta is below pass threshold"
  ]
}
```

这个 recommendation 会进入 release brief，并被映射为 `pass / warn / block`。如果候选模型在关键样本上退化，就不应该只看平均分。

## 7. Finetune Manifest 提供资产来源

`finetune-demo` 是 toy training scaffold。它不会训练真实大模型，但会输出 dataset registry、run manifest、checkpoint index 和 export manifest。它回答的问题是：

- 这个 eval candidate 来自哪个 dataset
- run 配置是什么
- export artifact 是否能追溯到 checkpoint
- lineage 是否一致

示例 manifest 片段：

```json
{
  "model": "Qwen/Qwen2.5-0.5B-Instruct",
  "dataset_id": "toy-support-sft",
  "run_id": "run_demo_001",
  "export_id": "export_demo_001",
  "lineage_status": "verified"
}
```

生产系统会把这些信息接到 artifact registry、model registry、experiment tracker 和审批系统；本项目先保留文件级证据，让你理解“一个模型版本为什么可信”。

## 8. Evidence Packet 汇总复盘材料

最后运行：

```bash
PYTHON=.venv/bin/python make infra-evidence
```

输出：

```text
.tmp/evidence/evidence_packet.json
.tmp/evidence/evidence_packet.md
```

evidence packet 不替代 observability 平台。它的作用是把一次学习或 PR 需要解释的材料放在同一处：health snapshot、request timeline、metrics、eval report、manifest、release recommendation。

## 学习型实现 vs 生产系统差距

| 维度 | 当前学习实现 | 生产系统会怎么做 |
| --- | --- | --- |
| 模型执行 | mock engine 默认可跑 | vLLM / SGLang / managed OpenAI-compatible backend |
| 状态存储 | events / metrics 多为内存或本地文件 | logs、traces、metrics、object storage、warehouse |
| 鉴权 | 示例 token | tenant、quota、policy、audit |
| tracing | request id + events | OpenTelemetry trace/span + GenAI semantic mapping |
| eval | toy tasks + compare report | 回归集、人工评审、线上反馈、release gate |
| training lineage | toy manifest | registry、签名、权限、不可变 artifact |

这个差距是故意保留的。学习项目如果一开始就引入完整平台，读者会先被部署成本淹没，而不是看懂链路。更稳的路线是：先用 mock 跑通证据链，再按 [Production Migration](/landing/production-migration) 小步替换真实 backend、tracing、metrics 和 eval gate。

## 继续阅读

- [15 分钟 Quickstart](/quickstart/15-minute-demo)
- [示例输出与证据库](/13-output-gallery/00-overview)
- [失败案例手册](/11-case-studies/06-failure-case-playbook)
- [生产迁移路线总览](/12-production-migration/00-overview)
- [OpenAI-compatible Backend Adapter](/12-production-migration/09-openai-compatible-backend-adapter)
