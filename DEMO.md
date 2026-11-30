# Demo

The 60-second demo needs no key and no server. It audits the three sample claims and prints each verdict with one finding.

## Commands

```bash
make install
make demo
```

Or, with the virtual environment already made:

```bash
.venv/bin/claimguard demo
```

## Expected output

Pasted verbatim from the actual run on 2026-11-30:

```text
sample-1-clean-lipid.json: verdict READY_TO_SUBMIT (0 finding(s))
  e.g. no findings, ready to submit

sample-2-botox-missing-auth.json: verdict NEEDS_PRIOR_AUTH (2 finding(s))
  e.g. Prior authorization number is missing -> would-be CO-15

sample-3-botox-too-soon.json: verdict LIKELY_DENIED (2 finding(s))
  e.g. Diagnosis is not on the policy's covered list -> would-be CO-167
```

## What each sample is

- Sample 1, clean lipid panel: a lipid panel (CPT 80061) for hypercholesterolemia (E78.00) under NCD 190.23, filed 5 days after service, last panel a year ago. Nothing is missing, so it is ready to submit.
- Sample 2, Botox with no prior auth: a Botox injection (CPT 64615) for chronic migraine (G43.709) under L39857 in Ohio. The prior authorization number is missing, and the amount of drug discarded is not documented. Two findings, verdict NEEDS_PRIOR_AUTH.
- Sample 3, Botox too soon with the wrong diagnosis: the same injection 25 days after the last one (the policy needs 84 days), and the diagnosis is hypercholesterolemia, which is not a covered diagnosis for Botox. Two findings, verdict LIKELY_DENIED.

Each sample also exists as a Synthea-shaped FHIR bundle in `data/samples/` (same case, FHIR form). Audit one with:

```bash
.venv/bin/claimguard audit data/samples/sample-1-clean-lipid-fhir.json --policy NCD-190.23 --state OH
```

Expected output for that command, from the actual run (line wraps depend on terminal width):

```text
CLM-SAMPLE-1  policy NCD-190.23  verdict READY_TO_SUBMIT
  No findings. Ready to submit.

Justification draft (template):
Claim CLM-SAMPLE-1 is submitted under NCD-190.23 (Lipid Testing), CMS
(national), jurisdiction National, effective 2005-01-01, policy as of
2026-11-30.
Billed procedure codes: 80061. Linked diagnoses: E78.00.
The record meets the policy as checked: diagnosis is on the covered list,
frequency limits are met, and the required documentation elements are present.
```

## Dashboard demo

```bash
make frontend
make serve
```

Open http://127.0.0.1:8000, press a sample button, then Run audit. The verdict, findings table with would-be denial codes, missing-documentation checklist, justification draft with a copy button, review queue, and policy pack are all on one page.
