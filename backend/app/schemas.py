"""Agent result contract (RAVAN Research Report v1) and API models.

The JSON Schema below is handed to every agent CLI (--json-schema / --output-schema).
It is written in the strict subset Codex accepts: every property required,
additionalProperties false, nullable via type unions.
"""
import re
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, field_validator, model_validator

_SITE = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}(/[\w\-./~%]*)?$")


def _sites(v: list[str]) -> list[str]:
    """'https://www.Reddit.com/r/gameDevClassifieds/' -> 'reddit.com/r/gameDevClassifieds'. Hosts and paths only."""
    out = []
    for s in v:
        s = re.sub(r"^https?://", "", s.strip(), flags=re.I).split("?")[0].split("#")[0].rstrip("/")
        host, _, path = s.partition("/")
        s = host.lower().removeprefix("www.") + ("/" + path if path else "")
        if not _SITE.match(s):
            raise ValueError(f"'{s}' is not a website address (example: reddit.com/r/gameDevClassifieds)")
        if s not in out:
            out.append(s)
    return out


Sites = Annotated[list[str], Field(max_length=10), AfterValidator(_sites)]

OppType = Literal["ACTIVE_REQUIREMENT", "EMERGING_SIGNAL", "ICP_PROSPECT"]
Level = Literal["high", "medium", "low", "none", "unknown"]
Platform = Literal["android", "ios", "both", "other", "unknown"]
Size = Literal["small", "medium", "large", "unknown"]

REPORT_VERSION = "ravan.report.v1"


def _s(nullable=False, desc=None):
    d = {"type": ["string", "null"] if nullable else "string"}
    if desc:
        d["description"] = desc
    return d


_LEVEL = {"type": "string", "enum": ["high", "medium", "low", "none", "unknown"]}
_STRS = {"type": "array", "items": {"type": "string"}}

OPPORTUNITY_PROPS = {
    "opportunity_type": {"type": "string", "enum": ["ACTIVE_REQUIREMENT", "EMERGING_SIGNAL", "ICP_PROSPECT"],
                         "description": "ACTIVE_REQUIREMENT = buyer publicly asking for the service now; "
                                        "EMERGING_SIGNAL = event suggesting future demand; "
                                        "ICP_PROSPECT = matches the customer profile, no stated need"},
    "title": _s(),
    "company": _s(True),
    "buyer": _s(True, "Person or organisation that published the need, null if unknown"),
    "industry": _s(True),
    "country": _s(True),
    "website": _s(True),
    "service": _s(False, "Service required (active) or proposed (signal/prospect)"),
    "description": _s(),
    "budget_text": _s(True, "Budget exactly as stated, null if not stated"),
    "source_url": _s(False, "Original source URL you actually opened"),
    "source_platform": _s(),
    "publication_date": _s(True, "YYYY-MM-DD as shown on the source, null if not shown"),
    "deadline": _s(True, "YYYY-MM-DD or null"),
    "evidence_quote": _s(False, "Short verbatim excerpt from the source"),
    "paid_evidence": _s(True, "Text showing the work is paid, null if not stated"),
    "buying_intent": _LEVEL,
    "personal_fit": _LEVEL,
    "agency_fit": _LEVEL,
    "fit_reason": _s(False, "Why it fits or not, using only the supplied profile facts"),
    "signal_explanation": _s(True, "EMERGING_SIGNAL/ICP_PROSPECT: what happened and why it may create demand"),
    "alternative_explanations": _s(True),
    "contact_channels": {**_STRS, "description": "Public business contact or application channels only"},
    "red_flags": _STRS,
    "missing_information": _STRS,
    "recommended_next_action": _s(),
    # product facts; "unknown"/null when the source does not say (never guessed)
    "platform": {"type": "string", "enum": ["android", "ios", "both", "other", "unknown"],
                 "description": "Target platform as stated: android, ios, both (Android and iOS), other (PC, web, "
                                "console only), unknown"},
    "genre": _s(True, "Game genre as stated (e.g. puzzle, hypercasual, multiplayer), null if not stated"),
    "engine": _s(True, "Game engine as stated (Unity, Godot, Unreal...), null if not stated"),
    "project_size": {"type": "string", "enum": ["small", "medium", "large", "unknown"],
                     "description": "small = one developer for weeks; medium = a small team or a few months; "
                                    "large = agency-sized or long-term; unknown if the source gives no basis"},
}

REPORT_JSON_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["opportunities", "rejected", "queries_executed", "sources_searched", "access_limitations", "notes"],
    "properties": {
        "opportunities": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": list(OPPORTUNITY_PROPS), "properties": OPPORTUNITY_PROPS}},
        "rejected": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["source_url", "reason"],
            "properties": {"source_url": _s(True), "reason": _s()}}},
        "queries_executed": _STRS,
        "sources_searched": _STRS,
        "access_limitations": _STRS,
        "notes": _s(),
    },
}


class Opportunity(BaseModel):
    opportunity_type: OppType
    title: str = Field(min_length=1)
    company: str | None = None
    buyer: str | None = None
    industry: str | None = None
    country: str | None = None
    website: str | None = None
    service: str = ""
    description: str = ""
    budget_text: str | None = None
    source_url: str = Field(min_length=1)
    source_platform: str = ""
    publication_date: str | None = None
    deadline: str | None = None
    evidence_quote: str = ""
    paid_evidence: str | None = None
    buying_intent: Level = "unknown"
    personal_fit: Level = "unknown"
    agency_fit: Level = "unknown"
    fit_reason: str = ""
    signal_explanation: str | None = None
    alternative_explanations: str | None = None
    contact_channels: list[str] = []
    red_flags: list[str] = []
    missing_information: list[str] = []
    recommended_next_action: str = ""
    platform: Platform = "unknown"
    genre: str | None = None
    engine: str | None = None
    project_size: Size = "unknown"

    @field_validator("platform", "project_size", mode="before")
    @classmethod
    def _lower(cls, v):
        return v.lower().strip() if isinstance(v, str) else ("unknown" if v is None else v)


class Rejected(BaseModel):
    source_url: str | None = None
    reason: str


class ResearchReport(BaseModel):
    opportunities: list[Opportunity] = []
    rejected: list[Rejected] = []
    queries_executed: list[str] = []
    sources_searched: list[str] = []
    access_limitations: list[str] = []
    notes: str = ""


# ---- API models ----

class Profile(BaseModel):
    """Facts only. Empty means unknown; agents are told to treat it as unknown."""
    display_name: str = ""
    summary: str = ""
    services: list[str] = []
    skills: list[str] = []
    technologies: list[str] = []
    portfolio: list[str] = []
    capacity: str = ""
    availability: str = ""
    min_budget: str = ""
    target_industries: list[str] = []
    target_countries: list[str] = []
    excluded: list[str] = []
    outreach_style: str = ""


class TaskCreate(BaseModel):
    objective: str = Field(min_length=3, max_length=4000)
    engine: Literal["client_hunter", "lead_generator", "opportunity_radar", "verification"] = "client_hunter"
    provider: str
    profile_scope: Literal["personal", "agency", "combined"] = "combined"
    allowed_sources: Sites = []
    freshness_days: int = Field(60, ge=1, le=730)
    timeout_s: int = Field(900, ge=60, le=3600)
    target_lead_id: int | None = None  # required for engine 'verification'
    playbook: str | None = Field(None, pattern=r"^[a-z_]{1,40}$")  # prompts/playbooks/<name>.md

    @model_validator(mode="after")
    def _verification_needs_lead(self):
        if (self.engine == "verification") != (self.target_lead_id is not None):
            raise ValueError("target_lead_id is required for verification tasks, and only for them")
        return self


class LeadPatch(BaseModel):
    sales_stage: Literal["DISCOVERED", "SHORTLISTED", "CONTACTED", "REPLIED", "MEETING",
                         "NEGOTIATION", "WON", "LOST", "ARCHIVED"] | None = None
    opportunity_state: Literal["ACTIVE", "UNKNOWN", "EXPIRED", "CLOSED", "WATCHLIST"] | None = None
    verification_status: Literal["VERIFIED", "PARTIALLY_VERIFIED", "UNVERIFIED", "REJECTED"] | None = None
    fulfillment: Literal["PERSONAL", "AGENCY", "BOTH", "NEEDS_REVIEW"] | None = None
    score_override: int | None = Field(None, ge=0, le=100)
    override_reason: str | None = None
    follow_up_on: str | None = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    outreach_draft: str | None = Field(None, max_length=20000)


class SearchCreate(BaseModel):
    """A business-level search: run by every available research agent in parallel (the 'AI Research Team')."""
    objective: str = Field(min_length=3, max_length=4000)
    engine: Literal["client_hunter", "lead_generator", "opportunity_radar"] = "client_hunter"
    allowed_sources: Sites = []
    freshness_days: int = Field(60, ge=1, le=730)
    providers: list[str] | None = None   # None = every available agent with confirmed web research


class CampaignCreate(BaseModel):
    """A saved search. every_days: 0 = run only on request, 1 = daily, 7 = weekly (any 1-30)."""
    name: str = Field(min_length=1, max_length=120)
    objective: str = Field(min_length=3, max_length=4000)
    engine: Literal["client_hunter", "lead_generator", "opportunity_radar"] = "client_hunter"
    allowed_sources: Sites = []
    freshness_days: int = Field(60, ge=1, le=730)
    every_days: int = Field(0, ge=0, le=30)
    run_now: bool = False


class CampaignPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    every_days: int | None = Field(None, ge=0, le=30)
    enabled: bool | None = None


class Settings(BaseModel):
    work_mode: Literal["personal", "agency", "both"] = "both"
    allow_rev_share: bool = False  # include revenue-share-only projects (flagged) instead of excluding them
    paused_agents: list[Literal["claude", "codex", "antigravity"]] = []  # never started, e.g. to spare a personal plan
    onboarded: bool = False


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=10000)


class LinkAdd(BaseModel):
    """A client the owner found themselves (e.g. a LinkedIn post RAVAN cannot read): the link plus the post's words."""
    url: str = Field(pattern=r"^https?://\S+$", max_length=2000)
    text: str = Field(min_length=20, max_length=10000)
    opportunity_type: OppType = "ACTIVE_REQUIREMENT"
