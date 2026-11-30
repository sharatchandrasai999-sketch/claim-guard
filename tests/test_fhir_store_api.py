"""Tests for FHIR parsing, the crosswalk, the store, and the API."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from claimguard.api import create_app
from claimguard.crosswalk import is_mapped_procedure, map_diagnosis, map_procedure
from claimguard.engine import audit_claim
from claimguard.fhir import FhirParseError, load_bundle_file, load_claim_json_file
from claimguard.schemas import ClaimInput, ReviewDecision
from claimguard.store import get_audit, list_review_queue, review_audit, save_audit

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "samples"


def test_crosswalk_maps_botox() -> None:
    """The Botox SNOMED code maps to a CPT number."""
    assert map_procedure("385009007") == "64615"


def test_crosswalk_maps_migraine_diagnosis() -> None:
    """The chronic migraine SNOMED code maps to an ICD-10 code."""
    assert map_diagnosis("24700007") == "G43.709"


def test_crosswalk_returns_none_for_unknown() -> None:
    """An unknown SNOMED code maps to nothing, never to a guess."""
    assert map_procedure("999999999") is None
    assert is_mapped_procedure("999999999") is False


def test_fhir_bundle_parses_to_claim() -> None:
    """The clean FHIR sample parses, maps SNOMED to CPT, and audits clean."""
    claim = load_bundle_file(SAMPLES / "sample-1-clean-lipid-fhir.json", policy_id="NCD-190.23", patient_state="OH")
    assert claim.lines[0].cpt_code == "80061"
    assert claim.lines[0].diagnosis_codes == ["E78.00"]
    result = audit_claim(claim)
    assert result.verdict.value == "READY_TO_SUBMIT"


def test_fhir_bundle_botox_too_soon() -> None:
    """The too-soon FHIR sample audits as likely denied."""
    claim = load_bundle_file(SAMPLES / "sample-3-botox-too-soon-fhir.json", policy_id="L39857", patient_state="OH")
    assert claim.lines[0].cpt_code == "64615"
    result = audit_claim(claim)
    assert result.verdict.value == "LIKELY_DENIED"


def test_fhir_bundle_without_claim_raises() -> None:
    """A bundle with no Claim is an error, not an empty audit."""
    import json
    import tempfile

    bundle = {"resourceType": "Bundle", "type": "transaction", "entry": []}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(bundle, handle)
        name = handle.name
    try:
        import pytest

        with pytest.raises(FhirParseError):
            load_bundle_file(name, policy_id="L39857", patient_state="OH")
    finally:
        Path(name).unlink(missing_ok=True)


def test_claim_json_loads() -> None:
    """A plain claim JSON file loads into a ClaimInput."""
    claim = load_claim_json_file(SAMPLES / "sample-1-clean-lipid.json")
    assert isinstance(claim, ClaimInput)
    assert claim.claim_id == "CLM-SAMPLE-1"


def test_store_save_and_review(tmp_path) -> None:
    """Saving an audit, then approving it, works once and only once."""
    import pytest

    db = tmp_path / "test.db"
    claim = load_claim_json_file(SAMPLES / "sample-2-botox-missing-auth.json")
    result = audit_claim(claim, audit_id="AUD-TEST-1")
    save_audit(db, result)
    assert get_audit(db, "AUD-TEST-1") is not None
    assert len(list_review_queue(db)) == 1
    decided = review_audit(db, "AUD-TEST-1", ReviewDecision(decision="approve", reviewer="tester", note="ok"))
    assert decided is not None and decided.review_status == "approved"
    assert list_review_queue(db) == []
    with pytest.raises(ValueError, match="already"):
        review_audit(db, "AUD-TEST-1", ReviewDecision(decision="approve", reviewer="tester", note="again"))


def test_api_audit_and_review(tmp_path) -> None:
    """The API audits a claim, lists it, and lets a reviewer approve it."""
    db = tmp_path / "api.db"
    client = TestClient(create_app(db_path=str(db)))
    assert client.get("/health").json()["status"] == "ok"
    claim = load_claim_json_file(SAMPLES / "sample-1-clean-lipid.json")
    reply = client.post("/v1/audits", json=claim.model_dump(mode="json"))
    assert reply.status_code == 200, reply.text
    audit_id = reply.json()["audit_id"]
    assert reply.json()["verdict"] == "READY_TO_SUBMIT"
    assert client.get("/v1/audits").json()[0]["audit_id"] == audit_id
    review = client.post(
        f"/v1/audits/{audit_id}/review",
        json={"decision": "approve", "reviewer": "tester", "note": "ok"},
    )
    assert review.status_code == 200
    assert review.json()["review_status"] == "approved"
    second = client.post(
        f"/v1/audits/{audit_id}/review",
        json={"decision": "approve", "reviewer": "tester", "note": "again"},
    )
    assert second.status_code == 409
    assert client.get("/v1/metrics").json()["total_audits"] == 1
    assert client.get("/v1/policies").status_code == 200
    assert len(client.get("/v1/policies").json()) >= 4


def test_api_unknown_policy_is_400(tmp_path) -> None:
    """The API rejects a claim naming an unknown policy."""
    client = TestClient(create_app(db_path=str(tmp_path / "api2.db")))
    claim = load_claim_json_file(SAMPLES / "sample-1-clean-lipid.json")
    payload = claim.model_dump(mode="json")
    payload["policy_id"] = "L99999"
    assert client.post("/v1/audits", json=payload).status_code == 400
