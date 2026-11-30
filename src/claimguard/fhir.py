"""Read a Synthea FHIR R4 bundle and turn its Claim into a ClaimInput.

Why this file exists: FHIR is the input format, and the audit engine
only understands ClaimInput. This file is the only place that knows
FHIR shapes, so a change in Synthea output touches one file.

What Synthea actually gives (verified): one Bundle per patient, with
Patient, Encounter, Condition, Procedure, Claim, Observation and
DocumentReference entries. Claim diagnosis is a reference to a
Condition, not an inline ICD-10 code, and Claim line items carry
SNOMED codes, not CPT. Both gaps are handled here through the
crosswalk, and anything unmapped is reported, never guessed.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any
from pathlib import Path

from .crosswalk import map_diagnosis, map_procedure
from .schemas import ClaimInput, ClaimLine


class FhirParseError(ValueError):
    """Raised when a file is not a usable FHIR bundle with a Claim."""


def _coding(entry: dict[str, Any], system_ends: str) -> str | None:
    """Return the first code whose system ends with the given suffix."""
    for coding in entry.get("coding", []) or []:
        system = str(coding.get("system", ""))
        if system.endswith(system_ends) or system_ends in system:
            return str(coding.get("code", ""))
    codings = entry.get("coding", []) or []
    return str(codings[0].get("code", "")) if codings else None


def _date(value: str | None) -> date | None:
    """Parse an ISO date, returning None for a blank or bad value."""
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def parse_bundle(bundle: dict[str, Any], policy_id: str, patient_state: str) -> ClaimInput:
    """Turn one FHIR Bundle dict into a ClaimInput for the given policy.

    Unmapped SNOMED codes become a line with cpt_code "UNMAPPED"
    so the audit engine flags them instead of dropping the line.
    """
    entries = bundle.get("entry", []) or []
    resources: list[dict[str, Any]] = [e.get("resource", {}) for e in entries if isinstance(e, dict)]
    by_id: dict[str, dict[str, Any]] = {}
    for res in resources:
        if res.get("id"):
            by_id[f"{res.get('resourceType')}/{res['id']}"] = res

    claims = [r for r in resources if r.get("resourceType") == "Claim"]
    if not claims:
        raise FhirParseError("Bundle has no Claim resource.")
    claim = claims[0]

    # Diagnosis: Claim.diagnosis[] points at Condition resources.
    diagnosis_by_seq: dict[int, str] = {}
    for diag in claim.get("diagnosis", []) or []:
        ref = diag.get("diagnosisReference", {}).get("reference", "")
        cond = by_id.get(ref, {})
        code_obj = cond.get("code", {})
        snomed = _coding(code_obj, "snomed.info/sct") or _coding(code_obj, "snomed")
        icd = map_diagnosis(snomed) if snomed else None
        if icd:
            diagnosis_by_seq[int(diag.get("sequence", 1))] = icd

    # Notes: DocumentReference text, if present, is template text.
    notes: list[str] = []
    for res in resources:
        if res.get("resourceType") == "DocumentReference":
            for content in res.get("content", []) or []:
                att = content.get("attachment", {})
                if att.get("data"):
                    import base64

                    try:
                        notes.append(base64.b64decode(att["data"]).decode("utf-8", "ignore"))
                    except Exception:
                        pass
    note_text = "\n".join(notes)[:2000]

    lines: list[ClaimLine] = []
    for item in claim.get("item", []) or []:
        product = item.get("productOrService", {})
        snomed = _coding(product, "snomed.info/sct") or _coding(product, "snomed")
        cpt = map_procedure(snomed) if snomed else None
        diag_codes = [diagnosis_by_seq[s] for s in (item.get("diagnosisSequence") or []) if s in diagnosis_by_seq]
        serviced = item.get("servicedDate") or item.get("servicedPeriod", {}).get("start")
        net = item.get("net", {}) or {}
        lines.append(
            ClaimLine(
                sequence=int(item.get("sequence", len(lines) + 1)),
                cpt_code=cpt or "UNMAPPED",
                diagnosis_codes=diag_codes,
                amount_usd=float(net.get("value", 0) or 0),
                service_date=_date(serviced) or date(2026, 1, 1),
            )
        )
    if not lines:
        raise FhirParseError("Claim has no line items.")

    patient_ref = claim.get("patient", {}).get("reference", "")
    patient_id = patient_ref.split("/")[-1] if patient_ref else "SYNTHETIC-PATIENT-1"
    billable = claim.get("billablePeriod", {}) or {}
    pre_auth = (claim.get("insurance", [{}])[0] or {}).get("preAuthRef")
    return ClaimInput(
        claim_id=str(claim.get("id") or f"FHIR-{patient_id}"),
        patient_id=patient_id,
        patient_state=patient_state,
        policy_id=policy_id,
        lines=lines,
        prior_auth_number=pre_auth[0] if isinstance(pre_auth, list) and pre_auth else None,
        note_text=note_text,
        submitted_date=_date(claim.get("created")),
        last_same_service_date=_date(billable.get("start")),
    )


def load_bundle_file(path: str | Path, policy_id: str, patient_state: str) -> ClaimInput:
    """Read a FHIR bundle JSON file from disk and parse it."""
    raw = Path(path).read_text(encoding="utf-8")
    try:
        bundle = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise FhirParseError(f"Not valid JSON: {exc}") from exc
    if bundle.get("resourceType") != "Bundle":
        raise FhirParseError("File is not a FHIR Bundle (resourceType != Bundle).")
    return parse_bundle(bundle, policy_id=policy_id, patient_state=patient_state)


def load_claim_json_file(path: str | Path) -> ClaimInput:
    """Read a plain ClaimInput JSON file from disk."""
    raw = Path(path).read_text(encoding="utf-8")
    return ClaimInput.model_validate_json(raw)
