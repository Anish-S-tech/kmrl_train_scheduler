"""Health / root blueprint."""

from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Kochi Metro Depot API is running"})


@health_bp.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "version": "1.0.0",
        "capabilities": [
            "layer1_optimization",
            "layer2_scheduling",
            "what_if_analysis",
            "delay_prediction",
            "operator_management",
            "parking_management",
        ],
    })
