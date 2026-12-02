"""Merge two leads that are the same client (B-07). Only ever started by the owner.

Everything attached to the dropped lead moves to the kept one: quotes (evidence), notes, which searches
found it, its history and its second-AI check. Missing facts are filled in from the dropped lead, never
overwritten. The owner's own progress wins: the further sales stage and the owner's own check are kept.
The dropped lead's URL becomes an alias, so a later search that finds it updates the kept lead instead of
re-creating it. A full copy of the dropped row is stored in the audit history.
"""
import json

from . import db

FILL = ("company", "buyer", "industry", "country", "website", "service", "budget_text", "currency",
        "publication_date", "deadline", "qualification_reason", "signal_explanation", "alternative_explanations",
        "next_action", "follow_up_on", "outreach_draft", "score_override", "override_reason", "last_verified")
UNION = ("agents", "contact_channels", "red_flags", "missing_info")
STAGES = ["ARCHIVED", "DISCOVERED", "SHORTLISTED", "CONTACTED", "REPLIED", "MEETING", "NEGOTIATION", "LOST", "WON"]
OWNER_CHECKS = ("VERIFIED", "REJECTED")  # set only by the owner
AUTO_CHECKS = ["UNVERIFIED", "PARTIALLY_VERIFIED"]


class MergeError(Exception):
    pass


def merged_fields(keep: dict, drop: dict) -> dict:
    out = {k: drop[k] for k in FILL if keep.get(k) in (None, "") and drop.get(k) not in (None, "")}
    for k in UNION:
        out[k] = list(dict.fromkeys((keep[k] or []) + (drop[k] or [])))
    if STAGES.index(drop["sales_stage"]) > STAGES.index(keep["sales_stage"]):
        out["sales_stage"] = drop["sales_stage"]
    kv, dv = keep["verification_status"], drop["verification_status"]
    if kv not in OWNER_CHECKS and (dv in OWNER_CHECKS or AUTO_CHECKS.index(dv) > AUTO_CHECKS.index(kv)):
        out["verification_status"] = dv
    if not keep["second_check"] and drop["second_check"]:
        for k in ("second_check", "second_check_detail", "second_check_by", "second_check_at", "second_check_task"):
            out[k] = drop[k]
    if drop["created_at"] < keep["created_at"]:  # discovered when either was first found
        out["created_at"], out["first_task_id"] = drop["created_at"], drop["first_task_id"]
    return out


def merge(con, keep_id: int, drop_id: int) -> dict:
    if keep_id == drop_id:
        raise MergeError("a client cannot be merged with itself")
    keep = db.row(con.execute("SELECT * FROM leads WHERE id=?", (keep_id,)).fetchone())
    drop = db.row(con.execute("SELECT * FROM leads WHERE id=?", (drop_id,)).fetchone())
    if not keep or not drop:
        raise MergeError("client not found")
    fields = merged_fields(keep, drop)
    try:
        sets = ", ".join(f"{k}=?" for k in fields)  # keys come from FILL/UNION/fixed names above, never from input
        vals = [json.dumps(v) if k in UNION else v for k, v in fields.items()]
        con.execute(f"UPDATE leads SET {sets}, updated_at=? WHERE id=?", (*vals, db.now(), keep_id))
        # same quote from the same page already on the kept lead -> the dropped copy is redundant
        con.execute("DELETE FROM evidence WHERE lead_id=? AND EXISTS (SELECT 1 FROM evidence k WHERE k.lead_id=? "
                    "AND k.source_url=evidence.source_url AND k.quote=evidence.quote)", (drop_id, keep_id))
        con.execute("UPDATE evidence SET lead_id=? WHERE lead_id=?", (keep_id, drop_id))
        con.execute("UPDATE notes SET lead_id=? WHERE lead_id=?", (keep_id, drop_id))
        con.execute("INSERT OR IGNORE INTO lead_tasks(lead_id, task_id) SELECT ?, task_id FROM lead_tasks "
                    "WHERE lead_id=?", (keep_id, drop_id))
        con.execute("DELETE FROM lead_tasks WHERE lead_id=?", (drop_id,))
        con.execute("UPDATE tasks SET target_lead_id=? WHERE target_lead_id=?", (keep_id, drop_id))
        con.execute("UPDATE audit SET entity_id=? WHERE entity='lead' AND entity_id=?", (str(keep_id), str(drop_id)))
        # this pair is resolved; other suspected duplicates of the dropped lead now point at the kept one
        con.execute("UPDATE duplicate_candidates SET status='merged' WHERE (lead_id=? AND other_lead_id=?) OR "
                    "(lead_id=? AND other_lead_id=?)", (keep_id, drop_id, drop_id, keep_id))
        for col, other in (("lead_id", "other_lead_id"), ("other_lead_id", "lead_id")):
            con.execute(f"UPDATE OR IGNORE duplicate_candidates SET {col}=? WHERE {col}=? AND {other}!=?",
                        (keep_id, drop_id, keep_id))
        con.execute("DELETE FROM duplicate_candidates WHERE lead_id=? OR other_lead_id=?", (drop_id, drop_id))
        con.execute("INSERT OR REPLACE INTO lead_aliases(canonical_url, lead_id) VALUES (?,?)",
                    (drop["canonical_url"], keep_id))
        con.execute("UPDATE lead_aliases SET lead_id=? WHERE lead_id=?", (keep_id, drop_id))
        con.execute("DELETE FROM leads WHERE id=?", (drop_id,))
        db.audit(con, "lead", keep_id, "merged", {"merged_lead_id": drop_id, "merged_lead": drop,
                                                   "filled": sorted(k for k in fields if k not in UNION)})
        con.commit()
    except Exception:
        con.rollback()
        raise
    return {"kept": keep_id, "merged": drop_id, "filled": sorted(k for k in fields if k not in UNION)}
