# Open-source reuse assessment
Checked 2026-12-02 via the GitHub API (licence, language, last push) plus a code inspection where reuse was considered.

| Project | Licence | What we took | Code copied? | Why |
|---|---|---|---|---|
| [paperclipai/paperclip](https://github.com/paperclipai/paperclip) | MIT | Pattern: agents as managed resources with a status/last-task card; a task list with an execution log; a compact operational dashboard | No | TypeScript, built around its own org/agent model. Copying would import a lot of unrelated structure. |
| [rohanchoudhary5210/ClipCrop](https://github.com/rohanchoudhary5210/ClipCrop) (owner's own) | MIT | Dark purple identity; local-first, owner-approved workflows; AGENTS/CLAUDE/GEMINI.md per-agent instruction files; the backup pattern (verified snapshot + manifest) planned for B-09 | No | `creatoros/backups.py` is tied to ClipCrop's JSON-file `StorageEngine` and file locks. RAVAN uses SQLite, where `sqlite3.Connection.backup()` gives a consistent snapshot in a few lines. Its dashboard is React+TS, the same stack, but its components are content-specific. |
| [asiifdev/business-leads-ai-automation](https://github.com/asiifdev/business-leads-ai-automation) (Prospex) | **AGPL-3.0** | Interaction ideas only: a filterable lead table, a detail view with a qualification explanation, and pipeline stages | **No — must not be copied** | AGPL would require RAVAN's source to be released under AGPL if it is ever offered over a network. That is incompatible with keeping commercialisation open. |
| [eracle/OpenOutreach](https://github.com/eracle/OpenOutreach) | Apache-2.0 | Ideas: typed errors, resumable state | No | Its LinkedIn automation and automated sending are out of scope (prohibited by LinkedIn's terms and by RAVAN's no-auto-outreach rule). |
| [eracle/OpenOutFind](https://github.com/eracle/OpenOutFind) | Apache-2.0 | Ideas: a structured CLI contract for an external agent, and the agent qualifying candidates against a schema | No | The idea was small enough to reimplement (`ravan.report.v1` + Pydantic). We do not inherit its central contacts store. |

## Third-party packages actually used
- Backend: FastAPI (MIT), Uvicorn (BSD-3), Pydantic (MIT), pypdf (BSD-3, PDF text for the quote checker; pure Python, no dependencies), pytest (MIT), httpx (BSD-3, tests only).
- Frontend tests: @playwright/test (Apache-2.0), driving the installed Microsoft Edge.
- Frontend: React (MIT), Vite (MIT), Tailwind CSS (MIT), lucide-react (ISC), TypeScript (Apache-2.0), oxlint (MIT, scaffold default).

No AGPL or GPL code is included.
