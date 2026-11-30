"""The deterministic audit engine. Pure Python, no LLM.

Why this file exists: it is the part a recruiter can trust. It
re-derives every finding from the claim and the seeded policy, with
no model output in the loop. The LangGraph workflow calls it, and
its verdict can veto any justification draft.

Each finding carries the denial code the payer would have returned
(CARC/RARC plus group code), the exact missing element, and the
policy clause it breaks, so the fix is obvious.
"""

from __future__ import annotations

import time
from datetime import date

from .crosswalk import SCREENING_ICD10
from .justification import draft_justification
from .policies import get_policy
from .schemas import (
    AuditFinding,
    AuditResult,
    ClaimInput,
    JustificationDraft,
    Policy,
    Severity,
    Verdict,
)

# State -> MAC that serves it, for the policies in the seeded pack.
STATE_TO_MAC: dict[str, str] = {
    "KY": "CGS Administrators, LLC",
    "OH": "CGS Administrators, LLC",
    "IL": "Wellpoint Federal",
    "MN": "Wellpoint Federal",
    "WI": "Wellpoint Federal",
    "CT": "Wellpoint Federal",
    "NY": "Wellpoint Federal",
    "MA": "Wellpoint Federal",
    "ME": "Wellpoint Federal",
    "NH": "Wellpoint Federal",
    "RI": "Wellpoint Federal",
    "VT": "Wellpoint Federal",
    "TX": "Novitas Solutions",
    "OK": "Novitas Solutions",
    "PA": "Novitas Solutions",
    "NJ": "Novitas Solutions",
}


def _finding(
    rule_id: str,
    title: str,
    detail: str,
    severity: Severity,
    clause: str,
    policy_id: str,
    group_code: str,
    carc: str,
    rarc: str | None = None,
    missing: str | None = None,
    line: int | None = None,
) -> AuditFinding:
    """Build one finding with its would-be denial code attached."""
    return AuditFinding(
        rule_id=rule_id,
        title=title,
        detail=detail,
        severity=severity,
        missing_element=missing,
        policy_clause=clause,
        policy_id=policy_id,
        group_code=group_code,
        carc=carc,
        rarc=rarc,
        line_sequence=line,
    )


def _check_wrong_mac(claim: ClaimInput, policy: Policy, findings: list[AuditFinding]) -> None:
    """Flag a claim sent to the wrong MAC for the state where care was given."""
    if policy.kind == "NCD" or policy.jurisdiction == "National":
        return  # National policies have no MAC jurisdiction to get wrong.
    expected = STATE_TO_MAC.get(claim.patient_state)
    wrong = False
    detail = ""
    if expected and expected != policy.contractor:
        wrong = True
        detail = (
            f"Care was in {claim.patient_state}, served by {expected}, but this policy belongs to {policy.contractor}."
        )
    elif expected and claim.mac and claim.mac != expected:
        wrong = True
        detail = f"Care was in {claim.patient_state}, served by {expected}, but the claim names {claim.mac}."
    if wrong:
        findings.append(
            _finding(
                "wrong-mac",
                "Claim is routed to the wrong Medicare contractor for this state",
                detail,
                Severity.CRITICAL,
                "An LCD applies only in its MAC jurisdiction. A claim sent to the wrong "
                "contractor is not covered by that contractor.",
                policy.policy_id,
                "CO",
                "109",
                missing="correct_mac",
            )
        )


def _check_lines(claim: ClaimInput, policy: Policy, findings: list[AuditFinding]) -> None:
    """Check each billed line: unmapped codes, covered diagnosis, linkage."""
    covered_cpt: set[str] = set()
    covered_icd: set[str] = set()
    for rule in policy.rules:
        covered_cpt.update(rule.covered_cpt)
        covered_icd.update(rule.covered_icd10)
    for line in claim.lines:
        if line.cpt_code == "UNMAPPED":
            findings.append(
                _finding(
                    "unmapped-procedure",
                    "Procedure code could not be mapped to a CPT number",
                    f"Line {line.sequence}: the SNOMED procedure has no CPT mapping in "
                    "ClaimGuard's crosswalk, so it cannot be checked against the policy.",
                    Severity.MAJOR,
                    "Billing requires a CPT or HCPCS code. An unmapped procedure cannot be billed.",
                    policy.policy_id,
                    "CO",
                    "16",
                    rarc="M51",
                    missing="cpt_code",
                    line=line.sequence,
                )
            )
            continue
        if covered_cpt and line.cpt_code not in covered_cpt:
            findings.append(
                _finding(
                    "procedure-not-covered",
                    "Procedure is not in this policy's covered code list",
                    f"Line {line.sequence}: CPT {line.cpt_code} is not listed for {policy.policy_id}.",
                    Severity.CRITICAL,
                    "The companion Billing and Coding Article lists the CPT codes the policy covers.",
                    policy.policy_id,
                    "CO",
                    "50",
                    missing="covered_procedure_code",
                    line=line.sequence,
                )
            )
        for icd in line.diagnosis_codes:
            if covered_icd and icd not in covered_icd:
                findings.append(
                    _finding(
                        "diagnosis-not-covered",
                        "Diagnosis is not on the policy's covered list",
                        f"Line {line.sequence}: ICD-10 {icd} is not a covered diagnosis for {policy.policy_id}.",
                        Severity.CRITICAL,
                        "The companion Billing and Coding Article lists the covered ICD-10 codes.",
                        policy.policy_id,
                        "CO",
                        "167",
                        missing="covered_diagnosis",
                        line=line.sequence,
                    )
                )
            if not line.diagnosis_codes:
                findings.append(
                    _finding(
                        "diagnosis-missing",
                        "Line has no diagnosis linked to it",
                        f"Line {line.sequence}: no ICD-10 code is linked, so medical necessity cannot be shown.",
                        Severity.CRITICAL,
                        "Each billed line needs a diagnosis pointer linking it to a diagnosis.",
                        policy.policy_id,
                        "CO",
                        "11",
                        rarc="M76",
                        missing="diagnosis_code",
                        line=line.sequence,
                    )
                )
                break


def _check_rules(claim: ClaimInput, policy: Policy, findings: list[AuditFinding]) -> None:
    """Run the policy's own rules: frequency, documentation, prior auth."""
    if claim.prior_auth_required or any(r.requires_prior_auth for r in policy.rules):
        if not claim.prior_auth_number:
            findings.append(
                _finding(
                    "prior-auth-missing",
                    "Prior authorization number is missing",
                    "This policy needs prior authorization, but no authorization number is on the claim.",
                    Severity.CRITICAL,
                    "Prior authorization is required before the service.",
                    policy.policy_id,
                    "CO",
                    "15",
                    missing="prior_auth_number",
                )
            )
        elif claim.prior_auth_expiry and claim.prior_auth_expiry < claim.lines[0].service_date:
            findings.append(
                _finding(
                    "prior-auth-expired",
                    "Prior authorization expired before the service date",
                    f"Authorization expired {claim.prior_auth_expiry}, service was {claim.lines[0].service_date}.",
                    Severity.CRITICAL,
                    "An expired authorization does not cover the service.",
                    policy.policy_id,
                    "CO",
                    "15",
                    missing="valid_prior_auth",
                )
            )
    for rule in policy.rules:
        if rule.rule_id == "lipid-screening-benefit" and not claim.is_screening:
            # The 5-year gap is a screening-benefit rule, not a diagnostic-test rule.
            pass
        elif rule.min_days_between_services and claim.last_same_service_date:
            gap = (claim.lines[0].service_date - claim.last_same_service_date).days
            if 0 <= gap < rule.min_days_between_services:
                findings.append(
                    _finding(
                        rule.rule_id,
                        f"{rule.title} ({gap} days since last service)",
                        f"Last same service was {claim.last_same_service_date}, "
                        f"{gap} days before this one. The policy needs at least "
                        f"{rule.min_days_between_services} days.",
                        Severity.CRITICAL,
                        rule.clause,
                        policy.policy_id,
                        "CO",
                        "50",
                        missing="required_waiting_period",
                    )
                )
        for element in rule.required_documentation:
            if not claim.documentation.get(element, False):
                findings.append(
                    _finding(
                        rule.rule_id,
                        f"Missing documentation: {element}",
                        f"The record does not show {element.replace('_', ' ')}.",
                        Severity.MAJOR,
                        rule.clause,
                        policy.policy_id,
                        "CO",
                        "17",
                        rarc="MA130" if rule.rule_id.endswith("documentation") else None,
                        missing=element,
                    )
                )


def _check_filing_and_duplicates(claim: ClaimInput, policy: Policy, findings: list[AuditFinding]) -> None:
    """Check timely filing, duplicate submission, and screening rules."""
    if claim.submitted_date and claim.lines:
        days = (claim.submitted_date - claim.lines[0].service_date).days
        if days > 365:
            findings.append(
                _finding(
                    "timely-filing",
                    "Claim was filed more than 365 days after the service",
                    f"Service {claim.lines[0].service_date}, submitted {claim.submitted_date} "
                    f"({days} days later). Medicare timely filing is 12 months.",
                    Severity.CRITICAL,
                    "Claims must be filed within 12 months of the date of service.",
                    policy.policy_id,
                    "CO",
                    "29",
                    missing="timely_submission",
                )
            )
    if claim.is_duplicate:
        findings.append(
            _finding(
                "duplicate-claim",
                "Exact duplicate of a claim already submitted",
                "The same claim was already submitted. A duplicate is denied, not paid twice.",
                Severity.CRITICAL,
                "Duplicate claims are denied under CARC 18.",
                policy.policy_id,
                "CO",
                "18",
                missing="unique_claim",
            )
        )
    if claim.is_screening and policy.policy_id == "NCD-190.23":
        has_screening_dx = any(icd in SCREENING_ICD10 for line in claim.lines for icd in line.diagnosis_codes)
        if has_screening_dx:
            findings.append(
                _finding(
                    "lipid-screening-benefit",
                    "Routine screening lipid test is not covered as a diagnostic test",
                    "The claim is for routine screening (Z13.6). The diagnostic NCD does not "
                    "cover screening; the separate screening benefit is once every 5 years.",
                    Severity.CRITICAL,
                    "Routine screening for lipid disorder is not covered under NCD 190.23.",
                    policy.policy_id,
                    "CO",
                    "50",
                    missing="diagnostic_indication",
                )
            )


def decide_verdict(findings: list[AuditFinding]) -> Verdict:
    """Turn findings into one verdict. Critical findings deny, auth blocks first."""
    if not findings:
        return Verdict.READY_TO_SUBMIT
    if any(f.rule_id in ("prior-auth-missing", "prior-auth-expired") for f in findings):
        return Verdict.NEEDS_PRIOR_AUTH
    if any(f.severity == Severity.CRITICAL for f in findings):
        return Verdict.LIKELY_DENIED
    if any(f.rule_id in ("unmapped-procedure",) for f in findings):
        return Verdict.NEEDS_HUMAN_REVIEW
    return Verdict.NEEDS_DOCUMENTATION


def audit_claim(claim: ClaimInput, audit_id: str = "AUD-1") -> AuditResult:
    """Audit one claim against its named policy and return the full result.

    This is the one function the CLI, the API and the workflow all call.
    It never calls an LLM: the justification draft is a template, and
    the verdict comes only from the rules above.
    """
    started = time.perf_counter()
    policy = get_policy(claim.policy_id)
    if policy is None:
        raise ValueError(f"Unknown policy id: {claim.policy_id}")
    if policy.status == "retired":
        raise ValueError(f"Policy {claim.policy_id} is retired. Re-audit against its replacement.")
    findings: list[AuditFinding] = []
    _check_wrong_mac(claim, policy, findings)
    _check_lines(claim, policy, findings)
    _check_rules(claim, policy, findings)
    _check_filing_and_duplicates(claim, policy, findings)
    verdict = decide_verdict(findings)
    justification: JustificationDraft = draft_justification(claim, policy, findings, verdict)
    latency_ms = (time.perf_counter() - started) * 1000
    return AuditResult(
        audit_id=audit_id,
        claim_id=claim.claim_id,
        policy_id=claim.policy_id,
        verdict=verdict,
        findings=findings,
        justification=justification,
        checked_at=date(2026, 11, 30).isoformat(),
        latency_ms=round(latency_ms, 2),
        cost_usd=0.0,
    )
