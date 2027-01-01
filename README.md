# Credit & KYC Screening Agent (LangGraph + Human-in-the-Loop)

Production-grade multi-step **Credit & KYC Screening Agent** built with **LangGraph**, **Pydantic v2**, **FastAPI**, **deterministic banking policy rules**, **prompt-injection guardrails**, and **stateful Human-in-the-Loop (`interrupt_before`)** checkpoints.

## LangGraph Workflow

```text
START ──► ingest_and_guardrail (prompt-injection check)
              │
              ▼
          external_kyc_check (sanctions watchlist + DTI + KYC docs)
              │
              ▼
          policy_evaluation (deterministic banking rules)
              ├── approved / rejected ──────────────────► audit_report ──► END
              └── borderline / missing docs ──► [INTERRUPT: human_review] ──► audit_report ──► END
```

## Quick Start

```bash
# Docker
docker compose up --build

# Or locally
pip install -e ".[dev]"
uvicorn api.main:app --reload
```

Open `http://localhost:8000` for the interactive Human-in-the-Loop underwriter console or `http://localhost:8000/docs` for Swagger/OpenAPI.

## Tests & Synthetic Evals

```bash
pytest -q
python -m evals.run_evals
```

See [evals/eval_report.md](evals/eval_report.md) for the automated routing, prompt-injection defense, and HITL interrupt benchmark.
