from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.build_release_brief import ReleaseBriefError, build_release_brief, render_markdown, write_outputs


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))


def minimal_inventory() -> dict:
    return {
        "report_type": "ai_infra_learning_inventory",
        "summary": {
            "page_count": 119,
            "section_count": 16,
            "course_track_count": 7,
            "missing_track_route_count": 0,
        },
        "quality_signals": {
            "hands_on_lab_pages": 7,
            "assessment_pages": 6,
            "case_study_pages": 4,
            "evidence_gallery_pages": 8,
            "workshop_kit_pages": 7,
            "project_count": 4,
        },
        "sections": [
            {"title": "总览与学习路径", "page_count": 16, "learning_weight": 100},
            {"title": "参考资料", "page_count": 10, "learning_weight": 80},
        ],
        "course_tracks": [
            {
                "id": "zero-to-one",
                "title": "从 0 到 1 主线",
                "matched_route_count": 8,
                "route_count": 8,
                "missing_routes": [],
            }
        ],
    }


def minimal_evidence() -> dict:
    return {
        "report_type": "ai_infra_evidence_packet",
        "summary": {
            "section_count": 3,
            "available_sections": ["serving_gateway", "eval", "finetune"],
            "available_section_count": 3,
            "missing_artifact_count": 0,
            "release_recommendation": "review",
            "finetune_export_status": "success",
            "release_review_gate": "warn",
            "evidence_completeness": "complete",
        },
        "release_review": {
            "gate": "warn",
            "smoke_status": "pass",
            "gateway_status": "pass",
            "inference_status": "pass",
            "eval_recommendation": "review",
            "eval_gate": "warn",
            "finetune_lineage_status": "pass",
            "evidence_completeness": "complete",
            "known_risks": ["Eval recommendation asks for review."],
            "next_actions": ["Read eval release reasons before publishing."],
        },
        "sections": {
            "serving_gateway": {
                "status": "available",
                "health": {"inference_status": "healthy", "gateway_status": "healthy"},
                "events": {"gateway_status_code_counts": {"401": 1, "404": 1}},
            },
            "eval": {
                "status": "available",
                "release_recommendation": "review",
                "run": {"task": "mmlu", "accuracy": 0.65},
            },
            "finetune": {
                "status": "available",
                "export_status": "success",
                "run": {"method": "lora", "dataset_id": "train@sha256:abc"},
                "export_index": {"adapter_model_sha256": "adapter-sha"},
            },
        },
    }


def evidence_with_openai_compatible() -> dict:
    payload = minimal_evidence()
    payload["summary"]["section_count"] = 4
    payload["summary"]["available_sections"] = ["serving_gateway", "eval", "finetune", "openai_compatible"]
    payload["summary"]["available_section_count"] = 4
    payload["summary"]["openai_compatible_status"] = "available"
    payload["sections"]["openai_compatible"] = {
        "status": "available",
        "health": {"inference_engine": "openai-compatible"},
        "requests": {
            "non_stream_status_code": 200,
            "fake_upstream_marker_present": True,
            "stream_done_marker_present": True,
        },
    }
    return payload


def test_build_release_brief_combines_inventory_and_evidence(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    write_json(inventory, minimal_inventory())
    write_json(evidence, minimal_evidence())

    brief = build_release_brief(inventory, evidence, strict=True)

    assert brief["report_type"] == "ai_infra_release_brief"
    assert brief["summary"]["release_readiness"] == "ready"
    assert brief["summary"]["docs_pages"] == 119
    assert brief["summary"]["evidence_sections"] == 3
    assert brief["summary"]["eval_release_gate"] == "warn"
    assert brief["summary"]["release_review_gate"] == "warn"
    assert brief["summary"]["evidence_completeness"] == "complete"
    assert brief["summary"]["public_release_gate"] == "warn"
    assert brief["validation"]["ready_for_public_review"] is True
    assert brief["runtime_evidence"]["eval"]["task"] == "mmlu"
    assert brief["runtime_evidence"]["eval"]["release_gate"] == "warn"
    assert brief["runtime_evidence"]["release_review"]["gate"] == "warn"
    assert "AI Infra Release Brief" in render_markdown(brief)
    assert "## Release Gate" in render_markdown(brief)
    assert "Evidence review" in render_markdown(brief)


def test_build_release_brief_surfaces_openai_compatible_evidence(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    write_json(inventory, minimal_inventory())
    write_json(evidence, evidence_with_openai_compatible())

    brief = build_release_brief(inventory, evidence, strict=True)

    assert brief["summary"]["evidence_sections"] == 4
    assert brief["runtime_evidence"]["openai_compatible"]["inference_engine"] == "openai-compatible"
    markdown = render_markdown(brief)
    assert "OpenAI-compatible adapter status" in markdown
    assert "OpenAI-compatible fake marker" in markdown


def test_release_gate_maps_eval_approve_to_public_pass(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    payload = minimal_evidence()
    payload["summary"]["release_recommendation"] = "approve"
    payload["summary"]["release_review_gate"] = "pass"
    payload["release_review"]["gate"] = "pass"
    payload["release_review"]["eval_recommendation"] = "approve"
    payload["release_review"]["eval_gate"] = "pass"
    payload["release_review"]["known_risks"] = []
    payload["release_review"]["next_actions"] = []
    payload["sections"]["eval"]["release_recommendation"] = "approve"
    write_json(inventory, minimal_inventory())
    write_json(evidence, payload)

    brief = build_release_brief(inventory, evidence, strict=True)

    assert brief["summary"]["eval_release_gate"] == "pass"
    assert brief["summary"]["public_release_gate"] == "pass"
    assert brief["release_gate"]["public"]["gate"] == "pass"


def test_release_gate_maps_eval_block_to_public_block(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    payload = minimal_evidence()
    payload["summary"]["release_recommendation"] = "block"
    payload["summary"]["release_review_gate"] = "block"
    payload["release_review"]["gate"] = "block"
    payload["release_review"]["eval_recommendation"] = "block"
    payload["release_review"]["eval_gate"] = "block"
    payload["release_review"]["known_risks"] = ["Eval recommendation is block."]
    payload["sections"]["eval"]["release_recommendation"] = "block"
    write_json(inventory, minimal_inventory())
    write_json(evidence, payload)

    brief = build_release_brief(inventory, evidence, strict=True)

    assert brief["summary"]["eval_release_gate"] == "block"
    assert brief["summary"]["public_release_gate"] == "block"
    assert any("Eval comparison recommends block" in reason for reason in brief["release_gate"]["public"]["reasons"])


def test_release_brief_blocks_incomplete_release_review_even_when_eval_approves(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    payload = minimal_evidence()
    payload["summary"]["release_recommendation"] = "approve"
    payload["summary"]["release_review_gate"] = "incomplete"
    payload["summary"]["evidence_completeness"] = "incomplete"
    payload["release_review"]["gate"] = "incomplete"
    payload["release_review"]["eval_recommendation"] = "approve"
    payload["release_review"]["eval_gate"] = "pass"
    payload["release_review"]["evidence_completeness"] = "incomplete"
    payload["release_review"]["known_risks"] = ["Finetune export manifest or lineage fields are incomplete."]
    payload["sections"]["eval"]["release_recommendation"] = "approve"
    write_json(inventory, minimal_inventory())
    write_json(evidence, payload)

    brief = build_release_brief(inventory, evidence, strict=True)

    assert brief["summary"]["eval_release_gate"] == "pass"
    assert brief["summary"]["release_review_gate"] == "incomplete"
    assert brief["summary"]["public_release_gate"] == "block"
    assert any("release review is incomplete" in reason for reason in brief["release_gate"]["public"]["reasons"])


def test_public_release_gate_blocks_validation_errors_even_with_passing_evidence(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    inventory_payload = minimal_inventory()
    inventory_payload["summary"]["missing_track_route_count"] = 1
    payload = minimal_evidence()
    payload["summary"]["release_recommendation"] = "approve"
    payload["summary"]["release_review_gate"] = "pass"
    payload["release_review"]["gate"] = "pass"
    payload["release_review"]["eval_recommendation"] = "approve"
    payload["release_review"]["eval_gate"] = "pass"
    payload["release_review"]["known_risks"] = []
    payload["release_review"]["next_actions"] = []
    payload["sections"]["eval"]["release_recommendation"] = "approve"
    write_json(inventory, inventory_payload)
    write_json(evidence, payload)

    brief = build_release_brief(inventory, evidence, strict=False)

    assert brief["summary"]["eval_release_gate"] == "pass"
    assert brief["summary"]["release_review_gate"] == "pass"
    assert brief["summary"]["public_release_gate"] == "block"
    assert any("missing tracked routes" in reason for reason in brief["release_gate"]["public"]["reasons"])


def test_strict_mode_rejects_incomplete_evidence(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    payload = minimal_evidence()
    payload["summary"]["missing_artifact_count"] = 1
    write_json(inventory, minimal_inventory())
    write_json(evidence, payload)

    with pytest.raises(ReleaseBriefError, match="missing artifacts"):
        build_release_brief(inventory, evidence, strict=True)

    brief = build_release_brief(inventory, evidence, strict=False)
    assert brief["summary"]["release_readiness"] == "review"
    assert brief["summary"]["public_release_gate"] == "block"


def test_write_outputs_persists_release_brief(tmp_path: Path) -> None:
    inventory = tmp_path / "inventory.json"
    evidence = tmp_path / "evidence.json"
    write_json(inventory, minimal_inventory())
    write_json(evidence, minimal_evidence())
    brief = build_release_brief(inventory, evidence, strict=True)

    json_target, markdown_target = write_outputs(brief, tmp_path / "brief.json", tmp_path / "brief.md")

    assert json.loads(json_target.read_text())["summary"]["release_readiness"] == "ready"
    assert markdown_target.read_text().startswith("# AI Infra Release Brief")
