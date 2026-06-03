"""Build an end-to-end evidence packet from smoke-test artifacts."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class MissingArtifactError(RuntimeError):
    """Raised when strict mode is enabled and required evidence is missing."""


def build_evidence_packet(
    smoke_dir: str | Path,
    *,
    openai_smoke_dir: str | Path | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    smoke_path = Path(smoke_dir)
    openai_smoke_path = Path(openai_smoke_dir) if openai_smoke_dir else smoke_path.parent / "openai-compatible-smoke"
    missing: list[dict[str, str]] = []
    sections = {
        "serving_gateway": build_serving_gateway_section(smoke_path / "serving", missing),
        "eval": build_eval_section(smoke_path / "eval", missing),
        "finetune": build_finetune_section(smoke_path / "finetune", missing),
        "openai_compatible": build_openai_compatible_section(openai_smoke_path, missing),
    }
    if strict and missing:
        missing_paths = ", ".join(item["path"] for item in missing)
        raise MissingArtifactError(f"Missing required evidence artifacts: {missing_paths}")

    collected_sections = [name for name, section in sections.items() if section["status"] != "not_collected"]
    available_sections = [name for name in collected_sections if sections[name]["status"] == "available"]
    release_review = build_release_review(sections, missing)
    return {
        "report_type": "ai_infra_evidence_packet",
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "source": {
            "smoke_dir": str(smoke_path),
            "openai_smoke_dir": str(openai_smoke_path),
        },
        "summary": {
            "section_count": len(collected_sections),
            "available_sections": available_sections,
            "available_section_count": len(available_sections),
            "missing_artifact_count": len(missing),
            "release_recommendation": sections["eval"].get("release_recommendation"),
            "finetune_export_status": sections["finetune"].get("export_status"),
            "openai_compatible_status": sections["openai_compatible"].get("status"),
            "release_review_gate": release_review["gate"],
            "evidence_completeness": release_review["evidence_completeness"],
        },
        "release_review": release_review,
        "sections": sections,
        "missing_artifacts": missing,
        "review_prompts": [
            "Can a reader trace one request through gateway and inference evidence?",
            "Can a reader explain the eval release recommendation from the comparison report?",
            "Can a reader trace the finetune export back to dataset, run, and checkpoint?",
            "If OpenAI-compatible smoke evidence exists, can a reader prove the adapter path without a real key?",
            "Which conclusions are supported by this evidence, and which still need production data?",
        ],
    }


def build_serving_gateway_section(serving_dir: Path, missing: list[dict[str, str]]) -> dict[str, Any]:
    files = {
        "inference_health": serving_dir / "inference_health.json",
        "gateway_health": serving_dir / "gateway_health.json",
        "inference_models": serving_dir / "inference_models.json",
        "gateway_models": serving_dir / "gateway_models.json",
        "inference_events_summary": serving_dir / "inference_events_summary.json",
        "gateway_events_summary": serving_dir / "gateway_events_summary.json",
        "gateway_failure_summary": serving_dir / "gateway_failure_summary.json",
        "inference_request_index": serving_dir / "inference_request_index.json",
        "gateway_request_index": serving_dir / "gateway_request_index.json",
        "inference_request_timeline": serving_dir / "inference_request_timeline.json",
        "gateway_request_timeline": serving_dir / "gateway_request_timeline.json",
        "inference_metrics": serving_dir / "inference_metrics.prom",
        "gateway_metrics": serving_dir / "gateway_metrics.prom",
    }
    loaded = {
        name: read_json_artifact(path, "serving_gateway", missing)
        for name, path in files.items()
        if path.suffix == ".json"
    }
    inference_metrics = read_text_artifact(files["inference_metrics"], "serving_gateway", missing)
    gateway_metrics = read_text_artifact(files["gateway_metrics"], "serving_gateway", missing)

    inference_health = loaded.get("inference_health") or {}
    gateway_health = loaded.get("gateway_health") or {}
    inference_models = loaded.get("inference_models") or {}
    gateway_models = loaded.get("gateway_models") or {}
    inference_summary = (loaded.get("inference_events_summary") or {}).get("summary", {})
    gateway_summary = (loaded.get("gateway_events_summary") or {}).get("summary", {})
    gateway_failures = (loaded.get("gateway_failure_summary") or {}).get("failure_summary", {})

    return {
        "status": section_status(files.values()),
        "files": file_manifest(files, serving_dir),
        "health": {
            "inference_status": inference_health.get("status"),
            "inference_engine": inference_health.get("engine"),
            "gateway_status": gateway_health.get("status"),
            "gateway_upstream_services": gateway_health.get("upstream_services", {}),
        },
        "models": {
            "inference_model_ids": model_ids(inference_models),
            "gateway_model_ids": model_ids(gateway_models),
        },
        "events": {
            "inference_event_type_counts": inference_summary.get("event_type_counts", {}),
            "gateway_event_type_counts": gateway_summary.get("event_type_counts", {}),
            "gateway_status_code_counts": gateway_failures.get("status_code_counts", {}),
            "inference_request_count": (loaded.get("inference_request_index") or {})
            .get("request_index", {})
            .get("matched_request_count"),
            "gateway_request_count": (loaded.get("gateway_request_index") or {})
            .get("request_index", {})
            .get("matched_request_count"),
        },
        "metrics": {
            "inference_metric_names": prometheus_metric_names(inference_metrics or ""),
            "gateway_metric_names": prometheus_metric_names(gateway_metrics or ""),
        },
        "evidence_notes": [
            "Health snapshots show whether gateway can see its inference upstream.",
            "Header and event snapshots should be paired by request id when explaining one request.",
            "Metrics prove counters are moving, not that latency or quality is production-ready.",
        ],
    }


def build_openai_compatible_section(openai_dir: Path, missing: list[dict[str, str]]) -> dict[str, Any]:
    files = {
        "fake_backend_health": openai_dir / "fake_backend_health.json",
        "inference_health": openai_dir / "inference_health.json",
        "inference_models": openai_dir / "inference_models.json",
        "non_stream_headers": openai_dir / "non_stream_headers.txt",
        "non_stream_response": openai_dir / "non_stream_response.json",
        "stream_response": openai_dir / "stream_response.sse",
        "inference_metrics": openai_dir / "inference_metrics.prom",
        "non_stream_events": openai_dir / "non_stream_events.json",
        "stream_events": openai_dir / "stream_events.json",
    }
    if not openai_dir.exists():
        return {
            "status": "not_collected",
            "files": file_manifest(files, openai_dir),
            "health": {},
            "models": {},
            "requests": {},
            "events": {},
            "metrics": {},
            "evidence_notes": [
                "Run make openai-compatible-smoke before infra-evidence to include adapter smoke evidence.",
                "This optional section is intentionally not required for the default quickstart evidence packet.",
            ],
        }

    loaded = {
        name: read_json_artifact(path, "openai_compatible", missing)
        for name, path in files.items()
        if path.suffix == ".json"
    }
    non_stream_headers = read_text_artifact(files["non_stream_headers"], "openai_compatible", missing) or ""
    stream_response = read_text_artifact(files["stream_response"], "openai_compatible", missing) or ""
    inference_metrics = read_text_artifact(files["inference_metrics"], "openai_compatible", missing) or ""
    fake_backend_health = loaded.get("fake_backend_health") or {}
    inference_health = loaded.get("inference_health") or {}
    non_stream_response = loaded.get("non_stream_response") or {}
    non_stream_timeline = (loaded.get("non_stream_events") or {}).get("timeline", {})
    stream_timeline = (loaded.get("stream_events") or {}).get("timeline", {})

    return {
        "status": section_status(files.values()),
        "files": file_manifest(files, openai_dir),
        "health": {
            "fake_backend_status": fake_backend_health.get("status"),
            "inference_status": inference_health.get("status"),
            "inference_engine": inference_health.get("engine"),
            "model": inference_health.get("model"),
            "upstream_base_url_configured": inference_health.get("upstream_base_url_configured"),
            "api_key_configured": inference_health.get("api_key_configured"),
        },
        "models": {
            "inference_model_ids": model_ids(loaded.get("inference_models") or {}),
        },
        "requests": {
            "non_stream_status_code": http_status_code(non_stream_headers),
            "non_stream_request_id": header_value(non_stream_headers, "x-request-id"),
            "fake_upstream_marker_present": "[fake-openai]" in json.dumps(non_stream_response, ensure_ascii=False),
            "usage_total_tokens": (non_stream_response.get("usage") or {}).get("total_tokens"),
            "stream_done_marker_present": "data: [DONE]" in stream_response,
            "stream_fake_upstream_marker_present": "[fake-openai]" in stream_response,
        },
        "events": {
            "non_stream_request_id": non_stream_timeline.get("request_id"),
            "stream_request_id": stream_timeline.get("request_id"),
            "non_stream_engines": non_stream_timeline.get("engines", []),
            "stream_engines": stream_timeline.get("engines", []),
            "non_stream_terminal_event_type": non_stream_timeline.get("terminal_event_type"),
            "stream_terminal_event_type": stream_timeline.get("terminal_event_type"),
        },
        "metrics": {
            "inference_metric_names": prometheus_metric_names(inference_metrics),
        },
        "evidence_notes": [
            "Health proves the inference service is running in OpenAI-compatible adapter mode.",
            "The fake upstream marker proves the response did not come from the default mock engine.",
            "Request ids, events, and metrics prove the adapter path still preserves observability evidence.",
        ],
    }


def build_eval_section(eval_dir: Path, missing: list[dict[str, str]]) -> dict[str, Any]:
    files = {
        "run_result": eval_dir / "baseline.json",
        "sample_summary": eval_dir / "baseline" / "sample_summary.json",
        "sample_analysis": eval_dir / "baseline" / "sample_analysis.json",
        "comparison": eval_dir / "compare.json",
        "leaderboard": eval_dir / "leaderboard.json",
        "run_index": eval_dir / "run_index.json",
        "comparison_index": eval_dir / "comparison_index.json",
    }
    loaded = {name: read_json_artifact(path, "eval", missing) for name, path in files.items()}
    run_result = loaded.get("run_result") or {}
    sample_summary = loaded.get("sample_summary") or {}
    sample_analysis = loaded.get("sample_analysis") or {}
    comparison = loaded.get("comparison") or {}
    comparison_summary = comparison.get("summary", {})
    leaderboard = loaded.get("leaderboard") or {}
    run_index = loaded.get("run_index") or {}
    comparison_index = loaded.get("comparison_index") or {}

    return {
        "status": section_status(files.values()),
        "files": file_manifest(files, eval_dir),
        "run": {
            "task": run_result.get("task"),
            "model": run_result.get("model"),
            "backend": run_result.get("backend"),
            "accuracy": run_result.get("accuracy"),
            "num_samples": run_result.get("num_samples"),
            "num_fewshot": run_result.get("num_fewshot"),
            "metrics": run_result.get("metrics", {}),
        },
        "sample_summary": {
            "sample_count": sample_summary.get("sample_count"),
            "passed_count": sample_summary.get("passed_count"),
            "failed_count": sample_summary.get("failed_count"),
            "average_score": sample_summary.get("average_score"),
            "pass_rate": sample_analysis.get("pass_rate"),
            "score_buckets": sample_analysis.get("score_buckets", {}),
            "judge_reason_counts": sample_analysis.get("judge_reason_counts", {}),
            "failed_sample_ids": sample_analysis.get("failed_sample_ids", []),
        },
        "comparison": {
            "verdict": comparison_summary.get("verdict"),
            "release_recommendation": comparison_summary.get("release_recommendation"),
            "delta": comparison_summary.get("delta"),
            "min_delta": comparison_summary.get("min_delta"),
            "release_reasons": comparison_summary.get("release_reasons", []),
        },
        "leaderboard": {
            "entry_count": leaderboard.get("entry_count"),
            "model_count": leaderboard.get("model_count"),
            "backend_groups": sorted((leaderboard.get("backend_groups") or {}).keys()),
            "fewshot_groups": sorted((leaderboard.get("fewshot_groups") or {}).keys()),
        },
        "indexes": {
            "matched_run_count": run_index.get("matched_run_count"),
            "matched_comparison_count": comparison_index.get("matched_comparison_count"),
            "verdict_counts": comparison_index.get("verdict_counts", {}),
            "recommendation_counts": comparison_index.get("recommendation_counts", {}),
        },
        "release_recommendation": comparison_summary.get("release_recommendation"),
        "evidence_notes": [
            "Run evidence records the factual result and sample-level outputs.",
            "Comparison evidence records whether the candidate clears the configured release gate.",
            "Leaderboard evidence is a view over history, not a release decision by itself.",
        ],
    }


def build_finetune_section(finetune_dir: Path, missing: list[dict[str, str]]) -> dict[str, Any]:
    files = {
        "run_manifest": finetune_dir / "run" / "run_manifest.json",
        "dataset_summary": finetune_dir / "run" / "data" / "dataset_summary.json",
        "checkpoint_index": finetune_dir / "run" / "checkpoints" / "checkpoint_index.json",
        "export_manifest": finetune_dir / "exported" / "export_manifest.json",
        "dataset_registry_report": finetune_dir / "dataset_registry_report.json",
        "run_index": finetune_dir / "run_index.json",
        "export_index": finetune_dir / "export_index.json",
    }
    loaded = {name: read_json_artifact(path, "finetune", missing) for name, path in files.items()}
    run_manifest = loaded.get("run_manifest") or {}
    dataset_summary = loaded.get("dataset_summary") or {}
    checkpoint_index = loaded.get("checkpoint_index") or {}
    export_manifest = loaded.get("export_manifest") or {}
    dataset_registry_report = loaded.get("dataset_registry_report") or {}
    run_index = loaded.get("run_index") or {}
    export_index = loaded.get("export_index") or {}
    lineage = export_manifest.get("lineage", {})
    first_checkpoint = first_item(checkpoint_index.get("checkpoints", [])) or {}
    first_export = first_item(export_index.get("exports", [])) or {}

    return {
        "status": section_status(files.values()),
        "files": file_manifest(files, finetune_dir),
        "run": {
            "method": run_manifest.get("method"),
            "model": run_manifest.get("model"),
            "output_dir": run_manifest.get("output_dir"),
            "dataset_id": (run_manifest.get("dataset") or {}).get("id"),
            "dataset_version": (run_manifest.get("dataset") or {}).get("version"),
        },
        "dataset": {
            "records": dataset_summary.get("records"),
            "messages": dataset_summary.get("messages"),
            "role_counts": dataset_summary.get("role_counts", {}),
            "dataset_version": dataset_summary.get("dataset_version"),
            "dataset_sha256": dataset_summary.get("dataset_sha256"),
            "registry_entry_count": dataset_registry_report.get("entry_count"),
            "duplicate_entry_count": dataset_registry_report.get("duplicate_entry_count"),
        },
        "checkpoint": {
            "checkpoint_count": checkpoint_index.get("checkpoint_count"),
            "latest_checkpoint": checkpoint_index.get("latest_checkpoint"),
            "adapter_model_sha256": first_checkpoint.get("adapter_model_sha256"),
            "resumable": first_checkpoint.get("resumable"),
        },
        "export": {
            "status": export_manifest.get("status"),
            "adapter_format": export_manifest.get("adapter_format"),
            "duration_seconds": export_manifest.get("duration_seconds"),
            "exported_file_count": export_manifest.get("exported_file_count"),
            "adapter_model_sha256": first_export.get("adapter_model_sha256"),
            "lineage": {
                "source_checkpoint": lineage.get("source_checkpoint"),
                "training_method": lineage.get("training_method"),
                "training_model": lineage.get("training_model"),
                "dataset_id": lineage.get("dataset_id"),
                "dataset_version": lineage.get("dataset_version"),
                "epochs": lineage.get("epochs"),
            },
        },
        "indexes": {
            "matched_run_count": run_index.get("matched_run_count"),
            "matched_export_count": export_index.get("matched_export_count"),
            "status_counts": export_index.get("status_counts", {}),
        },
        "export_status": export_manifest.get("status"),
        "evidence_notes": [
            "Run manifest records the training method, model, dataset, and artifact pointers.",
            "Checkpoint index records resumability and adapter file fingerprints.",
            "Export manifest records lineage from exported adapter back to checkpoint and dataset.",
        ],
    }


def read_json_artifact(path: Path, section: str, missing: list[dict[str, str]]) -> Any:
    if not path.exists():
        missing.append({"section": section, "path": str(path), "reason": "missing"})
        return None
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        missing.append({"section": section, "path": str(path), "reason": f"invalid_json:{exc.lineno}"})
        return None


def read_text_artifact(path: Path, section: str, missing: list[dict[str, str]]) -> str | None:
    if not path.exists():
        missing.append({"section": section, "path": str(path), "reason": "missing"})
        return None
    return path.read_text()


def section_status(paths: Any) -> str:
    return "available" if all(Path(path).exists() for path in paths) else "partial"


def file_manifest(files: dict[str, Path], root: Path) -> dict[str, dict[str, Any]]:
    return {name: file_entry(path, root) for name, path in files.items()}


def file_entry(path: Path, root: Path) -> dict[str, Any]:
    try:
        display_path = path.relative_to(root).as_posix()
    except ValueError:
        display_path = path.as_posix()
    return {
        "path": display_path,
        "exists": path.exists(),
        "size_bytes": path.stat().st_size if path.exists() else None,
    }


def model_ids(payload: dict[str, Any]) -> list[str]:
    models = payload.get("data", [])
    return [str(model.get("id")) for model in models if isinstance(model, dict) and model.get("id")]


def prometheus_metric_names(metrics_text: str) -> list[str]:
    names: set[str] = set()
    for line in metrics_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = re.match(r"(?P<name>[a-zA-Z_:][a-zA-Z0-9_:]*)", stripped)
        if match:
            names.add(match.group("name"))
    return sorted(names)


def first_item(items: Any) -> dict[str, Any] | None:
    if isinstance(items, list) and items and isinstance(items[0], dict):
        return items[0]
    return None


def http_status_code(headers_text: str) -> int | None:
    for line in headers_text.splitlines():
        if line.lower().startswith("http/"):
            parts = line.split()
            if len(parts) >= 2 and parts[1].isdigit():
                return int(parts[1])
    return None


def build_release_review(sections: dict[str, dict[str, Any]], missing: list[dict[str, str]]) -> dict[str, Any]:
    serving = sections["serving_gateway"]
    eval_section = sections["eval"]
    finetune = sections["finetune"]
    openai = sections["openai_compatible"]
    known_risks: list[str] = []
    next_actions: list[str] = []

    inference_status = health_gate(serving["health"].get("inference_status"))
    gateway_status = health_gate(serving["health"].get("gateway_status"))
    upstream_services = serving["health"].get("gateway_upstream_services", {})
    unhealthy_upstreams = sorted(name for name, status in upstream_services.items() if status != "healthy")
    if unhealthy_upstreams:
        gateway_status = "block"
        known_risks.append(
            "Gateway health reports unhealthy upstream services: " + ", ".join(unhealthy_upstreams) + "."
        )
        next_actions.append("Check gateway upstream health and rerun PYTHON=.venv/bin/python make infra-smoke.")

    smoke_status = combine_component_statuses([inference_status, gateway_status])
    if serving["status"] != "available":
        smoke_status = downgrade_to_incomplete(smoke_status)
        known_risks.append("Serving or gateway smoke evidence is partial; request evidence may not be reproducible.")
        next_actions.append("Regenerate serving evidence with PYTHON=.venv/bin/python make infra-smoke.")
    if inference_status == "block":
        known_risks.append("Inference health is not healthy, so release evidence cannot prove the request path.")
        next_actions.append("Inspect .tmp/smoke/serving/inference_health.json and inference service logs.")
    if gateway_status == "block":
        known_risks.append("Gateway health is not healthy, so routing and request-id evidence cannot be trusted.")
        next_actions.append("Inspect .tmp/smoke/serving/gateway_health.json and gateway service logs.")

    eval_recommendation = eval_section.get("release_recommendation") or "missing"
    eval_status = eval_recommendation_gate(eval_recommendation)
    if eval_section["status"] != "available" or eval_status == "incomplete":
        eval_status = "incomplete"
        eval_recommendation = "missing"
        known_risks.append("Eval comparison evidence is missing or partial; release recommendation is incomplete.")
        next_actions.append("Regenerate eval evidence and inspect .tmp/smoke/eval/compare.json.")
    elif eval_status == "block":
        known_risks.append("Eval recommendation is block; treat this as a release-stopping regression.")
        next_actions.append("Review .tmp/smoke/eval/compare.md and fix the failing task before release.")
    elif eval_status == "warn":
        known_risks.append("Eval recommendation asks for review; do not treat this evidence as a clean pass.")
        next_actions.append("Read eval release reasons and decide whether the change needs more samples or fixes.")

    finetune_lineage_status = finetune_lineage_gate(finetune)
    if finetune_lineage_status == "incomplete":
        known_risks.append("Finetune export manifest or lineage fields are incomplete.")
        next_actions.append(
            "Regenerate finetune evidence and inspect .tmp/smoke/finetune/exported/export_manifest.json."
        )
    elif finetune_lineage_status == "warn":
        known_risks.append("Finetune export did not report success; lineage should be reviewed before sharing.")
        next_actions.append("Inspect finetune export status and rerun the export step if needed.")

    if openai["status"] == "partial":
        known_risks.append(
            "OpenAI-compatible adapter smoke evidence is partial; optional real-backend evidence is not reliable."
        )
        next_actions.append(
            "Rerun PYTHON=.venv/bin/python make openai-compatible-smoke if this PR changes adapter behavior."
        )

    evidence_completeness = "complete"
    required_section_statuses = [serving["status"], eval_section["status"], finetune["status"]]
    if missing or any(status != "available" for status in required_section_statuses):
        evidence_completeness = "incomplete"
    if "incomplete" in {smoke_status, eval_status, finetune_lineage_status}:
        evidence_completeness = "incomplete"

    gate = release_gate(
        smoke_status=smoke_status,
        eval_status=eval_status,
        finetune_lineage_status=finetune_lineage_status,
        evidence_completeness=evidence_completeness,
    )
    return {
        "gate": gate,
        "smoke_status": smoke_status,
        "gateway_status": gateway_status,
        "inference_status": inference_status,
        "eval_recommendation": eval_recommendation,
        "eval_gate": eval_status,
        "finetune_lineage_status": finetune_lineage_status,
        "evidence_completeness": evidence_completeness,
        "known_risks": known_risks,
        "next_actions": dedupe_preserving_order(next_actions),
    }


def health_gate(status: Any) -> str:
    if status == "healthy":
        return "pass"
    if status in (None, ""):
        return "incomplete"
    return "block"


def eval_recommendation_gate(recommendation: Any) -> str:
    normalized = str(recommendation or "").lower()
    if normalized in {"approve", "pass", "promote"}:
        return "pass"
    if normalized in {"review", "warn", "warning"}:
        return "warn"
    if normalized == "block":
        return "block"
    return "incomplete"


def finetune_lineage_gate(finetune: dict[str, Any]) -> str:
    if finetune["status"] != "available":
        return "incomplete"
    export = finetune["export"]
    if not export.get("status"):
        return "incomplete"
    if export.get("status") != "success":
        return "warn"
    lineage = export.get("lineage", {})
    required_fields = [
        "source_checkpoint",
        "training_method",
        "training_model",
        "dataset_id",
        "dataset_version",
    ]
    if any(not lineage.get(field) for field in required_fields):
        return "incomplete"
    return "pass"


def combine_component_statuses(statuses: list[str]) -> str:
    if "block" in statuses:
        return "block"
    if "incomplete" in statuses:
        return "incomplete"
    if "warn" in statuses:
        return "warn"
    return "pass"


def downgrade_to_incomplete(status: str) -> str:
    return status if status == "block" else "incomplete"


def release_gate(
    *,
    smoke_status: str,
    eval_status: str,
    finetune_lineage_status: str,
    evidence_completeness: str,
) -> str:
    statuses = [smoke_status, eval_status, finetune_lineage_status]
    if "block" in statuses:
        return "block"
    if evidence_completeness == "incomplete" or "incomplete" in statuses:
        return "incomplete"
    if "warn" in statuses:
        return "warn"
    return "pass"


def dedupe_preserving_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


def header_value(headers_text: str, name: str) -> str | None:
    prefix = f"{name.lower()}:"
    for line in headers_text.splitlines():
        if line.lower().startswith(prefix):
            return line.split(":", 1)[1].strip()
    return None


def write_outputs(packet: dict[str, Any], output: Path, markdown_output: Path | None) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n")
    if markdown_output:
        markdown_output.parent.mkdir(parents=True, exist_ok=True)
        markdown_output.write_text(render_markdown(packet))


def render_markdown(packet: dict[str, Any]) -> str:
    sections = packet["sections"]
    lines = [
        "# AI Infra Evidence Packet",
        "",
        f"- Generated at: `{packet['generated_at']}`",
        f"- Smoke dir: `{packet['source']['smoke_dir']}`",
        f"- Available sections: `{', '.join(packet['summary']['available_sections'])}`",
        f"- Missing artifacts: `{packet['summary']['missing_artifact_count']}`",
        "",
        "## Release Review Summary",
        "",
    ]
    review = packet["release_review"]
    lines.extend(
        [
            "| Signal | Status |",
            "| --- | --- |",
            f"| Gate | `{review['gate']}` |",
            f"| Smoke | `{review['smoke_status']}` |",
            f"| Gateway | `{review['gateway_status']}` |",
            f"| Inference | `{review['inference_status']}` |",
            f"| Eval recommendation | `{review['eval_recommendation']}` |",
            f"| Eval gate | `{review['eval_gate']}` |",
            f"| Finetune lineage | `{review['finetune_lineage_status']}` |",
            f"| Evidence completeness | `{review['evidence_completeness']}` |",
            "",
        ]
    )
    if review["known_risks"]:
        lines.extend(["Known risks:", ""])
        lines.extend(f"- {risk}" for risk in review["known_risks"])
        lines.append("")
    if review["next_actions"]:
        lines.extend(["Next actions:", ""])
        lines.extend(f"- {action}" for action in review["next_actions"])
        lines.append("")
    lines.extend(
        [
            "## Serving / Gateway",
            "",
        ]
    )
    serving = sections["serving_gateway"]
    lines.extend(
        [
            f"- Status: `{serving['status']}`",
            f"- Inference health: `{serving['health']['inference_status']}`",
            f"- Gateway health: `{serving['health']['gateway_status']}`",
            f"- Inference models: `{', '.join(serving['models']['inference_model_ids'])}`",
            f"- Gateway models: `{', '.join(serving['models']['gateway_model_ids'])}`",
            f"- Gateway failure status codes: `{serving['events']['gateway_status_code_counts']}`",
            "",
            "## Eval",
            "",
        ]
    )
    eval_section = sections["eval"]
    comparison = eval_section["comparison"]
    lines.extend(
        [
            f"- Status: `{eval_section['status']}`",
            f"- Task: `{eval_section['run']['task']}`",
            f"- Model: `{eval_section['run']['model']}`",
            f"- Accuracy: `{eval_section['run']['accuracy']}`",
            f"- Sample pass rate: `{eval_section['sample_summary']['pass_rate']}`",
            f"- Verdict: `{comparison['verdict']}`",
            f"- Release recommendation: `{comparison['release_recommendation']}`",
            "",
            "## Finetune",
            "",
        ]
    )
    finetune = sections["finetune"]
    lines.extend(
        [
            f"- Status: `{finetune['status']}`",
            f"- Method: `{finetune['run']['method']}`",
            f"- Model: `{finetune['run']['model']}`",
            f"- Dataset version: `{finetune['dataset']['dataset_version']}`",
            f"- Latest checkpoint: `{finetune['checkpoint']['latest_checkpoint']}`",
            f"- Export status: `{finetune['export']['status']}`",
            f"- Adapter sha256: `{finetune['export']['adapter_model_sha256']}`",
            "",
        ]
    )
    openai = sections["openai_compatible"]
    if openai["status"] != "not_collected":
        lines.extend(
            [
                "## OpenAI-compatible Adapter",
                "",
                f"- Status: `{openai['status']}`",
                f"- Inference engine: `{openai['health']['inference_engine']}`",
                f"- Model: `{openai['health']['model']}`",
                f"- Non-stream status: `{openai['requests']['non_stream_status_code']}`",
                f"- Non-stream request id: `{openai['requests']['non_stream_request_id']}`",
                f"- Fake upstream marker present: `{openai['requests']['fake_upstream_marker_present']}`",
                f"- Stream done marker present: `{openai['requests']['stream_done_marker_present']}`",
                "",
            ]
        )
    lines.extend(
        [
            "## Review Prompts",
            "",
        ]
    )
    lines.extend(f"- {prompt}" for prompt in packet["review_prompts"])
    if packet["missing_artifacts"]:
        lines.extend(["", "## Missing Artifacts", ""])
        lines.extend(
            f"- `{item['section']}`: `{item['path']}` ({item['reason']})" for item in packet["missing_artifacts"]
        )
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build an AI Infra evidence packet from smoke artifacts.")
    parser.add_argument("--smoke-dir", default=".tmp/smoke", help="Directory containing smoke-test artifacts.")
    parser.add_argument(
        "--openai-smoke-dir",
        default=".tmp/openai-compatible-smoke",
        help="Optional directory containing OpenAI-compatible adapter smoke artifacts.",
    )
    parser.add_argument("--output", default=".tmp/evidence/evidence_packet.json", help="JSON output path.")
    parser.add_argument("--markdown-output", default=".tmp/evidence/evidence_packet.md", help="Markdown output path.")
    parser.add_argument("--strict", action="store_true", help="Fail when any required artifact is missing.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        packet = build_evidence_packet(args.smoke_dir, openai_smoke_dir=args.openai_smoke_dir, strict=args.strict)
    except MissingArtifactError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    markdown_output = Path(args.markdown_output) if args.markdown_output else None
    write_outputs(packet, Path(args.output), markdown_output)
    print(f"Evidence packet written to {args.output}")
    if markdown_output:
        print(f"Evidence packet markdown written to {markdown_output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
