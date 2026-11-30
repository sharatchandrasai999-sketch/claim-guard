# Verification

Every number here comes from a command run on 2026-11-30 in this repo. Nothing is estimated.

## Tests

Command:

```bash
.venv/bin/python -m pytest -q
```

Result:

```text
31 passed in 0.77s
```

Coverage: schemas (4 tests), audit engine (13 tests), FHIR parsing and crosswalk (6 tests), store and review queue (2 tests), API (2 tests), workflow and justification (4 tests).

## Lint and types

Commands:

```bash
.venv/bin/python -m ruff check src tests evals
.venv/bin/python -m ruff format --check src tests evals
.venv/bin/python -m mypy src
```

Results:

```text
All checks passed!
17 files already formatted
Success: no issues found in 12 source files
```

## Evals

Command:

```bash
.venv/bin/python evals/run_evals.py
```

Result:

```text
cases: 20
correct: 20
accuracy: 100.0%
likely-denied catch rate: 8/8
missing-documentation catch rate: 4/4
```

The 20 cases are in `evals/cases.json`. They cover clean claims, missing and expired prior auth, frequency violations, uncovered diagnoses, missing documents, screening billed as diagnostic, late filing, duplicates, wrong MAC, unknown and unmapped procedure codes, and both therapy jurisdictions.

## Demo

Command:

```bash
.venv/bin/claimguard demo
```

Result:

```text
sample-1-clean-lipid.json: verdict READY_TO_SUBMIT (0 finding(s))
  e.g. no findings, ready to submit

sample-2-botox-missing-auth.json: verdict NEEDS_PRIOR_AUTH (2 finding(s))
  e.g. Prior authorization number is missing -> would-be CO-15

sample-3-botox-too-soon.json: verdict LIKELY_DENIED (2 finding(s))
  e.g. Diagnosis is not on the policy's covered list -> would-be CO-167
```

## API and dashboard

Commands run: started `claimguard serve --port 8123`, then curled the endpoints, then stopped the server.

Results:

- `GET /health` returned `{"status":"ok","service":"claimguard","version":"0.1.0"}`
- `GET /v1/policies` returned the seeded pack (6 policies, 4 current and 2 retired)
- `POST /v1/audits` with sample 2 returned verdict `NEEDS_PRIOR_AUTH` with 2 findings
- `GET /v1/metrics` returned `{"total_audits":1,"pending_review":1,"by_verdict":{"NEEDS_PRIOR_AUTH":1},"total_findings":2}`
- `GET /` (dashboard) returned HTTP 200
- `GET /samples/sample-1-clean-lipid.json` returned HTTP 200

## Frontend build

Command:

```bash
cd frontend && npm run build
```

Result:

```text
vite v5.4.21 building for production...
30 modules transformed.
dist/index.html                  0.22 kB
dist/assets/index-V9jBdwKE.js  147.56 kB
built in 1.27s
```

## What was not verified

- The CMS Coverage API live sync is a design only (see docs/ARCHITECTURE.md). It was not run against CMS, because it needs a license token and the seeded pack is the shipped source.
- No real patient data was used anywhere. All claims are synthetic.
- The Groq LLM justification path was not run end to end, because no key was set in this build. The template path is what the tests and demo exercise, and the LLM path falls back to it when no key is present.
