---
title: LLM Observability
description: 从 request id、headers、events timeline、metrics、failure summary 到 evidence packet，学习如何复盘一次 LLM 请求，而不只看接口是否返回。
---

# LLM Observability

> 本页解决：LLM 系统怎么从“接口能返回”升级到“请求可解释”。
> 读完能做：用 request id、events、metrics 和未来 tracing 设计排查一次模型调用。
> 关联代码：`projects/ai-gateway`、`projects/inference-service`、`scripts/integration_smoke_test.sh`。
> 验证命令：`PYTHON=.venv/bin/python make infra-smoke`。

English summary: Observability starts with a request-level evidence chain, then grows into tracing, metrics and release-quality diagnostics.

LLM Observability 不只是 dashboard。对学习者来说，它首先是一条证据链：

```text
request id -> headers -> events timeline -> metrics -> failure summary -> evidence packet
```

## 工程判断

这个项目先做 events，再讨论 OpenTelemetry，不是因为 events 比 tracing 高级，而是因为学习者需要先看懂“单次请求发生了什么”。如果一开始就接 SDK、collector、exporter，很容易把注意力放在工具配置上，反而看不清 request id、latency、token usage、upstream error 这些语义。

生产系统应该把这些事件映射进 traces、logs 和 metrics，并且明确字段版本。学习项目只保留最小字段，是为了让你先能手工复盘，再理解为什么需要自动化观测。

## 先看哪三个入口

| 入口 | 用途 |
| --- | --- |
| `/events/requests/{request_id}` | 复盘单次请求 |
| `/events/summary` | 看某类事件是否聚集 |
| `/metrics` | 看服务或平台趋势 |

## 推荐路径

1. [Tracing、Metrics、Logs](/04-evaluation-observability/03-observability-traces-metrics-logs)
2. [Serving 与 Gateway 输出证据](/13-output-gallery/01-serving-gateway-evidence)
3. [Prometheus Metrics 对照表](/12-production-migration/07-prometheus-metrics-map)
4. [OpenTelemetry GenAI Tracing 设计](/12-production-migration/06-opentelemetry-genai-tracing)
5. [失败案例手册](/11-case-studies/06-failure-case-playbook)

## 快速验证

```bash
curl -s 'http://localhost:8080/events/requests/req_smoke_gateway_1'
curl -s 'http://localhost:8080/events/failures'
curl -s http://localhost:8080/metrics
curl -s http://localhost:8000/metrics
```

## FAQ

### events 和 traces 是一回事吗

不是。当前项目用 events 训练可读证据，未来可以把它映射到 OpenTelemetry traces。

### metrics 能证明回答质量好吗

不能。metrics 证明运行状态，质量要看 eval report 和 sample analysis。

### 为什么要强调 request id

没有 request id，gateway、inference、eval 和 evidence 很难串成一次可复盘故事。
