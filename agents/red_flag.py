# agents/red_flag.py

from enum import Enum

class Severity(Enum):
    OK = "OK"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

# These are clinically-grounded thresholds.
# Each entry: "lab_name": (warning_threshold, critical_threshold, direction)
# direction = "high" means above threshold is bad, "low" means below is bad

LAB_THRESHOLDS = {
    "troponin":   (0.04,  0.10,  "high"),
    "wbc":        (4.0,   2.0,   "low"),
    "hemoglobin": (10.0,  7.0,   "low"),
    "potassium":  (5.5,   6.0,   "high"),
    "sodium":     (135.0, 125.0, "low"),
    "glucose":    (180.0, 400.0, "high"),
    "creatinine": (1.5,   3.0,   "high"),
}

def check_red_flags(lab_values: dict) -> dict:
    """
    Takes a dict of lab values.
    Returns severity, list of triggered flags, and original values.
    """
    flags = []
    highest_severity = Severity.OK

    for lab, value in lab_values.items():
        if lab not in LAB_THRESHOLDS:
            continue

        warning_thresh, critical_thresh, direction = LAB_THRESHOLDS[lab]

        if direction == "high":
            if value >= critical_thresh:
                severity = Severity.CRITICAL
            elif value >= warning_thresh:
                severity = Severity.WARNING
            else:
                continue
        else:  # direction == "low"
            if value <= critical_thresh:
                severity = Severity.CRITICAL
            elif value <= warning_thresh:
                severity = Severity.WARNING
            else:
                continue

        flags.append({
            "lab": lab,
            "value": value,
            "severity": severity.value,
            "threshold": critical_thresh if severity == Severity.CRITICAL else warning_thresh,
            "direction": direction
        })

        # Escalate overall severity if this flag is worse
        if severity == Severity.CRITICAL:
            highest_severity = Severity.CRITICAL
        elif severity == Severity.WARNING and highest_severity != Severity.CRITICAL:
            highest_severity = Severity.WARNING

    return {
        "severity": highest_severity.value,
        "flags": flags,
        "lab_values": lab_values
    }