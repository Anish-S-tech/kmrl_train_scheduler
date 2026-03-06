"""Predictions blueprint – delay prediction & rotation schedule."""

from flask import Blueprint, jsonify, request
from app.models.db import get_all_trains, get_latest_optimization
from app.services.delay_service import (
    build_rotation_schedule, predict_delays_for_schedule,
)
import logging

logger = logging.getLogger(__name__)
predictions_bp = Blueprint("predictions", __name__)


@predictions_bp.route("/rotation", methods=["GET"])
def rotation_schedule():
    """Generate full rotation schedule for all service trains."""
    layer2 = get_latest_optimization(layer=2)
    if not layer2:
        return jsonify({"error": "Run Layer 2 scheduling first"}), 404

    trains = get_all_trains()
    schedule = layer2.get("departure_schedule", [])
    rotation = build_rotation_schedule(schedule, trains)
    return jsonify({"rotations": rotation})


@predictions_bp.route("/delays", methods=["GET"])
def delay_predictions():
    """Predict delays for the current rotation schedule."""
    layer2 = get_latest_optimization(layer=2)
    if not layer2:
        return jsonify({"error": "Run Layer 2 scheduling first"}), 404

    trains = get_all_trains()
    schedule = layer2.get("departure_schedule", [])
    rotation = build_rotation_schedule(schedule, trains)
    predictions = predict_delays_for_schedule(rotation, trains)
    return jsonify({"predictions": predictions})
