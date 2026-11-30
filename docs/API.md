# API

Base URL when run locally: http://127.0.0.1:8000

## GET /health

Liveness check. Returns `{"status":"ok","service":"claimguard","version":"0.1.0"}`.

## GET /v1/policies

Returns the seeded CMS rule pack: 6 policies (4 current, 2 retired), each with contractor, jurisdiction, effective date, as-of date, source URL, and rules.

## GET /v1/policies/{policy_id}

Returns one policy. Unknown id returns 404.

## POST /v1/audits

Audits one claim. Body is a `ClaimInput` JSON object. Query parameter `use_llm` (default false) asks for a Groq justification draft when a key is set; without a key it falls back to the template.

Returns an `AuditResult`: audit id, claim id, policy id, verdict, findings (each with rule id, missing element, policy clause, group code, CARC, and RARC when one applies), justification draft, latency, and cost.

A claim naming an unknown or retired policy returns 400. A claim that fails validation returns 422.

Example:

```bash
curl -X POST http://127.0.0.1:8000/v1/audits \
  -H "Content-Type: application/json" \
  --data @data/samples/sample-2-botox-missing-auth.json
```

## GET /v1/audits

Lists saved audits, newest first.

## GET /v1/audits/{audit_id}

Returns one saved audit. Unknown id returns 404.

## POST /v1/audits/{audit_id}/review

Body: `{"decision":"approve"|"reject","reviewer":"name","note":""}`.

Approves or rejects a pending audit. A decided audit returns 409. Unknown id returns 404.

## GET /v1/review-queue

Audits still waiting for a human decision.

## GET /v1/metrics

Counts: total audits, pending reviews, audits by verdict, total findings.

## GET /samples/{name}.json

Serves one sample claim file for the dashboard's sample buttons, for example `/samples/sample-1-clean-lipid.json`.

## GET /

The React dashboard, served from the built frontend files.
