"""
Synthetic data seeder for the Kochi Metro Depot system.

Generates a realistic fleet of 25 trains with fitness certificates,
job cards, branding contracts, mileage, cleaning records, and depot layout.
"""

import random
from datetime import datetime, timedelta
from typing import Any, Dict, List

from app.utils.constants import DEFAULT_THRESHOLDS


random.seed(42)

TRAIN_IDS = [f"TM{i:03d}" for i in range(1, 26)]

BRANDS = [
    "Federal Bank", "Malabar Gold", "Kalyan Silks", "BevQ",
    "Lulu Mall", "Deepa Silks", "South Indian Bank",
]

JOB_DESCRIPTIONS = {
    "critical": [
        "Brake system overhaul",
        "Bogie fracture inspection",
        "Emergency brake actuator failure",
        "Main traction motor fault",
    ],
    "high": [
        "Door mechanism recalibration",
        "HVAC compressor service",
        "Pantograph carbon strip replacement",
        "Signalling relay replacement",
    ],
    "medium": [
        "Seat cushion replacement",
        "Floor tile repair",
        "Interior panel refit",
        "Handrail tightening",
    ],
    "low": [
        "Interior spot cleaning",
        "Exterior body wash",
        "Lubrication schedule",
        "Dashboard polishing",
    ],
}


def _random_date_str(start_days_ago: int, end_days_ago: int) -> str:
    delta = random.randint(end_days_ago, start_days_ago)
    return (datetime.now() - timedelta(days=delta)).strftime("%Y-%m-%d")


def _future_date_str(min_days: int, max_days: int) -> str:
    delta = random.randint(min_days, max_days)
    return (datetime.now() + timedelta(days=delta)).strftime("%Y-%m-%d")


def generate_train(train_id: str) -> Dict[str, Any]:
    """Generate one synthetic train document."""
    # Fitness certificates
    certs = {}
    for dept in ("rolling_stock", "signalling", "telecom"):
        expired = random.random() < 0.10
        certs[dept] = {
            "department": dept,
            "issue_date": _random_date_str(500, 100),
            "expiry_date": (
                _random_date_str(30, 1) if expired else _future_date_str(30, 365)
            ),
            "status": "expired" if expired else "valid",
        }

    # Job cards
    num_jobs = random.choices([0, 1, 2, 3], weights=[0.3, 0.4, 0.2, 0.1])[0]
    job_cards = []
    for _ in range(num_jobs):
        crit = random.choices(
            ["critical", "high", "medium", "low"],
            weights=[0.08, 0.18, 0.34, 0.40],
        )[0]
        job_cards.append({
            "job_id": f"JC{random.randint(1000, 9999)}",
            "description": random.choice(JOB_DESCRIPTIONS[crit]),
            "open_date": _random_date_str(30, 1),
            "criticality": crit,
            "estimated_hours": round(random.uniform(1, 8), 1),
        })

    # Branding
    branding = []
    if random.random() < 0.45:
        total = random.randint(40, 200)
        branding.append({
            "brand": random.choice(BRANDS),
            "total_exposure_hours": total,
            "completed_hours": random.randint(0, total),
            "deadline": _future_date_str(7, 60),
            "priority": random.randint(1, 10),
        })

    # Mileage
    mileage = {
        "bogie": round(random.uniform(8000, 14900), 0),
        "brake_pad": round(random.uniform(6000, 13100), 0),
        "hvac": round(random.uniform(7500, 15100), 0),
    }

    # Status
    has_expired = any(c["status"] == "expired" for c in certs.values())
    has_critical = any(j["criticality"] == "critical" for j in job_cards)
    overdue = any(mileage[k] >= DEFAULT_THRESHOLDS[k] for k in DEFAULT_THRESHOLDS)

    if has_expired or has_critical or overdue:
        status = "ibl"
    else:
        status = random.choice(["parking", "standby", "in_service"])

    track = f"PT{random.randint(1, 12):02d}"
    position = random.choice([1, 2])

    days_since_cleaning = random.choices(
        [random.randint(0, 4), random.randint(5, 6), random.randint(7, 10)],
        weights=[0.5, 0.2, 0.3],
    )[0]

    return {
        "train_id": train_id,
        "fitness_certificates": certs,
        "job_cards": job_cards,
        "branding_contracts": branding,
        "current_mileage": mileage,
        "maintenance_thresholds": dict(DEFAULT_THRESHOLDS),
        "last_deep_cleaning": (
            datetime.now() - timedelta(days=days_since_cleaning)
        ).strftime("%Y-%m-%d"),
        "cleaning_duration": random.choice([2, 3, 4, 5]),
        "status": status,
        "current_position": f"{track}-{position}",
    }


def generate_fleet() -> List[Dict[str, Any]]:
    """Generate all 25 trains."""
    return [generate_train(tid) for tid in TRAIN_IDS]


def generate_depot_layout() -> Dict[str, Any]:
    """Build the default Muttom depot layout."""
    tracks = []
    for i in range(1, 13):
        tid = f"PT{i:02d}"
        tracks.append({"id": tid, "capacity": 2, "current_trains": []})

    ibl_bays = [f"IBL{i:02d}" for i in range(1, 6)]
    exit_points = ["EXIT01", "EXIT02"]

    connections: Dict[str, List[str]] = {}
    for trk in tracks:
        tid = trk["id"]
        num = int(tid[2:])
        nbrs = []
        if num > 1:
            nbrs.append(f"PT{num - 1:02d}")
        if num < 12:
            nbrs.append(f"PT{num + 1:02d}")
        if num <= 3:
            nbrs.extend(["IBL01", "IBL02"])
        if num >= 10:
            nbrs.extend(["IBL04", "IBL05"])
        if num <= 6:
            nbrs.append("EXIT01")
        else:
            nbrs.append("EXIT02")
        connections[tid] = nbrs

    for bay in ibl_bays:
        bnum = int(bay[3:])
        c = []
        if bnum > 1:
            c.append(f"IBL{bnum - 1:02d}")
        if bnum < 5:
            c.append(f"IBL{bnum + 1:02d}")
        if bnum <= 2:
            c.extend(["PT01", "PT02", "PT03"])
        else:
            c.extend(["PT10", "PT11", "PT12"])
        connections[bay] = c

    connections["EXIT01"] = [f"PT{i:02d}" for i in range(1, 7)]
    connections["EXIT02"] = [f"PT{i:02d}" for i in range(7, 13)]

    return {
        "parking_tracks": tracks,
        "ibl_bays": ibl_bays,
        "exit_points": exit_points,
        "connections": connections,
    }
