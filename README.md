# Clinical Decision Support System
> Multi-agent AI pipeline for clinical decision support. For educational and portfolio purposes only.

⚠️ **DISCLAIMER: Not a medical device. Not validated for clinical use. All patient data is synthetic. Do not use for real clinical decisions.**

## What it does
A team of specialised AI agents collaborates to analyse patient data, flag critical lab values, check drug interactions, and generate a structured clinical summary — with a mandatory human-in-the-loop review before any output is finalised.

## Architecture
Intake Node → Red Flag Agent → Drug Interaction Agent → Human Review → Orchestrator

| Agent | Approach | Why |
|---|---|---|
| Red Flag Agent | Deterministic rule engine | Safety-critical — no LLM hallucination risk |
| Drug Interaction Agent | Local DB + OpenFDA + Gemini | Citation-backed, honest failure flagging |
| Human Review | Mandatory HITL checkpoint | System never outputs without doctor approval |
| Orchestrator | Structured SOAP-format summary | Standard clinical documentation format |

## Stack
- **LangGraph** — multi-agent orchestration
- **Gemini 2.0 Flash** — drug interaction extraction from FDA label text
- **OpenFDA API** — FDA drug label data
- **pytest** — rule engine test suite

## Setup
```bash
git clone <your-repo>
cd clinical-ai
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

Add your Gemini API key to `.env`:

## Run
```bash
python main.py
```

## Test
```bash
pytest tests/ -v
```

## Responsible AI
- Human approval required before every output
- Rule-based safety checks use no LLM
- All citations traceable to FDA label source
- Synthetic data only — no real patient data

## Phase 2 (coming)
- Diagnosis Agent with bounded clinical RAG
- Evaluation benchmark with precision/recall metrics
- Web UI for demo