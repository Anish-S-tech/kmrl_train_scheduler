"""
Delay prediction and rotation schedule service.

Builds a full daily rotation timetable for service trains, then
predicts per-station delays using a simple rule-based model.
(A trained ML model can be swapped in later via the same interface.)
"""

from __future__ import annotations

import logging
import math
import random
from datetime import datetime, timedelta
from typing import Any, Dict, List

from app.utils.constants import (
    DELAY_KEYWORDS, STATIONS, STATION_TYPES,
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Weather simulation (synthetic)
# ─────────────────────────────────────────────────────────────────────────────

WEATHER_PROFILES = [
    {"type": "clear", "severity": 0, "weight": 0.50},
    {"type": "cloudy", "severity": 1, "weight": 0.20},
    {"type": "light_rain", "severity": 2, "weight": 0.15},
    {"type": "heavy_rain", "severity": 4, "weight": 0.10},
    {"type": "thunderstorm", "severity": 6, "weight": 0.05},
]


def _weather_for_hour(hour: int) -> dict:
    """Return a synthetic weather condition for a given hour."""
    # Monsoon months (June-Sept) increase rain probability
    month = datetime.now().month
    is_monsoon = 6 <= month <= 9
    profiles = list(WEATHER_PROFILES)
    if is_monsoon:
        # Boost rain weights
        for p in profiles:
            if "rain" in p["type"] or "thunder" in p["type"]:
                p["weight"] *= 2.5
    total = sum(p["weight"] for p in profiles)
    r = random.uniform(0, total)
    cumulative = 0
    for p in profiles:
        cumulative += p["weight"]
        if r <= cumulative:
            return {"type": p["type"], "severity": p["severity"]}
    return profiles[0]


# ─────────────────────────────────────────────────────────────────────────────
# Rotation schedule builder
# ─────────────────────────────────────────────────────────────────────────────


def build_rotation_schedule(
    departure_schedule: List[dict],
    trains: List[dict],
    rotations_per_train: int = 8,
) -> List[dict]:
    """
    Build a complete daily rotation schedule for every service train.

    Each rotation = forward (Aluva → Pettah) + return (Pettah → Aluva).
    """
    train_map = {t["train_id"]: t for t in trains}
    schedule = []

    for dep in departure_schedule:
        tid = dep["train_id"]
        dep_time_str = dep.get("departure_time", "07:30")
        h, m = map(int, dep_time_str.split(":"))
        base = datetime.now().replace(hour=h, minute=m, second=0)

        inter_station = timedelta(minutes=2)  # ~2 min between stations
        dwell = timedelta(seconds=30)
        turnaround = timedelta(minutes=5)

        current = base
        for rotation in range(1, rotations_per_train + 1):
            events = []

            # Forward journey
            for i, station in enumerate(STATIONS):
                arr = current + inter_station * i
                dep_t = arr + dwell
                weather = _weather_for_hour(arr.hour)
                events.append({
                    "station": station,
                    "station_type": STATION_TYPES.get(station, "local"),
                    "direction": "UP",
                    "arrival": arr.strftime("%H:%M:%S"),
                    "departure": dep_t.strftime("%H:%M:%S"),
                    "weather": weather,
                })

            current += inter_station * len(STATIONS) + turnaround

            # Return journey
            for i, station in enumerate(reversed(STATIONS)):
                arr = current + inter_station * i
                dep_t = arr + dwell
                weather = _weather_for_hour(arr.hour)
                events.append({
                    "station": station,
                    "station_type": STATION_TYPES.get(station, "local"),
                    "direction": "DOWN",
                    "arrival": arr.strftime("%H:%M:%S"),
                    "departure": dep_t.strftime("%H:%M:%S"),
                    "weather": weather,
                })

            current += inter_station * len(STATIONS) + turnaround

            schedule.append({
                "train_id": tid,
                "rotation": rotation,
                "events": events,
            })

    return schedule


# ─────────────────────────────────────────────────────────────────────────────
# Delay prediction (rule-based; ML upgrade path available)
# ─────────────────────────────────────────────────────────────────────────────


def _job_card_delay_factor(train: dict) -> float:
    """Compute extra delay factor from open delay-related job cards."""
    factor = 0.0
    for jc in train.get("job_cards", []):
        desc = (jc.get("description") or "").lower()
        if any(kw in desc for kw in DELAY_KEYWORDS):
            crit = jc.get("criticality", "low")
            factor += {"critical": 3.0, "high": 1.5, "medium": 0.8, "low": 0.3}.get(crit, 0.3)
    return factor


def predict_delays_for_schedule(
    rotation_schedule: List[dict],
    trains: List[dict],
) -> List[dict]:
    """
    Predict per-event delays for every rotation.

    Uses a rule-based model considering:
      - Weather severity
      - Station type (terminals/interchanges get more dwell delay)
      - Open job cards (delay-related keywords)
      - Mileage utilisation (fatigue factor)
      - Time of day (peak hours = more crowding)
    """
    train_map = {t["train_id"]: t for t in trains}
    predictions = []

    for entry in rotation_schedule:
        tid = entry["train_id"]
        train = train_map.get(tid, {})
        jc_factor = _job_card_delay_factor(train)

        # Mileage fatigue
        mileage = train.get("current_mileage", {})
        thresholds = train.get("maintenance_thresholds", {})
        utilisation = 0.0
        for comp in ("bogie", "brake_pad", "hvac"):
            km = mileage.get(comp, 0)
            limit = thresholds.get(comp, 15000)
            utilisation = max(utilisation, km / limit if limit else 0)
        fatigue = 1.0 + max(0, (utilisation - 0.8)) * 1.5  # up to +30 %

        cumulative = 0.0
        predicted_events = []

        for ev in entry.get("events", []):
            # Base delay probability: 15 %
            if random.random() > 0.15:
                predicted_events.append({**ev, "predicted_delay_min": 0, "causes": []})
                continue

            # Severity roll
            severity = random.random()
            if severity < 0.66:
                base = random.uniform(0.1, 1.0)
            elif severity < 0.93:
                base = random.uniform(1.0, 3.0)
            elif severity < 0.99:
                base = random.uniform(3.0, 5.0)
            else:
                base = random.uniform(5.0, 8.0)

            causes = []

            # Weather
            w_sev = ev.get("weather", {}).get("severity", 0)
            if w_sev >= 2:
                base += w_sev * 0.4
                causes.append(f"weather:{ev['weather']['type']}")

            # Station type
            stype = ev.get("station_type", "local")
            if stype in ("terminal", "major_interchange", "major"):
                base += random.uniform(0.3, 1.0)
                causes.append(f"station_type:{stype}")

            # Job card factor
            if jc_factor > 0:
                base += jc_factor * 0.3
                causes.append("maintenance_issue")

            # Peak hour
            try:
                hour = int(ev.get("arrival", "12:00:00").split(":")[0])
            except (ValueError, IndexError):
                hour = 12
            if 8 <= hour <= 10 or 17 <= hour <= 19:
                base *= 1.15
                causes.append("peak_hour")

            # Fatigue
            base *= fatigue

            delay = round(min(base, 20.0), 2)
            cumulative += delay

            predicted_events.append({
                **ev,
                "predicted_delay_min": delay,
                "cumulative_delay_min": round(cumulative, 2),
                "causes": causes,
            })

        predictions.append({
            "train_id": tid,
            "rotation": entry["rotation"],
            "total_delay_min": round(cumulative, 2),
            "events": predicted_events,
        })

    return predictions
