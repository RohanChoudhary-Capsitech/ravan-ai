# Business View — design and usability check (2026-12-02)

## Structure
| Business View (default) | What it answers |
|---|---|
| Dashboard | What RAVAN does (hero sentence), what it is doing now (live status line), 8 business metrics (each opens filtered clients), today's recommended actions, three search buttons, sales summary |
| Find Clients | Three searches (Find Clients Now, Find Potential Customers, Discover Future Opportunities), five topic presets, one Start button, live progress per AI researcher |
| Clients | Client cards with priority, need, budget, deadline, where found, check status, why to contact, source link. The detail panel has outreach drafting, sales progress, notes, and technical details folded away |
| Sales Progress | Board: Shortlisted -> Contacted -> Replied -> Meeting -> Negotiating -> Won/Lost (drag, or arrow buttons for keyboard users) |
| Reports | Period report, source distribution, sales progress, stated budgets, research activity, operating cost; CSV export and print/PDF |
| Business Profile | Plain-language profile, work mode, "run setup again" |

Advanced view (toggle in the sidebar) adds Agent operations: research runs and logs, custom research, the AI research team (agent status), the raw lead table, and report import.

## Honesty rules in the UI
- Every number comes from stored rows. "Known potential project value" sums only budgets clients stated with a currency, from open requests. Requests without a stated budget are counted and shown, never estimated. An amount without a currency is labelled "currency not stated" and is not summed.
- Priority comes from the deterministic score and gates. Any hard gate means low priority, and an expired, rejected, archived, won or lost item counts as closed.
- Research progress messages map one-to-one to stages the runner writes at real step boundaries: `searching` (agent process running), `checking` (validating the agent's output), `organising` (dedup + ranking), `done`. Codex also streams a real count of its web searches. Claude reports only at the end, so no count is shown for it.
- A failed researcher shows a plain reason (usage limit, timeout, no web access) instead of a stack trace. Details stay in Advanced view.
- Outreach drafts are templates filled only from the Business Profile. Missing facts appear as `[brackets]`. Nothing is sent.
- Time saved is not reported: there is no measured manual baseline.

## Usability acceptance check (performed by the developer in the in-app browser, not by a naive user)
| Criterion | Result |
|---|---|
| Understand the product within 10 s | Dashboard hero states it in one sentence plus a short paragraph |
| Start a search within 3 clicks after setup | 2 clicks: Dashboard "Find clients now" -> "Start" |
| Identify the best opportunities | "High-priority opportunities" card and "Today's recommended actions" (deadlines first) |
| Understand why to contact | "Why contact them" on every card and in the detail panel |
| Open the original source | "Source" on every card; "Open original post on …" in the detail panel |
| Prepare an outreach message | "Prepare a message" -> editable draft -> Copy -> "I sent it — mark as contacted" |
| Know whether research is running or blocked | Dashboard status line, plus per-researcher live stage or plain failure reason on Find Clients |
| View a business report | Reports page, with CSV export and print/PDF |

Not yet done: a test with a real non-technical user. That is the actual acceptance test and is still outstanding.
