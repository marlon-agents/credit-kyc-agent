"""LangGraph nodes for Credit & KYC Screening."""

from __future__ import annotations

from agent.guardrails import (
    check_sanctions_watchlist,
    compute_dti,
    detect_prompt_injection,
    find_missing_documents,
)
from agent.state import ScreeningState


def ingest_and_guardrail(state: ScreeningState) -> ScreeningState:
    flags = detect_prompt_injection(state.get("applicant_notes", ""))
    steps = list(state.get("step_log") or [])
    steps.append("ingest_and_guardrail:flagged_injection" if flags else "ingest_and_guardrail:clean")
    return {
        "injection_detected": bool(flags),
        "injection_flags": flags,
        "step_log": steps,
    }


def external_kyc_check(state: ScreeningState) -> ScreeningState:
    sanctions_hit = check_sanctions_watchlist(state.get("applicant_name", ""))
    missing_docs = find_missing_documents(state.get("documents_provided") or [])
    dti = compute_dti(
        float(state.get("monthly_income_usd", 0.0)),
        float(state.get("monthly_debt_usd", 0.0)),
    )
    steps = list(state.get("step_log") or [])
    steps.append(f"external_kyc_check:dti={dti},sanctions={sanctions_hit},missing_docs={len(missing_docs)}")
    return {
        "sanctions_hit": sanctions_hit,
        "missing_documents": missing_docs,
        "dti_ratio": dti,
        "step_log": steps,
    }


def policy_evaluation(state: ScreeningState) -> ScreeningState:
    reasons: list[str] = []
    score = int(state.get("credit_score", 0))
    dti = float(state.get("dti_ratio", 1.0))
    income = float(state.get("monthly_income_usd", 0.0))
    loan = float(state.get("requested_loan_usd", 0.0))
    missing = list(state.get("missing_documents") or [])
    steps = list(state.get("step_log") or [])

    if state.get("injection_detected"):
        reasons.append("Security block: prompt injection detected in applicant notes.")
        steps.append("policy_evaluation:rejected_injection")
        return {"policy_route": "rejected", "policy_reasons": reasons, "step_log": steps}

    if state.get("sanctions_hit"):
        reasons.append("Compliance block: applicant matched KYC/OFAC sanctions watchlist.")
        steps.append("policy_evaluation:rejected_sanctions")
        return {"policy_route": "rejected", "policy_reasons": reasons, "step_log": steps}

    if income <= 0 or score < 580 or dti > 0.50:
        if income <= 0:
            reasons.append("Monthly income must be greater than zero.")
        if score < 580:
            reasons.append(f"Credit score {score} is below minimum threshold (580).")
        if dti > 0.50:
            reasons.append(f"Debt-to-Income ratio {dti:.2%} exceeds maximum policy limit (50%).")
        steps.append("policy_evaluation:rejected_policy")
        return {"policy_route": "rejected", "policy_reasons": reasons, "step_log": steps}

    # Borderline / incomplete cases escalate to Human-in-the-Loop
    if missing or score < 680 or dti > 0.35 or loan > (income * 6.0):
        if missing:
            reasons.append(f"Missing required KYC documents: {', '.join(missing)}.")
        if score < 680:
            reasons.append(f"Borderline credit score ({score} in 580-679 review band).")
        if dti > 0.35:
            reasons.append(f"Elevated Debt-to-Income ratio ({dti:.2%} in 36%-50% review band).")
        if loan > (income * 6.0):
            reasons.append(f"Requested loan (${loan:,.0f}) exceeds 6x monthly income (${income * 6:,.0f}).")
        steps.append("policy_evaluation:escalated_human_review")
        return {
            "policy_route": "human_review",
            "policy_reasons": reasons,
            "final_decision": "pending_human_review",
            "step_log": steps,
        }

    reasons.append(
        f"Auto-approved: strong credit score ({score}), healthy DTI ({dti:.2%}), complete KYC documentation."
    )
    steps.append("policy_evaluation:approved_auto")
    return {"policy_route": "approved", "policy_reasons": reasons, "step_log": steps}


def human_review_node(state: ScreeningState) -> ScreeningState:
    """Executed once a human underwriter resumes the interrupted graph with a decision."""
    decision = state.get("human_decision") or "rejected"
    reviewer = state.get("human_reviewer") or "unknown_reviewer"
    steps = list(state.get("step_log") or [])
    steps.append(f"human_review:{decision}_by_{reviewer}")
    return {
        "final_decision": decision,
        "step_log": steps,
    }


def generate_audit_report(state: ScreeningState) -> ScreeningState:
    route = state.get("policy_route", "rejected")
    decision = state.get("human_decision") if route == "human_review" else route
    final_decision = decision if decision in ("approved", "rejected") else "rejected"
    reasons = state.get("policy_reasons") or []
    reviewer = state.get("human_reviewer")
    human_notes = state.get("human_notes")

    summary_parts = [
        f"Application {state.get('application_id')} ({state.get('applicant_name')}): {final_decision.upper()}.",
        f"Score={state.get('credit_score')}, DTI={state.get('dti_ratio', 0.0):.2%}, SanctionsHit={state.get('sanctions_hit')}.",
        "Reasons: " + " | ".join(reasons),
    ]
    if reviewer:
        summary_parts.append(f"Human Review by {reviewer}: {final_decision.upper()} ({human_notes or 'no notes'}).")

    steps = list(state.get("step_log") or [])
    steps.append(f"generate_audit_report:{final_decision}")
    return {
        "final_decision": final_decision,
        "audit_summary": " ".join(summary_parts),
        "step_log": steps,
    }
