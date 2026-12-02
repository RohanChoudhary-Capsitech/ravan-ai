# ADR 0004 — Models judge, Python gates
Status: accepted · 2026-12-02

Agents return **levels** (`buying_intent`, `personal_fit`, `agency_fit`: high/medium/low/none/unknown) and evidence, never a numeric score. Python computes the score with weights that differ by opportunity type. Python also applies hard gates: no evidence, deadline passed, unpaid wording without paid evidence, fraud wording, or a requirement older than the freshness window. Any gate caps the score at 20.
Verification is never set to `VERIFIED` automatically. An evidence quote plus a publication date gives `PARTIALLY_VERIFIED`. `VERIFIED` needs the owner (now) or an independent verification task (backlog B-03).
Owner overrides are allowed but need a written reason, and are stored in the audit log.
