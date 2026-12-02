# ADR 0001 — Bring-your-own-agent through official CLIs
Status: accepted · 2026-12-02

## Context
The owner already has Claude (Pro), ChatGPT/Codex, and Google Antigravity. The MVP must not require new paid LLM or search APIs. Consumer chat UIs must not be automated, and credentials must not be extracted.

## Decision
Each agent is a `ResearchProvider` that runs the vendor's **unmodified CLI** in its **documented non-interactive mode**, under the owner's own login, on the owner's machine:
- Claude: `claude -p --output-format json --json-schema … --tools WebSearch,WebFetch --allowedTools WebSearch,WebFetch`
- Codex: `codex --search exec --ignore-user-config --sandbox read-only --output-schema … --json`
- Antigravity: `agy -p --output-format json --json-schema … --print-timeout …`
- Manual: import a report (RAVAN JSON or Global Lead Report Standard v1.0) produced by any agent, including the agents' own native scheduled tasks.

The same JSON Schema contract (`ravan.report.v1`) is passed to every provider. Output is validated with Pydantic before storage.

## Consequences
- No extra API spend. Each run consumes the owner's plan quota, and quotas are real: Codex hit its 5-hour limit during Phase 0.
- Per Anthropic's legal page, subscription OAuth covers "ordinary use" of the unmodified Claude Code binary by the subscriber. That fits personal use. It does **not** permit offering RAVAN to other users on the owner's subscription. Commercialisation needs API-key providers (see ADR 0004).
- `claude --bare` must not be used, because it ignores OAuth and requires an API key.
- CLIs change quickly. Flags were taken from `--help` output and the vendor docs on 2026-12-02, and are pinned in `backend/app/providers.py`.
