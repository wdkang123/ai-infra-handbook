# Release Notes

## v0.2.0-public-growth - Public Growth Foundations

AI Infra Handbook v0.2.0-public-growth moves the project from a complete learning site toward a public contributor-friendly learning project.

It keeps the same boundary as v0.1: this is a runnable learning project, not a production platform. The default path still uses local mock services, while real backend migration remains optional and evidence-driven.

Highlights:

- Adds OpenAI-compatible backend adapter foundations with v0.2 environment aliases and fake-upstream smoke evidence.
- Extends evidence packet `release_review` into a clearer `pass / warn / block / incomplete` release review layer.
- Documents reproducible release review scenarios, including eval regression block and missing evidence incomplete.
- Generates v0.2 public growth issue seeds for real backend, observability, eval gate, and community feedback.
- Strengthens contributor onboarding with PR evidence templates, First PR Playbook, safe evidence guidance, and `.tmp/` artifact boundaries.
- Keeps Quickstart and mock mode unchanged so first-time readers can still run the project without GPU, real keys, or external services.

Validation before publishing:

```bash
PYTHON=.venv/bin/python make infra-release
npm run docs:build
```

Release evidence:

- Docs pages: 158
- Course tracks: 7
- Issue seeds: 23
- Starter issues: 8
- v0.2 starter issues: 7
- Launch readiness: ready

Known boundaries:

- `release_review.gate=pass` means learning evidence is complete; it is not production approval.
- OpenAI-compatible smoke uses a local fake upstream by default.
- vLLM, SGLang, OpenTelemetry GenAI, and Prometheus migration remain staged follow-up work.
- Contributors should summarize evidence in PRs and avoid committing `.tmp/` raw artifacts.

## v0.1.0 - Public Learning Launch

AI Infra Handbook v0.1.0 is the first public learning release. It is a learning project, not a production platform.

This release helps backend, platform, and AI application developers understand AI Infra through runnable code, structured documentation, hands-on labs, and evidence-driven review.

Highlights:

- Four runnable learning projects: `inference-service`, `ai-gateway`, `eval-module`, `finetune-demo`.
- A 15-minute quickstart path through `make quickstart`.
- OpenAI-compatible learning endpoints for chat completions and model listing.
- Request evidence through `x-request-id`, events, request timelines, metrics, and failure summaries.
- Eval reports with run, compare, leaderboard, sample analysis, and release recommendation.
- Finetune asset lineage through dataset registry, run manifest, checkpoint index, export manifest, and history.
- Public learning materials: labs, case studies, output gallery, workshop kit, assessments, publication checklist, starter issues, and migration design notes.

Validation before publishing:

```bash
PYTHON=.venv/bin/python make docs-quality
PYTHON=.venv/bin/python make infra-check
PYTHON=.venv/bin/python make infra-smoke
PYTHON=.venv/bin/python make public-check
```

Known boundaries:

- This is not a production serving platform.
- The default backend is still a learning/mock path.
- Real vLLM, SGLang, OpenTelemetry, Prometheus, and richer eval release gates are staged as migration work.
- External secrets, local machine paths, model weights, caches, logs, and real `.env` files should not be committed.

Next stage:

- Add a real vLLM adapter path while preserving the current API contract.
- Add versioned OpenTelemetry GenAI tracing mapping.
- Align current and real backend metrics with Prometheus-style dashboards.
- Expand eval regression gates and failure case labs.
- Convert starter issue seeds into GitHub issues after the first public release.
