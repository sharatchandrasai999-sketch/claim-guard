"""Tests for the deterministic audit engine, one rule at a time."""

from __future__ import annotations

from datetime import date

from claimguard.engine import audit_claim, decide_verdict
from claimguard.schemas import ClaimInput, ClaimLine, Severity, Verdict

DOCS = {
    "history_and_exam": True,
    "diagnostic_test_results": True,
    "dosage_site_frequency": True,
    "amount_administered": True,
    "amount_discarded": True,
    "treatment_effectiveness": True,
    "headache_days_per_month": True,
    "migraine_days_per_month": True,
    "failed_drug_trial": True,
    "medical_indication_not_cosmetic": True,
}


def _claim(**overrides) -> ClaimInput:
    """Build a clean Botox claim, then apply the test's changes."""
    base = {
        "claim_id": "T1",
        "patient_state": "OH",
        "mac": "CGS Administrators, LLC",
        "policy_id": "L39857",
        "lines": [
            ClaimLine(
                sequence=1,
                cpt_code="64615",
                diagnosis_codes=["G43.709"],
                amount_usd=385.0,
                service_date=date(2026, 10, 15),
            )
        ],
        "prior_auth_number": "PA-1",
        "prior_auth_expiry": date(2026, 12, 31),
        "prior_auth_required": True,
        "last_same_service_date": date(2026, 6, 1),
        "documentation": dict(DOCS),
        "submitted_date": date(2026, 10, 20),
    }
    base.update(overrides)
    return ClaimInput(**base)


def test_clean_botox_is_ready() -> None:
    """A complete Botox claim passes with no findings."""
    result = audit_claim(_claim())
    assert result.verdict == Verdict.READY_TO_SUBMIT
    assert result.findings == []


def test_missing_prior_auth_blocks() -> None:
    """No auth number means NEEDS_PRIOR_AUTH, with CARC 15."""
    result = audit_claim(_claim(prior_auth_number=None))
    assert result.verdict == Verdict.NEEDS_PRIOR_AUTH
    assert any(f.carc == "15" for f in result.findings)


def test_expired_prior_auth_blocks() -> None:
    """An auth that expired before the service date blocks the claim."""
    result = audit_claim(_claim(prior_auth_expiry=date(2026, 9, 1)))
    assert result.verdict == Verdict.NEEDS_PRIOR_AUTH


def test_botox_too_soon_is_likely_denied() -> None:
    """A repeat injection 25 days later breaks the 12-week rule."""
    result = audit_claim(_claim(last_same_service_date=date(2026, 9, 20)))
    assert result.verdict == Verdict.LIKELY_DENIED
    assert any(f.carc == "50" for f in result.findings)


def test_uncovered_diagnosis_is_likely_denied() -> None:
    """A diagnosis off the covered list maps to CO-50 / CARC 167."""
    claim = _claim(
        lines=[
            ClaimLine(
                sequence=1,
                cpt_code="64615",
                diagnosis_codes=["E78.00"],
                amount_usd=385.0,
                service_date=date(2026, 10, 15),
            )
        ]
    )
    result = audit_claim(claim)
    assert result.verdict == Verdict.LIKELY_DENIED
    assert any(f.carc == "167" and f.group_code == "CO" for f in result.findings)


def test_missing_documentation_names_the_element() -> None:
    """A missing doc element is named, not just counted."""
    docs = dict(DOCS)
    del docs["amount_discarded"]
    result = audit_claim(_claim(documentation=docs))
    assert result.verdict == Verdict.NEEDS_DOCUMENTATION
    assert any(f.missing_element == "amount_discarded" for f in result.findings)


def test_duplicate_is_likely_denied() -> None:
    """A duplicate submission maps to CARC 18."""
    result = audit_claim(_claim(is_duplicate=True))
    assert any(f.carc == "18" for f in result.findings)


def test_timely_filing_is_checked() -> None:
    """Filing more than a year after service maps to CARC 29."""
    result = audit_claim(_claim(submitted_date=date(2027, 11, 1)))
    assert any(f.carc == "29" for f in result.findings)


def test_unmapped_procedure_needs_human() -> None:
    """An unmapped code goes to a person, not to a guess."""
    claim = _claim(
        lines=[
            ClaimLine(
                sequence=1,
                cpt_code="UNMAPPED",
                diagnosis_codes=["G43.709"],
                amount_usd=1.0,
                service_date=date(2026, 10, 15),
            )
        ]
    )
    result = audit_claim(claim)
    assert result.verdict == Verdict.NEEDS_HUMAN_REVIEW


def test_unknown_policy_raises() -> None:
    """An unknown policy id fails loudly instead of auditing against nothing."""
    import pytest

    with pytest.raises(ValueError, match="Unknown policy"):
        audit_claim(_claim(policy_id="L99999"))


def test_retired_policy_raises() -> None:
    """A retired policy must not be used for a live audit."""
    import pytest

    with pytest.raises(ValueError, match="retired"):
        audit_claim(_claim(policy_id="L33949"))


def test_decide_verdict_empty_is_ready() -> None:
    """No findings means ready to submit."""
    assert decide_verdict([]) == Verdict.READY_TO_SUBMIT


def test_severity_is_recorded() -> None:
    """Critical findings carry their severity in the output."""
    result = audit_claim(_claim(last_same_service_date=date(2026, 9, 20)))
    assert any(f.severity == Severity.CRITICAL for f in result.findings)
