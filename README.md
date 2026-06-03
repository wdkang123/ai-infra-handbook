# AI Infra Handbook

[![CI](https://github.com/wdkang123/ai-infra-handbook/actions/workflows/ci.yml/badge.svg)](https://github.com/wdkang123/ai-infra-handbook/actions/workflows/ci.yml)
[![Docs Pages](https://github.com/wdkang123/ai-infra-handbook/actions/workflows/docs-pages.yml/badge.svg)](https://github.com/wdkang123/ai-infra-handbook/actions/workflows/docs-pages.yml)
[![Release](https://img.shields.io/github/v/release/wdkang123/ai-infra-handbook?label=release)](https://github.com/wdkang123/ai-infra-handbook/releases/latest)
[![MIT License](https://img.shields.io/badge/license-MIT-green.svg)](./LICENSE)

![AI Infra Handbook social preview](./docs/public/og-image.png)

> 面向后端、平台和 AI 应用开发者的 AI Infra 工程学习手册：用四个本地模块跑通一次 LLM 请求、网关治理、评测建议、训练资产 lineage、release review 和 evidence packet。

**English summary:** AI Infra Handbook is a runnable learning project for backend, platform, and AI application developers. It explains the minimum AI infrastructure path with local services, request evidence, eval reports, training manifests, and migration notes. It is not a production platform.

在线入口：

- 文档站：https://wdkang123.github.io/ai-infra-handbook/
- 最新 release：https://github.com/wdkang123/ai-infra-handbook/releases/tag/v0.2.0-public-growth
- v0.1.0 release：https://github.com/wdkang123/ai-infra-handbook/releases/tag/v0.1.0-learning-site
- Good first issues：https://github.com/wdkang123/ai-infra-handbook/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22

## 为什么值得跑

很多 AI Infra 教程会从 vLLM、Gateway、Tracing 或 Eval 的概念开始讲，但新手最容易卡住的不是术语，而是“这些东西在一条请求里到底怎么连起来”。这个仓库故意保留一个小而完整的学习系统：默认 mock、不需要 GPU、不需要真实 key，但每一步都会留下 request id、events、metrics、eval report、manifest 和 evidence packet。

跑完之后，你不是只得到一个网页或几段摘要，而是能拿着本地输出解释：请求进了哪里、网关做了什么、推理服务返回了什么、评测怎么给发布建议、训练产物如何追溯、证据包为什么不能替代生产观测。

## 适合谁

- 想从“会调模型 API”进阶到理解 serving、gateway、evaluation、finetune asset 和 observability 的开发者。
- 想在本地看到 request id、events、metrics、eval report、manifest 和 evidence packet 如何串起来的人。
- 想把学习过程公开分享，或者给这个仓库提第一个 PR 的读者。

不适合：想直接拿来承载生产流量、接真实用户数据、替代生产网关或跳过本地验证直接接线上模型的人。这个仓库保留学习型 mock 默认路径，OpenAI-compatible / vLLM / SGLang 只作为可选进阶迁移路径。

## 15 分钟能跑出什么

一次 Quickstart 会跑通四件事：

- `inference-service`：OpenAI-compatible 风格的 chat completion / streaming / metrics / events。
- `ai-gateway`：鉴权、模型路由、限流、fallback、request id、upstream health。
- `eval-module`：生成 eval report、sample analysis 和 release recommendation。
- `finetune-demo`：生成 toy dataset registry、run manifest、export manifest 和 lineage 证据。

跑完后你会得到 `.tmp/smoke/` 下的运行证据，以及 `.tmp/evidence/evidence_packet.md` 汇总复盘材料。

## 最小系统图

```mermaid
flowchart LR
  Client["curl / SDK"] --> Gateway["ai-gateway<br/>auth / routing / request id"]
  Gateway --> Serving["inference-service<br/>chat completion / stream"]
  Gateway --> Events["events + metrics"]
  Serving --> Events
  Serving --> Eval["eval-module<br/>report / recommendation"]
  Finetune["finetune-demo<br/>manifest / lineage"] --> Eval
  Events --> Evidence["evidence packet"]
  Eval --> Evidence
  Finetune --> Evidence
```

## Quickstart

第一次 clone 后先跑这一条。它会安装依赖、启动本地 smoke、生成 evidence packet，并留下可继续手动请求的 inference / gateway 服务。

```bash
python3 scripts/doctor.py
python3 -m venv .venv
PYTHON=.venv/bin/python make quickstart
```

成功后重点看这些证据：

| 证据 | 你能验证什么 |
| --- | --- |
| `x-request-id` | 一次请求是否能跨 gateway / inference 复盘 |
| `/events/requests/{request_id}` | 鉴权、路由、upstream attempt、成功或失败时间线 |
| `/metrics` | 请求数、失败数、fallback、token 计数是否变化 |
| `.tmp/smoke/eval/compare.md` | eval 是否给出 pass / warn / block 建议 |
| `.tmp/smoke/finetune/export_manifest.json` | 训练导出资产是否能追溯 lineage |
| `.tmp/evidence/evidence_packet.md` | Release Review Summary、缺失证据、公开复盘材料是否能被汇总 |

下一步建议先看这几页：

1. [15 分钟 Quickstart](./docs/quickstart/15-minute-demo.md)：照着命令跑出第一批真实输出。
2. [One Request Journey](./docs/00-overview/16-one-request-journey.md)：看一条请求如何穿过最小 AI Infra 系统。
3. [示例输出与证据库](./docs/13-output-gallery/00-overview.md)：对照你本地生成的 evidence 判断是否跑对。
4. [v0.2 公开增长路线图](./docs/08-publication/18-v0-2-roadmap.md)：看下一阶段真实 backend、observability、eval gate 和社区反馈怎么拆成可贡献任务。

更多学习路线、共学材料、贡献入口和生产迁移说明已经下沉到 [文档站](./docs/00-overview/02-learning-route.md)。

## 文档站

这套 Markdown 已经可以直接挂成一个本地学习站：

```bash
nvm use
npm install
npm run docs:dev
```

`nvm use` 会读取仓库里的 `.nvmrc`，当前推荐 Node 22。

然后打开：

- `http://localhost:5173`

如果你想构建静态站：

```bash
npm run docs:build
npm run docs:preview
```

如果你准备部署到 GitHub Pages，请看：

- [GitHub Pages 发布指南](./docs/08-publication/01-github-pages.md)

## 质量检查

第一次准备开发时，先装 Python 项目依赖和开发工具：

```bash
PYTHON=.venv/bin/python make infra-dev-install
```

如果你想记录本地端口或配置路径，可以参考 `.env.example`。  
真实 `.env` 文件已被 `.gitignore` 忽略，不要把真实密钥写进仓库。

日常改完代码和文档后，先跑：

```bash
PYTHON=.venv/bin/python make infra-check
```

这会检查 Python lint、四个项目的单元测试、文档质量检查，以及文档站构建。

公开上传或发 PR 前，建议先跑安全检查：

```bash
PYTHON=.venv/bin/python make security-check
```

它只扫描 Git 候选入库文件，重点检查高置信密钥、私钥、连接串、本机路径、个人痕迹和不适合公开提交的文件类型。

如果你想用一条命令完成公开上传前的主要检查，可以跑：

```bash
PYTHON=.venv/bin/python make public-check
```

这会先跑 `security-check` 和 `infra-check`，再检查构建产物里的 `sitemap.xml`、`llms.txt`、OG 图和核心页面 canonical / `og:url`。

如果 GitHub Pages 已经部署完成，可以再跑线上入口检查：

```bash
PYTHON=.venv/bin/python make live-site-check
```

它会确认线上首页、Quickstart、One Request Journey、核心 landing pages、`sitemap.xml`、`llms.txt`、OG 图、release 和 Good First Issues 入口可达。

改到跨服务链路时，再跑：

```bash
PYTHON=.venv/bin/python make infra-smoke
```

如果改到真实 backend adapter、vLLM / SGLang 迁移入口，或想在没有真实 key/GPU 的情况下验证 OpenAI-compatible 契约，再跑：

```bash
PYTHON=.venv/bin/python make openai-compatible-smoke
```

如果你想把本轮 smoke 输出整理成可分享的复盘材料，再跑：

```bash
PYTHON=.venv/bin/python make infra-evidence
```

如果你想把学习站结构整理成可分享的课程地图，再跑：

```bash
PYTHON=.venv/bin/python make docs-inventory
```

如果你想把课程主线整理成可带练模块，再跑：

```bash
PYTHON=.venv/bin/python make course-catalog
```

如果你想把课程地图和运行证据合成公开发布摘要，再跑：

```bash
PYTHON=.venv/bin/python make release-brief
```

如果你想把课程目录和发布摘要整理成可带练共学包，再跑：

```bash
PYTHON=.venv/bin/python make workshop-packet
```

如果你想把课程模块整理成可测评题目、证据要求和评分标准，再跑：

```bash
PYTHON=.venv/bin/python make assessment-pack
```

如果你想把发布摘要和测评弱点整理成首批 GitHub issue 种子，再跑：

```bash
PYTHON=.venv/bin/python make roadmap-pack
```

如果你想把 release notes、首批 issue、标签规范和发布后检查表整理成首发运营包，再跑：

```bash
PYTHON=.venv/bin/python make launch-pack
```

## 当前项目状态

当前四个项目已经形成最小可运行闭环：

1. `inference-service`：最小服务骨架、`/health`、`/metrics`、可按事件类型/请求/模型过滤的 `/events`、`/events/summary`、`/events/requests`、`/events/requests/{request_id}`、`/v1/models`、`/v1/chat/completions`、最小 `stream=true` SSE、`x-request-id`、OpenAI-compatible engine adapter、结构化错误语义、mock token usage 估算
2. `ai-gateway`：鉴权、模型路由、模型列表、代理、限流、最小 streaming 透传、`x-request-id` 贯穿、最小 upstream 健康探测、默认 fallback 示例、fallback metrics、可过滤的 `/events`、`/events/summary`、`/events/failures`、`/events/requests` 和 `/events/requests/{request_id}` 结构化事件、`x-upstream-model` / `x-fallback-used` / `x-cache` 可观察 header
3. `eval-module`：`run / compare / leaderboard / list-runs / list-comparisons / list-tasks` CLI、runner factory、JSON/Markdown 报告、run/comparison bundle、sample outputs、sample summary、sample analysis、history 落盘、带 task summaries 的 run index、comparison index verdict/recommendation/task 聚合、带 backend/few-shot 过滤和分组视图的最小 leaderboard、best/latest 文件追踪、最小阈值、task 一致性校验、release recommendation
4. `finetune-demo`：`train / save / export / list-runs / list-datasets / diff-datasets / list-exports` CLI、mock 训练产物、run/export manifest、checkpoint index、artifacts bundle、history、数据集结构校验、dataset registry 查询/过滤/重复统计/diff、dataset version、dataset role stats、trainer/export lineage、带 run/checkpoint manifest pointer 和 model/dataset summaries 的 run index、带 export manifest pointer/status/duration/model/dataset summaries 的 export index

根级 `Makefile` 和 smoke 也已经能打通 `gateway / inference / eval / finetune` 的最小联调链路。
另外，`scripts/docs_quality_check.py` 会检查 Markdown 内链与 heading 锚点、H1 结构、VitePress nav/sidebar 路由、首页配置与 Vue 组件链接、README 关键入口和首页文档页统计，避免文档站在持续扩展中慢慢漂移。
`scripts/build_evidence_packet.py` 会把 `.tmp/smoke` 里的服务快照、eval 报告和 finetune 产物汇总成 JSON / Markdown 证据包，方便公开演示和 PR 复盘。
`scripts/build_learning_inventory.py` 会扫描 `docs/`，把章节、页面、课程主线、内容信号和 Makefile 目标汇总成 JSON / Markdown 学习站清单，方便 GitHub 发布、共学带练和课程维护。
`scripts/build_course_catalog.py` 会读取学习站清单，把 7 条主线整理成 JSON / Markdown 课程目录，方便讲师、学习小组和公开演示复用同一份带练材料。
`scripts/build_release_brief.py` 会把学习站清单和证据包合成 JSON / Markdown 发布摘要，方便 GitHub 首发、PR 复盘和公开演示。
`scripts/build_workshop_packet.py` 会把课程目录和发布摘要合成 JSON / Markdown 共学包，方便讲师安排议程、拆分模块、布置学习者交付和收集复盘问题。
`scripts/build_assessment_pack.py` 会把课程目录和共学包合成 JSON / Markdown 测评包，方便按模块生成题目、证据要求、rubric 和 Capstone 追问。
`scripts/build_roadmap_pack.py` 会把发布摘要和测评包合成 JSON / Markdown 路线图包，方便整理首批 GitHub issue 种子、推荐 label、验收标准和验证命令。
`scripts/build_launch_pack.py` 会把发布摘要和路线图包合成 JSON / Markdown 首发运营包，并生成 `.tmp/launch/github-issues/*.md` 单条 issue 草稿，方便统一 release notes、starter issues、标签规范和发布后复盘清单。

## 核心学习入口

README 第一屏只保留启动路径；完整学习入口放在这里，方便公开读者和贡献者按目标进入。

- 新手路径：[从 0 到 1](./docs/00-overview/00-zero-to-one.md)、[学习路线图](./docs/00-overview/02-learning-route.md)、[课程大纲](./docs/00-overview/12-course-syllabus.md)、[项目成熟度地图](./docs/00-overview/14-project-maturity-map.md)、[两周学习计划](./docs/00-overview/15-two-week-learning-plan.md)
- 可运行主线：[One Request Journey](./docs/00-overview/16-one-request-journey.md)、[深度实战](./docs/07-hands-on-labs/00-overview.md)、[公开发布验收 Lab](./docs/07-hands-on-labs/06-public-release-readiness-lab.md)、[案例复盘](./docs/11-case-studies/00-overview.md)
- 验证与证据：[学习自测](./docs/10-assessments/00-overview.md)、[生成测评包](./docs/10-assessments/06-generated-assessment-pack.md)、[示例输出](./docs/13-output-gallery/00-overview.md)、[Evidence Packet](./docs/13-output-gallery/07-generated-evidence-packet.md)
- 共学与发布：[共学套件](./docs/14-workshop-kit/00-overview.md)、[生成共学包](./docs/14-workshop-kit/07-generated-workshop-packet.md)、[生产迁移](./docs/12-production-migration/00-overview.md)、[路线图包](./docs/08-publication/05-generated-roadmap-pack.md)、[首发运营包](./docs/08-publication/13-generated-launch-pack.md)、[发布清单](./PUBLICATION_CHECKLIST.md)
- 参考索引：[API Surface](./docs/09-reference/05-api-surface.md)、[CLI Surface](./docs/09-reference/06-cli-surface.md)、[验证矩阵](./docs/09-reference/07-validation-matrix.md)、[学习站清单](./docs/09-reference/08-learning-inventory.md)、[发布摘要](./docs/09-reference/09-release-brief.md)、[课程目录](./docs/09-reference/10-course-catalog.md)

## 深度实战

为了让这个仓库更适合公开学习和分享，文档站现在新增了 5 个 lab：

1. [Serving 可观测性 Lab](./docs/07-hands-on-labs/01-serving-observability-lab.md)
2. [Gateway 韧性 Lab](./docs/07-hands-on-labs/02-gateway-resilience-lab.md)
3. [Eval 发布门禁 Lab](./docs/07-hands-on-labs/03-eval-release-gate-lab.md)
4. [Finetune 复现资产 Lab](./docs/07-hands-on-labs/04-finetune-reproducibility-lab.md)
5. [系统 Capstone 与验收 Rubric](./docs/07-hands-on-labs/05-capstone-review-rubric.md)
6. [公开发布验收 Lab](./docs/07-hands-on-labs/06-public-release-readiness-lab.md)

这些 lab 的目标不是堆更多概念，而是让读者能按任务完成观察、改动、验证和复盘。

## 学习自测

为了让这个学习站更适合分享给别人，文档站新增了一组阶段自测：

- [系统地图自测](./docs/10-assessments/01-system-map-check.md)
- [Serving 与 Gateway 自测](./docs/10-assessments/02-serving-gateway-quiz.md)
- [Eval 与 Finetune 自测](./docs/10-assessments/03-eval-finetune-quiz.md)
- [Capstone 答辩稿](./docs/10-assessments/04-capstone-defense.md)
- [参考答案与讲解](./docs/10-assessments/05-answer-key.md)
- [自动生成测评包](./docs/10-assessments/06-generated-assessment-pack.md)

这些自测用于判断读者是否已经能讲清系统边界、请求链路、失败路径、产物复现和下一步改进方案。

## 案例复盘

为了让读者不只会读概念和跑命令，文档站新增了一组跨项目案例：

- [请求失败排查案例](./docs/11-case-studies/01-request-incident-walkthrough.md)
- [模型发布判断案例](./docs/11-case-studies/02-model-release-decision-walkthrough.md)
- [训练产物复现案例](./docs/11-case-studies/03-finetune-to-eval-asset-lineage.md)

这些案例把 request id、事件摘要、eval sample analysis、comparison、checkpoint index、dataset registry 和 export lineage 串成可以复盘的工程故事。

## 示例输出与证据库

为了让读者跑完命令后知道“该看什么、怎么看、怎么复盘”，文档站新增了一组输出证据页面：

- [示例输出与证据库总览](./docs/13-output-gallery/00-overview.md)
- [Serving 与 Gateway 输出证据](./docs/13-output-gallery/01-serving-gateway-evidence.md)
- [Eval 报告证据](./docs/13-output-gallery/02-eval-report-evidence.md)
- [Finetune 产物证据](./docs/13-output-gallery/03-finetune-artifact-evidence.md)
- [端到端复盘证据包](./docs/13-output-gallery/04-end-to-end-review-packet.md)
- [失败症状到证据地图](./docs/13-output-gallery/05-failure-evidence-map.md)
- [公开演示脚本](./docs/13-output-gallery/06-public-demo-script.md)
- [自动生成证据包](./docs/13-output-gallery/07-generated-evidence-packet.md)
- [OpenAI-compatible Smoke 输出证据](./docs/13-output-gallery/08-openai-compatible-smoke-evidence.md)

这些页面补上了公开学习站最容易缺的一层：不只告诉读者怎么跑，还告诉读者哪些输出能作为工程证据，并且可以用 `make infra-evidence` 自动生成一份复盘材料。

## 共学与公开分享套件

为了让这个项目更适合发到 GitHub、组织学习小组、做公开演示和吸收贡献，文档站新增了一组共学材料：

- [共学与公开分享套件总览](./docs/14-workshop-kit/00-overview.md)
- [讲师与带练指南](./docs/14-workshop-kit/01-facilitator-guide.md)
- [学习者工作簿](./docs/14-workshop-kit/02-learner-workbook.md)
- [学习小组议程](./docs/14-workshop-kit/03-study-group-agenda.md)
- [复盘与评审模板](./docs/14-workshop-kit/04-review-templates.md)
- [贡献者协作手册](./docs/14-workshop-kit/05-contribution-playbook.md)
- [GitHub 发布计划](./docs/14-workshop-kit/06-github-release-plan.md)
- [自动生成共学包](./docs/14-workshop-kit/07-generated-workshop-packet.md)
- [自动生成测评包](./docs/10-assessments/06-generated-assessment-pack.md)
- [自动生成路线图包](./docs/08-publication/05-generated-roadmap-pack.md)
- [自动生成首发运营包](./docs/08-publication/13-generated-launch-pack.md)

这些页面把“个人自学”继续推进成“可以带别人学、可以收反馈、可以持续迭代”的公开项目形态。

## 生产迁移路线

如果你已经跑通学习型闭环，下一步可以看：

- [生产迁移路线总览](./docs/12-production-migration/00-overview.md)
- [Serving 后端迁移](./docs/12-production-migration/01-serving-backend-migration.md)
- [Gateway 平台化加固](./docs/12-production-migration/02-gateway-platform-hardening.md)
- [Eval 评测系统迁移](./docs/12-production-migration/03-eval-judge-dashboard-migration.md)
- [Finetune 真实训练迁移](./docs/12-production-migration/04-finetune-real-training-migration.md)
- [vLLM Adapter 设计](./docs/12-production-migration/05-vllm-adapter-design.md)
- [OpenTelemetry GenAI Tracing 设计](./docs/12-production-migration/06-opentelemetry-genai-tracing.md)
- [Prometheus Metrics 对照表](./docs/12-production-migration/07-prometheus-metrics-map.md)
- [SGLang 迁移对比](./docs/12-production-migration/08-sglang-migration-notes.md)

这些页面不会把当前项目说成生产平台，而是说明如何保留接口、观测、manifest 和验证，再逐步替换真实后端、平台策略、judge/dashboard 和训练执行。

## 参考资料

为了让读者在学习中少迷路，文档站也补了一组随查随用的参考页：

- [命令速查](./docs/09-reference/01-command-cheatsheet.md)
- [概念到代码索引](./docs/09-reference/02-concept-to-code-index.md)
- [产物与文件索引](./docs/09-reference/03-artifacts-and-files.md)
- [常见排障手册](./docs/09-reference/04-troubleshooting.md)
- [API Surface 速查](./docs/09-reference/05-api-surface.md)
- [CLI Surface 速查](./docs/09-reference/06-cli-surface.md)
- [验证矩阵](./docs/09-reference/07-validation-matrix.md)
- [学习站清单生成器](./docs/09-reference/08-learning-inventory.md)
- [发布摘要生成器](./docs/09-reference/09-release-brief.md)
- [课程目录生成器](./docs/09-reference/10-course-catalog.md)
- [自动生成共学包](./docs/14-workshop-kit/07-generated-workshop-packet.md)
- [自动生成测评包](./docs/10-assessments/06-generated-assessment-pack.md)
- [自动生成路线图包](./docs/08-publication/05-generated-roadmap-pack.md)
- [自动生成首发运营包](./docs/08-publication/13-generated-launch-pack.md)

## 仓库结构

- `docs/`：学习手册正文和文档站内容
- `projects/`：项目代码与实验
- `scripts/`：质量检查、证据包、课程目录和发布材料生成器
- `tasks/`：脱敏后的任务卡、研究记录、评审记录和演进工作台
- `prompts/`：脱敏后的 AI 协作提示词和任务执行模板
- `.github/`：CI、Pages workflow、issue templates 和 PR template
- `llms.txt` / `docs/public/llms.txt`：面向搜索、AI 工具和公开分享的核心入口清单
- `PUBLICATION_CHECKLIST.md`：公开发布前检查清单
- `SECURITY.md`：安全边界、密钥处理约定和报告方式

为了让公开仓库既丰富又安全，任务卡和提示词可以在脱敏后公开；临时交接文档、个人本机路径、运行输出、缓存、模型权重、日志和真实 `.env` 不会作为公开内容提交。对应规范见 [公开仓库卫生规范](./docs/08-publication/06-public-repo-hygiene.md)。

## 贡献和发布

- [贡献指南](./CONTRIBUTING.md)
- [行为准则](./CODE_OF_CONDUCT.md)
- [安全说明](./SECURITY.md)
- [公开发布清单](./PUBLICATION_CHECKLIST.md)
- [更新日志](./CHANGELOG.md)
- [v0.1.0-learning-site Release](https://github.com/wdkang123/ai-infra-handbook/releases/tag/v0.1.0-learning-site)
- [Good First Issues](https://github.com/wdkang123/ai-infra-handbook/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22)
- [MIT License](./LICENSE)
- [内容写作规范](./docs/08-publication/02-content-style-guide.md)
- [公开路线图](./docs/08-publication/03-public-roadmap.md)
- [GitHub 仓库设置建议](./docs/08-publication/04-repository-settings.md)
- [维护节奏与运营清单](./docs/08-publication/08-maintainer-rhythm.md)
- [Issue 分类与标签策略](./docs/08-publication/09-issue-triage-and-labels.md)
- [v0.1 首发发布手册](./docs/08-publication/10-v0-1-release-playbook.md)
- [首批公开 Issues 草稿（可复制模板）](./docs/08-publication/11-first-public-issues.md)
- [v0.1 Release Notes 草稿（历史模板）](./docs/08-publication/12-v0-1-release-notes-draft.md)
- [Starter Issues](./docs/08-publication/15-starter-issues.md)
- [v0.1.0 Release Notes](./docs/08-publication/16-v0-1-release-notes.md)
- [社区贡献路径](./docs/community/00-overview.md)
- [First PR Playbook](./docs/community/01-first-pr-playbook.md)
- [公开数据与证据规范](./docs/community/02-safe-data-and-evidence.md)
- [维护者 Triage 节奏](./docs/community/03-triage-and-maintainer-rhythm.md)
- [自动生成首发运营包](./docs/08-publication/13-generated-launch-pack.md)

## 当前状态

按公开分享目标来看，这套仓库已经从“可正式开始系统学习”推进到“公开增长态”的前半段：

- 学习手册主干已经收齐
- 本地文档站已经可用
- 四个项目的最小可运行闭环已经打通
- 15 分钟 Quickstart 已经成为第一入口
- 文档、代码、运行入口已经基本对齐
- 课程大纲、项目成熟度地图、两周学习计划、发布前验收 Lab 已经能支撑公开分享前的自查
- 示例输出与证据库已经能支撑读者按输出证据做复盘和公开演示
- 共学与公开分享套件已经能支撑学习小组、公开演示、贡献协作和 GitHub 首发计划
- `v0.1.0-learning-site` 已正式发布，首批 #9 到 #16 good first issues 已创建，community path、First PR Playbook、公开数据与证据规范、维护者 Triage 节奏、landing pages 和 `llms.txt` 已经补齐公开增长入口
- `v0.2.0-public-growth` 将 OpenAI-compatible adapter、release review、v0.2 issue seeds 和贡献者 evidence workflow 推进到可公开复盘状态
- vLLM、SGLang、OpenTelemetry GenAI、Prometheus metrics 和 Eval release gate 已经有迁移设计锚点
- release brief 已经能把 eval recommendation 映射成 pass / warn / block 的公开发布风险

所以你现在完全可以直接按文档开始学，而不是再等仓库继续长。

## 下一阶段会做什么

后续如果继续推进，重点会更偏向“真实 AI Infra 小步迁移”和“公开反馈回流”：

- 把 vLLM adapter 从设计页推进到可选实现，同时保留 mock 默认路径
- 给 gateway / inference 增加 OpenTelemetry GenAI tracing 的版本化映射
- 把当前 metrics 和真实 vLLM / SGLang runtime metrics 对齐到 Prometheus 观察清单
- 把 eval release gate 继续接入 evidence packet、CI release check 和发布 PR 模板
- 根据首批 GitHub issues 和读者反馈持续拆小任务
- 继续补真实失败案例、lab 和 evidence packet，让内容从“能读”继续变成“能验证、能贡献”
