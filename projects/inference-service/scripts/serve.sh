#!/usr/bin/env bash
set -euo pipefail

export PYTHONPATH="${PYTHONPATH:-src}"
PYTHON_BIN="${PYTHON:-python3}"
ARGS=(serve --port "${PORT:-8000}" --host "${HOST:-0.0.0.0}")
if [[ -n "${ENGINE:-${AI_INFRA_BACKEND:-}}" ]]; then
  ARGS+=(--engine "${ENGINE:-${AI_INFRA_BACKEND:-}}")
fi
if [[ -n "${MODEL:-}" ]]; then
  ARGS+=(--model "${MODEL}")
fi
if [[ -n "${OPENAI_COMPATIBLE_BASE_URL:-}" ]]; then
  ARGS+=(--engine-base-url "${OPENAI_COMPATIBLE_BASE_URL}")
fi
if [[ -n "${OPENAI_COMPATIBLE_API_KEY:-}" ]]; then
  ARGS+=(--engine-api-key "${OPENAI_COMPATIBLE_API_KEY}")
fi
"${PYTHON_BIN}" -m inference_service.main "${ARGS[@]}"
