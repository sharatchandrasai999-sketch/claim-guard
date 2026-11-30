"""Draft the clinical justification for a claim.

Why this file exists: a clean audit still needs words a person can
send with the claim, and a failed audit needs words that answer the
exact finding. The default draft is a template built only from the
claim, the policy and the findings, so it costs nothing and cannot
invent a diagnosis. When a Groq key is set, the caller may ask for
an LLM draft instead, but the deterministic verdict still stands
and the draft is labelled with its model.
"""

from __future__ import annotations

import os

from .schemas import AuditFinding, ClaimInput, JustificationDraft, Policy, Verdict


def draft_justification(
    claim: ClaimInput, policy: Policy, findings: list[AuditFinding], verdict: Verdict
) -> JustificationDraft:
    """Write a template justification from the claim, policy and findings."""
    lines = ", ".join(sorted({line.cpt_code for line in claim.lines}))
    diags = ", ".join(sorted({d for line in claim.lines for d in line.diagnosis_codes}) or ["none listed"])
    parts = [
        f"Claim {claim.claim_id} is submitted under {policy.policy_id} "
        f"({policy.title}), {policy.contractor}, jurisdiction {policy.jurisdiction}, "
        f"effective {policy.effective_date}, policy as of {policy.as_of_date}.",
        f"Billed procedure codes: {lines}. Linked diagnoses: {diags}.",
    ]
    if verdict == Verdict.READY_TO_SUBMIT:
        parts.append(
            "The record meets the policy as checked: diagnosis is on the covered list, "
            "frequency limits are met, and the required documentation elements are present."
        )
    else:
        parts.append("Before submission, fix each finding below:")
        for finding in findings:
            missing = f" Missing element: {finding.missing_element}." if finding.missing_element else ""
            parts.append(f"- {finding.title}: {finding.detail}{missing} Policy clause: {finding.policy_clause}")
    if claim.prior_auth_number:
        parts.append(f"Prior authorization on file: {claim.prior_auth_number}.")
    return JustificationDraft(
        text="\n".join(parts),
        source="template",
        model="template-v1",
        citations=[policy.source_url],
    )


def draft_with_llm(
    claim: ClaimInput, policy: Policy, findings: list[AuditFinding], verdict: Verdict
) -> JustificationDraft:
    """Draft with Groq when a key is set, else fall back to the template.

    The LLM only writes words. It never changes the verdict or the
    findings, which come from the deterministic engine.
    """
    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        return draft_justification(claim, policy, findings, verdict)
    try:
        from groq import Groq
    except ImportError:
        return draft_justification(claim, policy, findings, verdict)
    template = draft_justification(claim, policy, findings, verdict)
    try:
        client = Groq(api_key=api_key)
        model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
        reply = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "Rewrite the draft clinical justification in plain language. "
                    "Do not invent diagnoses, dates, or codes. Keep every finding and citation.",
                },
                {"role": "user", "content": template.text},
            ],
            temperature=0.0,
            max_tokens=800,
        )
        text = (reply.choices[0].message.content or "").strip() or template.text
        return JustificationDraft(text=text, source="groq-llm", model=model, citations=template.citations)
    except Exception:
        return template
