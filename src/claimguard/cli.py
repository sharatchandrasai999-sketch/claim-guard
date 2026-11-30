"""Command line for ClaimGuard.

Why this file exists: it is the 30-second demo path. `claimguard
demo` needs no keys and no server, and `claimguard audit` is how a
recruiter checks one file by hand.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .config import get_settings
from .engine import audit_claim
from .fhir import load_bundle_file, load_claim_json_file
from .policies import list_policies
from .schemas import AuditResult, ClaimInput
from .store import new_audit_id, save_audit
from .workflow import run_workflow

app = typer.Typer(help="ClaimGuard: audit a Medicare claim before submission.")
console = Console()

SAMPLES = [
    ("data/samples/sample-1-clean-lipid.json", "NCD-190.23", "OH"),
    ("data/samples/sample-2-botox-missing-auth.json", "L39857", "OH"),
    ("data/samples/sample-3-botox-too-soon.json", "L39857", "OH"),
]


def _print_result(result: AuditResult) -> None:
    """Print one audit verdict and its findings as a table."""
    console.print(
        f"[bold]{result.claim_id}[/bold]  policy {result.policy_id}  verdict [bold]{result.verdict.value}[/bold]"
    )
    if not result.findings:
        console.print("  No findings. Ready to submit.")
        return
    table = Table(show_header=True, header_style="bold")
    table.add_column("Rule")
    table.add_column("Finding")
    table.add_column("Would-be denial")
    table.add_column("Missing")
    for finding in result.findings:
        denial = f"{finding.group_code}-{finding.carc}"
        if finding.rarc:
            denial += f" / {finding.rarc}"
        table.add_row(finding.rule_id, finding.title, denial, finding.missing_element or "-")
    console.print(table)


def _load_input(path: Path, policy_id: str, state: str) -> ClaimInput:
    """Load a claim from a FHIR bundle or a plain claim JSON file."""
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    if data.get("resourceType") == "Bundle":
        return load_bundle_file(path, policy_id=policy_id, patient_state=state)
    return load_claim_json_file(path)


@app.command()
def audit(
    path: Path = typer.Argument(..., help="FHIR bundle JSON or claim JSON file."),
    policy: str = typer.Option("L39857", "--policy", help="Policy id to audit against."),
    state: str = typer.Option("OH", "--state", help="Two-letter state where care was given."),
    use_llm: bool = typer.Option(False, "--llm", help="Draft the justification with Groq when keyed."),
) -> None:
    """Audit one claim file and print the verdict and findings."""
    claim = _load_input(path, policy_id=policy, state=state)
    result = run_workflow(claim, use_llm=use_llm)
    result.audit_id = new_audit_id()
    save_audit(get_settings().database_path, result)
    _print_result(result)
    console.print(f"\nJustification draft ({result.justification.source}):")
    console.print(result.justification.text)


@app.command()
def demo() -> None:
    """Audit all 3 sample bundles and print each verdict and one finding."""
    root = Path(__file__).resolve().parents[2]
    for filename, policy_id, state in SAMPLES:
        path = root / filename
        claim = _load_input(path, policy_id=policy_id, state=state)
        result = audit_claim(claim, audit_id=new_audit_id())
        console.print(f"\n{path.name}: verdict {result.verdict.value} ({len(result.findings)} finding(s))")
        if result.findings:
            first = result.findings[0]
            console.print(
                f"  e.g. {first.title} -> would-be {first.group_code}-{first.carc}"
                + (f" / {first.rarc}" if first.rarc else "")
            )
        else:
            console.print("  e.g. no findings, ready to submit")


@app.command()
def policies() -> None:
    """List the seeded CMS rule pack with as-of dates."""
    for policy in list_policies():
        console.print(
            f"{policy.policy_id}  {policy.title}  {policy.contractor} "
            f"{policy.jurisdiction}  eff. {policy.effective_date}  "
            f"as of {policy.as_of_date}  [{policy.status}]"
        )


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port"),
) -> None:
    """Run the API and dashboard on http://127.0.0.1:8000."""
    import uvicorn

    uvicorn.run("claimguard.api:app", host=host, port=port)


if __name__ == "__main__":
    app()
