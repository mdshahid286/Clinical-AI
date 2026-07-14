# agents/drug_interaction.py

import json
import os
from urllib import response
import requests
from itertools import combinations
from dotenv import load_dotenv
from google import genai
load_dotenv()

# Configure Gemini
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Load local interaction database
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'drug_interactions.json')

def load_local_db() -> list:
    with open(DB_PATH, 'r') as f:
        data = json.load(f)
    return data['interactions']

def check_local_db(drug_a: str, drug_b: str, db: list) -> dict | None:
    """
    Check if a drug pair exists in local database.
    Order doesn't matter — (warfarin, aspirin) == (aspirin, warfarin)
    """
    drug_a = drug_a.lower()
    drug_b = drug_b.lower()

    for entry in db:
        pair = {entry['drug_1'].lower(), entry['drug_2'].lower()}
        if pair == {drug_a, drug_b}:
            return {
                "drug_1": drug_a,
                "drug_2": drug_b,
                "severity": entry['severity'],
                "description": entry['description'],
                "source": entry['source'],
                "method": "local_database"
            }
    return None

def check_openfda(drug_name: str) -> str | None:
    """
    Fetch drug interaction text from OpenFDA label endpoint.
    Returns raw interaction text or None if unavailable.
    """
    try:
        url = f"https://api.fda.gov/drug/label.json?search=openfda.generic_name:{drug_name}&limit=1"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            results = r.json().get('results', [])
            if results:
                interactions = results[0].get('drug_interactions', [])
                if interactions:
                    return interactions[0]
    except Exception:
        pass
    return None

def parse_interaction_with_gemini(drug_a: str, drug_b: str, fda_text: str) -> dict | None:
    """
    Ask Gemini to extract specific interaction between drug_a and drug_b
    from raw FDA label text.
    """
    prompt = f"""
You are a clinical pharmacology assistant. 
From the following FDA drug label text, determine if there is a documented 
interaction between {drug_a} and {drug_b}.

FDA Label Text:
{fda_text[:2000]}

Respond in this exact JSON format with no extra text:
{{
  "interaction_found": true or false,
  "severity": "HIGH", "MODERATE", "LOW", or "UNKNOWN",
  "description": "one sentence description of the interaction or null"
}}
"""
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        text = response.text.strip()
        # Remove markdown code fences if present
        text = text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)
        if result.get("interaction_found"):
            return {
                "drug_1": drug_a,
                "drug_2": drug_b,
                "severity": result.get("severity", "UNKNOWN"),
                "description": result.get("description", ""),
                "source": "OpenFDA label + Gemini extraction",
                "method": "openfda_gemini"
            }
    except Exception as e:
        pass
    return None

def check_drug_interactions(medications: list) -> dict:
    """
    Main function. Takes a list of medication names.
    Returns structured interaction findings.
    """
    if len(medications) < 2:
        return {
            "status": "OK",
            "interactions_found": [],
            "message": "Less than 2 medications — no pairs to check."
        }

    db = load_local_db()
    interactions_found = []
    pairs_checked = []
    api_unavailable = False

    for drug_a, drug_b in combinations(medications, 2):
        pair_label = f"{drug_a} + {drug_b}"
        pairs_checked.append(pair_label)

        # Step 1: Check local DB first
        result = check_local_db(drug_a, drug_b, db)
        if result:
            interactions_found.append(result)
            continue

        # Step 2: Try OpenFDA + Gemini
        fda_text = check_openfda(drug_a)
        if fda_text:
            result = parse_interaction_with_gemini(drug_a, drug_b, fda_text)
            if result:
                interactions_found.append(result)
        else:
            api_unavailable = True

    status = "OK"
    if interactions_found:
        severities = [i['severity'] for i in interactions_found]
        if "HIGH" in severities:
            status = "HIGH_RISK"
        elif "MODERATE" in severities:
            status = "MODERATE_RISK"

    return {
        "status": status,
        "pairs_checked": pairs_checked,
        "interactions_found": interactions_found,
        "api_unavailable": api_unavailable,
        "message": "Drug interaction check unavailable for some pairs — verify manually." if api_unavailable else None
    }