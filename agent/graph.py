"""Compiled LangGraph StateGraph with MemorySaver checkpointer & Human-in-the-Loop interrupt."""

from __future__ import annotations

from typing import Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from agent.nodes import (
    external_kyc_check,
    generate_audit_report,
    human_review_node,
    ingest_and_guardrail,
    policy_evaluation,
)
from agent.state import CreditApplicationInput, HumanReviewInput, ScreeningState


def _route_after_policy(state: ScreeningState) -> Literal["human_review", "audit_report"]:
    if state.get("policy_route") == "human_review":
        return "human_review"
    return "audit_report"


def build_screening_graph():
    builder = StateGraph(ScreeningState)
    builder.add_node("ingest_and_guardrail", ingest_and_guardrail)
    builder.add_node("external_kyc_check", external_kyc_check)
    builder.add_node("policy_evaluation", policy_evaluation)
    builder.add_node("human_review", human_review_node)
    builder.add_node("audit_report", generate_audit_report)

    builder.add_edge(START, "ingest_and_guardrail")
    builder.add_edge("ingest_and_guardrail", "external_kyc_check")
    builder.add_edge("external_kyc_check", "policy_evaluation")
    builder.add_conditional_edges(
        "policy_evaluation",
        _route_after_policy,
        {
            "human_review": "human_review",
            "audit_report": "audit_report",
        },
    )
    builder.add_edge("human_review", "audit_report")
    builder.add_edge("audit_report", END)

    checkpointer = MemorySaver()
    return builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["human_review"],
    )


screening_graph = build_screening_graph()


def submit_application(app_input: CreditApplicationInput, graph=screening_graph) -> dict:
    config = {"configurable": {"thread_id": app_input.application_id}}
    initial_state: ScreeningState = {
        **app_input.model_dump(),
        "step_log": [],
    }
    graph.invoke(initial_state, config=config)
    snapshot = graph.get_state(config)
    values = dict(snapshot.values)
    values["interrupted_for_human_review"] = "human_review" in (snapshot.next or ())
    return values


def get_application_state(application_id: str, graph=screening_graph) -> dict | None:
    config = {"configurable": {"thread_id": application_id}}
    snapshot = graph.get_state(config)
    if not snapshot or not snapshot.values:
        return None
    values = dict(snapshot.values)
    values["interrupted_for_human_review"] = "human_review" in (snapshot.next or ())
    return values


def resume_human_review(application_id: str, review: HumanReviewInput, graph=screening_graph) -> dict:
    config = {"configurable": {"thread_id": application_id}}
    snapshot = graph.get_state(config)
    if not snapshot or not snapshot.values:
        raise KeyError(f"Application '{application_id}' not found.")
    if "human_review" not in (snapshot.next or ()):
        raise ValueError(f"Application '{application_id}' is not paused for human review.")

    graph.update_state(
        config,
        {
            "human_reviewer": review.reviewer,
            "human_decision": review.decision,
            "human_notes": review.notes,
        },
    )
    graph.invoke(None, config=config)
    final_snapshot = graph.get_state(config)
    values = dict(final_snapshot.values)
    values["interrupted_for_human_review"] = "human_review" in (final_snapshot.next or ())
    return values
