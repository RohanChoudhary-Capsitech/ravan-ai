# Product requirements — RAVAN AI
**Research, Anticipation, Verification, Acquisition & Networking.** *Beyond leads. Ahead of demand.*

A personal, local-first business-development OS. It helps one owner (a software and game developer who can also field an agency team) find active client requirements, matching prospects, and early demand signals, using AI agents the owner already pays for.

## Core engines
| Engine | Output type | Question |
|---|---|---|
| A Client Hunter | ACTIVE_REQUIREMENT | Who is asking for this service now? |
| B Lead Generator | ICP_PROSPECT | Who fits my customer profile, even without a stated need? |
| C Opportunity Radar | EMERGING_SIGNAL | What events may create demand soon? |

## Non-negotiables
- No mandatory paid APIs. Agents are used through official, supported mechanisms only (ADR 0001).
- No fabrication. Every lead has a source URL and an evidence quote; unknown stays unknown; zero results is a valid result.
- Verification, buying intent, fit, opportunity state and sales stage are separate dimensions.
- No automated outreach and no logged-in automation of LinkedIn, Discord, X or Reddit.
- Lead data stays local. Only task inputs go to the chosen agent.
- Services are configurable. Nothing is hard-coded to games (profiles plus prompt templates).

## Acceptance criteria for the first functional release
| Criterion | Status |
|---|---|
| At least one authorised research agent integrated | Met: Claude (real runs) |
| Other two agents' status documented | Met: AGENT_CONNECTIVITY_REPORT.md |
| Actual discovery of sourced opportunities | See DEVELOPMENT_STATUS.md for the run results |
| Separation of active / signal / prospect | Met (schema + UI) |
| Personal/agency suitability | Met (`fulfillment` derived from agent fit levels) |
| Persistent storage, idempotent import, duplicate detection | Met and tested |
| Evidence-backed qualification | Met (gates + evidence table) |
| Honest handling of unavailable sources | Met (`access_limitations` per run, shown in the UI) |
| Lead review interface | Met |
| No automated outreach, no paid API, no third-party lead DB | Met |
| Setup instructions | Met (SETUP_WINDOWS.md) |
| Core automated tests pass | Met (21/21) |

The full original brief is the owner's "Master Product Development Instructions" (2026-12-02).
