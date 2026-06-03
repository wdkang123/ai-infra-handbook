from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.build_launch_pack import (
    LaunchPackError,
    build_launch_pack,
    normalize_labels,
    render_issue_markdown,
    render_markdown,
    write_outputs,
)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))


def minimal_release_brief(*, ready: bool = True, openai_compatible: bool = False) -> dict:
    payload = {
        "report_type": "ai_infra_release_brief",
        "summary": {
            "release_readiness": "ready" if ready else "review",
            "docs_pages": 133,
            "course_tracks": 7,
        },
        "validation": {"ready_for_public_review": ready},
        "runtime_evidence": {"available_sections": ["serving_gateway", "eval", "finetune"]},
    }
    if openai_compatible:
        payload["runtime_evidence"]["available_sections"].append("openai_compatible")
        payload["runtime_evidence"]["openai_compatible"] = {
            "status": "available",
            "inference_engine": "openai-compatible",
        }
    return payload


def minimal_roadmap_pack(*, ready: bool = True, issues: int = 2) -> dict:
    issue_seeds = [
        {
            "id": "launch-faq-from-assessment",
            "title": "[Docs] Add FAQ entries from assessment weak spots",
            "labels": ["documentation", "good first issue", "question"],
            "priority": "P0",
            "source_module": "cross-cutting",
            "learning_value": "把测评弱点回流到 FAQ。",
            "scope": ["补充 3 个 FAQ。"],
            "suggested_files": ["docs/00-overview/10-faq.md"],
            "acceptance_criteria": ["FAQ 链接到具体学习页。"],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
        {
            "id": "launch-evidence-gallery-depth",
            "title": "[Evidence] Add more public-demo evidence snippets",
            "labels": ["lab", "evidence", "feedback", "enhancement"],
            "priority": "P1",
            "source_module": "cross-cutting",
            "learning_value": "让读者更容易判断输出是否正确。",
            "scope": ["补充脱敏示例输出。"],
            "suggested_files": ["docs/13-output-gallery/01-serving-gateway-evidence.md"],
            "acceptance_criteria": ["不包含真实密钥或私有 endpoint。"],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        },
    ][:issues]
    return {
        "report_type": "ai_infra_roadmap_pack",
        "summary": {
            "roadmap_readiness": "ready" if ready else "review",
            "issue_seed_count": issues,
        },
        "validation": {"ready_for_public_roadmap": ready},
        "issue_seeds": issue_seeds,
        "recommended_commands": ["PYTHON=.venv/bin/python make roadmap-pack"],
    }


def v02_roadmap_pack() -> dict:
    old_issue = {
        "id": "launch-faq-from-assessment",
        "title": "[Docs] Add FAQ entries from assessment weak spots",
        "labels": ["documentation", "good first issue", "question"],
        "priority": "P0",
        "source_module": "cross-cutting",
        "learning_value": "把测评弱点回流到 FAQ。",
        "scope": ["补充 3 个 FAQ。"],
        "suggested_files": ["docs/00-overview/10-faq.md"],
        "acceptance_criteria": ["FAQ 链接到具体学习页。"],
        "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
    }
    v02_issues = [
        {
            "id": f"v02-starter-{index}",
            "title": f"[v0.2] Starter task {index}",
            "milestone": "v0.2-real-backend" if index <= 2 else "v0.2-community-feedback",
            "labels": ["documentation", "good first issue", "real-backend"],
            "priority": "P0" if index <= 4 else "P1",
            "source_module": "production-migration",
            "learning_value": "把 v0.2 公开增长任务拆成可贡献 issue。",
            "scope": ["补充可验证的小任务。"],
            "suggested_files": ["docs/08-publication/18-v0-2-roadmap.md"],
            "acceptance_criteria": ["包含验收标准。"],
            "verification_commands": ["PYTHON=.venv/bin/python make docs-quality"],
        }
        for index in range(1, 9)
    ]
    issue_seeds = [old_issue, *v02_issues]
    return {
        "report_type": "ai_infra_roadmap_pack",
        "summary": {
            "roadmap_readiness": "ready",
            "issue_seed_count": len(issue_seeds),
            "v02_issue_count": len(v02_issues),
        },
        "validation": {"ready_for_public_roadmap": True},
        "issue_seeds": issue_seeds,
        "recommended_commands": ["PYTHON=.venv/bin/python make roadmap-pack"],
    }


def test_build_launch_pack_creates_release_notes_and_starter_issues(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief())
    write_json(roadmap, minimal_roadmap_pack())

    packet = build_launch_pack(release, roadmap, strict=True)

    assert packet["report_type"] == "ai_infra_launch_pack"
    assert packet["summary"]["launch_readiness"] == "ready"
    assert packet["validation"]["ready_for_public_launch"] is True
    assert packet["summary"]["starter_issue_count"] == 2
    assert packet["release_notes"]["title"] == "AI Infra Handbook v0.1.0-learning-site"
    assert packet["starter_issues"][0]["difficulty"] == "beginner"
    assert packet["starter_issues"][1]["labels"] == ["documentation", "enhancement", "question"]
    markdown = render_markdown(packet)
    assert "AI Infra Launch Pack" in markdown
    assert "[Docs] Add FAQ entries" in markdown
    assert "Difficulty: `beginner`" in markdown


def test_build_launch_pack_includes_openai_compatible_verification_when_evidence_exists(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief(openai_compatible=True))
    write_json(roadmap, minimal_roadmap_pack())

    packet = build_launch_pack(release, roadmap, strict=True)

    assert "PYTHON=.venv/bin/python make openai-compatible-smoke" in packet["release_notes"]["verification"]
    assert any("OpenAI-compatible adapter" in item for item in packet["release_notes"]["highlights"])
    assert "PYTHON=.venv/bin/python make openai-compatible-smoke" in packet["recommended_commands"]


def test_strict_mode_rejects_unready_release_brief(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief(ready=False))
    write_json(roadmap, minimal_roadmap_pack())

    with pytest.raises(LaunchPackError, match="release brief is not ready"):
        build_launch_pack(release, roadmap, strict=True)

    packet = build_launch_pack(release, roadmap, strict=False)
    assert packet["summary"]["launch_readiness"] == "review"


def test_strict_mode_rejects_unready_roadmap_pack(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief())
    write_json(roadmap, minimal_roadmap_pack(ready=False))

    with pytest.raises(LaunchPackError, match="roadmap pack is not ready"):
        build_launch_pack(release, roadmap, strict=True)


def test_strict_mode_rejects_roadmap_without_issue_seeds(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief())
    write_json(roadmap, minimal_roadmap_pack(issues=0))

    with pytest.raises(LaunchPackError, match="roadmap pack has no issue seeds"):
        build_launch_pack(release, roadmap, strict=True)


def test_strict_mode_rejects_stale_roadmap_summary(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    payload = minimal_roadmap_pack()
    payload["summary"]["issue_seed_count"] = 99
    write_json(release, minimal_release_brief())
    write_json(roadmap, payload)

    with pytest.raises(LaunchPackError, match="issue seed count does not match"):
        build_launch_pack(release, roadmap, strict=True)


def test_normalize_labels_uses_github_default_labels() -> None:
    assert normalize_labels(["lab", "evidence", "feedback", "enhancement"]) == [
        "documentation",
        "enhancement",
        "question",
    ]
    assert normalize_labels(["unknown-special-label"]) == ["enhancement"]
    assert normalize_labels([]) == ["enhancement"]


def test_write_outputs_persists_launch_pack(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief())
    write_json(roadmap, minimal_roadmap_pack())
    packet = build_launch_pack(release, roadmap, strict=True)

    json_target, markdown_target = write_outputs(packet, tmp_path / "launch.json", tmp_path / "launch.md")

    assert json.loads(json_target.read_text())["summary"]["launch_readiness"] == "ready"
    assert markdown_target.read_text().startswith("# AI Infra Launch Pack")
    issue_files = sorted((tmp_path / "github-issues").glob("*.md"))
    assert len(issue_files) == 2
    assert issue_files[0].read_text().startswith("# [Docs] Add FAQ entries from assessment weak spots")


def test_write_outputs_removes_stale_github_issue_markdown(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    issue_dir = tmp_path / "github-issues"
    issue_dir.mkdir()
    stale = issue_dir / "99-stale.md"
    stale.write_text("# stale")
    write_json(release, minimal_release_brief())
    write_json(roadmap, minimal_roadmap_pack())
    packet = build_launch_pack(release, roadmap, strict=True)

    write_outputs(packet, tmp_path / "launch.json", tmp_path / "launch.md", issue_dir=issue_dir)

    issue_files = sorted(issue_dir.glob("*.md"))
    assert len(issue_files) == 2
    assert stale not in issue_files


def test_render_issue_markdown_contains_copyable_github_issue_sections(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief())
    write_json(roadmap, minimal_roadmap_pack())
    packet = build_launch_pack(release, roadmap, strict=True)

    markdown = render_issue_markdown(packet["starter_issues"][0])

    assert "## Background" in markdown
    assert "## Files To Change" in markdown
    assert "## Acceptance Criteria" in markdown
    assert "## Verification" in markdown
    assert "`PYTHON=.venv/bin/python make docs-quality`" in markdown


def test_launch_pack_prioritizes_v02_starter_issues_and_preserves_milestones(tmp_path: Path) -> None:
    release = tmp_path / "release.json"
    roadmap = tmp_path / "roadmap.json"
    write_json(release, minimal_release_brief())
    write_json(roadmap, v02_roadmap_pack())

    packet = build_launch_pack(release, roadmap, strict=True)

    assert packet["summary"]["starter_issue_count"] == 8
    assert packet["summary"]["v02_starter_issue_count"] == 8
    assert all(issue["id"].startswith("v02-") for issue in packet["starter_issues"])
    assert packet["starter_issues"][0]["milestone"].startswith("v0.2-")
    assert packet["starter_issues"][0]["labels"] == ["documentation", "good first issue", "enhancement"]
    issue_markdown = render_issue_markdown(packet["starter_issues"][0])
    assert "- Milestone: `v0.2-real-backend`" in issue_markdown
