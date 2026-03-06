"""Nightly operations blueprint – certificate updates, parking, cleaning."""

from flask import Blueprint, jsonify, request
from datetime import datetime
from app.models.db import (
    get_all_trains, get_train, upsert_train,
    get_parking_assignments, upsert_parking, release_parking,
)
import logging

logger = logging.getLogger(__name__)
nightly_bp = Blueprint("nightly", __name__)


# ── Train list & fitness ─────────────────────────────────────────────────────

@nightly_bp.route("/trains", methods=["GET"])
def list_train_ids():
    trains = get_all_trains()
    return jsonify({"trains": [t["train_id"] for t in trains]})


@nightly_bp.route("/train/<train_id>/fitness", methods=["GET"])
def train_fitness(train_id):
    train = get_train(train_id)
    if not train:
        return jsonify({"error": "Train not found"}), 404

    today = datetime.now().date()
    certs = train.get("fitness_certificates", {})
    result = {}
    for dept, cert in certs.items():
        exp_str = cert.get("expiry_date", "")
        try:
            exp = datetime.strptime(str(exp_str)[:10], "%Y-%m-%d").date()
            status = "valid" if exp >= today else "expired"
            days_remaining = (exp - today).days
        except (ValueError, TypeError):
            status = "unknown"
            days_remaining = None
        result[dept] = {**cert, "computed_status": status, "days_remaining": days_remaining}

    return jsonify({"train_id": train_id, "fitness_certificates": result})


@nightly_bp.route("/department/<dept>/invalid-certificates", methods=["GET"])
def dept_invalid_certs(dept):
    """List trains with expired certificates for a given department."""
    trains = get_all_trains()
    today = datetime.now().date()
    invalid = []

    for t in trains:
        cert = t.get("fitness_certificates", {}).get(dept, {})
        exp_str = cert.get("expiry_date", "")
        try:
            exp = datetime.strptime(str(exp_str)[:10], "%Y-%m-%d").date()
            if exp < today:
                invalid.append({
                    "train_id": t["train_id"],
                    "department": dept,
                    "expiry_date": str(exp),
                    "days_overdue": (today - exp).days,
                })
        except (ValueError, TypeError):
            pass

    return jsonify({"department": dept, "invalid_count": len(invalid), "trains": invalid})


# ── Nightly update ───────────────────────────────────────────────────────────

@nightly_bp.route("/update/train", methods=["POST"])
def update_train():
    """
    Nightly update for a single train.
    Body can include: fitness_certificates, branding, cleaning, stabling updates.
    """
    data = request.get_json()
    if not data or "train_id" not in data:
        return jsonify({"error": "train_id required"}), 400

    train = get_train(data["train_id"])
    if not train:
        return jsonify({"error": "Train not found"}), 404

    # Fitness certificate renewals
    if "fitness_certificates" in data:
        for dept, update in data["fitness_certificates"].items():
            if dept in train.get("fitness_certificates", {}):
                train["fitness_certificates"][dept].update(update)

    # Cleaning update
    if "last_deep_cleaning" in data:
        train["last_deep_cleaning"] = data["last_deep_cleaning"]
    if "cleaning_duration" in data:
        train["cleaning_duration"] = data["cleaning_duration"]

    # Stabling / position
    if "current_position" in data:
        train["current_position"] = data["current_position"]
    if "status" in data:
        train["status"] = data["status"]

    # Remove _id before upsert
    train.pop("_id", None)
    upsert_train(train)
    return jsonify({"message": f"Train {data['train_id']} updated"})


# ── Parking management ───────────────────────────────────────────────────────

@nightly_bp.route("/parking/bays", methods=["GET"])
def parking_bays():
    """Return all available parking bays."""
    stabling = [{"bay": f"PT{i:02d}", "capacity": 2, "type": "stabling"} for i in range(1, 13)]
    maintenance = [{"bay": f"IBL{i:02d}", "capacity": 1, "type": "maintenance"} for i in range(1, 6)]
    return jsonify({"bays": stabling + maintenance})


@nightly_bp.route("/parking/assignments", methods=["GET"])
def list_parking():
    assignments = get_parking_assignments(active_only=True)
    return jsonify({"assignments": assignments})


@nightly_bp.route("/parking/assignment", methods=["POST"])
def create_parking():
    data = request.get_json()
    if not data or "train_id" not in data or "bay" not in data:
        return jsonify({"error": "train_id and bay required"}), 400

    # Collision check
    existing = get_parking_assignments(active_only=True)
    for a in existing:
        if a["bay"] == data["bay"] and a.get("position") == data.get("position", 1):
            if a["train_id"] != data["train_id"]:
                return jsonify({"error": f"Bay {data['bay']} position {data.get('position', 1)} occupied by {a['train_id']}"}), 409

    upsert_parking(data)
    return jsonify({"message": "Parking assignment saved"}), 201


@nightly_bp.route("/parking/release/<train_id>", methods=["DELETE"])
def release_parking_spot(train_id):
    release_parking(train_id)
    return jsonify({"message": f"{train_id} released from parking"})
