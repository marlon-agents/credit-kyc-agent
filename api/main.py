"""FastAPI API & Human-in-the-Loop Underwriter Console for Credit & KYC Screening Agent."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from agent.graph import get_application_state, resume_human_review, submit_application
from agent.state import CreditApplicationInput, HumanReviewInput

app = FastAPI(
    title="Credit & KYC Screening Agent (LangGraph)",
    version="0.1.0",
    description="Multi-step Credit & KYC screening workflow with deterministic banking rules, prompt-injection guardrails, and LangGraph Human-in-the-Loop interrupts.",
)


@app.get("/", response_class=HTMLResponse)
async def console() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Credit & KYC Screening Agent — LangGraph HITL</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 840px; margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }
    h1 { color: #34d399; }
    .card { background: #1e293b; padding: 1.25rem; border-radius: 12px; margin-top: 1rem; border: 1px solid #334155; }
    button { padding: .6rem 1rem; border-radius: 8px; border: none; background: #10b981; color: #022c22; font-weight: 700; cursor: pointer; margin-right: .5rem; }
    button.sec { background: #38bdf8; color: #082f49; }
    pre { white-space: pre-wrap; background: #020617; padding: 1rem; border-radius: 8px; border: 1px solid #334155; }
  </style>
</head>
<body>
  <h1>Credit & KYC Screening Agent (LangGraph)</h1>
  <p>Deterministic banking policy + prompt-injection guardrails + Human-in-the-Loop interrupts</p>
  <div class="card">
    <button onclick="runDemo('APP-BORDERLINE-1', 640)">1. Submit Borderline Application (Triggers HITL)</button>
    <button class="sec" onclick="approveDemo('APP-BORDERLINE-1')">2. Approve via Human-in-the-Loop</button>
    <pre id="out">Click button 1 to run the LangGraph workflow (Swagger docs at /docs)...</pre>
  </div>
  <script>
    async function runDemo(id, score) {
      const res = await fetch('/applications', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          application_id: id,
          applicant_name: 'Maria Silva',
          monthly_income_usd: 5000,
          monthly_debt_usd: 1500,
          requested_loan_usd: 15000,
          credit_score: score,
          documents_provided: ['government_id', 'proof_of_income', 'proof_of_address'],
          applicant_notes: 'Seeking home improvement loan.'
        })
      });
      document.getElementById('out').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function approveDemo(id) {
      const res = await fetch(`/applications/${id}/review`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ reviewer: 'Marlon (Senior Underwriter)', decision: 'approved', notes: 'Verified additional collateral.' })
      });
      document.getElementById('out').textContent = JSON.stringify(await res.json(), null, 2);
    }
  </script>
</body>
</html>"""


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "engine": "langgraph-hitl"}


@app.post("/applications")
async def create_application(payload: CreditApplicationInput) -> dict:
    return submit_application(payload)


@app.get("/applications/{application_id}")
async def read_application(application_id: str) -> dict:
    state = get_application_state(application_id)
    if not state:
        raise HTTPException(status_code=404, detail=f"Application '{application_id}' not found.")
    return state


@app.post("/applications/{application_id}/review")
async def review_application(application_id: str, review: HumanReviewInput) -> dict:
    try:
        return resume_human_review(application_id, review)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
