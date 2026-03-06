"""Schedule blueprint – Layer 2 departure-slot endpoints."""

from flask import Blueprint, jsonify, request
from datetime import datetime
from app.models.db import get_latest_optimization, save_optimization_result
from app.services.layer2_service import schedule_departures, timetable_config
import logging

logger = logging.getLogger(__name__)
schedule_bp = Blueprint("schedule", __name__)


@schedule_bp.route("/run", methods=["POST"])
def run_schedule():
    """
    Run Layer 2 scheduling using latest Layer 1 output.
    Optionally pass { "service_date": "YYYY-MM-DD" }.
    """
    try:
        layer1 = get_latest_optimization(layer=1)
        if not layer1:
            return jsonify({"error": "Run Layer 1 optimisation first."}), 404

        service_date = None
        if request.is_json and request.json.get("service_date"):
            service_date = datetime.strptime(
                request.json["service_date"], "%Y-%m-%d"
            ).date()

        result = schedule_departures(layer1, service_date)

        # Persist
        save_optimization_result({**result, "layer": 2})
        return jsonify(result)
    except Exception as exc:
        logger.exception("Layer 2 scheduling failed")
        return jsonify({"error": str(exc)}), 500


@schedule_bp.route("/results", methods=["GET"])
def get_schedule_results():
    """Return the latest Layer 2 schedule."""
    doc = get_latest_optimization(layer=2)
    if not doc:
        return jsonify({"error": "No schedule results yet."}), 404
    return jsonify(doc)


@schedule_bp.route("/timetable", methods=["GET"])
def get_timetable():
    """Return timetable config for today (or a given date)."""
    date_str = request.args.get("date")
    service_date = None
    if date_str:
        service_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    tt = timetable_config(service_date)
    return jsonify(tt)
