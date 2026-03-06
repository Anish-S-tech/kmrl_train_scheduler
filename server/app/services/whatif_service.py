"""
What-If Analysis service – evaluate the impact of swapping a scheduled
train with a standby train before confirming the change.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.services.layer1_service import readiness_score

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Swap analysis
# ─────────────────────────────────────────────────────────────────────────────


def list_standby_trains(
    layer1_result: Dict[str, Any], all_trains: List[dict]
) -> List[dict]:
    """Return standby trains with their readiness info."""
    standby_ids = set(layer1_result.get("trains_to_standby", []))
    readiness_map = {
        r["train_id"]: r for r in layer1_result.get("readiness_scores", [])
    }
    out = []
    for tid in standby_ids:
        info = readiness_map.get(tid, {})
        out.append({
            "train_id": tid,
            "score": info.get("score", 0),
            "details": info.get("details", {}),
        })
    return sorted(out, key=lambda x: x["score"], reverse=True)


def generate_swap_scenarios(
    layer1_result: Dict[str, Any], max_scenarios: int = 20
) -> List[dict]:
    """Generate plausible swap pairs (service ↔ standby)."""
    service_ids = layer1_result.get("trains_to_service", [])
    standby_ids = layer1_result.get("trains_to_standby", [])
    readiness_map = {
        r["train_id"]: r.get("score", 0)
        for r in layer1_result.get("readiness_scores", [])
    }

    scenarios = []
    for svc_id in service_ids:
        for sb_id in standby_ids:
            scenarios.append({
                "scheduled_train": svc_id,
                "standby_train": sb_id,
                "scheduled_readiness": readiness_map.get(svc_id, 0),
                "standby_readiness": readiness_map.get(sb_id, 0),
                "readiness_delta": round(
                    readiness_map.get(sb_id, 0) - readiness_map.get(svc_id, 0), 2
                ),
            })

    # Sort by best improvement first, cap result
    scenarios.sort(key=lambda s: s["readiness_delta"], reverse=True)
    return scenarios[:max_scenarios]


def analyse_swap(
    scheduled_train: dict,
    standby_train: dict,
    layer1_result: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Deep-dive analysis of swapping *scheduled_train* with *standby_train*.

    Returns risk assessment, recommendation, and rationale.
    """
    sched_score, sched_details = readiness_score(scheduled_train)
    stand_score, stand_details = readiness_score(standby_train)
    delta = round(stand_score - sched_score, 2)

    # Risk factors
    risks = []

    # 1. Safety — expired certs on standby
    for dept, cert in standby_train.get("fitness_certificates", {}).items():
        if cert.get("status") == "expired":
            risks.append({
                "category": "safety",
                "severity": "critical",
                "detail": f"Standby train has expired {dept} certificate",
            })

    # 2. Maintenance — critical job cards on standby
    for jc in standby_train.get("job_cards", []):
        if jc.get("criticality") == "critical":
            risks.append({
                "category": "maintenance",
                "severity": "critical",
                "detail": f"Critical job card: {jc.get('description', '')}",
            })
        elif jc.get("criticality") == "high":
            risks.append({
                "category": "maintenance",
                "severity": "high",
                "detail": f"High-priority job card: {jc.get('description', '')}",
            })

    # 3. Mileage check on standby
    mileage = standby_train.get("current_mileage", {})
    thresholds = standby_train.get("maintenance_thresholds", {})
    for comp in ("bogie", "brake_pad", "hvac"):
        km = mileage.get(comp, 0)
        limit = thresholds.get(comp, 15000)
        if km >= limit * 0.95:
            risks.append({
                "category": "mileage",
                "severity": "high" if km >= limit else "medium",
                "detail": f"{comp} at {km:.0f}/{limit:.0f} km",
            })

    # 4. Shunting cost estimate (placeholder: +2 moves)
    shunting_extra = 2
    fuel_cost = shunting_extra * 2.5  # litres

    # Recommendation
    critical_risks = [r for r in risks if r["severity"] == "critical"]
    if critical_risks:
        recommendation = "REJECTED"
        reason = "Standby train has critical safety or maintenance issues."
    elif delta > 3:
        recommendation = "ACCEPTED"
        reason = f"Readiness improves by {delta} points with no critical risks."
    elif delta > -3:
        recommendation = "REVIEW_REQUIRED"
        reason = f"Marginal change ({delta:+.1f} pts). Manual review advised."
    else:
        recommendation = "REJECTED"
        reason = f"Readiness drops by {abs(delta):.1f} points."

    return {
        "scheduled_train": {
            "train_id": scheduled_train["train_id"],
            "readiness": sched_score,
            "details": sched_details,
        },
        "standby_train": {
            "train_id": standby_train["train_id"],
            "readiness": stand_score,
            "details": stand_details,
        },
        "readiness_delta": delta,
        "risks": risks,
        "shunting_extra_moves": shunting_extra,
        "estimated_fuel_litres": fuel_cost,
        "recommendation": recommendation,
        "reason": reason,
        "analysed_at": datetime.utcnow().isoformat(),
    }
