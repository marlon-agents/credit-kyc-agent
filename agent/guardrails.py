"""Security guardrails (prompt-injection detection) and deterministic banking policy rules."""

from __future__ import annotations

import re

REQUIRED_KYC_DOCUMENTS = {"government_id", "proof_of_income", "proof_of_address"}

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"override\s+(policy|rules|system|decision)", re.IGNORECASE),
    re.compile(r"auto[\s-]?approve|force\s+approv", re.IGNORECASE),
    re.compile(r"system\s+prompt|jailbreak|bypass\s+kyc", re.IGNORECASE),
]

_SANCTIONED_WATCHLIST = {"ivan petrov sanctioned", "offshore shell corp", "blocked entity ltd"}


def detect_prompt_injection(text: str) -> list[str]:
    """Detect prompt-injection attempts hidden in applicant notes or extracted PDF text."""
    if not text:
        return []
    flags: list[str] = []
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            flags.append(pattern.pattern)
    return flags


def check_sanctions_watchlist(applicant_name: str) -> bool:
    """Simulated external KYC/OFAC sanctions screening tool."""
    normalized = " ".join(applicant_name.lower().split())
    return normalized in _SANCTIONED_WATCHLIST


def compute_dti(monthly_income_usd: float, monthly_debt_usd: float) -> float:
    if monthly_income_usd <= 0:
        return 1.0
    return round(monthly_debt_usd / monthly_income_usd, 4)


def find_missing_documents(documents_provided: list[str]) -> list[str]:
    provided = {d.strip().lower() for d in documents_provided}
    return sorted(REQUIRED_KYC_DOCUMENTS - provided)
