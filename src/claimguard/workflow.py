"""The LangGraph audit workflow.

Why this file exists: it is the pipeline a recruiter can trace in
docs/HOW_IT_WORKS.md. Five small steps, each one function, each
named for what it does:

    ingest -> extract -> rule_check -> draft -> review_gate

The deterministic engine does the deciding in rule_check. The LLM,
when used, only rewrites words in draft. The review gate never
approves a claim on its own: a claim with critical findings waits
for a person.
"""

from __future__ import annotations

from typing import TypedDict, cast

from langgraph.graph import END, StateGraph

from .engine import audit_claim
from .justification import draft_with_llm
from .schemas import AuditResult, ClaimInput, Verdict


class AuditState(TypedDict, total=False):
    """State carried from one workflow step to the next."""

    claim: ClaimInput
    result: AuditResult
    use_llm: bool
    needs_human: bool


def ingest(state: AuditState) -> AuditState:
    """Step 1: accept the claim as given. Parsing already happened in fhir.py."""
    return state


def extract(state: AuditState) -> AuditState:
    """Step 2: confirm the claim has the fields an audit needs."""
    claim = state["claim"]
    if not claim.lines:
        raise ValueError("Claim has no lines to audit.")
    return state


def rule_check(state: AuditState) -> AuditState:
    """Step 3: run the deterministic engine. This step decides the verdict."""
    result = audit_claim(state["claim"], audit_id="AUD-WORKFLOW")
    return {**state, "result": result}


def draft(state: AuditState) -> AuditState:
    """Step 4: write the justification. LLM only when asked and keyed."""
    result = state["result"]
    if state.get("use_llm"):
        from .policies import get_policy

        policy = get_policy(result.policy_id)
        if policy is not None:
            result.justification = draft_with_llm(state["claim"], policy, result.findings, result.verdict)
    return {**state, "result": result}


def review_gate(state: AuditState) -> AuditState:
    """Step 5: mark whether a person must look at this audit before submission."""
    result = state["result"]
    needs_human = result.verdict in (
        Verdict.LIKELY_DENIED,
        Verdict.NEEDS_HUMAN_REVIEW,
        Verdict.NEEDS_PRIOR_AUTH,
    )
    return {**state, "needs_human": needs_human}


def build_workflow() -> StateGraph[AuditState]:
    """Build the five-step audit graph."""
    graph: StateGraph[AuditState] = StateGraph(AuditState)
    graph.add_node("ingest", ingest)
    graph.add_node("extract", extract)
    graph.add_node("rule_check", rule_check)
    graph.add_node("draft", draft)
    graph.add_node("review_gate", review_gate)
    graph.set_entry_point("ingest")
    graph.add_edge("ingest", "extract")
    graph.add_edge("extract", "rule_check")
    graph.add_edge("rule_check", "draft")
    graph.add_edge("draft", "review_gate")
    graph.add_edge("review_gate", END)
    return graph


def run_workflow(claim: ClaimInput, use_llm: bool = False) -> AuditResult:
    """Run one claim through the whole graph and return its audit result."""
    app = build_workflow().compile()
    final = app.invoke({"claim": claim, "use_llm": use_llm})
    return cast(AuditResult, final["result"])
