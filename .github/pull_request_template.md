## What changed

- 

## Why

- 

## Change type

Please check the closest match:

- [ ] Docs-only: Markdown, navigation, homepage copy, examples, release notes
- [ ] Lab / case study: reproducible command, expected output, troubleshooting path
- [ ] Code-only: script, CLI, test, or one service internals
- [ ] Cross-service: gateway / inference / eval / finetune behavior or evidence chain
- [ ] Public release material: README, roadmap, launch pack, release brief, issue seeds

## Verification

Please check the commands you ran:

- [ ] `PYTHON=.venv/bin/python make public-check`
- [ ] `PYTHON=.venv/bin/python make security-check`
- [ ] `PYTHON=.venv/bin/python make infra-format`
- [ ] `PYTHON=.venv/bin/python make docs-quality`
- [ ] `PYTHON=.venv/bin/python make docs-inventory`
- [ ] `PYTHON=.venv/bin/python make course-catalog`
- [ ] `PYTHON=.venv/bin/python make infra-check`
- [ ] `PYTHON=.venv/bin/python make infra-smoke`
- [ ] `PYTHON=.venv/bin/python make infra-evidence`
- [ ] `PYTHON=.venv/bin/python make release-brief`
- [ ] `PYTHON=.venv/bin/python make workshop-packet`
- [ ] `PYTHON=.venv/bin/python make assessment-pack`
- [ ] `PYTHON=.venv/bin/python make roadmap-pack`
- [ ] `PYTHON=.venv/bin/python make launch-pack`
- [ ] `npm run docs:build`

## Evidence

For docs-only changes, a short note plus `docs-quality` is usually enough. For lab, code, cross-service, release, or evidence-chain changes, please fill the fields that apply.

```text
request id:
events:
metrics:
eval report:
manifest:
evidence packet:
release_review.gate:
release_review.eval_recommendation:
release_review.evidence_completeness:
known risk:
next action:
```

Do not paste real API keys, bearer tokens, cookies, private endpoints, real user prompts, customer data, local absolute paths, or private logs.

## Learning impact

- What will be clearer or easier for future learners?
-

## Docs impact

- [ ] No docs change needed
- [ ] Updated relevant docs
- [ ] Updated navigation/sidebar if new pages were added
- [ ] Updated learning inventory tracks if the learning path changed
- [ ] Updated course catalog modules if the guided course path changed
- [ ] Updated workshop packet if the guided sharing path changed
- [ ] Updated assessment pack if the self-check or review path changed
- [ ] Updated roadmap pack if public issue seeds or labels changed
- [ ] Updated launch pack if release notes, starter issues, labels, or post-release checks changed
- [ ] Updated README/checklist/changelog if the public learning path changed

## Public safety impact

- [ ] No public-safety impact
- [ ] Checked that examples are sanitized and use placeholders only
- [ ] Checked that `tasks/` / `prompts/` changes do not include personal paths, real accounts, private endpoints, or real keys
- [ ] Checked that evidence snippets use toy data or sanitized summaries

## Notes

- 
