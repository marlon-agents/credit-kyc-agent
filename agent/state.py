"""Typed state and Pydantic schemas for the Credit & KYC LangGraph workflow."""

from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class CreditApplicationInput(BaseModel):
    application_id: str = Field(min_length=2, max_length=64)
    applicant_name: str = Field(min_length=2, max_length=120)
    monthly_income_usd: float = Field(ge=0)
    monthly_debt_usd: float = Field(ge=0)
    requested_loan_usd: float = Field(gt=0)
    credit_score: int = Field(ge=300, le=850)
    documents_provided: list[str] = Field(default_factory=list)
    applicant_notes: str = ""


class HumanReviewInput(BaseModel):
    reviewer: str = Field(min_length=2, max_length=80)
    decision: Literal["approved", "rejected"]
    notes: str = ""


class ScreeningState(TypedDict, total=False):
    application_id: str
    applicant_name: str
    monthly_income_usd: float
    monthly_debt_usd: float
    requested_loan_usd: float
    credit_score: int
    documents_provided: list[str]
    applicant_notes: str

    # Computed & audit fields
    injection_detected: bool
    injection_flags: list[str]
    dti_ratio: float
    missing_documents: list[str]
    sanctions_hit: bool
    policy_route: Literal["approved", "rejected", "human_review"]
    policy_reasons: list[str]
    human_reviewer: str | None
    human_decision: Literal["approved", "rejected"] | None
    human_notes: str | None
    final_decision: Literal["approved", "rejected", "pending_human_review"]
    audit_summary: str
    step_log: list[str]
