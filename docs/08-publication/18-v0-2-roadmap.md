# v0.2 公开增长路线图

> 本页解决：v0.1 公开首发后，下一阶段应该优先补哪些“能跑、能验证、能贡献”的任务。
> 读完能做：把 v0.2 拆成 GitHub issue，并按验证命令判断任务是否真的完成。
> 关联代码：`projects/inference-service/`、`projects/ai-gateway/`、`projects/eval-module/`、`scripts/build_evidence_packet.py`、`scripts/openai_compatible_smoke_test.sh`。
> 验证命令：`PYTHON=.venv/bin/python make infra-release`、`npm run docs:build`。

v0.2 的目标不是继续堆页面，而是让外部开发者更容易真实跑通、真实理解、真实贡献。

这一版仍然坚持学习项目边界：默认路径必须 mock 可跑，不需要 GPU、不需要真实 key、不依赖外部网络。真实 backend、tracing、metrics 和 release gate 都应该作为可选进阶路径逐步接入，不能破坏 15 分钟 Quickstart。

## v0.2 的四个里程碑

| Milestone | 目标 | 不做什么 |
| --- | --- | --- |
| `v0.2-real-backend` | 把 OpenAI-compatible adapter 变成可解释、可验证的真实后端入口 | 不默认接真实 key，不承诺生产 SLA |
| `v0.2-observability` | 把 request id、events、metrics、trace 口径整理成可迁移观察面 | 不直接引入完整 tracing 平台 |
| `v0.2-eval-gate` | 把 eval recommendation 和 evidence packet 变成更清晰的发布复盘门禁 | 不把离线 eval 说成自动上线依据 |
| `v0.2-community-feedback` | 把公开读者反馈转成小 issue、小 PR 和可复盘证据 | 不制造没人维护的大任务池 |

工程判断：v0.2 不应该追求“看起来更像生产平台”。更好的推进方式是，每次只替换一个真实工程锚点，并保留证据链：请求能追、指标能看、失败能复现、结论能写进 evidence packet。

## Milestone 1：v0.2-real-backend

### Issue 1：统一 backend 环境变量说明

- Title：Document `INFERENCE_BACKEND` and OpenAI-compatible aliases
- Background：v0.1 同时出现过 `AI_INFRA_BACKEND`、`MODEL` 和 `INFERENCE_BACKEND`，新贡献者容易不知道该用哪组变量。
- Scope：更新 adapter 文档、lab、`.env.example`、README 相关说明，明确 `INFERENCE_BACKEND`、`OPENAI_COMPATIBLE_MODEL`、`OPENAI_COMPATIBLE_TIMEOUT_SECONDS` 是推荐入口，旧变量仅作兼容。
- Out of scope：不删除旧变量，不改默认 mock。
- Acceptance criteria：文档里能解释新旧变量优先级；OpenAI-compatible smoke 用推荐变量跑通；`docs-quality` 通过。
- Validation commands：`PYTHON=.venv/bin/python make openai-compatible-smoke`、`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`documentation`、`real-backend`、`good first issue`
- Difficulty：S

### Issue 2：补真实 endpoint 手动验证模板

- Title：Add a copyable real endpoint verification template
- Background：fake upstream 能验证契约，但读者接本地 vLLM、SGLang 或托管 endpoint 时，还需要知道哪些输出可以公开、哪些不能贴。
- Scope：在 OpenAI-compatible adapter 页新增手动验证模板，包含 health、models、non-stream、stream、events、metrics、evidence packet 和脱敏提醒。
- Out of scope：不要求维护者提供真实 key 或 GPU 环境。
- Acceptance criteria：模板包含命令、预期输出、失败排查、不要公开真实 key 的提示。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`documentation`、`real-backend`
- Difficulty：S

### Issue 3：adapter 失败语义补充到 output gallery

- Title：Add OpenAI-compatible failure evidence examples
- Background：真实 backend 最常见问题不是 happy path，而是 401、unknown model、timeout、connection refused 和 malformed response。
- Scope：扩展示例输出页或失败案例手册，给出每类失败的 status/body/events/metrics/evidence 观察方式。
- Out of scope：不接真实服务，不增加复杂 retry。
- Acceptance criteria：至少覆盖 `upstream_authentication_failed` 和 `upstream_timeout`；每个案例至少有一个命令和一个示例输出。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`documentation`、`real-backend`、`evidence`
- Difficulty：M

### Issue 4：vLLM adapter follow-up lab

- Title：Create a vLLM follow-up lab using OpenAI-compatible mode
- Background：vLLM 已经有设计页，但贡献者需要一个小步迁移 lab，知道如何从 fake upstream 走到本地 vLLM。
- Scope：新增或扩展 lab，说明 vLLM OpenAI server 启动方式、模型前置条件、base URL、metrics 对照和失败排查。
- Out of scope：不要求 CI 跑 GPU，不把 vLLM 变成默认依赖。
- Acceptance criteria：mock quickstart 不变；lab 明确前置条件；能说明哪些步骤只能手动验证。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`lab`、`real-backend`、`vllm`
- Difficulty：M

### Issue 5：SGLang adapter follow-up lab

- Title：Create an SGLang migration lab outline
- Background：SGLang 和 vLLM 都能作为 OpenAI-compatible 迁移目标，但教学重点不一样。
- Scope：补 SGLang lab outline，强调结构化生成、runtime 差异、模型支持和证据口径。
- Out of scope：不实现完整 SGLang adapter。
- Acceptance criteria：页面能回答“为什么它适合做迁移目标”“和 vLLM 教学差异是什么”“要观察哪些指标”。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`lab`、`real-backend`、`sglang`
- Difficulty：M

### Issue 6：adapter smoke 加入 release evidence 摘要

- Title：Surface adapter smoke status in evidence packet review
- Background：OpenAI-compatible smoke 是可选进阶证据，但 release reviewer 需要知道它是否采集、是否部分缺失。
- Scope：在 evidence packet 中保留 openai-compatible status，并在文档说明它不会阻断默认 quickstart，但 adapter 改动时应作为验证证据。
- Out of scope：不把 adapter smoke 变成所有 PR 的必跑项。
- Acceptance criteria：`make infra-evidence` 生成的 Markdown 能看到 adapter section 或说明未采集；脚本测试覆盖 secret 不回显。
- Validation commands：`PYTHON=.venv/bin/python make scripts-test`、`PYTHON=.venv/bin/python make infra-evidence`
- Suggested labels：`real-backend`、`evidence`
- Difficulty：M

## Milestone 2：v0.2-observability

### Issue 1：request id 到 trace id 映射说明

- Title：Document request id to trace id mapping
- Background：当前系统用 request id 做学习型复盘，真实系统会接 trace id、span id、tenant id。
- Scope：更新 OpenTelemetry GenAI tracing 页，说明 request id 如何映射到 trace attribute，以及哪些字段不应该放入 span。
- Out of scope：不接真实 OTel collector。
- Acceptance criteria：说明当前 request id 的作用、生产系统差距、字段脱敏边界。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`observability`、`documentation`
- Difficulty：S

### Issue 2：Prometheus metrics 对照补 v0.2 观察清单

- Title：Add v0.2 metrics observation checklist
- Background：当前 metrics 页有对照表，但新贡献者需要知道改完 gateway/inference 后最少看哪些指标。
- Scope：补一张 checklist，覆盖 request total、failed total、fallback、token counters、stream success、adapter smoke。
- Out of scope：不重命名现有指标。
- Acceptance criteria：每个指标都有“何时变化”“异常时先查哪里”。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`observability`、`metrics`、`good first issue`
- Difficulty：S

### Issue 3：events timeline 示例升级

- Title：Add event timeline examples for success and failure
- Background：读者常能看到 `/events`，但不一定知道哪些事件构成完整 timeline。
- Scope：在 output gallery 或 One Request Journey 中补 success、401、unknown model、upstream timeout 的 timeline 示例。
- Out of scope：不新增事件类型，除非已有输出无法表达。
- Acceptance criteria：每个 timeline 都能用 request id 串起 header、events 和 metrics。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`observability`、`evidence`
- Difficulty：M

### Issue 4：gateway upstream health 观察页

- Title：Explain upstream health checks in gateway evidence
- Background：Gateway health 很容易被误读成“模型质量正常”，但它只说明 upstream 连通和配置状态。
- Scope：补充 gateway health 文档，解释 healthy/unhealthy、fallback、events、metrics 的关系。
- Out of scope：不实现生产级 active/passive health checker。
- Acceptance criteria：页面包含至少一个 upstream down 示例和一个 fallback 示例。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`gateway`、`observability`
- Difficulty：M

### Issue 5：OTel GenAI semantic conventions 版本记录

- Title：Version the OpenTelemetry GenAI mapping table
- Background：GenAI semantic conventions 仍可能变化，学习项目应该告诉读者“当前映射是版本化设计，不是永久标准”。
- Scope：在 tracing 设计页加入 mapping version、字段来源、未来迁移策略。
- Out of scope：不追最新草案到每个字段。
- Acceptance criteria：读者能区分项目字段、OTel 字段和未来待确认字段。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`observability`、`documentation`
- Difficulty：S

### Issue 6：live site 可观测入口检查

- Title：Extend live-site check for observability pages
- Background：公开站点上线后，observability、output gallery、one request journey 是高价值入口，不能悄悄断链。
- Scope：更新 `scripts/live_site_check.py` 核心路径，覆盖 tracing、metrics、evidence packet 和 failure map。
- Out of scope：不检查所有 150+ 页面。
- Acceptance criteria：live-site-check 能报告这些入口是否可达；脚本测试同步更新。
- Validation commands：`PYTHON=.venv/bin/python make scripts-test`、`PYTHON=.venv/bin/python make live-site-check`
- Suggested labels：`observability`、`ci`
- Difficulty：M

## Milestone 3：v0.2-eval-gate

### Issue 1：release_review 文档化

- Title：Document evidence packet release_review gate
- Background：evidence packet 已能汇总证据，但读者需要更清楚地区分 `pass`、`warn`、`block`、`incomplete`。
- Scope：更新 evidence packet 页面、release brief 页面和 PR 复盘模板，说明 gate 的来源和限制。
- Out of scope：不把 `pass` 解释成生产发布许可。
- Acceptance criteria：每个 gate 都有解释、示例和下一步动作。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`eval`、`evidence`、`documentation`
- Difficulty：S

### Issue 2：eval block 复现训练

- Title：Make eval regression block reproducible from commands
- Background：案例页解释了 eval regression，但贡献者更需要一个可复现练习，能触发 block 并写进 evidence packet。
- Scope：补充 lab 或 case，给出触发命令、compare 输出、release recommendation、evidence packet 变化。
- Out of scope：不增加大型 benchmark。
- Acceptance criteria：至少包含一个命令和一段示例 JSON/Markdown 输出；能说明如何修复或回滚。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`eval`、`lab`
- Difficulty：M

### Issue 3：missing eval evidence 不允许 silent pass

- Title：Test incomplete release evidence when eval comparison is missing
- Background：公开复盘最危险的情况是 eval 没跑完，但摘要看起来像通过。
- Scope：为 evidence packet 增加或维护测试，确保缺少 eval comparison 时 gate 是 `incomplete`。
- Out of scope：不改变 strict mode 的错误策略。
- Acceptance criteria：脚本测试覆盖 missing eval；Markdown 显示 next action。
- Validation commands：`PYTHON=.venv/bin/python make scripts-test`
- Suggested labels：`eval`、`evidence`
- Difficulty：S

### Issue 4：finetune lineage 缺失门禁

- Title：Gate incomplete finetune export lineage in evidence packet
- Background：训练产物如果不能追溯 dataset/checkpoint，就不适合进入公开复盘。
- Scope：确保 export manifest 缺失或 lineage 字段缺失时，release review 不会 pass。
- Out of scope：不实现真实训练平台。
- Acceptance criteria：测试覆盖 missing export manifest、missing lineage field、export non-success。
- Validation commands：`PYTHON=.venv/bin/python make scripts-test`
- Suggested labels：`finetune`、`eval`、`evidence`
- Difficulty：M

### Issue 5：release brief 接入 release_review

- Title：Use release_review in generated release brief
- Background：release brief 现在主要读 summary 和 eval recommendation；v0.2 应该直接展示 evidence packet 的聚合判断。
- Scope：更新 `scripts/build_release_brief.py`，在 Runtime Evidence 或 Public Release Gate 中展示 `release_review.gate`、known risks、next actions。
- Out of scope：不改变 release brief 的全部结构。
- Acceptance criteria：脚本测试覆盖 pass/warn/block/incomplete；Markdown 能读出 gate。
- Validation commands：`PYTHON=.venv/bin/python make scripts-test`、`PYTHON=.venv/bin/python make release-brief`
- Suggested labels：`eval`、`evidence`、`ci`
- Difficulty：M

### Issue 6：PR template 加 evidence gate 字段

- Title：Ask contributors to paste release review gate in PRs
- Background：外部贡献者容易只写“tests passed”，reviewer 还要追问证据是否完整。
- Scope：更新 PR template，增加 `release_review.gate`、主要 known risk、验证命令字段。
- Out of scope：不要求 docs-only PR 跑 full infra-release。
- Acceptance criteria：模板能区分 docs-only、code-only、cross-service 三类验证。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`community`、`eval`、`good first issue`
- Difficulty：S

## Milestone 4：v0.2-community-feedback

### Issue 1：把 8 个 starter issue 升级为 v0.2 seeds

- Title：Refresh starter issues for v0.2 contributors
- Background：v0.1 已有首批 issue，v0.2 需要更贴近真实运行证据和迁移锚点。
- Scope：从本页选择 8 个适合 first-time contributor 的 issue，生成 `.tmp/launch/github-issues/*.md` 或更新 starter issues 文档。
- Out of scope：不一次性创建过多 GitHub issue。
- Acceptance criteria：每个 issue 有背景、文件、验收、命令、label、难度。
- Validation commands：`PYTHON=.venv/bin/python make launch-pack`
- Suggested labels：`community`、`good first issue`
- Difficulty：M

### Issue 2：贡献者 evidence packet 模板

- Title：Add contributor evidence packet snippet template
- Background：贡献者可能生成了证据包，但不知道在 PR 或 issue 中贴哪些字段。
- Scope：在 community 或 workshop 页补一个可复制片段，包含 release review、request id、eval recommendation、finetune lineage 和风险说明。
- Out of scope：不要求上传 `.tmp/` 原始目录。
- Acceptance criteria：模板说明哪些字段可以公开，哪些必须脱敏。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`community`、`evidence`、`good first issue`
- Difficulty：S

### Issue 3：学习问题到 FAQ 的月度流程

- Title：Document monthly learning-question triage
- Background：公开项目增长后，重复问题应该进入 FAQ、troubleshooting 或 lab，而不是散在 issue 评论里。
- Scope：更新维护者节奏页，定义每月如何整理 learning question、如何合并重复、如何转成 docs PR。
- Out of scope：不引入复杂项目管理系统。
- Acceptance criteria：流程包含 label、筛选规则、输出位置和验证命令。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`community`、`documentation`
- Difficulty：S

### Issue 4：README 下一阶段状态保持简洁

- Title：Keep README first screen aligned with v0.2 status
- Background：README 第一屏不能变成目录堆叠，但也要让新访客知道项目正在向公开增长推进。
- Scope：保留 120 行内的启动路径，补 v0.2 入口、release review 和学习边界。
- Out of scope：不把完整路线图塞回 README。
- Acceptance criteria：README 第一屏能回答 what/why/start/evidence/boundary；详细入口仍下沉到 docs。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`documentation`、`community`
- Difficulty：S

### Issue 5：共学反馈转 issue 的示例

- Title：Add examples for turning workshop feedback into issues
- Background：共学反馈常常是“某页看不懂”，需要维护者把它转成可验收任务。
- Scope：在 workshop 或 community 页补 3 个示例：文档解释不足、命令失败、证据看不懂。
- Out of scope：不要求真实用户数据。
- Acceptance criteria：每个示例包含原始反馈、拆解方式、建议文件、验收标准。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`community`、`workshop`
- Difficulty：S

### Issue 6：公开发布后 30 天复盘

- Title：Create a 30-day public growth review template
- Background：首发后如果不复盘，项目会逐渐变成无人维护的静态站。
- Scope：新增或更新发布页模板，记录访问入口、issues、PR、Dependabot、失败案例、读者卡点和下一轮优先级。
- Out of scope：不引入外部 analytics。
- Acceptance criteria：模板能直接用于月度维护；不会要求收集个人隐私数据。
- Validation commands：`PYTHON=.venv/bin/python make docs-quality`
- Suggested labels：`community`、`publication`
- Difficulty：S

## 推荐创建顺序

如果只创建第一批 8 个 issue，建议按这个顺序：

1. `Document INFERENCE_BACKEND and OpenAI-compatible aliases`
2. `Document evidence packet release_review gate`
3. `Add v0.2 metrics observation checklist`
4. `Add event timeline examples for success and failure`
5. `Test incomplete release evidence when eval comparison is missing`
6. `Ask contributors to paste release review gate in PRs`
7. `Add contributor evidence packet snippet template`
8. `Create a vLLM follow-up lab using OpenAI-compatible mode`

这 8 个任务覆盖 docs、lab、real-backend、observability、eval、community 和 good-first-issue，不需要一次性承诺大迁移。

## 验收口径

v0.2 任务进入合并前，至少满足：

- 不破坏 `make quickstart`
- 不让真实 backend 成为默认路径
- 新行为有测试或可运行 smoke
- 新文档有命令、输出或证据字段
- `PYTHON=.venv/bin/python make docs-quality` 通过
- 跨服务改动跑 `PYTHON=.venv/bin/python make infra-smoke`
- 发布前跑 `PYTHON=.venv/bin/python make infra-release` 和 `npm run docs:build`

## 下一步

- 如果你想先跑通项目，从 [15 分钟 Quickstart](/quickstart/15-minute-demo) 开始。
- 如果你想理解请求链路，看 [One Request Journey](/00-overview/16-one-request-journey)。
- 如果你想参与贡献，看 [社区贡献路径](/community/00-overview) 和 [First PR Playbook](/community/01-first-pr-playbook)。
- 如果你想接真实后端，看 [OpenAI-compatible Backend Adapter](/12-production-migration/09-openai-compatible-backend-adapter)。
