"""The seeded CMS rule pack.

Why this file exists: it holds the only coverage rules ClaimGuard
knows, each traced to a real CMS document verified on 2026-11-30
(see research/cms.md). The pack is seeded, not live: ClaimGuard does
not call the CMS Coverage API yet. docs/ARCHITECTURE.md explains the
live sync design (fresh 1-hour license token per run).

Only CPT numbers are stored here, never CPT descriptors, because CPT
text is AMA-copyrighted. ICD-10 lists are the small covered sets
needed for the demo policies, not the full quarterly lists.
"""

from __future__ import annotations

from pathlib import Path

from .schemas import Policy, PolicyRule

AS_OF = "2026-11-30"
MCD = "https://www.cms.gov/medicare-coverage-database/search.aspx"

SEED_POLICIES: list[Policy] = [
    Policy(
        policy_id="L39857",
        title="Botulinum Toxin Injections",
        kind="LCD",
        contractor="CGS Administrators, LLC",
        jurisdiction="J15",
        states=["KY", "OH"],
        effective_date="2026-02-22",
        as_of_date=AS_OF,
        source_url="https://www.cms.gov/medicare-coverage-database/view/lcd.aspx?lcdId=39856&ver=3",
        article_id="A59726",
        rules=[
            PolicyRule(
                rule_id="botox-frequency",
                title="No more often than every 12 weeks",
                clause="Administration no more frequently than every 12 weeks, regardless of diagnosis.",
                min_days_between_services=84,
            ),
            PolicyRule(
                rule_id="botox-covered-diagnosis",
                title="Diagnosis must be a covered diagnosis",
                clause="The record must show a covered diagnosis for botulinum toxin.",
                covered_icd10=["G43.709", "G24.3", "G51.3", "G24.5", "L74.510", "G43.719"],
                covered_cpt=[
                    "64612",
                    "64615",
                    "64616",
                    "64617",
                    "64642",
                    "64643",
                    "64644",
                    "64645",
                    "64646",
                    "64647",
                ],
            ),
            PolicyRule(
                rule_id="botox-documentation",
                title="Record must show dosage, site, frequency, amount given and discarded",
                clause="Documentation Requirements: relevant history, physical exam, test results, "
                "dosage(s), site(s) and frequency(ies), precise amount administered and discarded.",
                required_documentation=[
                    "history_and_exam",
                    "diagnostic_test_results",
                    "dosage_site_frequency",
                    "amount_administered",
                    "amount_discarded",
                    "treatment_effectiveness",
                ],
            ),
            PolicyRule(
                rule_id="botox-migraine-criteria",
                title="Chronic migraine first round needs headache-day and failed-drug history",
                clause="Chronic migraine first round: 15 or more headache days a month with 8 or more "
                "migraine days, migraines lasting 4 hours or more, and a 2-month trial of at least "
                "one drug from 2 of 4 classes that failed or could not be taken.",
                required_documentation=[
                    "headache_days_per_month",
                    "migraine_days_per_month",
                    "failed_drug_trial",
                ],
            ),
            PolicyRule(
                rule_id="botox-cosmetic-excluded",
                title="Cosmetic use is not a covered benefit",
                clause="Cosmetic use is not a covered benefit.",
                required_documentation=["medical_indication_not_cosmetic"],
            ),
        ],
    ),
    Policy(
        policy_id="L34049",
        title="Outpatient Physical and Occupational Therapy Services",
        kind="LCD",
        contractor="CGS Administrators, LLC",
        jurisdiction="J15",
        states=["KY", "OH"],
        effective_date="2026-06-04",
        as_of_date=AS_OF,
        source_url=MCD,
        rules=[
            PolicyRule(
                rule_id="therapy-plan-of-care",
                title="Certified plan of care must be complete",
                clause="Plan of care must contain diagnoses, measurable long-term goals, type, amount, "
                "duration and frequency of therapy, and anticipated discharge plan, with a legible "
                "signature, professional identity and date, plus physician certification.",
                required_documentation=[
                    "plan_of_care_diagnoses",
                    "measurable_goals",
                    "therapy_type_amount_duration_frequency",
                    "discharge_plan",
                    "clinician_signature",
                    "physician_certification",
                ],
            ),
            PolicyRule(
                rule_id="therapy-daily-note",
                title="A treatment note is needed for every treatment day",
                clause="A treatment note for every treatment day or service, with date, skilled "
                "intervention, and treatment minutes to justify billed codes and units.",
                required_documentation=["daily_treatment_note", "treatment_minutes"],
            ),
            PolicyRule(
                rule_id="therapy-covered-diagnosis",
                title="Diagnosis must support skilled therapy",
                clause="The billed diagnosis must support skilled physical or occupational therapy.",
                covered_icd10=["M62.81", "M25.511", "S72.001A", "G81.91", "M79.1"],
                covered_cpt=["97110", "97112", "97113", "97140", "97530"],
            ),
        ],
    ),
    Policy(
        policy_id="L33631",
        title="Outpatient Physical and Occupational Therapy Services",
        kind="LCD",
        contractor="Wellpoint Federal",
        jurisdiction="J6/JK",
        states=["IL", "MN", "WI", "CT", "NY", "MA", "ME", "NH", "RI", "VT"],
        effective_date="2026-04-01",
        as_of_date=AS_OF,
        source_url=MCD,
        rules=[
            PolicyRule(
                rule_id="therapy-plan-of-care",
                title="Certified plan of care must be complete",
                clause="Plan of care must contain diagnoses, measurable long-term goals, type, amount, "
                "duration and frequency of therapy, and anticipated discharge plan, with a legible "
                "signature, professional identity and date, plus physician certification.",
                required_documentation=[
                    "plan_of_care_diagnoses",
                    "measurable_goals",
                    "therapy_type_amount_duration_frequency",
                    "discharge_plan",
                    "clinician_signature",
                    "physician_certification",
                ],
            ),
            PolicyRule(
                rule_id="therapy-daily-note",
                title="A treatment note is needed for every treatment day",
                clause="A treatment note for every treatment day or service, with date, skilled "
                "intervention, and treatment minutes to justify billed codes and units.",
                required_documentation=["daily_treatment_note", "treatment_minutes"],
            ),
            PolicyRule(
                rule_id="therapy-covered-diagnosis",
                title="Diagnosis must support skilled therapy",
                clause="The billed diagnosis must support skilled physical or occupational therapy.",
                covered_icd10=["M62.81", "M25.511", "S72.001A", "G81.91", "M79.1"],
                covered_cpt=["97110", "97112", "97113", "97140", "97530"],
            ),
        ],
    ),
    Policy(
        policy_id="NCD-190.23",
        title="Lipid Testing",
        kind="NCD",
        contractor="CMS (national)",
        jurisdiction="National",
        states=[],
        effective_date="2005-01-01",
        as_of_date=AS_OF,
        source_url="https://www.cms.gov/medicare-coverage-database/view/ncd.aspx?ncdid=102&ncdver=1",
        rules=[
            PolicyRule(
                rule_id="lipid-covered-diagnosis",
                title="Lipid testing needs a covered diagnosis, not routine screening",
                clause="Lipid testing is covered to evaluate atherosclerotic cardiovascular disease, "
                "primary dyslipidemia, and diseases with altered lipid metabolism. Routine "
                "screening in people with no signs or symptoms is not covered.",
                covered_icd10=[
                    "E78.00",
                    "E78.01",
                    "E78.2",
                    "E78.5",
                    "I25.10",
                    "N04.9",
                    "K85.9",
                    "E03.9",
                ],
                covered_cpt=["80061", "82465", "83718", "84478", "83721"],
            ),
            PolicyRule(
                rule_id="lipid-frequency",
                title="Annual panel is usually enough; up to 6 times in the first year on therapy",
                clause="A lipid panel annually is usually adequate when monitoring long-term therapy. "
                "Any one component or measured LDL up to 6 times in the first year for monitoring therapy.",
                max_services_per_year=6,
            ),
            PolicyRule(
                rule_id="lipid-screening-benefit",
                title="Screening benefit is once every 5 years, with Z13.6",
                clause="Cardiovascular screening blood tests once every 5 years for patients with no "
                "signs or symptoms, reported with Z13.6.",
                min_days_between_services=1825,
            ),
        ],
    ),
    Policy(
        policy_id="L33949",
        title="Botulinum Toxins (archived)",
        kind="ARCHIVED",
        contractor="CGS Administrators, LLC",
        jurisdiction="J15",
        states=["KY", "OH"],
        effective_date="2026-02-21",
        as_of_date=AS_OF,
        source_url=MCD,
        status="retired",
        rules=[],
    ),
    Policy(
        policy_id="L35036",
        title="Therapy and Rehabilitation Services (archived)",
        kind="ARCHIVED",
        contractor="Novitas Solutions",
        jurisdiction="JH/JL",
        states=["TX", "OK", "NM", "CO", "AR", "LA", "MS", "PA", "NJ", "DE", "MD", "DC"],
        effective_date="2023-03-01",
        as_of_date=AS_OF,
        source_url=MCD,
        status="retired",
        rules=[],
    ),
]


def get_policy(policy_id: str) -> Policy | None:
    """Return one seeded policy by id, or None when the id is unknown."""
    for policy in SEED_POLICIES:
        if policy.policy_id == policy_id:
            return policy
    return None


def list_policies() -> list[Policy]:
    """Return the whole seeded pack, in the order it is shown in the dashboard."""
    return list(SEED_POLICIES)


def policy_path() -> Path:
    """Path of the JSON copy of the pack, written for recruiters to read."""
    return Path(__file__).resolve().parents[2] / "data" / "policies" / "seed_pack.json"
