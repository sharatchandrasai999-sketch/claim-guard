# Benchmark

How it was measured: `python evals/run_evals.py` runs the deterministic engine over the 20 cases in `evals/cases.json` and counts the verdicts. No model is involved, so the run costs $0.00.

## Results, run 2026-11-30

| Measure | Result |
| --- | --- |
| Cases | 20 |
| Correct verdicts | 20 |
| Accuracy | 100.0% |
| Likely-denied catch rate | 8/8 |
| Missing-documentation catch rate | 4/4 |

## What the 20 cases cover

- 5 clean claims that should pass (lipid, Botox, therapy in both jurisdictions)
- Missing prior auth, and prior auth expired before the service date
- Botox repeated 25 days after the last injection (policy needs 84 days)
- Diagnosis not on the covered list (Botox billed with hypercholesterolemia)
- Missing documentation: amount discarded, all documents, measurable therapy goals, daily therapy note and minutes
- Lipid screening (Z13.6) billed as a diagnostic test
- Claim filed 382 days after service (timely filing is 365 days)
- Duplicate claim
- Wrong MAC for the state, in both directions (Ohio routed to Novitas, Ohio therapy routed to Wellpoint)
- Unknown CPT number, and an unmapped procedure code (goes to a human, not to a guess)

## What this does not prove

- The eval set is 20 hand-built cases, not a real denial population. It shows the rules work as written, not a real-world denial rate.
- The seeded pack covers four policies. Accuracy on other LCDs is unmeasured until those policies are added and cased the same way.
- The Groq justification path is not scored here, because the evals run the deterministic engine only.
