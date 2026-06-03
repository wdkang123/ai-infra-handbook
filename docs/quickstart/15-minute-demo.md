# 15 分钟跑通 AI Infra 最小链路

> 本页解决：第一次 clone 后如何跑通 gateway、inference、eval、finetune 和证据包生成。
> 读完能做：发起一次带 request id 的请求，查看 events / metrics，并生成 evidence packet。
> 关联代码：`Makefile`、`scripts/integration_smoke_test.sh`、`scripts/build_evidence_packet.py`、`projects/inference-service`、`projects/ai-gateway`、`projects/eval-module`、`projects/finetune-demo`。
> 验证命令：`PYTHON=.venv/bin/python make quickstart`。

这条路径面向第一次打开仓库的人。它不会把当前项目说成生产平台，而是帮助你用最短路径看到 AI Infra 学习项目里最重要的工程证据：

- request id：一条请求如何被串起来
- events：gateway 和 inference 如何记录时间线
- metrics：服务和平台层暴露了哪些可观测信号
- eval report：评测如何给出 release recommendation
- manifest：训练和导出产物如何保留 lineage
- evidence packet：如何把 smoke 输出汇总成可分享复盘材料

## 0. 环境要求

建议使用：

- Python 3.11+
- Node 22
- `make`
- `curl`
- macOS、Linux 或 WSL

如果你只是跑后端链路，Node 不是必须；如果你要启动文档站，需要 Node 22。

## 0.5 本地 Doctor 检查

在创建 venv 前，可以先跑一次不依赖第三方包的本地检查：

```bash
python3 scripts/doctor.py
```

预期输出：

```text
AI Infra local doctor
[PASS] python: Python 3.11.6
[PASS] make: /usr/bin/make
[PASS] curl: /usr/bin/curl
[PASS] git: /usr/bin/git
[PASS] node: v22.x.x
[WARN] venv: Run `python3 -m venv .venv` before `make quickstart`
[PASS] port:8000: available
[PASS] port:8080: available
Doctor completed. Warnings may still matter before Quickstart.
```

这个输出说明：本机具备跑通第一用户路径的基本工具，默认端口没有被占用。`venv` warning 在第一次运行时正常，下一步创建 `.venv` 后会消失。

失败排查：

| 现象 | 处理 |
| --- | --- |
| Python 版本低于 3.11 | 安装新版本 Python，或切到已有 3.11+ 解释器 |
| `make` / `curl` / `git` missing | 先安装对应系统工具 |
| Node 不是 22+ | 如果要构建文档站，先执行 `nvm use 22` |
| `port:8000` 或 `port:8080` warning | 先停止占用服务，或后面使用自定义 `INFERENCE_PORT` / `GATEWAY_PORT` |

## 1. Clone 仓库

命令：

```bash
git clone https://github.com/wdkang123/ai-infra-handbook.git
cd ai-infra-handbook
```

预期输出：

```text
Cloning into 'ai-infra-handbook'...
```

失败排查：

| 现象 | 处理 |
| --- | --- |
| `repository not found` | 确认仓库地址是否拼写正确，或仓库是否已公开 |
| clone 很慢 | 可以先用浏览器打开 GitHub 仓库，确认网络是否可访问 |
| 目录已存在 | 换一个空目录，或进入已有目录继续后面的步骤 |

对应代码入口：仓库根目录的 `README.md`、`Makefile`、`docs/` 和 `projects/`。

下一步：准备 Python 和 Node 环境。

## 2. Install 依赖

命令：

```bash
python3 -m venv .venv
PYTHON=.venv/bin/python make infra-dev-install
```

如果要启动文档站，再运行：

```bash
nvm use 22
npm install
```

预期输出：

```text
Successfully installed ...
```

`infra-dev-install` 会安装四个学习项目和开发依赖：

- `projects/inference-service`
- `projects/ai-gateway`
- `projects/eval-module`
- `projects/finetune-demo`
- `requirements-dev.txt`

失败排查：

| 现象 | 处理 |
| --- | --- |
| `.venv/bin/python` 不存在 | 重新运行 `python3 -m venv .venv` |
| `pip` 下载失败 | 先确认网络，再重试 `PYTHON=.venv/bin/python make infra-dev-install` |
| `nvm` 找不到 | 先跳过文档站安装，后端 quickstart 不依赖 Node |
| Node 版本不对 | 使用 `nvm use 22`，或查看仓库 `.nvmrc` |

对应代码入口：根目录 `requirements-dev.txt`、各项目的 `pyproject.toml`。

下一步：运行一条聚合 quickstart。

## 3. 运行 `make quickstart`

命令：

```bash
PYTHON=.venv/bin/python make quickstart
```

这个目标会自动执行：

1. 安装开发依赖。
2. 运行 `infra-smoke`，打通 gateway、inference、eval、finetune。
3. 生成根级 evidence packet。
4. 启动本地 inference 和 gateway 服务，方便你继续手动请求。

预期输出会包含多条 smoke 检查：

```text
[PASS] IT-00 gateway upstream health
[PASS] IT-01 gateway proxy
[PASS] IT-07 gateway metrics
[PASS] IT-10b eval release recommendation
[PASS] IT-13c finetune export lineage
Evidence packet written to ./.tmp/evidence/evidence_packet.json
Evidence packet markdown written to .tmp/evidence/evidence_packet.md
Quickstart completed.
Services are available at http://localhost:8000 and http://localhost:8080
Smoke evidence: .tmp/smoke
Evidence packet: ./.tmp/evidence/evidence_packet.json
```

这个输出说明：

- gateway 能看见 inference upstream，基本路由链路通了。
- eval 和 finetune 不只是“有代码”，smoke 已经生成了 report、recommendation、manifest 和 lineage 证据。
- `.tmp/smoke` 是本次端到端运行的原始证据目录，`.tmp/evidence` 是汇总后的复盘材料。

失败排查：

| 现象 | 处理 |
| --- | --- |
| 端口 `8000` 或 `8080` 被占用 | 运行 `PYTHON=.venv/bin/python make all-stop`，或设置 `INFERENCE_PORT=8100 GATEWAY_PORT=8180` |
| smoke 卡在 health check | 查看 `/tmp/ai-infra-smoke-inference.log` 和 `/tmp/ai-infra-smoke-gateway.log` |
| eval 或 finetune 子检查失败 | 先运行 `PYTHON=.venv/bin/python make infra-check` 定位单元测试问题 |
| 证据包生成失败 | 确认 `.tmp/smoke` 下是否已有 serving、eval、finetune 输出 |

对应代码入口：`scripts/integration_smoke_test.sh` 会写入 `.tmp/smoke`，`scripts/build_evidence_packet.py` 会汇总证据。

下一步：自己发送一次带 request id 的请求。

## 4. Send request

命令：

```bash
curl -sD - -X POST http://localhost:8080/v1/chat/completions \
  -H 'Authorization: Bearer dev-gateway-key-1' \
  -H 'X-Request-ID: req_quickstart_manual_1' \
  -H 'Content-Type: application/json' \
  -d '{"model":"vllm-local","messages":[{"role":"user","content":"用一句话解释 AI Infra。"}]}'
```

预期输出：

```text
HTTP/1.1 200 OK
x-request-id: req_quickstart_manual_1
x-upstream-model: vllm-local
x-cache: bypass

{"id":"chatcmpl_...","object":"chat.completion",...}
```

更完整的响应体形状类似：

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
        "content": "[mock] inference-service received: 用一句话解释 AI Infra。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 7,
    "completion_tokens": 11,
    "total_tokens": 18
  }
}
```

这个输出说明：

- `x-request-id` 是后续查 events 的主键。
- `x-upstream-model` 说明 gateway 实际选择了哪个 upstream。
- `x-cache: bypass` 说明这次不是缓存命中，而是实际转发到了 upstream。
- response body 的 `usage` 是学习型估算，但它保留了真实 OpenAI-compatible 迁移时需要的字段形状。

失败排查：

| 现象 | 处理 |
| --- | --- |
| `401` | 检查是否带了 `Authorization: Bearer dev-gateway-key-1` |
| `404 unknown model` | 使用当前 gateway 暴露的 `vllm-local` |
| `connection refused` | 服务没有启动，重新运行 `PYTHON=.venv/bin/python make quickstart` 或 `make all-serve` |
| `502` | 先看 gateway `/events/failures`，再看 inference `/health` |

对应代码入口：`projects/ai-gateway` 负责鉴权、路由、fallback、events；`projects/inference-service` 负责 `/v1/chat/completions`。

下一步：用 request id 查证据。

## 5. Inspect request id、events 和 metrics

查看 gateway timeline：

```bash
curl -s 'http://localhost:8080/events/requests/req_quickstart_manual_1'
```

预期输出应包含：

```json
{
  "timeline": {
    "request_id": "req_quickstart_manual_1",
    "event_types": [
      "request_received",
      "upstream_attempt",
      "request_success"
    ],
    "terminal_event_type": "request_success",
    "requested_models": ["vllm-local"],
    "upstream_models": ["vllm-local"]
  }
}
```

这个输出说明：这条请求不是“接口刚好返回 200”，而是已经留下了可复盘时间线。如果 `terminal_event_type` 不是 `request_success`，就应该去 `/events/failures` 和 metrics 找失败聚集。

查看 gateway 事件摘要：

```bash
curl -s 'http://localhost:8080/events/summary?event_type=request_success&upstream_model=vllm-local'
```

查看 gateway metrics：

```bash
curl -s http://localhost:8080/metrics
```

查看 inference metrics：

```bash
curl -s http://localhost:8000/metrics
```

预期输出中可以重点找：

```text
ai_gateway_requests_total
ai_gateway_fallback_attempts_total
vllm_num_requests_total
vllm_prompt_tokens_total
vllm_completion_tokens_total
```

一次成功请求后，片段通常会像这样：

```text
ai_gateway_requests_total 1
ai_gateway_upstream_requests_total 1
ai_gateway_upstream_errors_total 0
ai_gateway_fallback_attempts_total 0
vllm_num_requests_total 1
vllm_num_requests_successful_total 1
```

这个输出说明：gateway 视角和 inference 视角都看到了请求。events 用来解释单次请求发生了什么，metrics 用来判断同类现象是否开始聚集。

失败排查：

| 现象 | 处理 |
| --- | --- |
| request id 查不到 | 确认手动请求里真的带了 `X-Request-ID` |
| events 有成功但 metrics 没增长 | 确认查询的是 gateway 还是 inference 的端口 |
| metrics 很多看不懂 | 先读 [Prometheus metrics 对照表](/12-production-migration/07-prometheus-metrics-map) |

对应代码入口：`/events/requests/{request_id}` 是单次请求复盘入口，`/metrics` 是聚合趋势入口。

下一步：生成或查看 evidence packet。

## 6. Generate evidence packet

`make quickstart` 已经生成了根级证据包。你可以重新生成一次：

```bash
PYTHON=.venv/bin/python make infra-evidence
```

预期输出文件：

```text
.tmp/evidence/evidence_packet.json
.tmp/evidence/evidence_packet.md
```

markdown 里应该能看到类似片段：

```markdown
## Release Review Summary

| Signal | Status |
| --- | --- |
| Gate | `warn` |
| Smoke | `pass` |
| Gateway | `pass` |
| Inference | `pass` |
| Eval recommendation | `review` |
| Eval gate | `warn` |
| Finetune lineage | `pass` |
| Evidence completeness | `complete` |

## Serving / Gateway

- Inference health: `healthy`
- Gateway health: `healthy`

## Eval

- Release recommendation: `review`

## Finetune

- Export status: `success`
```

这个输出说明：evidence packet 不是新系统，它只是把本地 smoke 已经产出的证据集中到一个可分享文件里。`Gate: warn` 在默认 smoke 里是正常的，因为 eval recommendation 是 `review`，它要求你继续人工看样本和风险，而不是把学习型结果当成生产发布许可。

如果你想看 smoke 过程中自动生成的证据包，也可以打开：

```text
.tmp/smoke/evidence/evidence_packet.json
.tmp/smoke/evidence/evidence_packet.md
```

失败排查：

| 现象 | 处理 |
| --- | --- |
| 提示 `.tmp/smoke` 缺文件 | 先运行 `PYTHON=.venv/bin/python make infra-smoke` |
| strict 校验缺 serving 证据 | 查看 `scripts/integration_smoke_test.sh` 的 `save_serving_evidence` |
| markdown 生成了但内容为空 | 检查 `.tmp/smoke/eval` 和 `.tmp/smoke/finetune` 是否存在 |

对应代码入口：`scripts/build_evidence_packet.py`。

## 最常见 5 个失败

| 失败 | 常见现象 | 先查哪里 | 修复方式 |
| --- | --- | --- | --- |
| 端口占用 | `Address already in use` 或 health check 卡住 | `lsof -i :8000`、`lsof -i :8080` | `PYTHON=.venv/bin/python make all-stop`，或设置 `INFERENCE_PORT=8100 GATEWAY_PORT=8180` |
| 依赖安装失败 | `ModuleNotFoundError`、`pip` 下载失败 | `.venv/bin/python -m pip --version` | 重新建 venv，再跑 `PYTHON=.venv/bin/python make infra-dev-install` |
| 401 | HTTP status 是 `401` | 请求头是否带 `Authorization` | 使用 `Authorization: Bearer dev-gateway-key-1` |
| unknown model | HTTP status 是 `404`，body 里有 `Model not found` | `/v1/models` | quickstart 走 gateway 时使用 `vllm-local`，直连 inference 时使用 `Qwen/Qwen2.5-0.5B-Instruct` |
| upstream / gateway connection refused | curl 直接连接失败 | `/health`、`/tmp/ai-infra-*.log` | 先确认 `make quickstart` 仍在运行服务；必要时执行 `make all-serve` |

下一步：

- 想系统学习：进入 [学习路线图](/00-overview/02-learning-route)。
- 想看输出证据：进入 [示例输出与证据库](/13-output-gallery/00-overview)。
- 想贡献任务：进入 [社区贡献路径](/community/00-overview)。
- 想规划真实迁移：进入 [生产迁移路线总览](/12-production-migration/00-overview)。

## 7. 清理本地服务

如果你只是验证一次，结束后可以停止服务：

```bash
PYTHON=.venv/bin/python make all-stop
```

预期结果：再次访问 `http://localhost:8080/health` 会连接失败。

这一步不会删除 `.tmp/smoke` 或 `.tmp/evidence`，所以你的证据包仍然保留。
