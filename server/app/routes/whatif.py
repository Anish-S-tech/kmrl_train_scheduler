"""What-If analysis blueprint."""

from flask import Blueprint, jsonify, request
from app.models.db import get_latest_optimization, get_all_trains, get_train
from app.services.whatif_service import (
    list_standby_trains, generate_swap_scenarios, analyse_swap,
)
import logging

logger = logging.getLogger(__name__)
whatif_bp = Blueprint("whatif", __name__)


@whatif_bp.route("/standby-trains", methods=["GET"])
def standby_trains():
    """List standby trains with readiness details."""
    layer1 = get_latest_optimization(layer=1)
    if not layer1:
        return jsonify({"error": "No Layer 1 results"}), 404
    trains = get_all_trains()
    result = list_standby_trains(layer1, trains)
    return jsonify({"standby_trains": result})


@whatif_bp.route("/scenarios", methods=["GET"])
def swap_scenarios():
    """Generate all plausible service↔standby swap scenarios."""
    layer1 = get_latest_optimization(layer=1)
    if not layer1:
        return jsonify({"error": "No Layer 1 results"}), 404
    scenarios = generate_swap_scenarios(layer1)
    return jsonify({"count": len(scenarios), "scenarios": scenarios})


@whatif_bp.route("/analyze", methods=["POST"])
def analyze():
    """
    Analyse a specific swap.
    Body: { "scheduled_train_id": "TM001", "standby_train_id": "TM020" }
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "JSON body required"}), 400

    sched_id = data.get("scheduled_train_id")
    stand_id = data.get("standby_train_id")

    if not sched_id or not stand_id:
        return jsonify({"error": "scheduled_train_id and standby_train_id required"}), 400

    sched = get_train(sched_id)
    stand = get_train(stand_id)
    if not sched:
        return jsonify({"error": f"Train {sched_id} not found"}), 404
    if not stand:
        return jsonify({"error": f"Train {stand_id} not found"}), 404

    layer1 = get_latest_optimization(layer=1)
    if not layer1:
        return jsonify({"error": "No Layer 1 results"}), 404

    result = analyse_swap(sched, stand, layer1)
    return jsonify(result)
