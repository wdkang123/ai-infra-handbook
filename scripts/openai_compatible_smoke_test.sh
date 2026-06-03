#!/usr/bin/env bash
set -euo pipefail

MODEL="${OPENAI_COMPATIBLE_MODEL:-${MODEL:-Qwen/Qwen2.5-0.5B-Instruct}}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON:-$ROOT_DIR/.venv/bin/python}"
INFERENCE_PORT="${INFERENCE_PORT:-18000}"
FAKE_BACKEND_PORT="${FAKE_BACKEND_PORT:-18001}"
TMP_DIR="${TMP_DIR:-$ROOT_DIR/.tmp/openai-compatible-smoke}"
FAILURES=0
FAKE_PID=""
INFERENCE_PID=""

if [[ "$PYTHON_BIN" == */* && "$PYTHON_BIN" != /* ]]; then
  PYTHON_BIN="$ROOT_DIR/$PYTHON_BIN"
fi

wait_for_url() {
  local url="$1"
  local retries=30
  while [ "$retries" -gt 0 ]; do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    retries=$((retries - 1))
    sleep 1
  done
  return 1
}

cleanup() {
  if [ -n "$INFERENCE_PID" ]; then
    kill "$INFERENCE_PID" 2>/dev/null || true
    wait "$INFERENCE_PID" 2>/dev/null || true
  fi
  if [ -n "$FAKE_PID" ]; then
    kill "$FAKE_PID" 2>/dev/null || true
    wait "$FAKE_PID" 2>/dev/null || true
  fi
}

trap cleanup EXIT

check_code() {
  local name="$1"
  local expected="$2"
  local cmd="$3"
  local code
  code="$(eval "$cmd")"
  if [ "$code" = "$expected" ]; then
    echo "[PASS] $name"
  else
    echo "[FAIL] $name (expected $expected got $code)"
    FAILURES=$((FAILURES + 1))
  fi
}

check_body_contains() {
  local name="$1"
  local needle="$2"
  local cmd="$3"
  local body
  body="$(eval "$cmd")"
  if grep -q "$needle" <<<"$body"; then
    echo "[PASS] $name"
  else
    echo "[FAIL] $name (missing '$needle')"
    FAILURES=$((FAILURES + 1))
  fi
}

save_snapshot() {
  local url="$1"
  local path="$2"
  mkdir -p "$(dirname "$path")"
  curl -fsS "$url" >"$path"
}

mkdir -p "$TMP_DIR"
rm -rf "$TMP_DIR"/*

"$PYTHON_BIN" "$ROOT_DIR/scripts/fake_openai_compatible_backend.py" \
  --host 127.0.0.1 \
  --port "$FAKE_BACKEND_PORT" >/tmp/ai-infra-fake-openai-compatible.log 2>&1 &
FAKE_PID=$!
wait_for_url "http://localhost:${FAKE_BACKEND_PORT}/health"

(
  cd "$ROOT_DIR/projects/inference-service"
  env \
    PYTHON="$PYTHON_BIN" \
    INFERENCE_BACKEND=openai-compatible \
    OPENAI_COMPATIBLE_BASE_URL="http://localhost:${FAKE_BACKEND_PORT}/v1" \
    OPENAI_COMPATIBLE_API_KEY=local-dev-key \
    OPENAI_COMPATIBLE_MODEL="$MODEL" \
    OPENAI_COMPATIBLE_TIMEOUT_SECONDS=10 \
    PORT="$INFERENCE_PORT" \
    bash scripts/serve.sh
) >/tmp/ai-infra-openai-compatible-inference.log 2>&1 &
INFERENCE_PID=$!
wait_for_url "http://localhost:${INFERENCE_PORT}/health"

save_snapshot "http://localhost:${FAKE_BACKEND_PORT}/health" "$TMP_DIR/fake_backend_health.json"
save_snapshot "http://localhost:${INFERENCE_PORT}/health" "$TMP_DIR/inference_health.json"
save_snapshot "http://localhost:${INFERENCE_PORT}/v1/models" "$TMP_DIR/inference_models.json"

curl -sD "$TMP_DIR/non_stream_headers.txt" \
  -o "$TMP_DIR/non_stream_response.json" \
  -X POST "http://localhost:${INFERENCE_PORT}/v1/chat/completions" \
  -H "X-Request-ID: req_openai_adapter_1" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"${MODEL}\",\"messages\":[{\"role\":\"user\",\"content\":\"adapter smoke\"}]}"

curl -sN \
  -X POST "http://localhost:${INFERENCE_PORT}/v1/chat/completions" \
  -H "X-Request-ID: req_openai_adapter_stream_1" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"${MODEL}\",\"messages\":[{\"role\":\"user\",\"content\":\"adapter stream\"}],\"stream\":true}" \
  >"$TMP_DIR/stream_response.sse"

save_snapshot "http://localhost:${INFERENCE_PORT}/metrics" "$TMP_DIR/inference_metrics.prom"
save_snapshot "http://localhost:${INFERENCE_PORT}/events/requests/req_openai_adapter_1" "$TMP_DIR/non_stream_events.json"
save_snapshot "http://localhost:${INFERENCE_PORT}/events/requests/req_openai_adapter_stream_1" "$TMP_DIR/stream_events.json"

check_body_contains "OC-00 fake backend health" "fake-openai-compatible" "cat '$TMP_DIR/fake_backend_health.json'"
check_body_contains "OC-01 inference health uses adapter" "\"engine\":\"openai-compatible\"" "cat '$TMP_DIR/inference_health.json' | tr -d '[:space:]'"
check_body_contains "OC-02 inference health has upstream config" "\"upstream_base_url_configured\":true" "cat '$TMP_DIR/inference_health.json' | tr -d '[:space:]'"
check_body_contains "OC-03 inference model list" "\"id\":\"${MODEL}\"" "cat '$TMP_DIR/inference_models.json' | tr -d '[:space:]'"
check_code "OC-04 non-stream status" "200" "grep -m1 '^HTTP/' '$TMP_DIR/non_stream_headers.txt' | awk '{print \$2}'"
check_body_contains "OC-05 non-stream body from fake backend" "\\[fake-openai\\] adapter smoke" "cat '$TMP_DIR/non_stream_response.json'"
check_body_contains "OC-06 request id header preserved" "x-request-id: req_openai_adapter_1" "cat '$TMP_DIR/non_stream_headers.txt' | tr '[:upper:]' '[:lower:]'"
check_body_contains "OC-07 streaming body from fake backend" "\\[fake-openai\\] adapter stream" "cat '$TMP_DIR/stream_response.sse'"
check_body_contains "OC-08 streaming done marker" "data: \\[DONE\\]" "cat '$TMP_DIR/stream_response.sse'"
check_body_contains "OC-09 metrics request counter" "vllm_num_requests_total" "cat '$TMP_DIR/inference_metrics.prom'"
check_body_contains "OC-10 metrics token counter" "vllm_completion_tokens_total" "cat '$TMP_DIR/inference_metrics.prom'"
check_body_contains "OC-11 non-stream event timeline" "request_success" "cat '$TMP_DIR/non_stream_events.json'"
check_body_contains "OC-12 stream event timeline" "request_success" "cat '$TMP_DIR/stream_events.json'"

if [ "$FAILURES" -ne 0 ]; then
  exit 1
fi

echo "OpenAI-compatible smoke evidence written to $TMP_DIR"
