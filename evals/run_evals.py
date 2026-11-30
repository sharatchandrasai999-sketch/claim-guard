"""Run the eval cases in evals/cases.json and print measured results.

Why this file exists: it is the proof that the engine works. It
counts verdicts from a real run, so the numbers in docs/BENCHMARK.md
come from here, not from a guess.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from claimguard.engine import audit_claim
from claimguard.schemas import ClaimInput


def main() -> int:
    """Run every case and print accuracy and catch rates."""
    cases = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
    correct = 0
    denied_expected = 0
    denied_caught = 0
    doc_expected = 0
    doc_caught = 0
    failures: list[str] = []
    for case in cases:
        claim = ClaimInput.model_validate(case["claim"])
        result = audit_claim(claim, audit_id=case["case_id"])
        expected = case["expected_verdict"]
        if result.verdict.value == expected:
            correct += 1
        else:
            failures.append(f"{case['case_id']}: expected {expected}, got {result.verdict.value}")
        if expected == "LIKELY_DENIED":
            denied_expected += 1
            if result.verdict.value == "LIKELY_DENIED":
                denied_caught += 1
        if expected == "NEEDS_DOCUMENTATION":
            doc_expected += 1
            if result.verdict.value == "NEEDS_DOCUMENTATION":
                doc_caught += 1
    total = len(cases)
    print(f"cases: {total}")
    print(f"correct: {correct}")
    print(f"accuracy: {correct / total * 100:.1f}%")
    print(f"likely-denied catch rate: {denied_caught}/{denied_expected}")
    print(f"missing-documentation catch rate: {doc_caught}/{doc_expected}")
    if failures:
        print("failures:")
        for failure in failures:
            print(f"  {failure}")
    return 0 if correct == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
