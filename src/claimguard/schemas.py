"""Data shapes for ClaimGuard.

Why this file exists: every object that crosses a boundary (CLI input,
API request, audit result, review decision) is a Pydantic model here,
so a bad claim fails loudly at the door instead of halfway through
an audit. No other module defines these shapes.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    """The audit outcome for one claim."""

    READY_TO_SUBMIT = "READY_TO_SUBMIT"
    NEEDS_DOCUMENTATION = "NEEDS_DOCUMENTATION"
    NEEDS_PRIOR_AUTH = "NEEDS_PRIOR_AUTH"
    LIKELY_DENIED = "LIKELY_DENIED"
    NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW"


class Severity(str, Enum):
    """How serious one finding is."""

    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"


class ClaimLine(BaseModel):
    """One billed line on a claim."""

    sequence: int = Field(ge=1)
    cpt_code: str = Field(min_length=1, description="CPT or HCPCS number only, no descriptor text.")
    diagnosis_codes: list[str] = Field(default_factory=list, description="ICD-10-CM codes linked to this line.")
    amount_usd: float = Field(ge=0)
    service_date: date


class ClaimInput(BaseModel):
    """A claim ready to audit. Built from FHIR or from a plain JSON file."""

    claim_id: str = Field(min_length=1)
    patient_id: str = Field(default="SYNTHETIC-PATIENT-1")
    patient_state: str = Field(min_length=2, max_length=2, description="Two-letter state where care was given.")
    mac: str = Field(default="", description="Medicare Administrative Contractor named on the claim, if any.")
    jurisdiction: str = Field(default="")
    policy_id: str = Field(min_length=1, description="LCD or NCD id to audit against, e.g. L39857.")
    lines: list[ClaimLine] = Field(min_length=1)
    prior_auth_number: str | None = None
    prior_auth_expiry: date | None = None
    prior_auth_required: bool = False
    last_same_service_date: date | None = None
    documentation: dict[str, bool] = Field(
        default_factory=dict,
        description="Named documentation element -> present in the record or not.",
    )
    note_text: str = Field(default="", description="Doctor note text, synthetic unless stated otherwise.")
    submitted_date: date | None = None
    is_duplicate: bool = False
    is_screening: bool = False


class AuditFinding(BaseModel):
    """One problem found, with the denial code it would have become."""

    rule_id: str
    title: str
    detail: str
    severity: Severity
    missing_element: str | None = None
    policy_clause: str
    policy_id: str
    group_code: str = Field(description="CO, PR, or OA. The group code a payer would use.")
    carc: str = Field(description="Claim Adjustment Reason Code the payer would return.")
    rarc: str | None = Field(default=None, description="Remittance Advice Remark Code, when one applies.")
    line_sequence: int | None = None


class JustificationDraft(BaseModel):
    """A draft clinical justification for the claim, to be reviewed by a person."""

    text: str
    source: Literal["template", "groq-llm"] = "template"
    model: str = "template-v1"
    citations: list[str] = Field(default_factory=list)


class AuditResult(BaseModel):
    """The full result of auditing one claim."""

    audit_id: str
    claim_id: str
    policy_id: str
    verdict: Verdict
    findings: list[AuditFinding] = Field(default_factory=list)
    justification: JustificationDraft
    checked_at: str
    latency_ms: float = 0.0
    cost_usd: float = 0.0
    review_status: Literal["pending", "approved", "rejected"] = "pending"
    review_note: str | None = None


class ReviewDecision(BaseModel):
    """A human decision on an audit that needs review."""

    decision: Literal["approve", "reject"]
    reviewer: str = Field(min_length=1)
    note: str = ""


class PolicyRule(BaseModel):
    """One checkable rule taken from a CMS policy, in ClaimGuard's own words."""

    rule_id: str
    title: str
    clause: str
    required_documentation: list[str] = Field(default_factory=list)
    covered_icd10: list[str] = Field(default_factory=list)
    covered_cpt: list[str] = Field(default_factory=list)
    min_days_between_services: int | None = None
    requires_prior_auth: bool = False
    max_services_per_year: int | None = None


class Policy(BaseModel):
    """One CMS coverage policy in the seeded rule pack."""

    policy_id: str
    title: str
    kind: Literal["LCD", "NCD", "ARCHIVED"]
    contractor: str
    jurisdiction: str
    states: list[str] = Field(default_factory=list)
    effective_date: str
    as_of_date: str = "2026-11-30"
    source_url: str
    article_id: str | None = None
    status: Literal["current", "retired"] = "current"
    rules: list[PolicyRule] = Field(default_factory=list)
