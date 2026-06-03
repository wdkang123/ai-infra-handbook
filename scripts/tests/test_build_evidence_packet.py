from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.build_evidence_packet import MissingArtifactError, build_evidence_packet, render_markdown


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))


def write_text(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload)


def create_smoke_artifacts(root: Path) -> None:
    serving = root / "serving"
    write_json(serving / "inference_health.json", {"status": "healthy", "engine": "mock"})
    write_json(
        serving / "gateway_health.json",
        {"status": "healthy", "upstream_services": {"vllm-local": "healthy"}},
    )
    write_json(serving / "inference_models.json", {"data": [{"id": "Qwen/Qwen2.5-0.5B-Instruct"}]})
    write_json(serving / "gateway_models.json", {"data": [{"id": "vllm-local"}]})
    write_json(serving / "inference_events_summary.json", {"summary": {"event_type_counts": {"request_success": 1}}})
    write_json(serving / "gateway_events_summary.json", {"summary": {"event_type_counts": {"request_success": 1}}})
    write_json(
        serving / "gateway_failure_summary.json",
        {"failure_summary": {"status_code_counts": {"404": 1}}},
    )
    write_json(serving / "inference_request_index.json", {"request_index": {"matched_request_count": 1}})
    write_json(serving / "gateway_request_index.json", {"request_index": {"matched_request_count": 1}})
    write_json(serving / "inference_request_timeline.json", {"timeline": {"event_types": ["request_success"]}})
    write_json(serving / "gateway_request_timeline.json", {"timeline": {"event_types": ["upstream_attempt"]}})
    write_text(serving / "inference_metrics.prom", "vllm_num_requests_total 1\n")
    write_text(serving / "gateway_metrics.prom", "ai_gateway_requests_total 1\n")

    eval_dir = root / "eval"
    write_json(
        eval_dir / "baseline.json",
        {
            "task": "mmlu",
            "model": "Qwen/Qwen2.5-0.5B-Instruct",
            "backend": "vllm",
            "accuracy": 0.65,
            "num_samples": 100,
            "num_fewshot": 5,
            "metrics": {"mmlu": 0.65},
        },
    )
    write_json(
        eval_dir / "baseline" / "sample_summary.json",
        {"sample_count": 2, "passed_count": 1, "failed_count": 1, "average_score": 0.65},
    )
    write_json(
        eval_dir / "baseline" / "sample_analysis.json",
        {
            "pass_rate": 0.5,
            "score_buckets": {"mid_0_5_to_0_8": 2},
            "judge_reason_counts": {"mock": 2},
            "failed_sample_ids": ["mmlu-2"],
        },
    )
    write_json(
        eval_dir / "compare.json",
        {
            "summary": {
                "verdict": "unchanged",
                "release_recommendation": "review",
                "delta": 0.0,
                "min_delta": 0.0,
                "release_reasons": ["unchanged"],
            }
        },
    )
    write_json(
        eval_dir / "leaderboard.json",
        {
            "entry_count": 1,
            "model_count": 1,
            "backend_groups": {"vllm": []},
            "fewshot_groups": {"5": []},
        },
    )
    write_json(eval_dir / "run_index.json", {"matched_run_count": 1})
    write_json(
        eval_dir / "comparison_index.json",
        {"matched_comparison_count": 1, "verdict_counts": {"unchanged": 1}, "recommendation_counts": {"review": 1}},
    )

    finetune = root / "finetune"
    write_json(
        finetune / "run" / "run_manifest.json",
        {
            "method": "lora",
            "model": "Qwen/Qwen2.5-0.5B-Instruct",
            "output_dir": "run",
            "dataset": {"id": "train@sha256:abc", "version": "sha256:abc"},
        },
    )
    write_json(
        finetune / "run" / "data" / "dataset_summary.json",
        {
            "records": 2,
            "messages": 4,
            "role_counts": {"user": 2, "assistant": 2},
            "dataset_version": "sha256:abc",
            "dataset_sha256": "abc",
        },
    )
    write_json(
        finetune / "run" / "checkpoints" / "checkpoint_index.json",
        {
            "checkpoint_count": 1,
            "latest_checkpoint": "checkpoint-0001",
            "checkpoints": [{"adapter_model_sha256": "adapter-sha", "resumable": True}],
        },
    )
    write_json(
        finetune / "exported" / "export_manifest.json",
        {
            "status": "success",
            "adapter_format": "mock-peft-adapter",
            "duration_seconds": 0.1,
            "exported_file_count": 3,
            "lineage": {
                "source_checkpoint": "checkpoint-0001",
                "training_method": "lora",
                "training_model": "Qwen/Qwen2.5-0.5B-Instruct",
                "dataset_id": "train@sha256:abc",
                "dataset_version": "sha256:abc",
                "epochs": 1,
            },
        },
    )
    write_json(
        finetune / "dataset_registry_report.json",
        {"entry_count": 1, "duplicate_entry_count": 0},
    )
    write_json(finetune / "run_index.json", {"matched_run_count": 1})
    write_json(
        finetune / "export_index.json",
        {
            "matched_export_count": 1,
            "status_counts": {"success": 1},
            "exports": [{"adapter_model_sha256": "adapter-sha"}],
        },
    )


def create_openai_compatible_artifacts(root: Path) -> None:
    write_json(root / "fake_backend_health.json", {"status": "healthy", "service": "fake-openai-compatible"})
    write_json(
        root / "inference_health.json",
        {
            "status": "healthy",
            "engine": "openai-compatible",
            "model": "Qwen/Qwen2.5-0.5B-Instruct",
            "upstream_base_url_configured": True,
            "api_key_configured": True,
        },
    )
    write_json(root / "inference_models.json", {"data": [{"id": "Qwen/Qwen2.5-0.5B-Instruct"}]})
    write_text(root / "non_stream_headers.txt", "HTTP/1.1 200 OK\nx-request-id: req_openai_adapter_1\n")
    write_json(
        root / "non_stream_response.json",
        {
            "choices": [{"message": {"content": "[fake-openai] adapter smoke"}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 7, "total_tokens": 10},
        },
    )
    write_text(root / "stream_response.sse", 'data: {"delta":"[fake-openai] adapter stream"}\n\ndata: [DONE]\n')
    write_text(root / "inference_metrics.prom", "vllm_num_requests_total 2\nvllm_completion_tokens_total 14\n")
    write_json(
        root / "non_stream_events.json",
        {"timeline": {"request_id": "req_openai_adapter_1", "engines": ["openai-compatible"]}},
    )
    write_json(
        root / "stream_events.json",
        {"timeline": {"request_id": "req_openai_adapter_stream_1", "engines": ["openai-compatible"]}},
    )


def set_eval_recommendation(root: Path, recommendation: str, *, verdict: str = "unchanged") -> None:
    write_json(
        root / "eval" / "compare.json",
        {
            "summary": {
                "verdict": verdict,
                "release_recommendation": recommendation,
                "delta": 0.0,
                "min_delta": 0.0,
                "release_reasons": [recommendation],
            }
        },
    )
    write_json(
        root / "eval" / "comparison_index.json",
        {
            "matched_comparison_count": 1,
            "verdict_counts": {verdict: 1},
            "recommendation_counts": {recommendation: 1},
        },
    )


def test_build_evidence_packet_summarizes_all_sections(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)

    packet = build_evidence_packet(tmp_path, strict=True)

    assert packet["report_type"] == "ai_infra_evidence_packet"
    assert packet["summary"]["section_count"] == 3
    assert packet["summary"]["available_section_count"] == 3
    assert packet["summary"]["release_recommendation"] == "review"
    assert packet["release_review"]["gate"] == "warn"
    assert packet["sections"]["serving_gateway"]["models"]["gateway_model_ids"] == ["vllm-local"]
    assert packet["sections"]["eval"]["sample_summary"]["pass_rate"] == 0.5
    assert packet["sections"]["finetune"]["export"]["adapter_model_sha256"] == "adapter-sha"
    markdown = render_markdown(packet)
    assert "AI Infra Evidence Packet" in markdown
    assert "Release Review Summary" in markdown


def test_build_evidence_packet_includes_optional_openai_compatible_section(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path / "smoke")
    create_openai_compatible_artifacts(tmp_path / "openai-compatible-smoke")

    packet = build_evidence_packet(
        tmp_path / "smoke",
        openai_smoke_dir=tmp_path / "openai-compatible-smoke",
        strict=True,
    )

    assert packet["summary"]["available_section_count"] == 4
    assert packet["summary"]["section_count"] == 4
    assert packet["sections"]["openai_compatible"]["status"] == "available"
    assert packet["sections"]["openai_compatible"]["health"]["inference_engine"] == "openai-compatible"
    assert packet["sections"]["openai_compatible"]["requests"]["non_stream_request_id"] == "req_openai_adapter_1"
    assert "OpenAI-compatible Adapter" in render_markdown(packet)


def test_strict_mode_rejects_missing_artifacts(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)
    (tmp_path / "eval" / "compare.json").unlink()

    with pytest.raises(MissingArtifactError):
        build_evidence_packet(tmp_path, strict=True)

    packet = build_evidence_packet(tmp_path, strict=False)
    assert packet["summary"]["missing_artifact_count"] == 1
    assert packet["sections"]["eval"]["status"] == "partial"
    assert packet["release_review"]["gate"] == "incomplete"


def test_release_review_passes_when_required_evidence_is_complete(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)
    set_eval_recommendation(tmp_path, "approve")

    packet = build_evidence_packet(tmp_path, strict=True)
    review = packet["release_review"]

    assert review["gate"] == "pass"
    assert review["smoke_status"] == "pass"
    assert review["gateway_status"] == "pass"
    assert review["inference_status"] == "pass"
    assert review["eval_recommendation"] == "approve"
    assert review["finetune_lineage_status"] == "pass"
    assert review["evidence_completeness"] == "complete"
    assert review["known_risks"] == []


def test_release_review_blocks_eval_regression(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)
    set_eval_recommendation(tmp_path, "block", verdict="regressed")

    packet = build_evidence_packet(tmp_path, strict=True)

    assert packet["release_review"]["gate"] == "block"
    assert packet["release_review"]["eval_recommendation"] == "block"
    assert any("eval" in item.lower() for item in packet["release_review"]["known_risks"])


def test_release_review_blocks_unhealthy_serving_evidence(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)
    set_eval_recommendation(tmp_path, "approve")
    write_json(tmp_path / "serving" / "inference_health.json", {"status": "unhealthy", "engine": "mock"})

    packet = build_evidence_packet(tmp_path, strict=True)
    review = packet["release_review"]

    assert review["gate"] == "block"
    assert review["smoke_status"] == "block"
    assert review["inference_status"] == "block"
    assert any("inference" in item.lower() for item in review["known_risks"])


def test_release_review_marks_missing_eval_evidence_incomplete(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)
    (tmp_path / "eval" / "compare.json").unlink()

    packet = build_evidence_packet(tmp_path, strict=False)
    review = packet["release_review"]

    assert review["gate"] == "incomplete"
    assert review["eval_recommendation"] == "missing"
    assert review["evidence_completeness"] == "incomplete"
    assert any("eval" in item.lower() for item in review["next_actions"])


def test_release_review_marks_missing_finetune_lineage_incomplete(tmp_path: Path) -> None:
    create_smoke_artifacts(tmp_path)
    set_eval_recommendation(tmp_path, "approve")
    (tmp_path / "finetune" / "exported" / "export_manifest.json").unlink()

    packet = build_evidence_packet(tmp_path, strict=False)
    review = packet["release_review"]

    assert review["gate"] == "incomplete"
    assert review["finetune_lineage_status"] == "incomplete"
    assert review["evidence_completeness"] == "incomplete"
    assert any("finetune" in item.lower() or "manifest" in item.lower() for item in review["known_risks"])


def test_evidence_packet_does_not_echo_openai_compatible_secrets(tmp_path: Path) -> None:
    secret = "sk-test-should-not-appear"
    create_smoke_artifacts(tmp_path / "smoke")
    create_openai_compatible_artifacts(tmp_path / "openai-compatible-smoke")
    write_text(
        tmp_path / "openai-compatible-smoke" / "non_stream_headers.txt",
        f"HTTP/1.1 200 OK\nx-request-id: req_openai_adapter_1\nauthorization: Bearer {secret}\n",
    )
    write_json(
        tmp_path / "openai-compatible-smoke" / "non_stream_response.json",
        {
            "choices": [{"message": {"content": f"[fake-openai] {secret}"}}],
            "usage": {"prompt_tokens": 3, "completion_tokens": 7, "total_tokens": 10},
        },
    )

    packet = build_evidence_packet(
        tmp_path / "smoke",
        openai_smoke_dir=tmp_path / "openai-compatible-smoke",
        strict=True,
    )
    rendered = render_markdown(packet)

    assert secret not in json.dumps(packet, ensure_ascii=False)
    assert secret not in rendered
