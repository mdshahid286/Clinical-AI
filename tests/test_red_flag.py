# tests/test_red_flag.py

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.red_flag import check_red_flags

def test_critical_troponin():
    result = check_red_flags({"troponin": 0.12})
    assert result["severity"] == "CRITICAL"
    assert len(result["flags"]) == 1
    assert result["flags"][0]["lab"] == "troponin"

def test_warning_troponin():
    result = check_red_flags({"troponin": 0.05})
    assert result["severity"] == "WARNING"

def test_low_wbc_critical():
    result = check_red_flags({"wbc": 1.5})
    assert result["severity"] == "CRITICAL"

def test_all_normal():
    result = check_red_flags({"troponin": 0.01, "wbc": 6.0, "hemoglobin": 13.0})
    assert result["severity"] == "OK"
    assert result["flags"] == []

def test_unknown_lab_ignored():
    result = check_red_flags({"alt_enzymes": 999})
    assert result["severity"] == "OK"
    assert result["flags"] == []

def test_critical_wins_over_warning():
    result = check_red_flags({"troponin": 0.05, "wbc": 1.5})
    assert result["severity"] == "CRITICAL"