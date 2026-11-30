# Contributing

## How to add a policy

1. Verify the LCD or NCD in the Medicare Coverage Database first, and note its effective date, MAC, jurisdiction, and companion Billing and Coding Article.
2. Add it to `src/claimguard/policies.py` with an as-of date and a source URL. Store CPT numbers only, never CPT descriptors.
3. Add at least two eval cases in `evals/cases.json`: one that passes under the new policy, and one that fails on its main rule.
4. Run the checks below and update `docs/VERIFICATION.md` with the real results.

## How to add a rule

1. Add the check to `src/claimguard/engine.py`, in the function for its family, with a test in `tests/test_engine.py`.
2. Give the finding the would-be CARC and RARC, the exact missing element, and the policy clause it breaks.
3. Never let a rule guess. An unknown code goes to a human.

## Checks before a pull request

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src tests evals
.venv/bin/python -m ruff format --check src tests evals
.venv/bin/python -m mypy src
.venv/bin/python evals/run_evals.py
```

All of them must pass. Numbers in docs must come from a real run, never from memory.
