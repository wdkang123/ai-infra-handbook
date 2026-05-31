#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PORTS = (8000, 8080)
MIN_PYTHON = (3, 11)
MIN_NODE_MAJOR = 22


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str
    detail: str


def run_doctor(root: Path = ROOT, *, check_ports: bool = True) -> list[CheckResult]:
    results = [
        check_python_version(),
        check_command("make"),
        check_command("curl"),
        check_command("git"),
        check_node_version(),
        *check_required_paths(root),
        check_venv_hint(root),
        check_env_file(root),
    ]
    if check_ports:
        results.extend(check_default_ports(DEFAULT_PORTS))
    return results


def check_python_version(version: tuple[int, int, int] | None = None) -> CheckResult:
    current = version or sys.version_info[:3]
    if current >= MIN_PYTHON:
        return CheckResult("python", "pass", f"Python {format_version(current)}")
    return CheckResult(
        "python",
        "fail",
        f"Python {format_version(current)} found, Python {format_version(MIN_PYTHON)}+ required",
    )


def check_command(command: str) -> CheckResult:
    path = shutil.which(command)
    if path:
        return CheckResult(command, "pass", path)
    return CheckResult(command, "fail", f"`{command}` is required for the first-user path")


def check_node_version() -> CheckResult:
    node = shutil.which("node")
    if not node:
        return CheckResult("node", "warn", "Node is optional for backend Quickstart, but required for docs:build")
    try:
        completed = subprocess.run(
            [node, "--version"],
            check=True,
            capture_output=True,
            text=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return CheckResult("node", "warn", f"Could not read Node version: {exc}")

    version_text = completed.stdout.strip()
    major = parse_node_major(version_text)
    if major is None:
        return CheckResult("node", "warn", f"Could not parse Node version: {version_text}")
    if major < MIN_NODE_MAJOR:
        return CheckResult("node", "warn", f"{version_text} found, Node {MIN_NODE_MAJOR}+ recommended")
    return CheckResult("node", "pass", version_text)


def parse_node_major(version_text: str) -> int | None:
    match = re.match(r"v?(?P<major>\d+)", version_text.strip())
    if not match:
        return None
    return int(match.group("major"))


def check_required_paths(root: Path) -> list[CheckResult]:
    required = [
        "Makefile",
        "README.md",
        "docs",
        "projects/inference-service",
        "projects/ai-gateway",
        "projects/eval-module",
        "projects/finetune-demo",
        "scripts/integration_smoke_test.sh",
    ]
    results: list[CheckResult] = []
    for relative in required:
        target = root / relative
        if target.exists():
            results.append(CheckResult(f"path:{relative}", "pass", "found"))
        else:
            results.append(CheckResult(f"path:{relative}", "fail", "missing"))
    return results


def check_venv_hint(root: Path) -> CheckResult:
    if (root / ".venv" / "bin" / "python").exists():
        return CheckResult("venv", "pass", ".venv/bin/python exists")
    return CheckResult("venv", "warn", "Run `python3 -m venv .venv` before `make quickstart`")


def check_env_file(root: Path) -> CheckResult:
    if (root / ".env").exists():
        return CheckResult("env", "warn", ".env exists locally; keep it out of Git and never paste secrets into docs")
    return CheckResult("env", "pass", "no local .env file detected")


def check_default_ports(ports: tuple[int, ...]) -> list[CheckResult]:
    results: list[CheckResult] = []
    for port in ports:
        if port_is_listening(port):
            results.append(
                CheckResult(
                    f"port:{port}",
                    "warn",
                    f"localhost:{port} is already listening; Quickstart may need custom ports",
                )
            )
        else:
            results.append(CheckResult(f"port:{port}", "pass", "available"))
    return results


def port_is_listening(port: int, host: str = "127.0.0.1") -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.2):
            return True
    except OSError:
        return False


def format_version(version: tuple[int, ...]) -> str:
    return ".".join(str(part) for part in version)


def exit_code(results: list[CheckResult]) -> int:
    return 2 if any(result.status == "fail" for result in results) else 0


def render_results(results: list[CheckResult]) -> str:
    lines = ["AI Infra local doctor"]
    for result in results:
        marker = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}[result.status]
        lines.append(f"[{marker}] {result.name}: {result.detail}")
    if exit_code(results) == 0:
        lines.append("Doctor completed. Warnings may still matter before Quickstart.")
    else:
        lines.append("Doctor found blocking issues. Fix FAIL items before Quickstart.")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check local prerequisites for the AI Infra first-user path.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--skip-port-check", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    results = run_doctor(args.root, check_ports=not args.skip_port_check)
    print(render_results(results))
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
