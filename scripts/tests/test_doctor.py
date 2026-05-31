from __future__ import annotations

from pathlib import Path

from scripts.doctor import (
    CheckResult,
    check_python_version,
    check_required_paths,
    exit_code,
    parse_node_major,
    render_results,
)


def create_minimal_project(root: Path) -> None:
    (root / "docs").mkdir()
    (root / "projects" / "inference-service").mkdir(parents=True)
    (root / "projects" / "ai-gateway").mkdir(parents=True)
    (root / "projects" / "eval-module").mkdir(parents=True)
    (root / "projects" / "finetune-demo").mkdir(parents=True)
    (root / "scripts").mkdir()
    for relative in ["Makefile", "README.md", "scripts/integration_smoke_test.sh"]:
        (root / relative).write_text("")


def test_parse_node_major_accepts_common_versions() -> None:
    assert parse_node_major("v22.11.0") == 22
    assert parse_node_major("20.19.0") == 20
    assert parse_node_major("not-a-version") is None


def test_python_version_check_requires_311_or_newer() -> None:
    assert check_python_version((3, 11, 0)).status == "pass"
    assert check_python_version((3, 10, 13)).status == "fail"


def test_required_paths_accept_minimal_project(tmp_path: Path) -> None:
    create_minimal_project(tmp_path)

    assert all(result.status == "pass" for result in check_required_paths(tmp_path))


def test_exit_code_fails_only_on_failures() -> None:
    assert exit_code([CheckResult("node", "warn", "missing")]) == 0
    assert exit_code([CheckResult("python", "fail", "too old")]) == 2


def test_render_results_includes_summary() -> None:
    output = render_results([CheckResult("python", "pass", "Python 3.11")])

    assert "[PASS] python: Python 3.11" in output
    assert "Doctor completed" in output
