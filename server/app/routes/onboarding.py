"""Onboarding blueprint – depot setup and CSV/XLSX upload."""

import os
from flask import Blueprint, jsonify, request, current_app
from werkzeug.utils import secure_filename
from app.models.db import (
    get_depots, upsert_depot, delete_depot as db_delete_depot,
    bulk_upsert_trains, save_snapshot,
)
from app.services.seeder import generate_fleet, generate_depot_layout
import pandas as pd
import logging

logger = logging.getLogger(__name__)
onboarding_bp = Blueprint("onboarding", __name__)

ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}


def _allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Depot CRUD ───────────────────────────────────────────────────────────────

@onboarding_bp.route("/depot", methods=["GET"])
def list_depots():
    return jsonify({"depots": get_depots()})


@onboarding_bp.route("/depot", methods=["POST"])
def add_depot():
    data = request.get_json()
    if not data or "name" not in data:
        return jsonify({"error": "name is required"}), 400
    upsert_depot(data)
    return jsonify({"message": "Depot saved", "depot": data}), 201


@onboarding_bp.route("/depot", methods=["DELETE"])
def remove_depot():
    data = request.get_json()
    name = data.get("name") if data else None
    if not name:
        return jsonify({"error": "name required"}), 400
    ok = db_delete_depot(name)
    if ok:
        return jsonify({"message": "Depot deleted"})
    return jsonify({"error": "Not found"}), 404


# ── Seed synthetic data ──────────────────────────────────────────────────────

@onboarding_bp.route("/seed", methods=["POST"])
def seed_data():
    """Populate MongoDB with 25 synthetic trains + depot layout."""
    trains = generate_fleet()
    bulk_upsert_trains(trains)

    depot = generate_depot_layout()
    upsert_depot({"name": "Muttom Depot", "location": "Aluva", **depot})

    save_snapshot({"source": "seed", "trains_count": len(trains)})
    return jsonify({"message": f"{len(trains)} trains seeded", "depot": "Muttom Depot"})


# ── File upload (CSV / XLSX) ─────────────────────────────────────────────────

@onboarding_bp.route("/upload", methods=["POST"])
def upload_files():
    """
    Accept up to 6 files:
      fitness (xlsx), jobcards (csv), branding (xlsx),
      mileage (csv), cleaning (csv), stabling (xlsx).
    Parse them → build unified train documents → save to MongoDB.
    """
    file_keys = ["fitness", "jobcards", "branding", "mileage", "cleaning", "stabling"]
    received = {}

    for key in file_keys:
        f = request.files.get(key)
        if f and f.filename and _allowed(f.filename):
            fname = secure_filename(f.filename)
            path = os.path.join(current_app.config["UPLOAD_FOLDER"], fname)
            f.save(path)
            received[key] = path

    if not received:
        return jsonify({"message": "No valid files uploaded"}), 400

    parsed = _parse_uploads(received)
    trains = _build_train_docs(parsed)
    bulk_upsert_trains(trains)

    save_snapshot({
        "source": "upload",
        "files": list(received.keys()),
        "trains_count": len(trains),
    })

    return jsonify({
        "message": f"{len(trains)} trains imported",
        "files_processed": list(received.keys()),
    })


def _parse_uploads(paths: dict) -> dict:
    """Read each file into a list of dicts."""
    data = {}
    for key, path in paths.items():
        try:
            if path.endswith(".csv"):
                df = pd.read_csv(path)
            else:
                df = pd.read_excel(path)
            data[key] = df.where(pd.notnull(df), None).to_dict(orient="records")
        except Exception as exc:
            logger.warning(f"Failed to parse {key}: {exc}")
    return data


def _build_train_docs(parsed: dict) -> list:
    """Merge parsed file data into per-train MongoDB documents."""
    trains_map: dict = {}

    # Mileage
    for row in parsed.get("mileage", []):
        tid = row.get("train_id")
        if not tid:
            continue
        trains_map.setdefault(tid, {"train_id": tid})
        trains_map[tid]["current_mileage"] = {
            "bogie": row.get("bogie_mileage", 0),
            "brake_pad": row.get("brake_pad_mileage", 0),
            "hvac": row.get("hvac_mileage", 0),
        }

    # Cleaning
    for row in parsed.get("cleaning", []):
        tid = row.get("train_id")
        if not tid:
            continue
        trains_map.setdefault(tid, {"train_id": tid})
        trains_map[tid]["last_deep_cleaning"] = row.get("last_deep_cleaning", "")
        trains_map[tid]["cleaning_duration"] = row.get("cleaning_duration", 3)

    # Job cards
    for row in parsed.get("jobcards", []):
        tid = row.get("train_id")
        if not tid:
            continue
        trains_map.setdefault(tid, {"train_id": tid})
        trains_map[tid].setdefault("job_cards", []).append({
            "job_id": row.get("job_id", ""),
            "description": row.get("description", ""),
            "open_date": str(row.get("open_date", "")),
            "criticality": row.get("criticality", "low"),
            "estimated_hours": row.get("estimated_hours", 1),
        })

    # Fitness certificates
    for row in parsed.get("fitness", []):
        tid = row.get("Train ID") or row.get("train_id")
        if not tid:
            continue
        trains_map.setdefault(tid, {"train_id": tid})
        certs = {}
        for dept in ("rolling_stock", "signalling", "telecom"):
            col = f"{dept.replace('_', ' ').title().replace(' ', '_')}_Valid"
            alt_col = f"{dept.replace('_', ' ').title()} Valid"
            val = row.get(col) or row.get(alt_col) or row.get(f"{dept}_valid")
            certs[dept] = {
                "department": dept,
                "issue_date": "",
                "expiry_date": str(val) if val else "",
                "status": "valid",
            }
        trains_map[tid]["fitness_certificates"] = certs

    # Defaults for any missing fields
    for tid, doc in trains_map.items():
        doc.setdefault("fitness_certificates", {})
        doc.setdefault("job_cards", [])
        doc.setdefault("branding_contracts", [])
        doc.setdefault("current_mileage", {"bogie": 0, "brake_pad": 0, "hvac": 0})
        doc.setdefault("maintenance_thresholds", {"bogie": 15000, "brake_pad": 13000, "hvac": 15000})
        doc.setdefault("last_deep_cleaning", "")
        doc.setdefault("cleaning_duration", 3)
        doc.setdefault("status", "parking")
        doc.setdefault("current_position", "PT01-1")

    return list(trains_map.values())
