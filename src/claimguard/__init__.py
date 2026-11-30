"""ClaimGuard: audit a Medicare claim before it is submitted.

The package checks a claim (from a Synthea FHIR bundle or a plain
claim JSON file) against a small seeded pack of real CMS coverage
rules, and says what is missing before the payer can deny it.
"""

__version__ = "0.1.0"
