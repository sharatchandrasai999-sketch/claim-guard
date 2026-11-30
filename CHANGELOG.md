# Changelog

## 0.1.0 - 2026-11-30

First release, built from scratch.

- Deterministic audit engine with 6 rule families: covered diagnosis, procedure coverage, frequency limits, prior authorization, required documentation, timely filing and duplicates, plus wrong-MAC routing.
- Seeded CMS rule pack: L39857, L34049, L33631, NCD 190.23, with L33949 and L35036 kept as labelled retired examples.
- SNOMED to CPT and SNOMED to ICD-10 crosswalk, with unmapped codes flagged.
- FHIR R4 bundle parsing for Synthea-shaped bundles.
- LangGraph workflow: ingest, extract, rule check, draft, review gate.
- Template justification drafter, with an optional Groq path that falls back to the template.
- SQLite store with audit trail and a review queue that cannot be decided twice.
- FastAPI app with audit, policy, review, and metrics endpoints, serving the React dashboard.
- React + TypeScript dashboard: sample claims, verdict and findings table, missing-documentation checklist, justification copy button, review queue, policy pack view.
- 31 pytest tests, 20 eval cases at 100.0% accuracy.
