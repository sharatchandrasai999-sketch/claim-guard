# Architecture

## Pieces

```text
                    +------------------+
                    |   Dashboard      |  React + TypeScript (frontend/src/App.tsx)
                    |   (one page)     |  Calls the API, never audits on its own
                    +--------+---------+
                             | HTTP
                    +--------v---------+
                    |   FastAPI app    |  src/claimguard/api.py
                    |   /v1/audits ... |  Thin: routes, saves, serves the dashboard
                    +--------+---------+
                             |
                    +--------v---------+
                    |   LangGraph      |  src/claimguard/workflow.py
                    |   ingest ->      |  Five nodes, in order
                    |   extract ->     |
                    |   rule_check ->  |
                    |   draft ->       |
                    |   review_gate    |
                    +--------+---------+
                             |
              +--------------+--------------+
              |                             |
     +--------v---------+          +--------v---------+
     | Deterministic    |          | Justification    |
     | engine           |          | drafter          |
     | engine.py        |          | justification.py |
     | Pure Python.     |          | Template by      |
     | Decides the      |          | default. Groq    |
     | verdict.         |          | only when keyed. |
     +--------+---------+          +------------------+
              |
     +--------v---------+    +------------------+
     | Seeded rule pack |    | FHIR parser      |
     | policies.py      |    | fhir.py          |
     | L39857, L34049,  |    | Synthea Bundle   |
     | L33631, NCD      |    | -> ClaimInput    |
     | 190.23, 2 retired|    | via crosswalk.py |
     +------------------+    +------------------+
              |
     +--------v---------+
     | SQLite store     |  src/claimguard/store.py
     | audits, findings, review queue, trail
     +------------------+
```

## Why it is shaped this way

- The engine is separate from the workflow and the API, so it can be tested without a server and without a model. The tests do exactly that.
- The workflow is separate from the engine, so the pipeline order is visible in one file and the deciding step is easy to find.
- The store is the only module that writes SQL. The API never does.
- Schemas are the only place that defines data shapes. A bad claim fails at the door.

## The seeded rule pack, and the live sync that is not built yet

ClaimGuard ships with a seeded pack (`src/claimguard/policies.py`, readable copy at `data/policies/seed_pack.json`). It covers four policies, verified 2026-11-30. It is seeded, not live: no code in this repo calls CMS.

The live sync design, for a later step, is:

1. Fetch a fresh license token per run from the CMS Coverage API (`/v1/metadata/license-agreement/`). The token lasts 1 hour, so it is never stored.
2. Pull LCDs (`/v1/data/lcd/`), articles (`/v1/data/article/`), and NCDs (`/v1/data/ncd/`).
3. Store each document with its policy id, MAC, jurisdiction, effective date, and the date it was fetched.
4. On every audit, stamp the policy as-of date on the result, and warn when the pack is older than the API's current update period (`/v1/metadata/update-period/`).
5. Keep retired policies as archived records, never as live rules.

`scripts/sync_cms.py` holds this design as a documented stub, so the next step starts from the right shape instead of a guess. It does not call CMS.

## Cost and latency

- The deterministic audit costs $0.00 and runs in milliseconds. The audit result records `latency_ms` and `cost_usd` for every run.
- The Groq path only runs when `GROQ_API_KEY` is set and the caller asks for it. Its cost is whatever Groq charges for one short completion, and the draft is labelled with its model.

## Decisions

- SQLite, not Postgres: one file, no server, enough for a demo and a review queue. The store module is the only place to change if it ever needs to move.
- FastAPI, not Flask: the project brief names FastAPI, and the typed schemas map cleanly onto it.
- Template justification by default: a demo with no key must still work, and a template cannot invent a diagnosis.
- CPT numbers only, no descriptors: CPT text is AMA-copyrighted, and the seeded pack respects that.
- No real patient data: Synthea is synthetic, and every sample says so.
