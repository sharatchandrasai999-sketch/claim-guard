# How ClaimGuard works

This page traces one claim from file in to verdict out. You need no setup to follow it: each step names the file that does it.

## The claim

Start with `data/samples/sample-2-botox-missing-auth.json`. It is a synthetic Botox claim for chronic migraine in Ohio, under policy L39857. It has an authorization number missing, and one documentation element missing (the amount of drug discarded). Everything in the file is synthetic, and the patient id says so.

## Step 1: Load the claim

File: `src/claimguard/fhir.py` (FHIR bundles) or `src/claimguard/schemas.py` (plain claim JSON)

- A FHIR bundle is one Synthea patient: Patient, Condition, Claim, and the rest. The Claim's diagnosis is a reference to a Condition, not an inline ICD-10 code, and its line items carry SNOMED codes, not CPT.
- `parse_bundle` follows the diagnosis reference, looks up the Condition's SNOMED code, and maps it to ICD-10 through `src/claimguard/crosswalk.py`.
- It maps each SNOMED procedure to a CPT number the same way. A code with no mapping becomes `UNMAPPED`, and the audit flags it later. Nothing is guessed.
- A plain claim JSON file is validated straight into a `ClaimInput` model. A bad file fails here, with a clear error, instead of halfway through an audit.

## Step 2: Pick the policy

File: `src/claimguard/policies.py`

The claim names its policy, for example `L39857`. `get_policy` returns that policy from the seeded pack, with its contractor, jurisdiction, effective date, as-of date, source URL, and its rules. A retired policy (L33949, L35036) raises an error instead of auditing against old rules. An unknown policy id does the same.

## Step 3: Run the deterministic rule check

File: `src/claimguard/engine.py`

This is the step that decides. It is pure Python and calls no model. It runs, in order:

1. Wrong contractor: is the claim routed to the MAC that serves the state where care was given? A therapy claim from Ohio routed to Wellpoint fails here. National NCDs skip this check.
2. Each billed line: is the CPT number on the policy's covered list? Is each linked diagnosis on the covered ICD-10 list? Is a diagnosis linked at all?
3. Frequency: for Botox, was the last same service at least 84 days (12 weeks) ago? For lipid screening, is the 5-year gap met?
4. Prior authorization: is a number present, and is it still valid on the service date? This is checked once per claim, not once per rule.
5. Documentation: for every element the policy requires (dosage, site, frequency, amount given, amount discarded, plan of care, treatment minutes), is it present in the record?
6. Filing and duplicates: was the claim filed within 365 days? Is it a duplicate? Is a screening lipid test being billed as a diagnostic test?

Each finding records the rule id, the exact missing element, the policy clause it breaks, and the denial code the payer would have returned: group code plus CARC, plus RARC when one applies. For example, a diagnosis off the covered list becomes `CO-167`, a missing authorization becomes `CO-15`, and a missing document becomes `CO-17`.

## Step 4: Decide the verdict

File: `src/claimguard/engine.py`, function `decide_verdict`

- No findings: `READY_TO_SUBMIT`
- Authorization missing or expired: `NEEDS_PRIOR_AUTH`
- Any critical finding: `LIKELY_DENIED`
- An unmapped procedure code: `NEEDS_HUMAN_REVIEW`
- Only missing documents: `NEEDS_DOCUMENTATION`

## Step 5: Draft the justification

File: `src/claimguard/justification.py`

The default draft is a template built only from the claim, the policy, and the findings. It names the policy, the codes, and each finding with its missing element. When a Groq key is set and the caller asks, `draft_with_llm` rewrites the same draft in plain language. The model never changes the verdict or the findings, and the draft is labelled with its source and model name.

## Step 6: Run the workflow

File: `src/claimguard/workflow.py`

The five steps above run as a LangGraph graph with five nodes, in this order: `ingest`, `extract`, `rule_check`, `draft`, `review_gate`. The review gate marks whether a person must look at the audit: yes for likely denied, prior auth, and human review verdicts. The API and the CLI both call `run_workflow`, so the dashboard and the command line can never drift apart.

## Step 7: Save it and review it

File: `src/claimguard/store.py`

The audit is saved to SQLite (`data/claimguard.db`) with its findings and justification, plus a trail entry. The dashboard lists it in the review queue. A reviewer approves or rejects it with a name and a note. A decided audit cannot be decided again: the second attempt returns 409.

## Running it yourself

On Windows, in PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\claimguard demo
.venv\Scripts\claimguard serve
```

On macOS or Linux, in bash:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
claimguard demo
claimguard serve
```

Then open http://127.0.0.1:8000.
