"""FastAPI app for ClaimGuard.

Why this file exists: it is the only HTTP layer. It takes a claim,
runs the workflow, saves the audit, and serves the dashboard files.
It never contains audit logic itself.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import get_settings
from .policies import get_policy, list_policies
from .schemas import AuditResult, ClaimInput, Policy, ReviewDecision
from .store import (
    counts,
    get_audit,
    list_audits,
    list_review_queue,
    new_audit_id,
    review_audit,
    save_audit,
)
from .workflow import run_workflow

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def create_app(db_path: str | None = None) -> FastAPI:
    """Build the FastAPI app. Pass a db path in tests to keep them isolated."""
    settings = get_settings()
    path = db_path or settings.database_path
    app = FastAPI(title="ClaimGuard", version="0.1.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        """Liveness check used by Docker and by the demo."""
        return {"status": "ok", "service": "claimguard", "version": "0.1.0"}

    @app.get("/v1/policies", response_model=list[Policy])
    def policies() -> list[Policy]:
        """Return the seeded CMS rule pack, with as-of dates."""
        return list_policies()

    @app.get("/v1/policies/{policy_id}", response_model=Policy)
    def one_policy(policy_id: str) -> Policy:
        """Return one policy from the pack."""
        policy = get_policy(policy_id)
        if policy is None:
            raise HTTPException(status_code=404, detail=f"Unknown policy {policy_id}")
        return policy

    @app.post("/v1/audits", response_model=AuditResult)
    def create_audit(claim: ClaimInput, use_llm: bool = False) -> AuditResult:
        """Audit one claim through the workflow and save the result."""
        try:
            result = run_workflow(claim, use_llm=use_llm)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        result.audit_id = new_audit_id()
        return save_audit(path, result)

    @app.get("/v1/audits", response_model=list[AuditResult])
    def audits() -> list[AuditResult]:
        """List saved audits, newest first."""
        return list_audits(path)

    @app.get("/v1/audits/{audit_id}", response_model=AuditResult)
    def one_audit(audit_id: str) -> AuditResult:
        """Return one saved audit."""
        result = get_audit(path, audit_id)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Unknown audit {audit_id}")
        return result

    @app.post("/v1/audits/{audit_id}/review", response_model=AuditResult)
    def review(audit_id: str, decision: ReviewDecision) -> AuditResult:
        """Approve or reject a pending audit. A decided audit returns 409."""
        try:
            result = review_audit(path, audit_id, decision)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if result is None:
            raise HTTPException(status_code=404, detail=f"Unknown audit {audit_id}")
        return result

    @app.get("/v1/review-queue", response_model=list[AuditResult])
    def review_queue() -> list[AuditResult]:
        """Audits still waiting for a human decision."""
        return list_review_queue(path)

    @app.get("/v1/metrics")
    def metrics() -> dict[str, object]:
        """Counts for the dashboard: totals, verdicts, pending reviews."""
        return counts(path)

    @app.get("/samples/{name}.json")
    def sample(name: str) -> FileResponse:
        """Serve one sample claim file for the dashboard's sample buttons."""
        file = Path(__file__).resolve().parents[2] / "data" / "samples" / f"{name}.json"
        if not file.is_file():
            raise HTTPException(status_code=404, detail=f"Unknown sample {name}")
        return FileResponse(str(file), media_type="application/json")

    if FRONTEND_DIST.is_dir():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
        # StaticFiles with html=True already serves index.html at /.

    return app


app = create_app()
