"""
Layer 1 – Overnight depot optimisation.

Responsibilities
────────────────
1.  Calculate a 0-100 readiness score for every train.
2.  Decide which trains go to service / standby / IBL.
3.  Generate a cleaning schedule.
4.  Assign parking positions and minimise shunting moves.

Uses Google OR-Tools CP-SAT solver with a greedy fallback.
"""

from __future__ import annotations

import logging
import math
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Tuple

from ortools.sat.python import cp_model

from app.utils.constants import (
    DEFAULT_IBL_BAYS,
    DEFAULT_SERVICE_TRAINS,
    DEFAULT_STANDBY_TRAINS,
    READINESS_WEIGHTS,
)
from app.utils.depot_graph import DepotGraph

logger = logging.getLogger(__name__)
W = READINESS_WEIGHTS


# ─────────────────────────────────────────────────────────────────────────────
# Readiness score
# ─────────────────────────────────────────────────────────────────────────────


def _fitness_score(train: dict) -> Tuple[float, str]:
    """30 % weight – any expired certificate → 0."""
    certs = train.get("fitness_certificates", {})
    expired = []
    for dept, cert in certs.items():
        status = cert.get("status", "valid")
        if status == "expired":
            expired.append(dept)
    if expired:
        return 0.0, f"Expired: {', '.join(expired)}"
    return 100.0, "All certificates valid"


def _job_card_score(train: dict) -> Tuple[float, str]:
    """30 % weight – penalise open job cards by criticality."""
    score = 100.0
    cards = train.get("job_cards", [])
    if not cards:
        return 100.0, "No open job cards"

    crit_map = {"critical": 0.0, "high": 0.5, "medium": 0.75, "low": 0.9}
    notes = []
    for jc in cards:
        crit = jc.get("criticality", "low")
        factor = crit_map.get(crit, 0.9)
        score *= factor
        notes.append(f"{crit}: {jc.get('description', '?')}")
    return round(score, 2), "; ".join(notes)


def _mileage_score(train: dict) -> Tuple[float, str]:
    """20 % weight – how close each component is to its threshold."""
    mileage = train.get("current_mileage", {})
    thresholds = train.get("maintenance_thresholds", {})
    if not mileage or not thresholds:
        return 100.0, "No mileage data"

    scores = []
    details = []
    for component in ("bogie", "brake_pad", "hvac"):
        km = mileage.get(component, 0)
        limit = thresholds.get(component, 15000)
        ratio = km / limit if limit else 1.0
        comp_score = max(0, (1 - ratio)) * 100
        scores.append(comp_score)
        details.append(f"{component}: {km:.0f}/{limit:.0f} km")

    avg = sum(scores) / len(scores) if scores else 100
    return round(avg, 2), "; ".join(details)


def _branding_score(train: dict) -> Tuple[float, str]:
    """10 % weight – urgency of branding contract deadlines."""
    contracts = train.get("branding_contracts", [])
    if not contracts:
        return 100.0, "No branding contracts"

    today = datetime.now().date()
    worst = 100.0
    notes = []
    for c in contracts:
        deadline_str = c.get("deadline", "")
        if isinstance(deadline_str, str):
            try:
                deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()
            except ValueError:
                continue
        else:
            deadline = deadline_str
        days_left = (deadline - today).days
        remaining = c.get("total_exposure_hours", 1) - c.get("completed_hours", 0)
        urgency = max(0, 100 - (remaining / max(days_left, 1)) * 10) if days_left > 0 else 0
        worst = min(worst, urgency)
        notes.append(f"{c.get('brand', '?')}: {days_left}d left")

    return round(worst, 2), "; ".join(notes)


def _cleaning_score(train: dict) -> Tuple[float, str]:
    """10 % weight – days since last deep cleaning."""
    last_str = train.get("last_deep_cleaning", "")
    if not last_str:
        return 50.0, "No cleaning date recorded"

    if isinstance(last_str, str):
        try:
            last = datetime.strptime(last_str, "%Y-%m-%d").date()
        except ValueError:
            return 50.0, "Invalid date"
    else:
        last = last_str

    days = (datetime.now().date() - last).days
    score = max(0, 100 - days * 15)  # drops 15 pts per day overdue
    return round(score, 2), f"{days} days since last deep clean"


def readiness_score(train: dict) -> Tuple[float, Dict[str, Any]]:
    """Compute weighted readiness score (0-100) for a train."""
    components = {
        "fitness_certificates": _fitness_score(train),
        "job_cards": _job_card_score(train),
        "mileage": _mileage_score(train),
        "branding": _branding_score(train),
        "cleaning": _cleaning_score(train),
    }
    total = 0.0
    details = {}
    for key, (score, note) in components.items():
        total += score * W[key]
        details[key] = {"score": score, "note": note}

    return round(total, 2), details


# ─────────────────────────────────────────────────────────────────────────────
# Constraint-programming optimiser
# ─────────────────────────────────────────────────────────────────────────────


def _must_go_ibl(train: dict) -> bool:
    """A train MUST go to IBL if it has expired certs, critical job cards,
    or mileage exceeding any threshold."""
    # Expired certificates
    for cert in train.get("fitness_certificates", {}).values():
        if cert.get("status") == "expired":
            return True
    # Critical job card
    for jc in train.get("job_cards", []):
        if jc.get("criticality") == "critical":
            return True
    # Mileage overdue
    mileage = train.get("current_mileage", {})
    thresholds = train.get("maintenance_thresholds", {})
    for comp in ("bogie", "brake_pad", "hvac"):
        if mileage.get(comp, 0) >= thresholds.get(comp, 15000):
            return True
    return False


def optimise_assignments(
    trains: List[dict],
    required_service: int = DEFAULT_SERVICE_TRAINS,
    required_standby: int = DEFAULT_STANDBY_TRAINS,
    ibl_capacity: int = DEFAULT_IBL_BAYS,
) -> Dict[str, Any]:
    """
    Assign each train to exactly one of: service / standby / IBL.

    Returns dict with keys:
        trains_to_service, trains_to_standby, trains_to_ibl,
        readiness_scores, explanation
    """
    # Pre-compute readiness
    scores = {}
    details = {}
    for t in trains:
        tid = t["train_id"]
        s, d = readiness_score(t)
        scores[tid] = s
        details[tid] = d

    # Forced IBL list
    forced_ibl = [t["train_id"] for t in trains if _must_go_ibl(t)]

    model = cp_model.CpModel()

    # Decision variables: x[tid][role] ∈ {0,1}
    roles = ("service", "standby", "ibl")
    x = {}
    for t in trains:
        tid = t["train_id"]
        x[tid] = {r: model.NewBoolVar(f"{tid}_{r}") for r in roles}

    # Each train → exactly one role
    for tid in x:
        model.Add(sum(x[tid][r] for r in roles) == 1)

    # Forced IBL
    for tid in forced_ibl:
        model.Add(x[tid]["ibl"] == 1)

    # Cardinality
    model.Add(sum(x[tid]["service"] for tid in x) == min(required_service, len(trains) - len(forced_ibl)))
    model.Add(sum(x[tid]["standby"] for tid in x) == min(required_standby, len(trains) - len(forced_ibl) - required_service))

    # IBL capacity
    model.Add(sum(x[tid]["ibl"] for tid in x) <= ibl_capacity)

    # Objective: maximise total readiness of service trains
    obj_terms = []
    for tid in x:
        int_score = int(scores[tid] * 100)
        obj_terms.append(x[tid]["service"] * int_score)
        obj_terms.append(x[tid]["standby"] * int(int_score * 0.5))
    model.Maximize(sum(obj_terms))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    status = solver.Solve(model)

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        result = {"service": [], "standby": [], "ibl": []}
        for tid in x:
            for r in roles:
                if solver.Value(x[tid][r]):
                    result[r].append(tid)
        return _build_result(result, scores, details, trains)

    # Fallback – greedy
    logger.warning("CP-SAT did not find a solution; using greedy fallback.")
    return _greedy_assignment(trains, scores, details, forced_ibl,
                              required_service, required_standby)


def _greedy_assignment(trains, scores, details, forced_ibl,
                       required_service, required_standby):
    ibl = set(forced_ibl)
    eligible = [t["train_id"] for t in trains if t["train_id"] not in ibl]
    eligible.sort(key=lambda tid: scores[tid], reverse=True)

    service = eligible[:required_service]
    standby = eligible[required_service:required_service + required_standby]
    remaining_ibl = eligible[required_service + required_standby:]

    result = {
        "service": service,
        "standby": standby,
        "ibl": list(ibl) + remaining_ibl,
    }
    return _build_result(result, scores, details, trains)


def _build_result(assignment, scores, details, trains):
    readiness_list = []
    for t in trains:
        tid = t["train_id"]
        role = "ibl"
        for r in ("service", "standby", "ibl"):
            if tid in assignment[r]:
                role = r
                break
        readiness_list.append({
            "train_id": tid,
            "score": scores[tid],
            "assigned_role": role,
            "details": details[tid],
        })

    readiness_list.sort(key=lambda x: x["score"], reverse=True)

    return {
        "trains_to_service": assignment["service"],
        "trains_to_standby": assignment["standby"],
        "trains_to_ibl": assignment["ibl"],
        "readiness_scores": readiness_list,
        "explanation": (
            f"Assigned {len(assignment['service'])} to service, "
            f"{len(assignment['standby'])} to standby, "
            f"{len(assignment['ibl'])} to IBL."
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Cleaning schedule
# ─────────────────────────────────────────────────────────────────────────────


def generate_cleaning_schedule(
    trains: List[dict],
    crew_count: int = 3,
) -> List[dict]:
    """
    Create a multi-crew parallel cleaning schedule.
    Priority: trains with oldest last_deep_cleaning first.
    """
    today = datetime.now().date()
    candidates = []
    for t in trains:
        last_str = t.get("last_deep_cleaning", "")
        if isinstance(last_str, str):
            try:
                last = datetime.strptime(last_str, "%Y-%m-%d").date()
            except ValueError:
                last = today - timedelta(days=30)
        else:
            last = last_str
        days_since = (today - last).days
        candidates.append({
            "train_id": t["train_id"],
            "days_since_cleaning": days_since,
            "duration_hours": t.get("cleaning_duration", 3),
        })

    candidates.sort(key=lambda c: c["days_since_cleaning"], reverse=True)

    # Assign in round-robin across crews
    schedule = []
    crew_end_time = [datetime.now().replace(hour=22, minute=0)] * crew_count
    base_time = datetime.now().replace(hour=22, minute=0)

    for i, cand in enumerate(candidates):
        crew = i % crew_count
        start = crew_end_time[crew]
        end = start + timedelta(hours=cand["duration_hours"])
        schedule.append({
            "train_id": cand["train_id"],
            "crew": crew + 1,
            "start": start.strftime("%H:%M"),
            "end": end.strftime("%H:%M"),
            "days_since_cleaning": cand["days_since_cleaning"],
        })
        crew_end_time[crew] = end

    return schedule


# ─────────────────────────────────────────────────────────────────────────────
# Parking assignment (shunting minimisation)
# ─────────────────────────────────────────────────────────────────────────────


def assign_parking(
    trains: List[dict],
    assignment: Dict[str, List[str]],
    depot_layout: dict,
) -> Tuple[List[dict], int]:
    """
    Assign trains to parking tracks minimising total shunting moves.
    Service trains go nearest exits; IBL trains go to IBL bays.
    Returns (parking_list, total_shunting_moves).
    """
    connections = depot_layout.get("connections", {})
    graph = DepotGraph(connections)
    exit_points = depot_layout.get("exit_points", ["EXIT01", "EXIT02"])

    tracks = depot_layout.get("parking_tracks", [])
    ibl_bays = depot_layout.get("ibl_bays", [])
    if isinstance(ibl_bays[0], dict):
        ibl_bays = [b["id"] for b in ibl_bays]

    # Build capacity map
    capacity = {}
    for trk in tracks:
        tid = trk["id"] if isinstance(trk, dict) else trk
        capacity[tid] = trk.get("capacity", 2) if isinstance(trk, dict) else 2
    for bay in ibl_bays:
        capacity[bay] = 1

    # Distance from each track to nearest exit
    exit_dist = {}
    for loc in list(capacity.keys()):
        dists = [graph.shortest_path(loc, ep)[0] for ep in exit_points]
        exit_dist[loc] = min(dists) if dists else 999

    # Sort tracks by exit proximity
    sorted_tracks = sorted(
        [t for t in capacity if t.startswith("PT")],
        key=lambda t: exit_dist.get(t, 999),
    )

    occupied = defaultdict(int)
    assignments = []
    shunting_moves = 0

    # Service trains → closest to exit
    for tid in assignment.get("service", []):
        train = next((t for t in trains if t["train_id"] == tid), None)
        if not train:
            continue
        for track in sorted_tracks:
            if occupied[track] < capacity.get(track, 2):
                occupied[track] += 1
                pos = occupied[track]
                cur = train.get("current_position", "")
                if cur and cur.split("-")[0] != track:
                    shunting_moves += 1
                assignments.append({
                    "train_id": tid,
                    "track_id": track,
                    "position": pos,
                    "type": "service",
                })
                break

    # Standby trains → next closest
    for tid in assignment.get("standby", []):
        train = next((t for t in trains if t["train_id"] == tid), None)
        if not train:
            continue
        for track in sorted_tracks:
            if occupied[track] < capacity.get(track, 2):
                occupied[track] += 1
                pos = occupied[track]
                cur = train.get("current_position", "")
                if cur and cur.split("-")[0] != track:
                    shunting_moves += 1
                assignments.append({
                    "train_id": tid,
                    "track_id": track,
                    "position": pos,
                    "type": "standby",
                })
                break

    # IBL trains → IBL bays
    for idx, tid in enumerate(assignment.get("ibl", [])):
        bay = ibl_bays[idx % len(ibl_bays)] if ibl_bays else "IBL01"
        shunting_moves += 1
        assignments.append({
            "train_id": tid,
            "track_id": bay,
            "position": 1,
            "type": "ibl",
        })

    return assignments, shunting_moves


# ─────────────────────────────────────────────────────────────────────────────
# Public entry point
# ─────────────────────────────────────────────────────────────────────────────


def run_layer1(
    trains: List[dict],
    depot_layout: dict,
    crew_count: int = 3,
) -> Dict[str, Any]:
    """Run end-to-end Layer 1 optimisation and return full result dict."""
    assignment = optimise_assignments(trains)
    cleaning = generate_cleaning_schedule(trains, crew_count)
    parking, shunting = assign_parking(trains, assignment, depot_layout)

    result = {
        **assignment,
        "cleaning_assignments": cleaning,
        "parking_assignments": parking,
        "total_shunting_moves": shunting,
        "metadata": {
            "run_id": str(uuid.uuid4()),
            "processing_time": datetime.utcnow().isoformat(),
            "solver": "CP-SAT (or-tools)",
        },
    }
    return result
