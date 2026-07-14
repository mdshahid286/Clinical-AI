# main.py

import json
import os
from pipeline.pipeline import build_pipeline

def load_patient(filename: str) -> dict:
    path = os.path.join('data', 'synthetic', filename)
    with open(path, 'r') as f:
        return json.load(f)

def run(patient_file: str):
    print(f"\nLoading patient: {patient_file}")
    patient = load_patient(patient_file)

    pipeline = build_pipeline()

    initial_state = {
        "patient": patient,
        "red_flag_result": {},
        "drug_result": {},
        "human_decision": {},
        "final_summary": "",
        "pipeline_status": "PENDING"
    }

    pipeline.invoke(initial_state)

if __name__ == "__main__":
    run("patient_003.json")