# Synthea + FHIR R4 — verified 2026-11-30

Source: https://github.com/synthetichealth/synthea (MITRE, Apache 2.0). Java 17+, `./run_synthea -p 100`, default output `./output/fhir`.
Formats: FHIR R4 / STU3 / DSTU2 JSON, Bulk FHIR ndjson, C-CDA, CSV. US Core R4 profiles opt-in.
Sample ZIP verified live: https://synthetichealth.github.io/synthea-sample-data/downloads/latest/synthea_sample_data_fhir_latest.zip — ~39 MB, 114 patient bundles, Last-Modified 2026-11-25.

## What Synthea actually generates (verified in 20 bundles)
Patient, Encounter, Condition, Procedure, Observation, MedicationRequest, DiagnosticReport, DocumentReference (US Core only, template notes), Claim (44 per patient in sample, professional, SNOMED line items, diagnosis as Condition references, USD net), ExplanationOfBenefit, CarePlan, AllergyIntolerance, Immunization, Device, ImagingStudy.

Claim fields that matter: status, type=professional, use=claim/preauthorization/predetermination, patient, provider, billablePeriod, diagnosis[] (Reference to Condition, NOT inline ICD-10), insurance[] (sequence/focal, coverage is only a display string e.g. "Humana"), item[] (sequence, productOrService, net, encounter, diagnosisSequence), total.

## Honest limits — design around these
- No realistic doctor notes. DocumentReference notes are template text ("Chief Complaint: No complaints."). Notes for audit must be LLM-drafted and clearly labelled synthetic.
- No CPT codes. Claim.item productOrService codings in sample were SNOMED CT, LOINC, RxNorm, CVX only. Zero CPT. Need a SNOMED→CPT crosswalk table built in, labelled as a mapping, not as Synthea output.
- No ClaimResponse, no CoverageEligibilityRequest/Response, no Coverage in the verified sample. No 837P/835, no denial codes, no prior-auth approvals. Denial outcomes must be simulated by the rules engine and labelled simulated.
- No CMS LCD/NCD content in Synthea. Separate ingestion workstream.
- No prior-auth documentation artifact. Supporting docs must be assembled from Condition/Observation/Procedure/DocumentReference references via Claim.supportingInfo[].
- Synthetic identifiers look real but are fake — strip/normalise before recruiter screenshots.
