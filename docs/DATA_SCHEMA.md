# Data schema
Source of truth: `backend/app/db.py` (SQL) and `backend/app/schemas.py` (agent contract).

## Agent contract `ravan.report.v1`
`{opportunities[], rejected[], queries_executed[], sources_searched[], access_limitations[], notes}`

Each opportunity has `opportunity_type`, title, company, buyer, industry, country, website, service, description, budget_text, source_url, source_platform, publication_date, deadline, evidence_quote, paid_evidence, buying_intent, personal_fit, agency_fit, fit_reason, signal_explanation, alternative_explanations, contact_channels[], red_flags[], missing_information[] and recommended_next_action.

Every field is required and nullable where unknown. This is the strict schema form Codex accepts. Versioning: a breaking change gets `ravan.report.v2` and an adapter in `ingest.py`, as was done for the legacy standard.

## Legacy import
Global Lead Report Standard v1.0 (`COMMUNITY_LEADS.json`) is mapped by `ingest.from_global_standard_v1`: HOT/WARM/COLD -> buying_intent high/medium/low; "Not disclosed" -> null; `agency_can_pursue` -> agency_fit.

## Tables
| Table | Purpose |
|---|---|
| `profiles` | `personal` and `agency` facts (JSON). Blank means unknown. |
| `tasks` | Research assignments: objective, engine, provider, sources, freshness, timeout, status, pid, timestamps, failure_reason, run_dir, stats (queries, sources, access limitations, usage). |
| `task_events` | Real progress events, also streamed over SSE. |
| `leads` | One row per canonical URL. These dimensions are independent: `opportunity_type`, `fulfillment`, `verification_status`, `opportunity_state`, `sales_stage`. Score plus an optional override with a reason. `is_mock` keeps test data out of every default view. |
| `evidence` | Every quote from every agent and task. Never overwritten. Unique on (lead, url, quote). Quote-check result in `check_status` (match / partial / not_found / cannot_check), `check_detail`, `checked_at`. |
| `leads.second_check*` | Second-AI verdict: `second_check` (confirmed / disputed / inconclusive), `_detail` (its own quote or reason), `_by` (provider), `_at`, `_task`. Set by a `tasks` row with `engine='verification'` and `target_lead_id`. Never changes `verification_status` or `agents`. |
| `campaigns` | Saved searches: name, engine, objective, sources, freshness, `every_days` (0 = run on request, 1 = daily, 7 = weekly), `enabled`, `last_run_at`. Tasks started by one carry `tasks.campaign_id`. Deleting a saved search keeps its past searches and clients. `collection` groups built-in campaign searches (e.g. "Mobile Gaming Clients"); `playbook` names `prompts/playbooks/<name>.md`, copied to `tasks.playbook`. |
| `leads.platform`, `genre`, `engine`, `project_size` | Game facts as stated by the source (`unknown`/null otherwise). Filled in on re-finds only where still unknown. |
| `duplicate_candidates` | Possible cross-source duplicates for manual review. Merging (owner only) moves evidence, notes, search links, history and second check to the kept lead, fills its empty fields, keeps the further sales stage and the owner's own check, deletes the other row and stores a full copy of it in `audit`. |
| `lead_aliases` | Canonical URL of a merged-away lead -> the kept lead, so a later search that finds that URL updates the kept lead instead of re-creating it. |
| `rejections` | Items agents looked at and excluded, with the reason. |
| `notes`, `audit` | Owner notes; an append-only history of creations and changes. |

## Enumerations
- opportunity_type: ACTIVE_REQUIREMENT, EMERGING_SIGNAL, ICP_PROSPECT
- fulfillment: PERSONAL, AGENCY, BOTH, NEEDS_REVIEW
- verification_status: VERIFIED, PARTIALLY_VERIFIED, UNVERIFIED, REJECTED
- opportunity_state: ACTIVE, UNKNOWN, EXPIRED, CLOSED, WATCHLIST
- sales_stage: DISCOVERED, SHORTLISTED, CONTACTED, REPLIED, MEETING, NEGOTIATION, WON, LOST, ARCHIVED

## Dedup rules
1. Canonical URL: https, lower-case host without `www.`/`m.`/`old.`, tracking parameters and fragment stripped, trailing slash removed, Discourse topic slug removed, and Bluesky `at://` and `bsky.app` URLs folded to one key. Same key = same lead. On merge: union of agents, red flags and evidence; human-set states are kept.
2. Same normalised company + same opportunity type at a different URL -> a `duplicate_candidates` row, never an automatic merge. The same company can have several genuine opportunities.
3. Re-importing a report is idempotent (tested).

## Scoring (`ingest.assess`)
Agent levels map to high 1.0, medium 0.6, unknown 0.3, low 0.25, none 0. Freshness is linear from 1.0 (today) to 0 at the freshness window; an unknown date gets 0.2.

| Weight | intent | fit | freshness | paid | contact |
|---|---|---|---|---|---|
| ACTIVE_REQUIREMENT | 35 | 20 | 20 | 15 | 10 |
| EMERGING_SIGNAL | 25 | 30 | 30 | 5 | 10 |
| ICP_PROSPECT | 15 | 50 | 10 | 5 | 20 |

Hard gates (cap the score at 20): no evidence, deadline passed (also sets the state to EXPIRED), unpaid wording without paid evidence, fraud wording, or an active requirement older than the window.
