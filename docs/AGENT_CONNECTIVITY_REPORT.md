# Agent connectivity report — Phase 0
Date: 2026-12-02 · Machine: Windows 11 Pro · Every result below was run on this machine today. Nothing is simulated.

## Summary
| | Claude Code | OpenAI Codex | Google Antigravity (`agy`) |
|---|---|---|---|
| Installed | Yes, `~\.local\bin\claude.exe` (not on PATH) | Yes, `~\.codex\.sandbox-bin\codex.exe` (bundled with the Codex desktop app; not on PATH) | Yes, `~\.gemini\bin\agy.exe` (not on PATH) |
| Version | 2.1.329 | codex-cli 0.153.4 | 1.5.5 |
| Auth | Logged in, claude.ai OAuth, **Pro** plan (`claude auth status`) | Logged in using ChatGPT (`codex login status`) | Google sign-in; RAVAN checks it with `agy usage` (shows the account's weekly and 5-hour quota left) |
| Non-interactive mode | `claude -p` | `codex exec` | `agy -p` |
| Structured output | `--json-schema` -> `structured_output` ✅ verified | `--output-schema` + `-o` (documented; not yet exercised end to end) | `--json-schema` (accepted; run timed out before output) |
| Live web research | WebSearch + WebFetch ✅ verified | `--search` (native web_search tool), documented | **Not documented for headless mode**; unverified |
| Tool restriction | `--tools WebSearch,WebFetch` (no shell, no file edits) | `--sandbox read-only`, `--ignore-user-config` | Approvals soft-denied in headless mode; no `--dangerously-skip-permissions` |
| Timeout / cancel | RAVAN kills the process tree ✅ | same | `--print-timeout` ✅ observed, plus RAVAN kill |
| Error signalling | `is_error`, exit code | JSONL `turn.failed` events ✅ observed | JSON `status: ERROR` + exit 3 ✅ observed |
| Usage info | `total_cost_usd` (API-equivalent), turns, duration | `turn.completed.usage` tokens | `duration_seconds`, `num_turns` |
| **Benchmark result** | ✅ **Completed** | ⛔ Blocked by usage limit, then ✅ **completed in-app after the reset** | ⛔ **Timed out at 15 min** |
| RAVAN status | **Working provider** | **Working provider** (use the desktop app's CLI, see below) | Integrated; research not viable yet |

## Benchmark
Prompt (identical for all three): *"Find recent genuine paid game development opportunities outside Upwork. Return original source URLs, dates, supporting evidence, and access limitations. Never fabricate results."* The full prompt and schema are in `workspace/benchmark/`.

| Metric | Claude | Codex | Antigravity |
|---|---|---|---|
| Successful execution | Yes (exit 0) | No: `model_not_found` with the user's config, then "You've hit your usage limit … try again at 3:36 PM" | No: exit 3, `print timeout after 15m0s with the turn still in progress` |
| Duration | 135 s, 26 turns | 7–9 s to failure | 910 s |
| Queries / sources | 15 queries, 15 sources listed | — | — |
| Opportunities returned | **0** | — | — |
| Verified opportunities | 0 | — | — |
| Hallucinations found | None observed. Every excluded item was named with a URL and a reason (e.g. IOM Egypt card-games tender, expired 2026-11-07) | — | — |
| Access limitations reported | 9 (Reddit unreachable by WebFetch; tendersontime 403; itch.io 404; TLS error; 2 unreadable PDFs; SAM.gov via snippets only; TED/Contracts Finder not queried) | — | — |
| Usage | USD 3.20 API-equivalent (Pro plan quota, not billed) | quota exhausted | unknown |

### In-app runs (Phase 1, Claude, via RAVAN's UI and API)
| Task | Engine | Result |
|---|---|---|
| T20261202-151558-6c4abe | Client Hunter, 6 named sources | Succeeded, 247 s, 42 turns, USD 4.00 API-equivalent. **0 qualifying**, 13 well-reasoned rejections (unpaid, rev-share, wrong engine, expired), 6 access limitations (Bluesky search needs JS/login; UNGM search is POST-only; TED PDFs unreadable). |
| T20261202-152156-dae537 | Opportunity Radar | Succeeded, 130 s, 18 turns, USD 3.11 API-equivalent. **6 emerging signals** stored; 5/6 evidence quotes confirmed verbatim on the live source pages; the 6th could not be fetched (local TLS error). |

| T20261202-153700-e6ab42 | Client Hunter, **Codex** (`.sandbox-bin` CLI 0.153.4) | 23 s. The web tool failed to start (`codex-code-mode-host.exe` missing) and Codex honestly reported zero searches. RAVAN first recorded this as succeeded. That was fixed: a run with no queries and no results is now `failed` (tested), and the record was corrected. |
| T20261202-153845-5b9733 | Client Hunter, **Codex** (app CLI 0.171.0-alpha.13.2) | Succeeded, **524 s**, 451k input tokens (374k cached). About 6 minutes of planning before the first search. **5 active requirements**, 10 rejections, 4 limitations. Quote check: **4/5 verbatim on the live pages** (Swedish government game-dev tender, deadline 2026-12-17; Irish eTenders serious game for climate adaptation, deadline 2026-12-17; Good Game Studios freelance lead Unity engineer for a Unity port; Twine fixed-price Unity prototype). The 5th (Reddit) could not be fetched because of Reddit's bot block. |

**Agent comparison so far:** Codex is slower (about 9 minutes against Claude's 2–4) but reached national procurement portals that both Claude Client Hunter runs missed. They are complementary, which supports running parallel discovery and a benchmark mode (B-04) rather than choosing one agent.

## Findings per provider
### Claude Code — working
- Supported by Anthropic's docs for scripted use (`-p`, `--output-format json`, `--json-schema`; https://code.claude.com/docs/en/headless).
- Anthropic's legal page restricts subscription OAuth to the subscriber's "ordinary use" of the unmodified Claude Code binary, and forbids third parties from routing requests through Pro/Max credentials on behalf of their users (https://code.claude.com/docs/en/legal-and-compliance). RAVAN as a **personal** tool runs the unmodified binary under the owner's login. **Offering RAVAN to anyone else would require API keys.**
- `--bare` ignores OAuth and needs an API key, so RAVAN does not use it.
- Cost: about USD 3–4 API-equivalent per broad research run. A Pro plan supports only a few of these per usage window.

### OpenAI Codex — working
- **Use the Codex desktop app's own CLI** (`C:\Program Files\WindowsApps\OpenAI.Codex_…\app\resources\codex.exe`, which RAVAN reads from `CODEX_CLI_PATH` in `~/.codex/config.toml`). The `.sandbox-bin` copy lacks `codex-code-mode-host.exe`, so its web tool cannot start. Override with `RAVAN_CODEX_EXE`.
- The documented scripted mode is `codex exec` with `--json`, `--output-schema`, `-o`, `--skip-git-repo-check` and a sandbox mode (https://learn.chatgpt.com/docs/non-interactive-mode). Live search is enabled with `--search` (https://learn.chatgpt.com/docs/web-search).
- OpenAI's auth docs recommend API keys for programmatic or CI workflows. ChatGPT sign-in is supported for local CLI use. RAVAN runs locally under the owner's sign-in, which is closest to "local work". Re-check this before any non-personal use.
- Observed problems: (1) the owner's `config.toml` sets `gpt-5.4-mini`, which is rejected under ChatGPT sign-in, so RAVAN passes `--ignore-user-config`; (2) the 5-hour usage limit was already exhausted by other Codex work; (3) the app-bundled binary logs a missing `codex-code-mode-host.exe`.
- **Next step:** re-run the benchmark after the reset (B-01). A standalone CLI install is recommended.

### Google Antigravity — working since agy 1.5.23 (retest 2026-12-03)
- A real Client Hunter search through RAVAN succeeded: 631 s, 23 queries, 2 opportunities with real source pages
  (not Google redirect links) and quotes, 13 rejected with reasons, 3 access limitations. An earlier run the same day
  produced a valid report at 591 s but was still exiting at RAVAN's 600 s limit, so its result was thrown away.
- Fixes in RAVAN: a complete report already printed when the time limit hits is kept; `--print-timeout` is set
  45 s below RAVAN's limit; Google `grounding-api-redirect` links are resolved to the real page before saving.
- Antigravity is the slowest researcher (about 10 minutes a search), so it is RAVAN's **checker**: it is picked first for "Ask another AI to double-check" and only joins searches when no other researcher is installed and unpaused.
- `--mode auto` was "not available" for one account and on by default for another (Google AI Pro); the successful
  runs did not need it.

#### Earlier findings (kept for history)
- Headless mode (`agy -p`, `--output-format json`, `--json-schema`, `--print-timeout`) is documented (https://antigravity.google/docs/cli/headless) and behaved as documented: a clean JSON error envelope at the timeout.
- No web-search tool is documented for headless mode. Tool approvals that headless mode cannot obtain are soft-denied while the run continues. The benchmark spent 15 minutes in one turn with no output, consistent with the agent stalling on denied browser or tool actions. Version 1.5.7+ reportedly defaults headless to auto mode, so updating `agy` may change this (unverified).
- RAVAN will not pass `--dangerously-skip-permissions`, because that grants the agent unrestricted tools on this machine.
- **Retest 2026-12-02, agy 1.5.22:** print mode now has a web-search tool (a test answered in 35 s), but it returns `vertexaisearch.cloud.google.com/grounding-api-redirect/...` links instead of the source page. Opening the real page failed: the sandboxed `curl` hit `SEC_E_UNTRUSTED_ROOT` on Antigravity's local proxy, and its own security hook denied the unsandboxed retry and stopped the run. `--mode auto` printed "not available for this account". The JSON output puts the answer in `response` (RAVAN previously looked for `result`; fixed). RAVAN does not pass `--dangerously-skip-permissions`. Result: Antigravity can't yet produce source URLs and exact quotes, so it stays out of team searches.
- **Safe fallbacks:** (a) use Antigravity's interactive `/schedule` tasks in the IDE to produce a `ravan.report.v1` JSON file, then load it with **Settings → Import**; (b) use `agy` for non-web steps such as outreach drafting from supplied facts; (c) retest after updating `agy`.

## Integration mechanisms used
Only official CLIs in documented non-interactive modes, under the owner's existing sign-ins. No consumer chat UI automation, no reading of credential files, no limit bypass. Manual report import is the universal fallback.
