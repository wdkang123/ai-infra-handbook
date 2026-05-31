# 线上站点检查

> 本页解决：GitHub Pages 部署成功以后，如何确认外部读者真正能打开核心页面和公开增长入口。
> 读完能做：运行 `make live-site-check`，判断线上站点、`llms.txt`、sitemap、OG 图、release 和 good first issues 是否可达。
> 关联代码：`scripts/live_site_check.py`、`scripts/tests/test_live_site_check.py`、`Makefile`。
> 验证命令：`PYTHON=.venv/bin/python make live-site-check`。

`public-check` 证明的是本地构建产物没有明显问题。`live-site-check` 证明的是部署后的公开 URL 真的能被外部访问。

这两个检查不要互相替代。前者适合提交前，后者适合 docs-pages 成功之后、发 release 之前或发布后巡检。

## 运行命令

```bash
PYTHON=.venv/bin/python make live-site-check
```

默认检查：

```text
https://wdkang123.github.io/ai-infra-handbook/
```

如果你 fork 了项目，或者改成自定义域名，可以覆盖：

```bash
PYTHON=.venv/bin/python make live-site-check \
  LIVE_SITE_URL=https://your-name.github.io/ai-infra-handbook/
```

成功时会看到：

```text
Live site check passed (11 core routes checked).
```

## 它检查什么

| 检查项 | 说明 |
| --- | --- |
| 核心页面 | 首页、15 分钟 Quickstart、One Request Journey、landing pages、OpenAI-compatible lab 和迁移页返回 2xx / 3xx |
| 内容类型 | 核心页面应该返回 `text/html` |
| sitemap | `sitemap.xml` 中包含核心页面 URL |
| llms.txt | `llms.txt` 包含 Quickstart、One Request Journey、Release、Good First Issues 和 backend adapter 入口 |
| OG 图 | `og-image.png` 返回 image content type |
| GitHub 入口 | `v0.1.0-learning-site` release 和 Good First Issues 页面可访问 |

## 和 public-site-check 的区别

| 命令 | 检查对象 | 适合时机 |
| --- | --- | --- |
| `make public-site-check` | 本地 `docs/.vitepress/dist` | 本地 build 后、push 前 |
| `make live-site-check` | 线上 GitHub Pages URL 和 GitHub 公开入口 | docs-pages 成功后、release 前后 |

`public-site-check` 更像出厂质检，能在没有网络的 CI 中稳定运行。`live-site-check` 更像开门巡检，会受网络、GitHub Pages 缓存和 GitHub 可用性影响，所以它默认不放进 CI 的阻塞路径。

## 失败怎么判断

### core route 返回 404

示例：

```text
Live site check failed:
- core route quickstart/15-minute-demo returned HTTP 404
```

先看 docs-pages 是否部署了最新提交，再检查：

- `docs/.vitepress/config.mts` 的 `base` 是否和仓库路径一致
- 目标页面是否在 sidebar / nav 中仍然存在
- `npm run docs:build` 是否生成了对应页面
- GitHub Pages 是否还在使用旧部署

### llms.txt 缺入口

示例：

```text
- live llms.txt should mention One Request Journey
```

这通常说明 `llms.txt` 和 `docs/public/llms.txt` 没有同步，或者 docs-pages 尚未部署最新版本。先跑：

```bash
PYTHON=.venv/bin/python make docs-quality
npm run docs:build
```

如果本地通过，再等 docs-pages 完成后重试线上检查。

### GitHub release 或 issue 入口不可达

示例：

```text
- GitHub good first issues link returned HTTP 404
```

这不一定是文档站问题。优先确认：

- release tag 是否仍然存在
- 仓库 visibility 是否符合公开分享预期
- issue 查询 URL 的 label 是否仍然存在
- GitHub 是否临时限流或返回异常

如果你只想检查站点本身，可以直接运行脚本并跳过 GitHub 外链：

```bash
PYTHON=.venv/bin/python scripts/live_site_check.py --skip-github
```

## 维护判断

推荐在这些时候运行：

- docs-pages workflow 成功后
- 发布 release 之前
- 改 README、首页、Quickstart、landing pages、`llms.txt` 或 GitHub 入口之后
- 每周维护时快速确认公开入口没有漂移

不要把它理解成性能、移动端视觉或可访问性测试。它只回答一个更基础的问题：外部读者现在能不能打开关键入口，并从站点进入 release 和 good first issues。

如果你要继续检查页面观感和移动端表现，再结合本地 preview 或浏览器巡检。

## 相关页面

- [GitHub Pages 发布指南](/08-publication/01-github-pages)
- [维护节奏与运营清单](/08-publication/08-maintainer-rhythm)
- [GitHub 入口与协作地图](/08-publication/14-github-entrypoints)
- [验证矩阵](/09-reference/07-validation-matrix)
