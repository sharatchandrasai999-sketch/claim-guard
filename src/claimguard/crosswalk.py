"""SNOMED CT to CPT, and SNOMED diagnosis to ICD-10, mapping.

Why this file exists: Synthea FHIR bundles use SNOMED CT for
procedures and conditions, and ship zero CPT codes (verified in
research/synthea-fhir.md). A claim still needs CPT and ICD-10, so
ClaimGuard maps the small set of SNOMED codes its demo policies use.

This table is a mapping ClaimGuard built, not a Synthea output and
not a complete crosswalk. Any code not in the table is flagged
UNMAPPED instead of guessed. CPT numbers only, no descriptors.
"""

from __future__ import annotations

# SNOMED procedure code -> CPT number
SNOMED_TO_CPT: dict[str, str] = {
    "385009007": "64615",  # botulinum toxin injection, chronic migraine
    "108699005": "64612",  # botulinum toxin injection, face
    "229065009": "97110",  # therapeutic exercise
    "229070006": "97112",  # neuromuscular re-education
    "275841003": "97113",  # aquatic therapy
    "229014007": "97140",  # manual therapy
    "428981000": "80061",  # lipid panel (lab procedure)
    "252164005": "80061",  # lipid panel, alternate SNOMED
}

# SNOMED condition code -> ICD-10-CM code
SNOMED_TO_ICD10: dict[str, str] = {
    "37796009": "G43.709",  # migraine
    "24700007": "G43.709",  # chronic migraine (mapped to chronic migraine without aura)
    "128597003": "G24.3",  # cervical dystonia
    "193031009": "G51.3",  # blepharospasm
    "302238000": "L74.510",  # primary focal hyperhidrosis, axilla
    "398069003": "M62.81",  # muscle weakness
    "399068003": "M25.511",  # shoulder pain
    "429740004": "E78.00",  # pure hypercholesterolemia
    "55822004": "E78.5",  # hyperlipidemia, unspecified
    "368581000": "I25.10",  # atherosclerotic heart disease
}

# ICD-10 codes that mean screening, not a diagnosis for treatment
SCREENING_ICD10 = {"Z13.6", "Z13.220", "Z00.00"}


def map_procedure(snomed_code: str) -> str | None:
    """Return the CPT number for a SNOMED procedure code, or None if unmapped."""
    return SNOMED_TO_CPT.get(snomed_code.strip())


def map_diagnosis(snomed_code: str) -> str | None:
    """Return the ICD-10 code for a SNOMED condition code, or None if unmapped."""
    return SNOMED_TO_ICD10.get(snomed_code.strip())


def is_mapped_procedure(snomed_code: str) -> bool:
    """True when a SNOMED procedure code has a CPT mapping in this table."""
    return snomed_code.strip() in SNOMED_TO_CPT
