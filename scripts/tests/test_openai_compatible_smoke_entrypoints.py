from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_makefile_exposes_openai_compatible_smoke_target() -> None:
    makefile = (ROOT / "Makefile").read_text()

    assert "openai-compatible-smoke:" in makefile
    assert "scripts/openai_compatible_smoke_test.sh" in makefile


def test_openai_compatible_smoke_script_exists() -> None:
    script = ROOT / "scripts" / "openai_compatible_smoke_test.sh"

    assert script.exists()
    assert "fake_openai_compatible_backend.py" in script.read_text()


def test_release_target_runs_openai_compatible_smoke_before_evidence() -> None:
    makefile = (ROOT / "Makefile").read_text()
    release_line = next(line for line in makefile.splitlines() if line.startswith("infra-release:"))

    assert "openai-compatible-smoke" in release_line
    assert release_line.index("openai-compatible-smoke") < release_line.index("infra-evidence")
