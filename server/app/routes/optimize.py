"""Optimize blueprint – Layer 1 optimisation endpoints."""

from flask import Blueprint, jsonify, request
from app.models.db import (
    get_all_trains, save_optimization_result, get_latest_optimization,
)
from app.services.layer1_service import run_layer1, readiness_score
import logging

logger = logging.getLogger(__name__)
optimize_bp = Blueprint("optimize", __name__)


def _default_depot_layout():
    """Build a default depot layout if none stored in DB."""
    tracks = [{"id": f"PT{i:02d}", "capacity": 2} for i in range(1, 13)]
    ibl_bays = [f"IBL{i:02d}" for i in range(1, 6)]
    exit_points = ["EXIT01", "EXIT02"]

    connections = {}
    for trk in tracks:
        tid = trk["id"]
        num = int(tid[2:])
        neighbours = []
        if num > 1:
            neighbours.append(f"PT{num - 1:02d}")
        if num < 12:
            neighbours.append(f"PT{num + 1:02d}")
        if num <= 3:
            neighbours.extend(["IBL01", "IBL02"])
        if num >= 10:
            neighbours.extend(["IBL04", "IBL05"])
        if num <= 6:
            neighbours.append("EXIT01")
        else:
            neighbours.append("EXIT02")
        connections[tid] = neighbours

    for bay in ibl_bays:
        bnum = int(bay[3:])
        conns = []
        if bnum > 1:
            conns.append(f"IBL{bnum - 1:02d}")
        if bnum < 5:
            conns.append(f"IBL{bnum + 1:02d}")
        if bnum <= 2:
            conns.extend(["PT01", "PT02", "PT03"])
        else:
            conns.extend(["PT10", "PT11", "PT12"])
        connections[bay] = conns

    for ep in exit_points:
        if ep == "EXIT01":
            connections[ep] = [f"PT{i:02d}" for i in range(1, 7)]
        else:
            connections[ep] = [f"PT{i:02d}" for i in range(7, 13)]

    return {
        "parking_tracks": tracks,
        "ibl_bays": ibl_bays,
        "exit_points": exit_points,
        "connections": connections,
    }


@optimize_bp.route("/run", methods=["POST"])
def run_optimization():
    """Run Layer 1 optimisation on all trains in MongoDB."""
    try:
        trains = get_all_trains()
        if not trains:
            return jsonify({"error": "No trains in database. Seed data first."}), 404

        depot_layout = _default_depot_layout()
        crew = request.json.get("crew_count", 3) if request.is_json else 3

        result = run_layer1(trains, depot_layout, crew)

        # Persist to MongoDB
        save_optimization_result({**result, "layer": 1})
        logger.info("Layer 1 optimisation completed and saved")

        return jsonify(result)
    except Exception as exc:
        logger.exception("Optimisation failed")
        return jsonify({"error": str(exc)}), 500


@optimize_bp.route("/results", methods=["GET"])
def get_results():
    """Return the latest Layer 1 results from MongoDB."""
    doc = get_latest_optimization(layer=1)
    if not doc:
        return jsonify({"error": "No results yet. Run optimisation first."}), 404
    return jsonify(doc)


@optimize_bp.route("/readiness/<train_id>", methods=["GET"])
def single_readiness(train_id):
    """Calculate readiness for one train on the fly."""
    from app.models.db import get_train
    train = get_train(train_id)
    if not train:
        return jsonify({"error": "Train not found"}), 404
    score, details = readiness_score(train)
    return jsonify({"train_id": train_id, "score": score, "details": details})
