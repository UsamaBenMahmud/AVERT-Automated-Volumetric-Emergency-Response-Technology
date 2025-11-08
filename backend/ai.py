from typing import List, Optional, Tuple
from models import AlertSeverity

# Simple heuristic AI for demo purposes (no external dependencies)
# Factors considered:
# - number of water sources within 1km
# - closest water source distance
# - time of day (peak hours higher risk due to congestion)
# - reported severity

def _risk_level(score: float) -> str:
    if score >= 0.8:
        return "critical"
    if score >= 0.6:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def compute_risk_and_recommendation(
    *,
    hour_24: int,
    num_water_sources: int,
    nearest_water_km: Optional[float],
    reported_severity: AlertSeverity,
) -> Tuple[float, str, AlertSeverity, str]:
    """Return (risk_score, risk_level, recommended_severity, rationale)."""
    # Base from reported severity
    base = {
        AlertSeverity.LOW: 0.25,
        AlertSeverity.MEDIUM: 0.5,
        AlertSeverity.HIGH: 0.7,
        AlertSeverity.CRITICAL: 0.9,
    }[reported_severity]

    score = base
    reasons = []

    # Water availability factor (more sources → lower risk)
    if num_water_sources == 0:
        score += 0.15
        reasons.append("No known water sources within 1km")
    elif num_water_sources <= 2:
        score += 0.08
        reasons.append("Limited water sources nearby")
    else:
        score -= 0.05
        reasons.append("Multiple water sources nearby")

    # Nearest distance factor
    if nearest_water_km is not None:
        if nearest_water_km > 0.8:
            score += 0.1
            reasons.append("Nearest water source is far (>0.8km)")
        elif nearest_water_km > 0.4:
            score += 0.05
            reasons.append("Nearest water source is moderate distance")
        else:
            score -= 0.05
            reasons.append("Nearest water source is close")

    # Traffic/operations factor by hour (peak hours 7-10, 16-20)
    if 7 <= hour_24 <= 10 or 16 <= hour_24 <= 20:
        score += 0.05
        reasons.append("Peak hour – potential response delays")
    else:
        score -= 0.02
        reasons.append("Off-peak – faster response likely")

    # Clamp
    score = max(0.0, min(1.0, score))

    level = _risk_level(score)

    # Recommend severity (nudge up if high risk)
    recommended = reported_severity
    if score >= 0.8:
        recommended = AlertSeverity.CRITICAL
    elif score >= 0.6 and reported_severity in (AlertSeverity.LOW, AlertSeverity.MEDIUM):
        recommended = AlertSeverity.HIGH
    elif score < 0.4 and reported_severity in (AlertSeverity.HIGH, AlertSeverity.CRITICAL):
        recommended = AlertSeverity.MEDIUM

    rationale = "; ".join(reasons)
    return score, level, recommended, rationale
