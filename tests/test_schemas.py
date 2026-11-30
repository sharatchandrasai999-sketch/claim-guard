"""Tests for ClaimGuard schemas."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from claimguard.schemas import ClaimInput, ClaimLine, Verdict


def _line() -> ClaimLine:
    """One valid billed line."""
    return ClaimLine(
        sequence=1,
        cpt_code="80061",
        diagnosis_codes=["E78.00"],
        amount_usd=42.5,
        service_date=date(2026, 10, 15),
    )


def test_claim_requires_at_least_one_line() -> None:
    """A claim with no lines is rejected at the door."""
    with pytest.raises(ValidationError):
        ClaimInput(claim_id="X", patient_state="OH", policy_id="NCD-190.23", lines=[])


def test_claim_accepts_valid_input() -> None:
    """A well-formed claim passes validation."""
    claim = ClaimInput(claim_id="X", patient_state="OH", policy_id="NCD-190.23", lines=[_line()])
    assert claim.claim_id == "X"
    assert claim.lines[0].cpt_code == "80061"


def test_verdict_values_are_stable() -> None:
    """Verdict names are part of the API, so they must not drift."""
    assert {v.value for v in Verdict} == {
        "READY_TO_SUBMIT",
        "NEEDS_DOCUMENTATION",
        "NEEDS_PRIOR_AUTH",
        "LIKELY_DENIED",
        "NEEDS_HUMAN_REVIEW",
    }


def test_negative_amount_is_rejected() -> None:
    """A negative billed amount is rejected."""
    with pytest.raises(ValidationError):
        ClaimLine(
            sequence=1,
            cpt_code="80061",
            diagnosis_codes=["E78.00"],
            amount_usd=-1,
            service_date=date(2026, 10, 15),
        )
