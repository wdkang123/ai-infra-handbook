# 自动生成证据包

这页说明新加入的证据包生成器怎么用。

前面的证据库页面告诉你“应该看什么”。证据包生成器进一步做了一件事：

> 把 smoke 过程中留下的 Serving、Gateway、Eval、Finetune 产物自动汇总成一份可以复盘和分享的 JSON / Markdown。

如果你额外跑过 `make openai-compatible-smoke`，证据包还会附带 OpenAI-compatible adapter 的本地契约证据。

## 什么时候用它

适合这些场景：

- 你刚跑完 `make infra-smoke`
- 你要整理一次端到端复盘
- 你准备公开演示项目
- 你想把本轮运行证据贴进 PR、issue 或学习者工作簿

它不替代人工理解，但能帮你把证据集中到一个入口。

## 证据包解决的具体问题

手动复盘时，最常见的问题不是没有证据，而是证据散落在多个目录里：

- Serving / Gateway 的证据在 smoke snapshot 里。
- Eval 的证据在 result、bundle、history 和 leaderboard 里。
- Finetune 的证据在 run manifest、checkpoint index、export manifest 和 registry 里。
- 发布复盘还需要把这些内容重新组织成一段人能读懂的话。

证据包生成器做的事情，就是把这些分散证据收敛成一个“索引层”。它不会替你判断系统是否生产可用，但会帮你快速回答：

- 本轮 smoke 是否覆盖了四个项目。
- 哪些证据已经生成。
- 哪些关键证据缺失。
- Eval 的发布建议是什么。
- Finetune 的 export 是否成功。
- 复盘时应该从哪些文件继续展开。

把它理解成“复盘入口”，不要理解成“最终报告”。最终报告仍然需要你写结论、说明风险和下一步。

## 命令

先跑 smoke：

```bash
PYTHON=.venv/bin/python make infra-smoke
```

smoke 会在 `.tmp/smoke` 下生成服务快照、eval 产物、finetune 产物和证据包：

```text
.tmp/smoke/
  serving/
  eval/
  finetune/
  evidence/
```

你也可以单独重新生成证据包：

```bash
PYTHON=.venv/bin/python make infra-evidence
```

如果 `.tmp/openai-compatible-smoke/` 存在，这条命令会自动把 adapter smoke 证据加入 packet；如果不存在，默认 quickstart 证据不会因此失败。

默认输出：

```text
.tmp/evidence/evidence_packet.json
.tmp/evidence/evidence_packet.md
```

如果你想指定 smoke 目录和输出位置：

```bash
PYTHON=.venv/bin/python scripts/build_evidence_packet.py \
  --smoke-dir .tmp/smoke \
  --openai-smoke-dir .tmp/openai-compatible-smoke \
  --output .tmp/evidence/evidence_packet.json \
  --markdown-output .tmp/evidence/evidence_packet.md \
  --strict
```

## 证据包里有什么

`evidence_packet.json` 默认包含三大必选 section：

| Section | 来源 | 说明 |
| --- | --- | --- |
| `serving_gateway` | `.tmp/smoke/serving` | health、model list、metrics、events summary、request timeline |
| `eval` | `.tmp/smoke/eval` | baseline、sample summary、sample analysis、comparison、leaderboard、run/comparison index |
| `finetune` | `.tmp/smoke/finetune` | run manifest、dataset summary、checkpoint index、export manifest、run/export index |

如果已经跑过 OpenAI-compatible smoke，还会包含一个可选 section：

| Section | 来源 | 说明 |
| --- | --- | --- |
| `openai_compatible` | `.tmp/openai-compatible-smoke` | fake upstream health、adapter health、non-stream、stream、events、metrics |

顶层 summary 会给出：

- 哪些 section 可用
- 缺了多少证据文件
- eval 的 release recommendation
- finetune export status
- OpenAI-compatible adapter 证据是否已采集
- release review gate 和 evidence completeness

## 15 分钟读法

如果你刚生成了一份证据包，不需要从头读完整 JSON。可以按这个顺序看：

1. 先看 `release_review.gate`，确认本轮证据是 `pass`、`warn`、`block` 还是 `incomplete`。
2. 看 `release_review.known_risks` 和 `release_review.next_actions`，确认要补证据还是要修问题。
3. 再看 `summary`，确认 section 数量和缺失文件数量。
4. 看 `missing_artifacts`，确认有没有关键缺口。
5. 看 `serving_gateway.health`，确认两个服务是否都健康。
6. 看 `serving_gateway.events`，确认请求和失败是否有 timeline。
7. 看 `eval.comparison.release_recommendation`，确认质量判断建议。
8. 看 `eval.sample_analysis`，确认样本级风险。
9. 看 `finetune.export.status` 和 `finetune.export.lineage`，确认训练产物来源。
10. 最后打开 Markdown 摘要，看它是否足够贴进 PR 或学习复盘。
11. 如果有 `openai_compatible` section，再确认 adapter 响应、events 和 metrics 是否一致。

这几步能让你快速判断：这份 evidence packet 是可以用于公开复盘，还是只能作为本地调试材料。

## 关键字段怎么看

### Release Review Summary

`release_review` 是这轮新增的聚合层。它不会替你做生产发布决定，但会把最容易被忽略的证据缺口摆到前面。

重点看：

- `gate`
- `smoke_status`
- `gateway_status`
- `inference_status`
- `eval_recommendation`
- `eval_gate`
- `finetune_lineage_status`
- `evidence_completeness`
- `known_risks`
- `next_actions`

读法：

| gate | 含义 | 应该怎么处理 |
| --- | --- | --- |
| `pass` | serving/gateway 健康，eval approve，finetune lineage 完整，关键证据齐全 | 可以用于学习复盘或 release brief，但仍不是生产上线许可 |
| `warn` | 证据齐全，但 eval 要 review，或某个非阻断信号需要人工判断 | 先读 `known_risks`，在 PR 或复盘中写清楚风险 |
| `block` | smoke health 或 eval regression 明确阻断 | 先修问题，不要把这份证据当成可发布材料 |
| `incomplete` | eval、finetune manifest 或关键 smoke 证据缺失 | 先补跑命令或修 artifact 生成，再谈结论 |

工程判断：`release_review` 故意把 `incomplete` 和 `warn` 分开。`warn` 表示证据存在但需要人判断；`incomplete` 表示证据本身不足。公开学习项目最常见的误区，是把“没有看到失败”当成“可以通过”。这个字段就是为了防止 silent pass。

### 四个 release_review 场景怎么复现

如果你只读 gate 定义，很容易把它当成抽象标签。更好的学习方式是：先跑出一份正常 smoke，再复制一份临时目录，在副本里构造不同 release 场景。

先准备实验目录：

```bash
PYTHON=.venv/bin/python make infra-smoke
cp -R .tmp/smoke .tmp/release-review-lab
```

不要直接修改 `.tmp/smoke`。它是当前项目的真实 smoke 证据；实验应该发生在 `.tmp/release-review-lab` 这种副本目录里。

#### warn：证据齐全，但 eval 需要 review

默认 smoke 通常会得到 `warn`，因为 eval comparison 会提醒你当前 candidate 仍需要人工 review。

查看命令：

```bash
PYTHON=.venv/bin/python scripts/build_evidence_packet.py \
  --smoke-dir .tmp/release-review-lab \
  --output .tmp/release-review-lab/evidence_packet.json \
  --markdown-output .tmp/release-review-lab/evidence_packet.md

jq '.release_review' .tmp/release-review-lab/evidence_packet.json
```

示例输出：

```json
{
  "gate": "warn",
  "smoke_status": "pass",
  "gateway_status": "ok",
  "inference_status": "ok",
  "eval_recommendation": "review",
  "eval_gate": "warn",
  "finetune_lineage_status": "complete",
  "evidence_completeness": "complete",
  "known_risks": [
    "Eval recommendation requires review; inspect comparison and sample analysis before release."
  ],
  "next_actions": [
    "Review eval comparison and sample-level failures before public release."
  ]
}
```

这个输出说明：服务链路和证据链是完整的，但质量判断还没有自动放行。`warn` 不是失败，也不是默认通过；它要求你把 review 原因写进 PR、release notes 或学习复盘。

#### pass：eval approve 且 lineage 完整

如果你想观察 `pass` 的形态，可以在副本目录中把 eval comparison 改成 approve：

```bash
cp -R .tmp/smoke .tmp/release-review-lab-pass
jq '.summary.release_recommendation = "approve" |
    .summary.verdict = "better" |
    .summary.release_reasons = ["candidate passes the learning smoke comparison"]' \
  .tmp/release-review-lab-pass/eval/compare.json > /tmp/compare.pass.json
mv /tmp/compare.pass.json .tmp/release-review-lab-pass/eval/compare.json

PYTHON=.venv/bin/python scripts/build_evidence_packet.py \
  --smoke-dir .tmp/release-review-lab-pass \
  --output .tmp/release-review-lab-pass/evidence_packet.json \
  --markdown-output .tmp/release-review-lab-pass/evidence_packet.md \
  --strict

jq '.release_review' .tmp/release-review-lab-pass/evidence_packet.json
```

示例输出：

```json
{
  "gate": "pass",
  "smoke_status": "pass",
  "eval_recommendation": "approve",
  "eval_gate": "pass",
  "finetune_lineage_status": "complete",
  "evidence_completeness": "complete",
  "known_risks": [
    "Learning smoke uses mock services and small eval samples; do not treat this as production approval."
  ],
  "next_actions": [
    "Attach evidence_packet.md to release notes or PR review."
  ]
}
```

这个输出说明：自动证据足以支持一次学习项目发布复盘。但它仍然不是生产上线许可，因为 mock backend、样本规模和真实流量风险都没有被覆盖。

#### block：eval regression 阻断发布

如果 candidate 明确退化，eval recommendation 应该能把 release review 推到 `block`：

```bash
cp -R .tmp/smoke .tmp/release-review-lab-block
jq '.summary.release_recommendation = "block" |
    .summary.verdict = "regressed" |
    .summary.release_reasons = ["candidate regressed on critical eval samples"]' \
  .tmp/release-review-lab-block/eval/compare.json > /tmp/compare.block.json
mv /tmp/compare.block.json .tmp/release-review-lab-block/eval/compare.json

PYTHON=.venv/bin/python scripts/build_evidence_packet.py \
  --smoke-dir .tmp/release-review-lab-block \
  --output .tmp/release-review-lab-block/evidence_packet.json \
  --markdown-output .tmp/release-review-lab-block/evidence_packet.md

jq '.release_review' .tmp/release-review-lab-block/evidence_packet.json
```

示例输出：

```json
{
  "gate": "block",
  "smoke_status": "pass",
  "eval_recommendation": "block",
  "eval_gate": "block",
  "finetune_lineage_status": "complete",
  "evidence_completeness": "complete",
  "known_risks": [
    "Eval comparison recommends block; release should not proceed without regression analysis."
  ],
  "next_actions": [
    "Open compare.md and sample_analysis.json to identify regressed samples."
  ]
}
```

这个输出说明：HTTP 链路可以健康，发布仍然可以被质量门禁阻断。AI Infra 的 release gate 不应该只问“服务有没有返回”，还要问“返回结果是否让核心能力退化”。

#### incomplete：关键证据缺失

`incomplete` 不是质量风险，而是证据风险。比如 eval comparison 丢失时，系统无法判断 release recommendation：

```bash
cp -R .tmp/smoke .tmp/release-review-lab-incomplete
rm .tmp/release-review-lab-incomplete/eval/compare.json

PYTHON=.venv/bin/python scripts/build_evidence_packet.py \
  --smoke-dir .tmp/release-review-lab-incomplete \
  --output .tmp/release-review-lab-incomplete/evidence_packet.json \
  --markdown-output .tmp/release-review-lab-incomplete/evidence_packet.md

jq '.release_review' .tmp/release-review-lab-incomplete/evidence_packet.json
```

示例输出：

```json
{
  "gate": "incomplete",
  "smoke_status": "pass",
  "eval_recommendation": "unknown",
  "eval_gate": "incomplete",
  "finetune_lineage_status": "complete",
  "evidence_completeness": "incomplete",
  "known_risks": [
    "Missing eval comparison; release recommendation is unavailable."
  ],
  "next_actions": [
    "Re-run eval comparison or full infra-smoke to regenerate compare.json."
  ]
}
```

这个输出说明：没有证据不能被解释成没有问题。公开项目最需要避免的就是 silent pass，所以 `incomplete` 应该先补证据，再继续谈 release 结论。

如果本机没有 `jq`，可以手动编辑对应的 `compare.json`，或直接阅读 `evidence_packet.json` 的 `release_review` 字段。这里用 `jq` 只是为了让实验更短、更可重复。

### Serving / Gateway

重点看：

- `health.inference_status`
- `health.gateway_status`
- `health.gateway_upstream_services`
- `models.inference_model_ids`
- `models.gateway_model_ids`
- `events.gateway_status_code_counts`
- `metrics.inference_metric_names`
- `metrics.gateway_metric_names`

它们能帮你确认：

- 服务是否启动
- gateway 是否能探测 upstream
- 模型列表是否暴露正确
- request / failure / metrics 是否留下了可观察证据

如果这里缺数据，通常说明 smoke 没有成功跑完、服务没有启动，或 snapshot 路径不对。不要直接跳到 eval/finetune，因为请求链路证据不完整时，端到端复盘的地基就不稳。

### Eval

重点看：

- `run.task`
- `run.model`
- `run.accuracy`
- `sample_summary.pass_rate`
- `comparison.verdict`
- `comparison.release_recommendation`
- `indexes.verdict_counts`

它们能帮你确认：

- 这次 eval 是什么任务、什么模型、什么 backend
- 样本层是否有失败
- candidate 是否达到发布门禁
- comparison history 里当前判断分布如何

这里最容易误读的是 `release_recommendation`。`approve` 不是“直接上线”，而是“离线比较结果和当前设置支持进入下一阶段”。你仍然需要看样本、任务覆盖、生产风险和回滚路径。

### Finetune

重点看：

- `run.method`
- `run.dataset_id`
- `dataset.dataset_version`
- `checkpoint.latest_checkpoint`
- `checkpoint.adapter_model_sha256`
- `export.status`
- `export.lineage`

它们能帮你确认：

- 训练 run 是否能追溯到 dataset
- checkpoint 是否有可校验指纹
- export 是否成功
- adapter 是否能追溯回 checkpoint、dataset 和训练参数

如果 `export.status` 是 success，但 lineage 缺 dataset 或 checkpoint 信息，就不要把它当成完整训练证据。训练产物的价值不仅在于文件存在，还在于能追溯来源。

### OpenAI-compatible Adapter

这个 section 是可选的，只有 `.tmp/openai-compatible-smoke/` 存在时才会进入证据包。

重点看：

- `health.inference_engine`
- `health.upstream_base_url_configured`
- `requests.non_stream_status_code`
- `requests.non_stream_request_id`
- `requests.fake_upstream_marker_present`
- `requests.stream_done_marker_present`
- `events.non_stream_engines`
- `metrics.inference_metric_names`

它们能帮你确认：

- inference-service 确实运行在 `openai-compatible` adapter 模式。
- non-stream 响应来自 fake upstream，而不是默认 mock engine。
- streaming 以 `[DONE]` 收尾。
- request id、events 和 metrics 没有因为换 backend 而断。

这里最容易误读的是 `fake_upstream_marker_present`。它证明的是“本地 adapter 契约跑通”，不是“真实模型质量或生产性能通过”。下一步要用同样的证据口径替换成 vLLM / SGLang。

## 完整度怎么判断

可以用下面三档判断一份证据包。

| 档位 | 表现 | 适合用途 |
| --- | --- | --- |
| Partial | 有 section 缺失或 missing artifacts 较多 | 本地排障 |
| Complete | Serving/Gateway、Eval、Finetune 三类证据齐全 | PR 复盘、学习记录 |
| Review-ready | `release_review.gate` 不是 `incomplete`，Markdown 摘要能说明结论和边界 | 公开演示、Capstone、release brief |

如果目标是公开分享，至少要达到 Complete；如果要做首发 release 或正式演示，最好达到 Review-ready。

## Markdown 证据包

`evidence_packet.md` 是给人看的轻量摘要，适合贴进：

- 学习复盘
- PR 描述
- issue 评论
- 公开演示讲稿

如果你要做更完整的复盘，再对照：

- [端到端复盘证据包](/13-output-gallery/04-end-to-end-review-packet)
- [复盘与评审模板](/14-workshop-kit/04-review-templates)

## 在 PR 里怎么引用

一个简洁的 PR 片段可以这样写：

```text
## Evidence

- Generated evidence packet: `.tmp/evidence/evidence_packet.md`
- Serving/Gateway: health OK, request timeline available
- Eval: release recommendation = `review`
- Finetune: export status = `success`, lineage includes dataset version and checkpoint

## Remaining risk

- Evidence is from learning smoke, not production traffic.
- Eval sample count is small; production release would require broader evaluation.
```

这样写比单独贴 “public-check passed” 更有信息量。它告诉 reviewer：你不只是跑了命令，也知道证据的边界。

## Strict 模式

加上 `--strict` 后，只要缺少关键证据文件，脚本就会失败。

这适合 CI、smoke 或发布前检查，因为你希望第一时间知道：

- serving snapshot 没有生成
- eval comparison 缺失
- finetune export manifest 缺失
- 某个 JSON 文件损坏

如果只是临时本地整理，可以不加 `--strict`。脚本会生成 partial packet，并在 `missing_artifacts` 里列出缺失项。

## 常见问题

### evidence packet 缺 serving_gateway

优先确认 `make infra-smoke` 是否完整执行，以及 `.tmp/smoke/serving` 是否存在。Serving/Gateway 证据通常来自 smoke snapshot，不是凭空生成。

### Eval 有 run，但没有 comparison

说明你有单次评测结果，但缺少发布判断层。补跑 compare 或完整 smoke，再重新生成证据包。

### Finetune 有 run，但 export status 缺失

说明训练产物链路没有走到交付资产。复盘时可以说明训练 run 存在，但不要声称 adapter 已经可用于后续 eval。

### Markdown 摘要太短

Markdown 是索引摘要，不是完整文章。如果要公开分享，需要继续使用 [端到端复盘证据包](/13-output-gallery/04-end-to-end-review-packet) 把关键字段写成解释。

### 为什么没有 openai_compatible section

说明你还没有跑过：

```bash
PYTHON=.venv/bin/python make openai-compatible-smoke
```

这不影响默认 Quickstart。OpenAI-compatible smoke 是进阶迁移证据，不是新手路径的必选项。

## 它不能证明什么

证据包能证明“这套学习链路的本轮输出是否完整”，但不能证明：

- 真实模型质量足够好
- 生产延迟达标
- fallback 策略已经生产可用
- mock finetune 产物可以直接上线

这些仍然需要真实后端、真实数据和生产观测。

## 下一步

如果你刚生成了一份证据包，建议接着做三件事：

1. 把 Markdown 摘要贴进 [学习者工作簿](/14-workshop-kit/02-learner-workbook)
2. 用 [失败症状到证据地图](/13-output-gallery/05-failure-evidence-map) 检查有没有异常
3. 用 [Capstone 答辩稿](/10-assessments/04-capstone-defense) 练习讲清这份证据
