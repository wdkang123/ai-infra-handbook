# v0.1 首发发布手册

这页用于准备第一个公开 release。

它不是要求你马上打 tag，而是把 v0.1 需要说清楚的范围、验证、发布说明和后续维护动作提前整理好。

第一个 release 的目标不是宣布项目完成，而是给读者一个稳定起点：

- 这是什么
- 能学什么
- 怎么运行
- 怎么验证
- 现在边界在哪里
- 下一步如何贡献

## v0.1 的定位

建议第一个 release 命名为：

```text
v0.1.0-learning-site
```

这个版本应该表达三件事：

| 维度 | v0.1 应该承诺什么 | v0.1 不应该承诺什么 |
| --- | --- | --- |
| 学习内容 | 有结构化学习路线、模块页、labs、案例、自测和共学材料 | 覆盖所有 AI Infra 主题 |
| 可运行代码 | 四个学习型项目能跑通最小闭环 | 等价于生产 serving、gateway、eval 或 training 平台 |
| 公开维护 | CI、Pages、模板、安全检查和维护文档齐全 | 已经有成熟社区治理 |

v0.1 的目标是让新读者可以开始系统学习，让维护者可以持续接住反馈。

## 什么时候不该打 release

如果出现下面情况，建议先不要创建 GitHub release：

| 情况 | 为什么要等 |
| --- | --- |
| `public-check` 失败 | 公网级分享前的基本门禁没过 |
| README 和网站首页说法不一致 | 新读者会不知道该信哪个入口 |
| 核心 lab 只有命令，没有验收标准 | release 后反馈会集中变成“我不知道算不算跑通” |
| 证据库没有覆盖关键输出 | 读者无法把实操结果转成复盘 |
| 安全扫描还有疑点 | 密钥、私有路径、endpoint 一旦公开成本很高 |
| release notes 承诺了未验证能力 | 会制造错误预期 |

延后 release 不是失败。
对学习型项目来说，一个可信的 v0.1 比一个匆忙的 v0.1 更有价值。

## 发布前门禁

发布前建议先跑：

```bash
nvm use 22
PYTHON=.venv/bin/python make public-check
PYTHON=.venv/bin/python make infra-smoke
PYTHON=.venv/bin/python make infra-evidence
PYTHON=.venv/bin/python make release-brief
PYTHON=.venv/bin/python make workshop-packet
PYTHON=.venv/bin/python make assessment-pack
PYTHON=.venv/bin/python make roadmap-pack
PYTHON=.venv/bin/python make launch-pack
npm audit --omit=dev --audit-level=moderate
```

如果你只是在小范围改文档，`public-check` 已经足够。

但打 release 之前，建议跑完整链路，因为 release notes 需要能说明这套学习站不仅能看，还能跑、能复盘、能组织共学、能拆路线图，并且首批 issues、默认标签和发布后检查表要能从同一份 launch pack 里复核。

如果 docs-pages 已经部署成功，release 前再补一次线上入口检查：

```bash
PYTHON=.venv/bin/python make live-site-check
```

它不替代本地门禁，只确认外部读者此刻能访问公开站点、release 和 good first issues。

## 人工检查清单

自动检查通过之后，再人工打开这些入口：

- [首页](/)
- [从 0 到 1 学习路径](/00-overview/00-zero-to-one)
- [学习路线图](/00-overview/02-learning-route)
- [最小运行手册](/00-overview/03-runbook)
- [第一次实操演练](/00-overview/04-first-walkthrough)
- [案例复盘总览](/11-case-studies/00-overview)
- [示例输出与证据库](/13-output-gallery/00-overview)
- [共学与公开分享套件](/14-workshop-kit/00-overview)
- [公开发布总览](/08-publication/00-overview)
- [维护节奏与运营清单](/08-publication/08-maintainer-rhythm)

重点看：

- 新读者是否知道第一步该做什么
- README 和首页是否没有互相矛盾
- 文档站里的核心入口是否都能从导航找到
- release 说明是否没有把学习型实现包装成生产系统
- GitHub Pages 是否返回 200

## Release Candidate 流程

真正打 tag 前，可以先按 RC 思路走一遍：

```text
本地大批量改动
  -> public-check
  -> docs build
  -> 本地 preview 人工抽查
  -> 整理 release notes 草稿
  -> 最后一次安全检查
  -> commit
  -> push main
  -> 等待 CI 和 Pages
  -> 创建 GitHub release
```

这个流程的好处是把“写内容”和“触发部署”分开。
平时可以在本地大批量推进，等到一个阶段完成后再提交和推送，减少 GitHub Pages 被频繁触发。

## Release Notes 模板

可以直接把下面这段作为 v0.1 release notes 的起点：

```text
AI Infra Handbook v0.1.0-learning-site

这是一个学习型首发版本，用于系统学习 AI Infra 的主干工程路径。

包含：
- VitePress 文档站与 GitHub Pages 发布流程
- 从 0 到 1 学习路径、课程大纲、两周学习计划和术语索引
- 四个可运行学习项目：inference-service、ai-gateway、eval-module、finetune-demo
- Hands-on labs：Serving、Gateway、Eval、Finetune、Capstone 和公开发布验收
- 案例复盘：请求失败、模型发布判断、训练产物复现、Gateway fallback/cache、Eval 退化阻断
- 示例输出与证据库：HTTP header、events、eval report、finetune manifest、失败证据和公开演示脚本
- 自动生成产物：learning inventory、course catalog、evidence packet、release brief、workshop packet、assessment pack、roadmap pack、launch pack
- 公开协作材料：issue templates、PR template、贡献指南、安全说明、维护节奏和 issue triage

验证：
- PYTHON=.venv/bin/python make public-check
- PYTHON=.venv/bin/python make infra-smoke
- PYTHON=.venv/bin/python make release-brief
- PYTHON=.venv/bin/python make workshop-packet
- PYTHON=.venv/bin/python make assessment-pack
- PYTHON=.venv/bin/python make roadmap-pack
- PYTHON=.venv/bin/python make launch-pack
- npm audit --omit=dev --audit-level=moderate

边界：
- 这是学习项目，不是生产平台
- 默认路径使用 mock / local scaffold，便于读者复现
- 真实 serving、gateway、eval 和 training 接入请参考生产迁移章节
```

发布前要按真实验证结果删改，不要照抄未运行的命令。

## 首发后 24 小时

发布后第一天不要急着继续大改。先确认：

| 检查 | 目标 |
| --- | --- |
| README | GitHub 第一屏能解释项目定位 |
| Pages | 在线站点能访问，核心入口能打开 |
| Actions | `ci`、`docs-pages`、Dependabot 相关检查没有失败 |
| Issues | 模板可用，没有引用不存在的 labels |
| Release | release notes 能说明验证命令和学习边界 |

如果收到第一批反馈，优先把它们归类成：

- FAQ
- 排障条目
- lab 验收补充
- 示例输出补充
- 路线图 issue

## 首发后 7 天

第一周最值得做的是收集真实卡点。

不要先追求新功能，先回答：

- 哪个入口最常被问
- 哪条命令最容易失败
- 哪个概念读者最难理解
- 哪个 lab 的成功标准不够清楚
- 哪类输出证据最需要补截图或字段解释

这些反馈应该回流到：

- [常见问题 FAQ](/00-overview/10-faq)
- [常见排障手册](/09-reference/04-troubleshooting)
- [示例输出与证据库](/13-output-gallery/00-overview)
- [Issue 分类与标签策略](/08-publication/09-issue-triage-and-labels)
- [自动生成路线图包](/08-publication/05-generated-roadmap-pack)

## 首发后 30 天

一个月后可以做一次结构性复盘：

- 哪些页面被访问或反馈最多
- 哪些 issue 自然形成贡献
- 哪些 lab 仍然太难
- 哪些真实接入方向最被期待
- 是否需要打 v0.1.1 或 v0.2.0

如果已经有稳定反馈，可以考虑：

- 增加一批 good first issue
- 更新路线图
- 补一个真实接入迁移案例
- 增加一页 FAQ 或排障扩展
- 发布一个 patch release

## 是否现在就创建 GitHub release

可以，但不必急。

比较稳的做法是：

1. 先让 `main` 上的 CI 和 Pages 连续通过。
2. 确认 README、站点首页和发布总览都已经指向在线站点。
3. 先运行 [自动生成首发运营包](/08-publication/13-generated-launch-pack)，再从这页或 `.tmp/launch/launch_pack.md` 复制 release notes，按实际验证结果删改。
4. 在 GitHub Releases 页面创建 `v0.1.0-learning-site`。
5. 发布后把 release 链接补回 README 或 Changelog。

如果你还没有创建首批 roadmap issues，也可以先不打 release，先把 issue 池整理出来。

## Patch release 与回滚

首发后如果发现问题，不一定要马上做大版本。
可以按影响范围选择：

| 问题 | 推荐动作 |
| --- | --- |
| 错字、断链、描述不清 | 修复后正常合入，不一定打 patch |
| 某个 lab 命令错误 | 修复、补验证结果，考虑 `v0.1.1` |
| README 或首页误导读者 | 尽快修复，并在 changelog 说明 |
| Pages 部署失败 | 先修 workflow/base/source，再确认在线站点恢复 |
| 发现敏感信息 | 立即移除、轮换相关密钥，并按安全策略处理历史 |
| release notes 承诺过度 | 修改 release notes 或补一个澄清条目 |

如果需要回滚，先判断是“网站展示问题”还是“仓库内容问题”。
展示问题通常优先修 Pages 配置；内容问题优先发修复 PR。
不要为了回滚而丢失未复核的本地改动。

## 发布失败时怎么办

不要急着重发 release。

先判断失败位置：

| 失败位置 | 先看 |
| --- | --- |
| public-check | 安全扫描、测试、构建输出 |
| docs-pages | Pages source、base、workflow、Node/npm |
| ci | pytest、smoke、生成器、docs-quality |
| release notes | 是否承诺未验证能力 |
| site 404 | Pages source、URL、base、部署环境 |

修复后再重新跑验证，并在 release notes 或 PR 中说明。

## 下一步

- 如果要创建公开任务，看 [Issue 分类与标签策略](/08-publication/09-issue-triage-and-labels)。
- 如果要从自动产物挑任务，看 [自动生成路线图包](/08-publication/05-generated-roadmap-pack)。
- 如果要统一 release notes、starter issues 和发布后检查表，看 [自动生成首发运营包](/08-publication/13-generated-launch-pack)。
- 如果要持续维护，看 [维护节奏与运营清单](/08-publication/08-maintainer-rhythm)。
