# graph/pipeline.py

import json
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from typing import TypedDict
from langgraph.graph import StateGraph, END

from agents.red_flag import check_red_flags
from agents.drug_interaction import check_drug_interactions

# ── 1. Define shared state schema ──────────────────────────────────────────

class PatientState(TypedDict):
    patient: dict
    red_flag_result: dict
    drug_result: dict
    human_decision: dict
    final_summary: str
    pipeline_status: str

# ── 2. Define nodes ────────────────────────────────────────────────────────

def intake_node(state: PatientState) -> PatientState:
    """Loads and validates patient data."""
    print(f"\n{'='*50}")
    print(f"INTAKE: Processing patient {state['patient']['id']}")
    print(f"Patient: {state['patient']['name']}, Age: {state['patient']['age']}")
    print(f"Symptoms: {', '.join(state['patient']['symptoms'])}")
    print(f"Medications: {', '.join(state['patient']['medications'])}")
    return {"pipeline_status": "PROCESSING"}

def red_flag_node(state: PatientState) -> PatientState:
    """Runs the deterministic red flag rule engine."""
    print(f"\n{'='*50}")
    print("RED FLAG AGENT: Analysing lab values...")

    result = check_red_flags(state['patient']['lab_values'])

    print(f"Severity: {result['severity']}")
    if result['flags']:
        for flag in result['flags']:
            print(f"  ⚠ {flag['lab'].upper()}: {flag['value']} ({flag['severity']})")
    else:
        print("  ✓ No red flags detected")

    return {"red_flag_result": result}

def drug_interaction_node(state: PatientState) -> PatientState:
    """Checks drug interactions using local DB + OpenFDA + Gemini."""
    print(f"\n{'='*50}")
    print("DRUG INTERACTION AGENT: Checking medications...")

    result = check_drug_interactions(state['patient']['medications'])

    print(f"Status: {result['status']}")
    if result['interactions_found']:
        for interaction in result['interactions_found']:
            print(f"  ⚠ {interaction['drug_1']} + {interaction['drug_2']}: {interaction['severity']}")
            print(f"    {interaction['description']}")
    else:
        print("  ✓ No interactions found in checked pairs")

    if result.get('api_unavailable'):
        print("  ⚠ Some pairs could not be checked — verify manually")

    return {"drug_result": result}

def human_review_node(state: PatientState) -> PatientState:
    """
    Human-in-the-loop checkpoint.
    Doctor reviews agent findings before final output is generated.
    """
    print(f"\n{'='*50}")
    print("HUMAN REVIEW: Agent findings summary")
    print(f"\n  Red Flag Severity : {state['red_flag_result']['severity']}")
    print(f"  Drug Risk Status  : {state['drug_result']['status']}")

    if state['red_flag_result']['flags']:
        print(f"\n  Critical/Warning Labs:")
        for flag in state['red_flag_result']['flags']:
            print(f"    - {flag['lab']}: {flag['value']} [{flag['severity']}]")

    if state['drug_result']['interactions_found']:
        print(f"\n  Drug Interactions:")
        for i in state['drug_result']['interactions_found']:
            print(f"    - {i['drug_1']} + {i['drug_2']}: {i['severity']}")

    print(f"\n{'─'*50}")
    print("Doctor, please review the above findings.")
    print("Options: [a]pprove  [r]eject  [e]dit note")
    
    while True:
        choice = input("Your decision: ").strip().lower()
        if choice in ['a', 'approve']:
            note = input("Add a note (or press Enter to skip): ").strip()
            return {
                "human_decision": {
                    "decision": "APPROVED",
                    "note": note or "Approved without additional notes"
                },
                "pipeline_status": "APPROVED"
            }
        elif choice in ['r', 'reject']:
            reason = input("Reason for rejection: ").strip()
            return {
                "human_decision": {
                    "decision": "REJECTED",
                    "note": reason
                },
                "pipeline_status": "REJECTED"
            }
        elif choice in ['e', 'edit']:
            note = input("Enter your clinical note: ").strip()
            return {
                "human_decision": {
                    "decision": "APPROVED_WITH_EDITS",
                    "note": note
                },
                "pipeline_status": "APPROVED"
            }
        else:
            print("Invalid input. Please enter 'a', 'r', or 'e'.")

def output_node(state: PatientState) -> PatientState:
    """Generates final structured summary."""
    print(f"\n{'='*50}")
    print("ORCHESTRATOR: Generating final summary...")

    patient = state['patient']
    red = state['red_flag_result']
    drug = state['drug_result']
    decision = state['human_decision']

    summary = f"""
CLINICAL DECISION SUPPORT — FINAL SUMMARY
==========================================
Patient  : {patient['name']}, Age {patient['age']}
ID       : {patient['id']}
Status   : {state['pipeline_status']}

SUBJECTIVE
----------
Symptoms : {', '.join(patient['symptoms'])}
Meds     : {', '.join(patient['medications'])}

OBJECTIVE — LAB RED FLAGS
--------------------------
Severity : {red['severity']}
Flags    : {len(red['flags'])} finding(s)
{chr(10).join(f"  • {f['lab'].upper()}: {f['value']} [{f['severity']}]" for f in red['flags'])}

OBJECTIVE — DRUG INTERACTIONS
------------------------------
Risk     : {drug['status']}
Pairs    : {len(drug['pairs_checked'])} checked
{chr(10).join(f"  • {i['drug_1']} + {i['drug_2']}: {i['severity']} — {i['description']}" for i in drug['interactions_found'])}
{f"  ⚠ WARNING: Some pairs unavailable — manual verification required" if drug.get('api_unavailable') else ""}

ASSESSMENT & PLAN
-----------------
Doctor decision : {decision['decision']}
Clinical note   : {decision['note']}

DISCLAIMER: Not a medical device. For educational purposes only.
"""

    print(summary)
    return {"final_summary": summary}

# ── 3. Build the graph ─────────────────────────────────────────────────────

def build_pipeline():
    graph = StateGraph(PatientState)

    graph.add_node("intake", intake_node)
    graph.add_node("red_flag", red_flag_node)
    graph.add_node("drug_interaction", drug_interaction_node)
    graph.add_node("human_review", human_review_node)
    graph.add_node("output", output_node)

    graph.set_entry_point("intake")
    graph.add_edge("intake", "red_flag")
    graph.add_edge("red_flag", "drug_interaction")
    graph.add_edge("drug_interaction", "human_review")
    graph.add_edge("human_review", "output")
    graph.add_edge("output", END)

    return graph.compile()