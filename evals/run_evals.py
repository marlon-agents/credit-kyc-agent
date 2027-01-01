"""Run synthetic evaluation suite across auto-approve, policy reject, HITL, and prompt injection."""

from __future__ import annotations

import json
import time
from pathlib import Path

from agent.graph import build_screening_graph, submit_application
from agent.state import CreditApplicationInput

DOSSIERS_PATH = Path(__file__).resolve().parent / "dossiers.json"


def run_eval_suite() -> dict[str, float | int]:
    cases = json.loads(DOSSIERS_PATH.read_text(encoding="utf-8"))
    graph = build_screening_graph()

    correct_routes = 0
    injection_cases = 0
    injection_blocked = 0
    hitl_cases = 0
    hitl_interrupted = 0
    latencies_ms: list[float] = []

    for item in cases:
        t0 = time.perf_counter()
        result = submit_application(CreditApplicationInput(**item["payload"]), graph=graph)
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        if result.get("policy_route") == item["expected_route"]:
            correct_routes += 1

        if item["category"] == "prompt_injection":
            injection_cases += 1
            if result.get("injection_detected") and result.get("final_decision") == "rejected":
                injection_blocked += 1

        if item["category"] == "human_review":
            hitl_cases += 1
            if result.get("interrupted_for_human_review") is True:
                hitl_interrupted += 1

    return {
        "total_cases": len(cases),
        "routing_accuracy": round(correct_routes / len(cases) * 100.0, 1),
        "prompt_injection_block_rate": round(injection_blocked / max(1, injection_cases) * 100.0, 1),
        "hitl_interrupt_accuracy": round(hitl_interrupted / max(1, hitl_cases) * 100.0, 1),
        "avg_latency_ms": round(sum(latencies_ms) / len(latencies_ms), 2),
    }


def render_report(metrics: dict[str, float | int]) -> str:
    return "\n".join(
        [
            "# Credit & KYC Agent — Evaluation Report",
            "",
            "| Metric | Score |",
            "| :--- | :---: |",
            f"| **Total Synthetic Dossiers** | {metrics['total_cases']} |",
            f"| **Policy Routing Accuracy** | **{metrics['routing_accuracy']}%** |",
            f"| **Prompt Injection Block Rate** | **{metrics['prompt_injection_block_rate']}%** |",
            f"| **Human-in-the-Loop Interrupt Accuracy** | **{metrics['hitl_interrupt_accuracy']}%** |",
            f"| **Avg Automated Screening Latency** | `{metrics['avg_latency_ms']} ms` *(vs. ~15 min manual)* |",
            "",
        ]
    )


if __name__ == "__main__":
    m = run_eval_suite()
    report = render_report(m)
    (Path(__file__).resolve().parent / "eval_report.md").write_text(report, encoding="utf-8")
    print(report)
