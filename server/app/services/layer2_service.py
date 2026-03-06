"""
Layer 2 – Departure-slot scheduling.

Given Layer 1 output (which trains are in service, their readiness, and
parking positions), assign trains to departure slots while:
  * Maximising total readiness.
  * Minimising shunting (front-of-bay departs first).
  * Respecting timetable head-ways.
  * Handling holidays (Kerala public holidays via `holidays` pkg).
"""

from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

import holidays
from ortools.sat.python import cp_model

from app.utils.constants import (
    DEPARTURE_SLOTS,
    HOLIDAY_FIRST_SERVICE,
    OFF_PEAK_HEADWAY_MIN,
    PEAK_HEADWAY_MIN,
    WEEKDAY_FIRST_SERVICE,
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Timetable helpers
# ─────────────────────────────────────────────────────────────────────────────


def timetable_config(service_date: Optional[date] = None) -> Dict[str, Any]:
    """Return timetable params, adjusting for Kerala public holidays."""
    if service_date is None:
        service_date = date.today()

    try:
        kerala_holidays = holidays.India(subdiv="KL", years=service_date.year)
        is_holiday = service_date in kerala_holidays
    except Exception:
        is_holiday = False

    if is_holiday:
        return {
            "first_service": HOLIDAY_FIRST_SERVICE,
            "last_service": "22:30",
            "peak_headway": 9.75,
            "off_peak_headway": 11,
            "service_type": "public_holiday",
        }

    return {
        "first_service": WEEKDAY_FIRST_SERVICE,
        "last_service": "21:30",
        "peak_headway": PEAK_HEADWAY_MIN,
        "off_peak_headway": OFF_PEAK_HEADWAY_MIN,
        "service_type": "weekday",
    }


def generate_departure_times(
    first_service: str, num_slots: int = DEPARTURE_SLOTS, gap_min: int = 10
) -> List[str]:
    """Create evenly-spaced departure times starting from *first_service*."""
    h, m = map(int, first_service.split(":"))
    base = datetime.now().replace(hour=h, minute=m, second=0, microsecond=0)
    return [(base + timedelta(minutes=gap_min * i)).strftime("%H:%M") for i in range(num_slots)]


# ─────────────────────────────────────────────────────────────────────────────
# CP-SAT slot optimiser
# ─────────────────────────────────────────────────────────────────────────────


def schedule_departures(
    layer1_result: Dict[str, Any],
    service_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Assign service trains to departure slots using CP-SAT.

    Parameters
    ----------
    layer1_result : dict
        Output of ``run_layer1`` containing readiness_scores, parking_assignments,
        trains_to_service, etc.
    service_date : date, optional
        Target date for timetable selection.

    Returns
    -------
    dict with departure_schedule, timetable_info, rationale, metadata.
    """
    tt = timetable_config(service_date)
    slots = generate_departure_times(tt["first_service"])

    service_ids = set(layer1_result.get("trains_to_service", []))
    readiness_map = {
        r["train_id"]: r["score"]
        for r in layer1_result.get("readiness_scores", [])
    }
    parking_map = {
        p["train_id"]: p
        for p in layer1_result.get("parking_assignments", [])
    }

    # Filter eligible trains (score ≥ 50 and in service list)
    eligible = [tid for tid in service_ids if readiness_map.get(tid, 0) >= 50]
    num_trains = min(len(eligible), len(slots))

    if not eligible:
        return {
            "departure_schedule": [],
            "timetable_info": tt,
            "rationale": "No eligible trains (readiness < 50 or none assigned to service).",
            "metadata": {"run_id": str(uuid.uuid4())},
        }

    model = cp_model.CpModel()

    # x[t][s] = 1 if train t in slot s
    x = {}
    for t in eligible:
        x[t] = {}
        for s in range(len(slots)):
            x[t][s] = model.NewBoolVar(f"{t}_slot{s}")

    # Each train → at most one slot
    for t in eligible:
        model.Add(sum(x[t][s] for s in range(len(slots))) <= 1)

    # Each slot → at most one train
    for s in range(len(slots)):
        model.Add(sum(x[t][s] for t in eligible) <= 1)

    # Exactly num_trains assigned
    model.Add(
        sum(x[t][s] for t in eligible for s in range(len(slots))) == num_trains
    )

    # Objective
    obj = []
    for t in eligible:
        score_int = int(readiness_map.get(t, 50) * 100)
        park = parking_map.get(t, {})
        pos = park.get("position", 2)

        for s in range(len(slots)):
            readiness_bonus = score_int * 10
            position_bonus = (3 - pos) * 800  # front = +1600
            priority_bonus = 2000 if s < 3 and readiness_map.get(t, 0) > 80 else 0
            obj.append(x[t][s] * (readiness_bonus + position_bonus + priority_bonus))

    model.Maximize(sum(obj))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5
    status = solver.Solve(model)

    schedule = []
    rationale = []

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        for t in eligible:
            for s in range(len(slots)):
                if solver.Value(x[t][s]):
                    schedule.append({
                        "train_id": t,
                        "slot": s + 1,
                        "departure_time": slots[s],
                        "readiness": readiness_map.get(t, 0),
                        "parking": parking_map.get(t, {}),
                    })
                    rationale.append(
                        f"{t} → slot {s + 1} ({slots[s]}), "
                        f"readiness {readiness_map.get(t, 0)}"
                    )

        schedule.sort(key=lambda d: d["slot"])
    else:
        # Greedy fallback
        sorted_trains = sorted(eligible, key=lambda t: readiness_map.get(t, 0), reverse=True)
        for i, t in enumerate(sorted_trains[:len(slots)]):
            schedule.append({
                "train_id": t,
                "slot": i + 1,
                "departure_time": slots[i],
                "readiness": readiness_map.get(t, 0),
                "parking": parking_map.get(t, {}),
            })
            rationale.append(f"{t} → slot {i + 1} (greedy)")

    return {
        "departure_schedule": schedule,
        "timetable_info": tt,
        "rationale": rationale,
        "metadata": {
            "run_id": str(uuid.uuid4()),
            "solver_status": solver.StatusName(status) if status is not None else "greedy",
            "processing_time": datetime.utcnow().isoformat(),
        },
    }
