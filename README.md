# 🏥 ClaimGuard: catch Medicare denials before the payer does

[![CI](https://github.com/sharatchandrasai999-sketch/claim-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/sharatchandrasai999-sketch/claim-guard/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688) ![React](https://img.shields.io/badge/React%20%2B%20TS-dashboard-61dafb) ![FHIR](https://img.shields.io/badge/FHIR-Synthea-orange) ![License](https://img.shields.io/github/license/sharatchandrasai999-sketch/claim-guard)

**Will this claim be paid, or will it come back as CO-15 in three weeks?**

ClaimGuard audits a Medicare claim before it is submitted, checks it against real CMS coverage rules, and tells you exactly what is missing before the payer can deny it. It reads a Synthea FHIR bundle or a plain claim JSON file, runs a deterministic rule check, maps each problem to the denial code the payer would have returned, and drafts the clinical justification. A person reviews anything risky before it goes out. On its 20-case eval set it scores **100% accuracy (20/20)**, catching **8/8 likely denials** and **4/4 missing-documentation cases**, backed by **31 passing tests**.

| | |
|---|---|
| ▶️ **Run it** | `make install && make demo` (no key, no server), or `make serve` for the dashboard |
| 💻 **Code** | this repo: `src/claimguard/` (engine, API) and `frontend/` (dashboard) |
| 📏 **Proof** | [docs/BENCHMARK.md](docs/BENCHMARK.md) and [docs/VERIFICATION.md](docs/VERIFICATION.md) |

![ClaimGuard dashboard: Botox claim with no prior auth returns NEEDS_PRIOR_AUTH with CO-15 and CO-17 findings and a justification draft](docs/screenshots/dashboard.png)

---

## The problem

A denied claim costs a clinic twice: once in lost or delayed payment, and again in staff time to fix and resubmit it. Most denials are predictable from the paperwork: a missing prior authorization, a diagnosis the policy does not cover, a service billed too soon. ClaimGuard checks those rules *before* submission, while the fix is still cheap.

| At a glance | |
|---|---|
| Inputs | Synthea FHIR bundle or claim JSON |
| Rules | seeded CMS pack: LCD L39857, L34049, L33631, NCD 190.23 |
| Verdicts | `READY_TO_SUBMIT`, `NEEDS_DOCUMENTATION`, `NEEDS_PRIOR_AUTH`, `LIKELY_DENIED`, `NEEDS_HUMAN_REVIEW` |
| Who decides | the rule engine; a model may only word the justification |

## 30-second quickstart

```bash
git clone https://github.com/sharatchandrasai999-sketch/claim-guard.git
cd claim-guard
make install
make demo
```

That last command audits all three sample claims and prints their verdicts. No key needed, no server needed.

```text
sample-1-clean-lipid.json: verdict READY_TO_SUBMIT (0 finding(s))
  e.g. no findings, ready to submit

sample-2-botox-missing-auth.json: verdict NEEDS_PRIOR_AUTH (2 finding(s))
  e.g. Prior authorization number is missing -> would-be CO-15

sample-3-botox-too-soon.json: verdict LIKELY_DENIED (2 finding(s))
  e.g. Diagnosis is not on the policy's covered list -> would-be CO-167
```

To audit one file yourself:

```bash
.venv/bin/claimguard audit data/samples/sample-2-botox-missing-auth.json --policy L39857 --state OH
```

To run the dashboard:

```bash
make frontend
make serve
```

Then open http://127.0.0.1:8000, load a sample, and press Run audit.

## How it works, in plain words

```mermaid
flowchart LR
    A[FHIR bundle<br/>or claim JSON] --> B[Parse<br/>fhir.py]
    B --> C[Rule check<br/>engine.py, no model]
    P[(CMS rule pack<br/>data/policies)] --> C
    C --> D{Verdict}
    D -- READY_TO_SUBMIT --> OK[Submit]
    D -- needs a fix --> E[Justification draft<br/>justification.py]
    E --> F[Review queue<br/>store.py]
    F --> G[Person approves<br/>or rejects]
```

| Step | What happens | File |
|---|---|---|
| 1. Parse | Synthea SNOMED codes become CPT and ICD-10 through a small crosswalk | `fhir.py` |
| 2. Rule check | covered diagnosis, frequency limit, prior auth, required documents, right MAC for the state, timely filing, duplicates | `engine.py` |
| 3. Verdict | one of five verdicts, each finding mapped to the would-be denial code (CO-15, CO-17, CO-167, ...) | `engine.py` |
| 4. Justification | a template by default, Groq only if you set a key | `justification.py` |
| 5. Review | a person approves or rejects anything that needs a look | `store.py` |

The same flow as plain text:

```
FHIR bundle / claim JSON
        |
        v
  Parse (fhir.py) - Synthea SNOMED codes become CPT and ICD-10 through a small crosswalk
        |
        v
  Rule check (engine.py) - pure Python, no model. Diagnosis on the covered list?
  Frequency limit met? Prior auth present and valid? Every required document there?
  Right MAC for the state? Filed on time? Not a duplicate?
        |
        v
  Verdict - READY_TO_SUBMIT, NEEDS_DOCUMENTATION, NEEDS_PRIOR_AUTH,
  LIKELY_DENIED, or NEEDS_HUMAN_REVIEW
        |
        v
  Justification draft (justification.py) - a template by default, Groq only if you set a key
        |
        v
  Review queue (store.py) - a person approves or rejects anything that needs a look
```

The rule check is the part that decides. The model only writes words, and it never changes a verdict. See docs/HOW_IT_WORKS.md for the step-by-step trace, with the file that does each step.

## Sample output: one real audit

Command: `claimguard audit data/samples/sample-2-botox-missing-auth.json --policy L39857 --state OH`

```text
CLM-SAMPLE-2  policy L39857  verdict NEEDS_PRIOR_AUTH
  Prior authorization number is missing -> would-be CO-15
    Missing element: prior_auth_number
  Missing documentation: amount_discarded -> would-be CO-17
    Missing element: amount_discarded

Justification draft (template):
Claim CLM-SAMPLE-2 is submitted under L39857 (Botulinum Toxin Injections),
CGS Administrators, LLC, jurisdiction J15, effective 2026-02-22, policy as of 2026-11-30.
Billed procedure codes: 64615. Linked diagnoses: G43.709.
Before submission, fix each finding below:
- Prior authorization number is missing ...
- Missing documentation: amount_discarded ...
```

## What is in this repo

```text
src/claimguard/     Python package: audit engine, FHIR parsing, API, CLI, workflow
frontend/           React + TypeScript dashboard (Vite), calls the real API
data/samples/       3 synthetic claims, each as claim JSON and as a Synthea-shaped FHIR bundle
data/policies/      The seeded CMS rule pack as readable JSON
evals/              20 messy cases and the runner that scores them
tests/              pytest tests for schemas, engine, FHIR, store, workflow, API
docs/               How it works, API, benchmark, verification proof
research/           Verified CMS and Synthea findings the rule pack is built on
```

## The rule pack

Seeded from real CMS documents, verified 2026-11-30, each stamped with its as-of date:

- L39857 Botulinum Toxin Injections, CGS J15 (KY, OH), effective 2026-02-22, article A59726
- L34049 Outpatient Therapy, CGS J15, and L33631 same title, Wellpoint J6/JK: same service, different contractor, so routing is by state
- NCD 190.23 Lipid Testing, national, effective 2005-01-01
- L33949 and L35036 kept only as labelled retired examples, never used for a live audit

The pack is seeded, not live. ClaimGuard does not call the CMS Coverage API yet; docs/ARCHITECTURE.md describes the sync design (fresh 1-hour license token per run). Re-check each policy in the Medicare Coverage Database before relying on it, because LCDs change.

## Measured results

- Tests: 31 passed (pytest)
- Evals: 20 of 20 cases correct, 100.0% accuracy, likely-denied catch 8/8, missing-documentation catch 4/4
- Lint and types: ruff clean, mypy strict clean
- Dashboard: `npm run build` passes, served by the API at http://127.0.0.1:8000

Full numbers and how they were measured are in docs/BENCHMARK.md. The proof log is in docs/VERIFICATION.md.

## Honest limits

- Synthea ships no CPT codes, no real doctor notes, and no payer decisions. ClaimGuard maps SNOMED to CPT with a small table and flags anything unmapped instead of guessing. Notes in the samples are synthetic and labelled as such. Denial outcomes are simulated by the rule engine.
- Only CPT numbers are stored, never CPT descriptors, because CPT text is AMA-copyrighted.
- The seeded pack covers four policies. A real deployment needs the full CMS Coverage API sync, the full covered-code lists, and a clinician review of every justification before submission.
- This is a demo and audit tool, not a billing system and not medical advice.

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | /health | Liveness check |
| GET | /v1/policies | Seeded rule pack |
| POST | /v1/audits | Audit one claim |
| GET | /v1/audits | List saved audits |
| GET | /v1/audits/{id} | One saved audit |
| POST | /v1/audits/{id}/review | Approve or reject a pending audit |
| GET | /v1/review-queue | Audits waiting for a person |
| GET | /v1/metrics | Counts by verdict |

Full detail in docs/API.md. PowerShell notes are in docs/HOW_IT_WORKS.md.

## License

MIT. See LICENSE.
