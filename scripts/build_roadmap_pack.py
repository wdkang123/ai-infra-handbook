"""Build GitHub-ready roadmap issue seeds from release and assessment artifacts."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_RELEASE_BRIEF = ROOT_DIR / ".tmp" / "release" / "release_brief.json"
DEFAULT_ASSESSMENT_PACK = ROOT_DIR / ".tmp" / "assessment" / "assessment_pack.json"
DEFAULT_OUTPUT = ROOT_DIR / ".tmp" / "roadmap" / "roadmap_pack.json"
DEFAULT_MARKDOWN_OUTPUT = ROOT_DIR / ".tmp" / "roadmap" / "roadmap_pack.md"


class RoadmapPackError(RuntimeError):
    """Raised when the roadmap pack cannot be built safely."""


def build_roadmap_pack(
    release_brief_path: str | Path = DEFAULT_RELEASE_BRIEF,
    assessment_pack_path: str | Path = DEFAULT_ASSESSMENT_PACK,
    *,
    strict: bool = False,
) -> dict[str, Any]:
    release_file = Path(release_brief_path).resolve()
    assessment_file = Path(assessment_pack_path).resolve()
    release_brief = read_json_file(release_file, label="release brief")
    assessment_pack = read_json_file(assessment_file, label="assessment pack")

    validation = build_validation_summary(release_brief, assessment_pack)
    if strict:
        errors = validation_errors(validation)
        if errors:
            raise RoadmapPackError("; ".join(errors))

    module_issues = [build_module_issue(module) for module in assessment_pack.get("module_assessments", [])]
    v02_issues = build_v02_issues(release_brief)
    launch_issues = build_launch_issues(release_brief, assessment_pack)
    issue_seeds = [*module_issues, *v02_issues, *launch_issues]
    milestone_counts = count_by_milestone(v02_issues)

    return {
        "report_type": "ai_infra_roadmap_pack",
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "source_files": {
            "release_brief": str(release_file),
            "assessment_pack": str(assessment_file),
        },
        "summary": {
            "roadmap_readiness": "ready" if not validation_errors(validation) else "review",
            "issue_seed_count": len(issue_seeds),
            "module_issue_count": len(module_issues),
            "v02_issue_count": len(v02_issues),
            "real_backend_issue_count": milestone_counts.get("v0.2-real-backend", 0),
            "observability_issue_count": milestone_counts.get("v0.2-observability", 0),
            "eval_gate_issue_count": milestone_counts.get("v0.2-eval-gate", 0),
            "community_feedback_issue_count": milestone_counts.get("v0.2-community-feedback", 0),
            "launch_issue_count": len(launch_issues),
            "docs_pages": get_nested(assessment_pack, ["summary", "docs_pages"], 0),
            "release_brief_ready": validation["release_brief_ready"],
            "assessment_pack_ready": validation["assessment_pack_ready"],
        },
        "validation": validation,
        "roadmap_principles": [
            "每条 issue 都要说明学习价值，不只描述要改什么。",
            "首批 issue 应该小而清楚，方便 first-time contributor 参与。",
            "涉及学习路径的 issue 必须包含验收命令和文档同步点。",
            "v0.2 优先把真实后端、观测、eval gate 和社区反馈变成可验证小任务。",
            "不要把学习型项目包装成生产承诺，路线图只表达下一步探索方向。",
        ],
        "issue_seeds": issue_seeds,
        "recommended_labels": build_recommended_labels(),
        "recommended_commands": [
            "PYTHON=.venv/bin/python make release-brief",
            "PYTHON=.venv/bin/python make assessment-pack",
            "PYTHON=.venv/bin/python make roadmap-pack",
            "PYTHON=.venv/bin/python make launch-pack",
            "PYTHON=.venv/bin/python make infra-release",
            "npm audit --omit=dev --audit-level=moderate",
        ],
        "publication_flow": [
            "发布前用 roadmap_pack.md 选择 5 到 8 条首批 issue。",
            "每条 issue 保留 learning value、suggested files、acceptance criteria 和 verification commands。",
            "先创建 2 到 3 条 good first issue，再创建较深的 migration 或 implementation issue。",
            "首发后 30 天把 workshop feedback 和 assessment weak spots 回流到 roadmap issue。",
        ],
    }


def read_json_file(path: Path, *, label: str) -> dict[str, Any]:
    if not path.exists():
        raise RoadmapPackError(f"Missing {label}: {path}")
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise RoadmapPackError(f"Invalid {label} JSON: {path}") from exc


def build_validation_summary(release_brief: dict[str, Any], assessment_pack: dict[str, Any]) -> dict[str, Any]:
    release_report_type = release_brief.get("report_type")
    assessment_report_type = assessment_pack.get("report_type")
    release_ready = get_nested(release_brief, ["summary", "release_readiness"]) == "ready"
    public_review_ready = bool(get_nested(release_brief, ["validation", "ready_for_public_review"], False))
    assessment_ready = get_nested(assessment_pack, ["summary", "assessment_readiness"]) == "ready"
    ready_for_assessment = bool(get_nested(assessment_pack, ["validation", "ready_for_assessment"], False))
    module_count = int(get_nested(assessment_pack, ["summary", "module_count"], 0) or 0)
    question_count = int(get_nested(assessment_pack, ["summary", "question_count"], 0) or 0)
    return {
        "release_brief_available": release_report_type == "ai_infra_release_brief",
        "assessment_pack_available": assessment_report_type == "ai_infra_assessment_pack",
        "release_brief_ready": release_ready,
        "release_ready_for_public_review": public_review_ready,
        "assessment_pack_ready": assessment_ready,
        "assessment_ready_for_review": ready_for_assessment,
        "module_count": module_count,
        "question_count": question_count,
        "ready_for_public_roadmap": (
            release_report_type == "ai_infra_release_brief"
            and assessment_report_type == "ai_infra_assessment_pack"
            and release_ready
            and public_review_ready
            and assessment_ready
            and ready_for_assessment
            and module_count > 0
            and question_count > 0
        ),
    }


def validation_errors(validation: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not validation["release_brief_available"]:
        errors.append("release brief is missing or has the wrong report_type")
    if not validation["assessment_pack_available"]:
        errors.append("assessment pack is missing or has the wrong report_type")
    if validation["release_brief_available"] and not validation["release_brief_ready"]:
        errors.append("release brief is not ready")
    if validation["release_brief_available"] and not validation["release_ready_for_public_review"]:
        errors.append("release brief is not ready for public review")
    if validation["assessment_pack_available"] and not validation["assessment_pack_ready"]:
        errors.append("assessment pack is not ready")
    if validation["assessment_pack_available"] and not validation["assessment_ready_for_review"]:
        errors.append("assessment pack is not ready for review")
    if validation["module_count"] <= 0:
        errors.append("assessment pack has no modules")
    if validation["question_count"] <= 0:
        errors.append("assessment pack has no questions")
    return errors


def build_module_issue(module: dict[str, Any]) -> dict[str, Any]:
    module_id = module["id"]
    title = module["title"]
    questions = module.get("questions") or [{}]
    evidence_requirements = module.get("evidence_requirements") or ["至少补充一条可复盘证据。"]
    primary_question = questions[0].get("prompt", f"深化 {title} 的学习任务。")
    evidence_requirement = evidence_requirements[0]
    suggested_files = route_files([module.get("entry_route", ""), *extract_routes(module)])
    return {
        "id": f"module-{module_id}-depth",
        "title": f"[Docs] Deepen {title}",
        "labels": ["documentation", "enhancement", "good first issue"],
        "priority": "P1",
        "source_module": module_id,
        "learning_value": f"帮助学习者回答：{primary_question}",
        "scope": [
            "补充一个更具体的例子或失败路径。",
            "补充至少一个证据解释，说明它能证明什么、不能证明什么。",
            "确认模块入口、lab、自测和产物说明互相能连起来。",
        ],
        "suggested_files": suggested_files[:6],
        "acceptance_criteria": [
            "页面解释比当前版本更容易让第一次学习者理解。",
            "至少有一个具体命令、输出字段或产物路径可供读者复盘。",
            f"保留学习型边界：{evidence_requirement}",
        ],
        "verification_commands": [
            "PYTHON=.venv/bin/python make docs-quality",
            "PYTHON=.venv/bin/python make assessment-pack",
        ],
    }


def build_v02_issues(release_brief: dict[str, Any]) -> list[dict[str, Any]]:
    release_review_gate = get_nested(release_brief, ["summary", "release_review_gate"], "unknown")
    evidence_completeness = get_nested(release_brief, ["summary", "evidence_completeness"], "unknown")
    public_release_gate = get_nested(release_brief, ["summary", "public_release_gate"], "unknown")
    return [
        {
            "id": "v02-real-backend-openai-env-docs",
            "title": "[Real Backend] Document v0.2 OpenAI-compatible env aliases",
            "milestone": "v0.2-real-backend",
            "labels": ["documentation", "good first issue", "real-backend"],
            "priority": "P0",
            "source_module": "production-migration",
            "learning_value": "让新贡献者明确 `INFERENCE_BACKEND`、`OPENAI_COMPATIBLE_MODEL` 和 legacy aliases 的优先级。",
            "scope": [
                "复核 README、adapter design、lab 和 `.env.example` 的变量命名是否一致。",
                "补一段“默认 mock，真实 backend 可选”的说明。",
                "说明错误配置应该先看 health/config，再看 events/metrics。",
            ],
            "suggested_files": [
                "README.md",
                ".env.example",
                "projects/inference-service/.env.example",
                "docs/12-production-migration/09-openai-compatible-backend-adapter.md",
                "docs/07-hands-on-labs/07-openai-compatible-backend-lab.md",
            ],
            "acceptance_criteria": [
                "推荐变量和 legacy aliases 的优先级在至少 3 个入口一致。",
                "文档明确 quickstart 默认不需要真实 key。",
                "没有把真实 backend 描述成生产平台能力。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make docs-quality",
                "PYTHON=.venv/bin/python make openai-compatible-smoke",
            ],
        },
        {
            "id": "v02-real-backend-auth-timeout-semantics",
            "title": "[Real Backend] Harden upstream auth and timeout evidence",
            "milestone": "v0.2-real-backend",
            "labels": ["enhancement", "real-backend"],
            "priority": "P1",
            "source_module": "production-migration",
            "learning_value": "把 401/403、timeout 和不回显密钥的规则变成可以测试的 adapter 契约。",
            "scope": [
                "补或复核 upstream auth failure、timeout、invalid timeout env 的测试。",
                "确认错误 code 可被 evidence packet 或 failure case 引用。",
                "保持 mock quickstart 不受真实 backend 配置影响。",
            ],
            "suggested_files": [
                "projects/inference-service/src/inference_service/config.py",
                "projects/inference-service/src/inference_service/engines.py",
                "projects/inference-service/tests/test_api.py",
                "docs/11-case-studies/06-failure-case-playbook.md",
            ],
            "acceptance_criteria": [
                "401/403 会映射成安全的 upstream auth failure。",
                "timeout 会映射成稳定的 upstream timeout code。",
                "测试证明错误响应不会包含 API key。",
            ],
            "verification_commands": [
                "PYTHONPATH=projects/inference-service/src .venv/bin/python -m pytest projects/inference-service/tests/test_api.py -q",
                "PYTHON=.venv/bin/python make openai-compatible-smoke",
            ],
        },
        {
            "id": "v02-real-backend-vllm-lab",
            "title": "[Real Backend] Add optional vLLM endpoint lab",
            "milestone": "v0.2-real-backend",
            "labels": ["documentation", "lab", "real-backend"],
            "priority": "P2",
            "source_module": "production-migration",
            "learning_value": "让进阶读者把 fake upstream 替换成 vLLM，同时保留同一套 evidence 口径。",
            "scope": [
                "新增或扩写 vLLM follow-up lab，不改变默认 quickstart。",
                "写清硬件、模型下载、端口和启动耗时成本。",
                "要求读者对照 fake upstream 和 vLLM 的 health、chat、stream、events、metrics。",
            ],
            "suggested_files": [
                "docs/07-hands-on-labs/07-openai-compatible-backend-lab.md",
                "docs/12-production-migration/05-vllm-adapter-design.md",
                "docs/13-output-gallery/08-openai-compatible-smoke-evidence.md",
            ],
            "acceptance_criteria": [
                "读者能先用 fake upstream 验证契约，再选择接 vLLM。",
                "lab 明确不会进入 CI 或默认 quickstart。",
                "输出证据仍能进入 evidence packet 的 optional section。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make docs-quality",
                "PYTHON=.venv/bin/python make openai-compatible-smoke",
            ],
        },
        {
            "id": "v02-observability-otel-genai-map",
            "title": "[Observability] Map request evidence to OTel GenAI spans",
            "milestone": "v0.2-observability",
            "labels": ["documentation", "observability"],
            "priority": "P1",
            "source_module": "observability",
            "learning_value": "把 request id、model span、token usage、latency 和 error 的学习证据映射到 OTel GenAI 语义约定。",
            "scope": [
                "补一张 current evidence -> OTel GenAI span attribute 的映射表。",
                "明确 GenAI semantic conventions 可能仍在 Development，文档需要记录版本。",
                "说明学习项目现在只做设计映射，不直接引入 collector。",
            ],
            "suggested_files": [
                "docs/12-production-migration/06-otel-genai-tracing-design.md",
                "docs/04-evaluation-observability/00-overview.md",
                "docs/13-output-gallery/01-serving-gateway-evidence.md",
            ],
            "acceptance_criteria": [
                "映射表覆盖 request id、model、token、latency、error、tool call。",
                "文档说明哪些字段当前项目已经有，哪些只是迁移目标。",
                "不要求读者部署真实 collector。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
        {
            "id": "v02-observability-prometheus-map",
            "title": "[Observability] Align project metrics with vLLM metrics",
            "milestone": "v0.2-observability",
            "labels": ["documentation", "observability", "good first issue"],
            "priority": "P1",
            "source_module": "observability",
            "learning_value": "让读者知道当前 mock/vLLM-style metrics 能观察什么，迁移到 vLLM 后该看什么。",
            "scope": [
                "补充项目 metrics、vLLM metrics 和学习观察点的对照。",
                "说明 fallback、token、latency、error counters 的边界。",
                "链接到 Quickstart、output gallery 和 production migration。",
            ],
            "suggested_files": [
                "docs/12-production-migration/07-prometheus-metrics-map.md",
                "docs/13-output-gallery/01-serving-gateway-evidence.md",
                "docs/quickstart/15-minute-demo.md",
            ],
            "acceptance_criteria": [
                "至少列出 8 个当前或目标 metrics。",
                "每个 metrics 都有“读者应该观察什么”。",
                "文档不把 mock metrics 当作真实容量指标。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
        {
            "id": "v02-eval-release-review-regression",
            "title": "[Eval Gate] Add release_review regression examples",
            "milestone": "v0.2-eval-gate",
            "labels": ["documentation", "eval", "good first issue"],
            "priority": "P0",
            "source_module": "eval-release",
            "learning_value": f"把当前 release_review `{release_review_gate}` 和 evidence completeness `{evidence_completeness}` 解释成可复现的 pass/warn/block/incomplete 案例。",
            "scope": [
                "补一个 eval regression 导致 release_review block 的示例。",
                "补一个证据缺失导致 release_review incomplete 的示例。",
                "说明 warn 代表人工 review，不代表失败。",
            ],
            "suggested_files": [
                "docs/13-output-gallery/07-generated-evidence-packet.md",
                "docs/09-reference/09-release-brief.md",
                "docs/11-case-studies/06-failure-case-playbook.md",
                "scripts/tests/test_build_evidence_packet.py",
            ],
            "acceptance_criteria": [
                "至少 2 个 release_review 场景有命令、输出片段和解释。",
                "block 与 incomplete 的区别写清楚。",
                "测试覆盖 eval regression 或 missing evidence 的 gate 行为。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make scripts-test",
                "PYTHON=.venv/bin/python make docs-quality",
            ],
        },
        {
            "id": "v02-eval-gate-release-brief-copy",
            "title": "[Eval Gate] Improve release brief warning copy",
            "milestone": "v0.2-eval-gate",
            "labels": ["documentation", "eval"],
            "priority": "P1",
            "source_module": "eval-release",
            "learning_value": f"让 public release gate `{public_release_gate}` 的 warning 能被维护者直接写进 PR 或 release notes。",
            "scope": [
                "优化 release brief Markdown 中 evidence review、eval、public gate 的解释。",
                "把 known risks 和 next actions 改成更像维护者复盘，而不是模板字段。",
                "补一条测试锁住 validation errors 不能被 eval approve 覆盖。",
            ],
            "suggested_files": [
                "scripts/build_release_brief.py",
                "scripts/tests/test_build_release_brief.py",
                "docs/09-reference/09-release-brief.md",
            ],
            "acceptance_criteria": [
                "release brief 的 warning 原因能直接复制进 PR。",
                "validation errors 始终会阻断 public pass。",
                "Markdown 不出现空 reasons 或重复噪音。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make scripts-test"],
        },
        {
            "id": "v02-eval-sample-evidence-gallery",
            "title": "[Eval Gate] Add sample-level evidence gallery snippets",
            "milestone": "v0.2-eval-gate",
            "labels": ["documentation", "eval", "good first issue"],
            "priority": "P1",
            "source_module": "eval-release",
            "learning_value": "让读者看到 eval report 不只是总分，还包括 sample output、score bucket 和 release reason。",
            "scope": [
                "补充 eval sample output、comparison summary 和 release reason 的脱敏片段。",
                "解释 sample-level evidence 怎么进入 release recommendation。",
                "链接到 eval release gate lab。",
            ],
            "suggested_files": [
                "docs/13-output-gallery/02-eval-report-evidence.md",
                "docs/07-hands-on-labs/03-eval-release-gate-lab.md",
                "docs/04-evaluation-observability/05-llm-evaluation.md",
            ],
            "acceptance_criteria": [
                "至少 2 个 sample-level 字段有解释。",
                "说明 sample evidence 不能替代完整 benchmark。",
                "新增内容通过 docs-quality。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
        {
            "id": "v02-community-starter-issue-refresh",
            "title": "[Community] Refresh starter issue seeds for v0.2",
            "milestone": "v0.2-community-feedback",
            "labels": ["documentation", "community", "good first issue"],
            "priority": "P0",
            "source_module": "publication",
            "learning_value": "把 v0.2 真实后端、观测、eval gate、社区反馈拆成 8 条 first-time contributor 能认领的任务。",
            "scope": [
                "从 roadmap pack 选择 8 条 starter issues。",
                "确认每条 issue 都有背景、文件、验收标准、验证命令、label 和难度。",
                "让 launch pack 生成的 `.tmp/launch/github-issues/*.md` 与文档路线一致。",
            ],
            "suggested_files": [
                "scripts/build_roadmap_pack.py",
                "scripts/build_launch_pack.py",
                "docs/08-publication/18-v0-2-roadmap.md",
                "docs/08-publication/13-generated-launch-pack.md",
            ],
            "acceptance_criteria": [
                "launch pack 生成 8 条 v0.2 相关 issue 草稿。",
                "首批 issue 不需要真实密钥或 GPU。",
                "issue seed 和文档 roadmap 不互相矛盾。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make roadmap-pack",
                "PYTHON=.venv/bin/python make launch-pack",
            ],
        },
        {
            "id": "v02-community-feedback-loop",
            "title": "[Community] Add first feedback loop checklist",
            "milestone": "v0.2-community-feedback",
            "labels": ["documentation", "community"],
            "priority": "P1",
            "source_module": "publication",
            "learning_value": "把读者第一次跑不通、看不懂、想贡献的反馈变成维护节奏，而不是散落在聊天里。",
            "scope": [
                "补一份首批反馈 triage 清单。",
                "定义 FAQ、failure case、lab、issue seed 四种反馈去向。",
                "说明哪些反馈暂不处理，避免项目越长越散。",
            ],
            "suggested_files": [
                "docs/community/00-overview.md",
                "docs/community/03-triage-and-maintainer-rhythm.md",
                "docs/08-publication/08-maintainer-rhythm.md",
            ],
            "acceptance_criteria": [
                "读者反馈能被分到 FAQ、failure case、lab 或 roadmap issue。",
                "维护者知道何时关闭、合并或拆分 issue。",
                "文档保留学习项目边界。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
    ]


def build_launch_issues(release_brief: dict[str, Any], assessment_pack: dict[str, Any]) -> list[dict[str, Any]]:
    docs_pages = get_nested(assessment_pack, ["summary", "docs_pages"], 0)
    release_readiness = get_nested(release_brief, ["summary", "release_readiness"], "review")
    return [
        {
            "id": "launch-faq-from-assessment",
            "title": "[Docs] Add FAQ entries from assessment weak spots",
            "labels": ["documentation", "good first issue", "question"],
            "priority": "P0",
            "source_module": "cross-cutting",
            "learning_value": "把测评中 Level 1/2 的常见卡点回流到 FAQ，降低第一次学习门槛。",
            "scope": [
                "从 assessment_pack.md 选择 3 到 5 个最容易答浅的问题。",
                "为每个问题补一个 FAQ 条目或前后链接。",
                "避免新增大段概念堆叠，优先给出读者下一步该看哪里。",
            ],
            "suggested_files": ["docs/00-overview/10-faq.md", "docs/10-assessments/06-generated-assessment-pack.md"],
            "acceptance_criteria": [
                "FAQ 至少新增或改进 3 个问题。",
                "每个 FAQ 条目都链接到一个具体学习页或 lab。",
                f"当前站点规模 `{docs_pages}` 页，新增内容不能破坏导航。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
        {
            "id": "launch-evidence-gallery-depth",
            "title": "[Evidence] Add more public-demo evidence snippets",
            "labels": ["documentation", "evidence", "enhancement"],
            "priority": "P1",
            "source_module": "cross-cutting",
            "learning_value": "让读者跑完命令后更容易判断输出是否正确，而不是只看到抽象说明。",
            "scope": [
                "为 serving/gateway、eval、finetune 各补一条脱敏示例输出或字段解释。",
                "写清每个字段能证明什么，哪些情况不能过度解读。",
                "把新增证据链接回对应 lab 或案例复盘。",
            ],
            "suggested_files": [
                "docs/13-output-gallery/01-serving-gateway-evidence.md",
                "docs/13-output-gallery/02-eval-report-evidence.md",
                "docs/13-output-gallery/03-finetune-artifact-evidence.md",
            ],
            "acceptance_criteria": [
                "至少 3 个证据片段得到补充。",
                "每个片段都有字段解释和常见误读。",
                "新增内容不包含真实密钥、私有 endpoint 或敏感日志。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
        {
            "id": "launch-vllm-adapter-lab",
            "title": "[Lab] Add a vLLM adapter follow-up lab",
            "labels": ["lab", "real-backend", "documentation", "enhancement"],
            "priority": "P2",
            "source_module": "production-migration",
            "learning_value": "在本地 fake OpenAI-compatible smoke 已经稳定后，给进阶读者一条替换为真实 vLLM endpoint 的练习路径。",
            "scope": [
                "基于现有 OpenAI-compatible Backend Lab，新增 vLLM 作为可选 follow-up，不改变默认 mock quickstart。",
                "说明模型下载、端口、显存和启动耗时等前置条件。",
                "要求读者用同一套 health、non-stream、stream、events、metrics 证据比较 fake upstream 与 vLLM upstream。",
            ],
            "suggested_files": [
                "docs/07-hands-on-labs/07-openai-compatible-backend-lab.md",
                "docs/13-output-gallery/08-openai-compatible-smoke-evidence.md",
                "docs/12-production-migration/05-vllm-adapter-design.md",
                "docs/12-production-migration/01-serving-backend-migration.md",
            ],
            "acceptance_criteria": [
                "读者能先用 fake upstream 验证契约，再选择是否接 vLLM。",
                "vLLM 路径明确标注硬件、下载和运行时间成本。",
                "新增内容不要求 CI 或 quickstart 依赖真实模型服务。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make docs-quality",
                "PYTHON=.venv/bin/python make openai-compatible-smoke",
            ],
        },
        {
            "id": "launch-eval-judge-adapter-example",
            "title": "[Eval] Add a minimal judge adapter example",
            "labels": ["enhancement", "documentation"],
            "priority": "P2",
            "source_module": "eval-release",
            "learning_value": "让 sample-level evaluation 更接近真实评测，同时保留当前可读的学习路径。",
            "scope": [
                "补一个最小 judge adapter 接口或文档化示例。",
                "说明 judge reason、score bucket 和 release recommendation 的关系。",
                "扩展测试或 smoke 证据时保持输出结构稳定。",
            ],
            "suggested_files": [
                "projects/eval-module/src/eval_module",
                "projects/eval-module/tests/test_runner.py",
                "docs/04-evaluation-observability/05-llm-evaluation.md",
            ],
            "acceptance_criteria": [
                "示例能解释 sample output 从哪里来。",
                "不会破坏现有 run/compare/leaderboard 输出契约。",
                "文档说明它仍是学习型 adapter，不是完整评测平台。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make eval-test",
                "PYTHON=.venv/bin/python make infra-check",
            ],
        },
        {
            "id": "launch-finetune-resume-checkpoint-lab",
            "title": "[Lab] Add finetune resume and checkpoint selection exercise",
            "labels": ["lab", "enhancement", "documentation"],
            "priority": "P2",
            "source_module": "training-lineage",
            "learning_value": "帮助学习者理解 checkpoint 不是单个文件，而是可选择、可恢复、可审计的训练资产。",
            "scope": [
                "设计一个小 lab，要求学习者比较 checkpoint index 和 export manifest。",
                "说明 resume / checkpoint selection 在真实训练系统中的边界。",
                "补充验收命令和产物路径。",
            ],
            "suggested_files": [
                "docs/07-hands-on-labs/04-finetune-reproducibility-lab.md",
                "docs/05-finetuning-training/02-run-artifacts-export.md",
                "projects/finetune-demo/tests/test_trainer.py",
            ],
            "acceptance_criteria": [
                "lab 有明确学习目标、步骤、证据要求和验收标准。",
                "读者能从 export manifest 追溯回 checkpoint 和 dataset。",
                "新增内容不声称执行真实 GPU 训练。",
            ],
            "verification_commands": [
                "PYTHON=.venv/bin/python make finetune-test",
                "PYTHON=.venv/bin/python make docs-quality",
            ],
        },
        {
            "id": "launch-roadmap-refresh",
            "title": "[Maintenance] Refresh public roadmap after first feedback",
            "labels": ["documentation", "feedback"],
            "priority": "P1",
            "source_module": "publication",
            "learning_value": f"让公开路线图和当前 release readiness `{release_readiness}` 保持一致，避免读者看到过期承诺。",
            "scope": [
                "首发后根据前 5 到 10 条反馈更新 public roadmap。",
                "把大想法拆成小 issue，并标出 good first issue。",
                "保留暂不优先做什么，避免路线图失焦。",
            ],
            "suggested_files": [
                "docs/08-publication/03-public-roadmap.md",
                "docs/08-publication/05-generated-roadmap-pack.md",
                "PUBLICATION_CHECKLIST.md",
            ],
            "acceptance_criteria": [
                "路线图能解释当前阶段、下一阶段和非目标。",
                "至少 5 条 issue 种子被整理成可创建的 GitHub issue。",
                "路线图不承诺具体发布日期。",
            ],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
    ]


def build_recommended_labels() -> list[dict[str, str]]:
    return [
        {"name": "good first issue", "purpose": "适合第一次贡献的小任务。"},
        {"name": "documentation", "purpose": "文档、学习路径或表达改进。"},
        {"name": "lab", "purpose": "hands-on lab、练习或验收任务。"},
        {"name": "evidence", "purpose": "输出证据、manifest、报告或截图。"},
        {"name": "real-backend", "purpose": "OpenAI-compatible、vLLM、SGLang 等真实后端迁移。"},
        {"name": "observability", "purpose": "metrics、tracing、events 和 evidence 对照。"},
        {"name": "eval", "purpose": "评测、release gate、sample evidence 和 regression 案例。"},
        {"name": "community", "purpose": "贡献入口、反馈闭环和维护者节奏。"},
        {"name": "feedback", "purpose": "共学、公开演示或读者反馈。"},
        {"name": "enhancement", "purpose": "学习体验或项目能力增强。"},
        {"name": "question", "purpose": "需要讨论的学习或设计问题。"},
    ]


def count_by_milestone(issues: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for issue in issues:
        milestone = issue.get("milestone")
        if not milestone:
            continue
        counts[milestone] = counts.get(milestone, 0) + 1
    return counts


def extract_routes(module: dict[str, Any]) -> list[str]:
    routes: list[str] = []
    for question in module.get("questions", []):
        routes.extend(extract_backtick_routes(question.get("prompt", "")))
    for evidence in module.get("evidence_requirements", []):
        routes.extend(extract_backtick_routes(evidence))
    return routes


def extract_backtick_routes(text: str) -> list[str]:
    routes: list[str] = []
    for chunk in text.split("`"):
        if chunk.startswith("/"):
            routes.append(chunk)
    return routes


def route_files(routes: list[str]) -> list[str]:
    files: list[str] = []
    for route in routes:
        if not route or not route.startswith("/"):
            continue
        path = "docs" + route
        if path.endswith("/"):
            path += "index"
        if not path.endswith(".md"):
            path = f"{path}.md"
        files.append(path)
    return dedupe_keep_order(files)


def get_nested(payload: dict[str, Any], path: list[str], default: Any = None) -> Any:
    current: Any = payload
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def dedupe_keep_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    deduped: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        deduped.append(item)
    return deduped


def write_outputs(packet: dict[str, Any], output: str | Path, markdown_output: str | Path) -> tuple[Path, Path]:
    json_path = Path(output)
    markdown_path = Path(markdown_output)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n")
    markdown_path.write_text(render_markdown(packet))
    return json_path, markdown_path


def render_markdown(packet: dict[str, Any]) -> str:
    summary = packet["summary"]
    validation = packet["validation"]
    lines = [
        "# AI Infra Roadmap Pack",
        "",
        f"- Generated at: `{packet['generated_at']}`",
        f"- Roadmap readiness: `{summary['roadmap_readiness']}`",
        f"- Issue seeds: `{summary['issue_seed_count']}`",
        f"- Module issues: `{summary['module_issue_count']}`",
        f"- v0.2 issues: `{summary['v02_issue_count']}`",
        f"- Launch issues: `{summary['launch_issue_count']}`",
        f"- Docs pages: `{summary['docs_pages']}`",
        "",
        "## Validation",
        "",
        "| Signal | Value |",
        "| --- | --- |",
    ]
    for key, value in validation.items():
        lines.append(f"| `{key}` | `{value}` |")

    lines.extend(["", "## Roadmap Principles", ""])
    lines.extend(f"- {item}" for item in packet["roadmap_principles"])

    lines.extend(["", "## Issue Seeds", ""])
    for issue in packet["issue_seeds"]:
        lines.extend(
            [
                f"### {issue['title']}",
                "",
                f"- ID: `{issue['id']}`",
                f"- Priority: `{issue['priority']}`",
                f"- Source module: `{issue['source_module']}`",
                f"- Milestone: `{issue.get('milestone', 'unassigned')}`",
                f"- Labels: `{', '.join(issue['labels'])}`",
                f"- Learning value: {issue['learning_value']}",
                "",
                "Scope:",
            ]
        )
        lines.extend(f"- {item}" for item in issue["scope"])
        lines.extend(["", "Suggested files:"])
        lines.extend(f"- `{item}`" for item in issue["suggested_files"])
        lines.extend(["", "Acceptance criteria:"])
        lines.extend(f"- {item}" for item in issue["acceptance_criteria"])
        lines.extend(["", "Verification commands:"])
        lines.extend(f"- `{item}`" for item in issue["verification_commands"])
        lines.append("")

    lines.extend(["## Recommended Labels", ""])
    for label in packet["recommended_labels"]:
        lines.append(f"- `{label['name']}`: {label['purpose']}")

    lines.extend(["", "## Publication Flow", ""])
    lines.extend(f"- {item}" for item in packet["publication_flow"])
    lines.extend(["", "## Recommended Commands", ""])
    lines.extend(f"- `{command}`" for command in packet["recommended_commands"])
    lines.append("")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build GitHub-ready roadmap issue seeds for the AI Infra project.")
    parser.add_argument("--release-brief", type=Path, default=DEFAULT_RELEASE_BRIEF)
    parser.add_argument("--assessment-pack", type=Path, default=DEFAULT_ASSESSMENT_PACK)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--markdown-output", type=Path, default=DEFAULT_MARKDOWN_OUTPUT)
    parser.add_argument("--strict", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    packet = build_roadmap_pack(args.release_brief, args.assessment_pack, strict=args.strict)
    json_target, markdown_target = write_outputs(packet, args.output, args.markdown_output)
    print(f"Roadmap pack written to {json_target}")
    print(f"Roadmap pack markdown written to {markdown_target}")
    print(f"Roadmap readiness: {packet['summary']['roadmap_readiness']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
