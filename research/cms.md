# CMS Medicare Coverage — verified 2026-11-30

MCD: https://www.cms.gov/medicare-coverage-database/search.aspx
Coverage API: https://api.coverage.cms.gov/ — v1.5 (2025-06-17) adds /v1/data/lcd/, /v1/data/article/, /v1/data/ncd/. LCD/Article endpoints require a 1-hour license-agreement token (Bearer), fetched per run from /v1/metadata/license-agreement/. NCDs apply nationwide and beat LCDs; LCDs are MAC/jurisdiction-specific (L + 5 digits, proposed DL + 5 digits).
Billing & Coding Article holds the operational detail: CPT/HCPCS codes + covered ICD-10-CM list. LCD alone does NOT contain code lists. Ingest LCD + article together.
Bulk downloads: 5 ZIP datasets, most recent version only, no attachments, license-gated (AMA CPT / ADA / AHA). Do NOT republish CPT descriptors — store CPT numbers only.

## Verified seed policies (re-verify in MCD before hard-coding)
- L39857 Botulinum Toxin Injections, CGS J15 (KY, OH), eff. 02/22/2026, article A59726. Replaces retired L33949 (retired 02/21/2026 — do NOT present as current). Rules: dosing per FDA label, no more than every 12 weeks, cosmetic use not covered, chronic migraine first round needs >=15 headache days/month with >=8 migraine days, >=4h, 2-month trial of >=1 drug from 2 of 4 classes that failed/could not be taken; later rounds need >=50% reduction. Record must show history, exam, test results, covered diagnosis, dosage/site/frequency, precise amount administered + discarded.
- L34049 Outpatient Physical and Occupational Therapy Services, CGS J15, eff. ~06/04/2026 (re-verify date). L33631 same title, Wellpoint Federal J6/JK, eff. ~04/01/2026 (re-verify date). Same title, different MAC = proof routing must be state → MAC → jurisdiction. Therapy needs certified plan of care (diagnoses, measurable long-term goals, type/amount/duration/frequency, discharge plan), legible signature + identity + date, physician certification, treatment note every treatment day with skilled intervention + minutes.
- NCD 190.23 Lipid Testing, national, eff. 01/01/2005. CPT 80061 etc. Annual panel usually adequate; any one component / measured LDL up to 6x in first year when monitoring therapy. Routine screening NOT covered. Screening benefit: 80061/82465/83718/84478 once every 5 years, Z13.6.
- Retired L33949 / L35036 (therapy, Novitas, retired 03/01/2023) only as labelled archived examples.

## Denial codes (CARC/RARC, HIPAA 835)
CARC = why (X12, https://x12.org/codes/claim-adjustment-reason-codes), RARC = detail (CMS, https://x12.org/codes/remittance-advice-remark-codes). Group codes: CO contractual, PR patient responsibility, OA other, PI payer-initiated (not used by Medicare). Lists update ~3x/year — version-stamp the table.
Key CARCs: 4 modifier mismatch, 5 POS mismatch, 11 diagnosis inconsistent with procedure, 15 auth number missing/invalid, 16 lacks info (RARC required), 17 info not provided/insufficient, 18 duplicate, 29 timely filing, 45 exceeds fee schedule, 50 non-covered / not medically necessary, 96 non-covered (RARC required), 97 bundled, 167 diagnosis not covered, 109 not covered by this payer.
Key RARCs: M77 place of service, M79 charge, M76 diagnosis, M51 procedure code, M15 bundled, N390 cannot bill separately, MA130 unprocessable claim.
Pre-submission flags should map to would-be CARC/RARC, e.g. diagnosis not on covered list → CO-50 / CARC 167; missing prior-auth number → CARC 15; frequency exceeded → CO-50.

## Code sets (CMS MLN900943, Sept 2026)
ICD-10-CM (CDC NCHS): diagnoses, 3-7 chars, annual Oct 1. CPT/HCPCS Level I (AMA, copyrighted/licensed): procedures, 5 digits, annual Jan 1. HCPCS Level II (CMS): supplies/drugs/DME, letter + 4 digits, quarterly. Use codes in effect on date of service, not submission date.
