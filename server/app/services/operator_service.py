"""
Operator duty management service.

Manages train operators across two shifts, handles leave/reassignment,
and generates per-operator duty sheets.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from app.utils.constants import SHIFTS, SPARE_RATIO, STATIONS

logger = logging.getLogger(__name__)

FIRST_NAMES = [
    "Arun", "Deepa", "Suresh", "Lakshmi", "Rajesh", "Kavitha", "Mohan",
    "Priya", "Vijay", "Anitha", "Sajan", "Meera", "Biju", "Rekha", "Hari",
    "Sree", "Manoj", "Divya", "Vinod", "Jaya", "Sandeep", "Reshma",
    "Ajith", "Nisha", "Prasad", "Smitha", "Ravi", "Beena", "Sajith", "Remya",
]
LAST_NAMES = [
    "Kumar", "Nair", "Menon", "Pillai", "Varma", "Das", "Panicker",
    "Iyer", "Krishnan", "Babu", "Thomas", "George", "Joseph", "Mathew",
    "Kuriakose",
]


def generate_operators(count: int = 60) -> List[dict]:
    """Create synthetic operator records with shift assignments."""
    operators = []
    random.seed(42)

    shifts = list(SHIFTS.keys())
    per_shift = count // len(shifts)
    spare_per_shift = max(1, int(per_shift * SPARE_RATIO))

    idx = 1
    for shift in shifts:
        for i in range(per_shift):
            is_spare = i >= (per_shift - spare_per_shift)
            operators.append({
                "operator_id": f"OP{idx:03d}",
                "name": f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
                "shift": shift,
                "is_spare": is_spare,
                "is_on_leave": False,
                "assigned_train": None,
                "contact": f"+91-9{random.randint(100000000, 999999999)}",
                "licence_expiry": (
                    datetime.now() + timedelta(days=random.randint(60, 730))
                ).strftime("%Y-%m-%d"),
            })
            idx += 1

    return operators


def assign_duties(
    operators: List[dict],
    departure_schedule: List[dict],
    shift: str = "EARLY",
) -> List[dict]:
    """
    Assign operators to trains based on departure schedule.

    Each scheduled train gets one available (non-spare, non-leave) operator
    in the matching shift. If a regular operator is unavailable, a spare
    is assigned instead.
    """
    available = [
        op for op in operators
        if op["shift"] == shift and not op["is_on_leave"] and not op["is_spare"]
    ]
    spares = [
        op for op in operators
        if op["shift"] == shift and not op["is_on_leave"] and op["is_spare"]
    ]

    duties = []
    pool = list(available)  # copy

    for dep in departure_schedule:
        train_id = dep["train_id"]
        if pool:
            op = pool.pop(0)
        elif spares:
            op = spares.pop(0)
        else:
            logger.warning(f"No operator available for {train_id}")
            continue

        duties.append({
            "operator_id": op["operator_id"],
            "operator_name": op["name"],
            "shift": shift,
            "train_id": train_id,
            "departure_time": dep.get("departure_time", ""),
            "readiness": dep.get("readiness", 0),
            "trips": _generate_trips(dep.get("departure_time", "07:30")),
            "checklist": [
                "Brake test completed",
                "Doors and interlock check",
                "PA system verified",
                "Headlights and tail-lights",
                "CCTV cameras operational",
                "Emergency equipment present",
            ],
            "emergency_contacts": {
                "control_room": "+91-484-2217001",
                "maintenance": "+91-484-2217002",
                "medical": "108",
            },
        })

    return duties


def _generate_trips(first_departure: str, rotations: int = 4) -> List[dict]:
    """Generate trip schedule (forward + return) for each rotation."""
    h, m = map(int, first_departure.split(":"))
    base = datetime.now().replace(hour=h, minute=m, second=0)
    trip_duration = timedelta(minutes=45)  # ~45 min one way
    dwell = timedelta(minutes=5)

    trips = []
    current = base
    for r in range(rotations):
        trips.append({
            "rotation": r + 1,
            "direction": "UP",
            "from": STATIONS[0],
            "to": STATIONS[-1],
            "depart": current.strftime("%H:%M"),
            "arrive": (current + trip_duration).strftime("%H:%M"),
        })
        current += trip_duration + dwell
        trips.append({
            "rotation": r + 1,
            "direction": "DOWN",
            "from": STATIONS[-1],
            "to": STATIONS[0],
            "depart": current.strftime("%H:%M"),
            "arrive": (current + trip_duration).strftime("%H:%M"),
        })
        current += trip_duration + dwell

    return trips


def handle_leave(
    operators: List[dict], operator_id: str
) -> Dict[str, Any]:
    """
    Mark operator on leave and auto-reassign their train to a spare.
    Returns the reassignment info.
    """
    target = None
    for op in operators:
        if op["operator_id"] == operator_id:
            target = op
            break

    if not target:
        return {"error": f"Operator {operator_id} not found"}

    target["is_on_leave"] = True
    train_id = target.get("assigned_train")

    if not train_id:
        return {
            "message": f"{operator_id} marked on leave (no train assigned)",
            "reassigned_to": None,
        }

    # Find a spare in same shift
    spare = next(
        (
            op
            for op in operators
            if op["shift"] == target["shift"]
            and op["is_spare"]
            and not op["is_on_leave"]
            and not op.get("assigned_train")
        ),
        None,
    )

    if spare:
        spare["assigned_train"] = train_id
        target["assigned_train"] = None
        return {
            "message": f"{operator_id} on leave. {train_id} reassigned.",
            "reassigned_to": spare["operator_id"],
            "spare_name": spare["name"],
        }

    return {
        "message": f"{operator_id} on leave. No spare available for {train_id}!",
        "reassigned_to": None,
    }
