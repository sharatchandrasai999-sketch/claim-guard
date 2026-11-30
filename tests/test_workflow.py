"""Tests for the LangGraph workflow and the justification drafter."""

from __future__ import annotations

from datetime import date

from claimguard.justification import draft_justification
from claimguard.policies import get_policy
from claimguard.schemas import ClaimInput, ClaimLine, Verdict
from claimguard.workflow import run_workflow


def _claim() -> ClaimInput:
    """One clean lipid claim."""
    return ClaimInput(
        claim_id="W1",
        patient_state="OH",
        policy_id="NCD-190.23",
        lines=[
            ClaimLine(
                sequence=1,
                cpt_code="80061",
                diagnosis_codes=["E78.00"],
                amount_usd=42.5,
                service_date=date(2026, 10, 15),
            )
        ],
        last_same_service_date=date(2025, 10, 10),
        submitted_date=date(2026, 10, 20),
    )


def test_workflow_returns_ready_for_clean_claim() -> None:
    """The five-step workflow ends with READY_TO_SUBMIT for a clean claim."""
    result = run_workflow(_claim())
    assert result.verdict == Verdict.READY_TO_SUBMIT


def test_workflow_without_key_uses_template() -> None:
    """With no Groq key, the justification comes from the template."""
    result = run_workflow(_claim(), use_llm=True)
    assert result.justification.source == "template"


def test_justification_cites_the_policy() -> None:
    """A justification draft names the policy and its source."""
    policy = get_policy("NCD-190.23")
    assert policy is not None
    draft = draft_justification(_claim(), policy, [], Verdict.READY_TO_SUBMIT)
    assert "NCD-190.23" in draft.text
    assert draft.citations == [policy.source_url]


def test_justification_lists_missing_items() -> None:
    """A failed audit draft lists what is missing."""
    from claimguard.engine import audit_claim

    claim = _claim()
    claim.policy_id = "L39857"
    claim.lines = [
        ClaimLine(
            sequence=1,
            cpt_code="64615",
            diagnosis_codes=["G43.709"],
            amount_usd=385.0,
            service_date=date(2026, 10, 15),
        )
    ]
    result = audit_claim(claim)
    assert "Missing element" in result.justification.text or "fix each finding" in result.justification.text
