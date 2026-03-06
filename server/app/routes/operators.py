"""Operators blueprint."""

from flask import Blueprint, jsonify, request
from app.models.db import (
    get_all_operators, get_operator, upsert_operator, bulk_upsert_operators,
    get_latest_optimization,
)
from app.services.operator_service import (
    generate_operators, assign_duties, handle_leave,
)
import logging

logger = logging.getLogger(__name__)
operators_bp = Blueprint("operators", __name__)


@operators_bp.route("/", methods=["GET"])
def list_operators():
    """List all operators."""
    ops = get_all_operators()
    if not ops:
        # Auto-seed on first call
        ops = generate_operators()
        bulk_upsert_operators(ops)
    return jsonify({"count": len(ops), "operators": ops})


@operators_bp.route("/<operator_id>", methods=["GET"])
def get_single_operator(operator_id):
    op = get_operator(operator_id)
    if not op:
        return jsonify({"error": "Operator not found"}), 404
    return jsonify(op)


@operators_bp.route("/<operator_id>/duty", methods=["GET"])
def get_duty(operator_id):
    """Get full duty schedule for an operator."""
    ops = get_all_operators()
    op = next((o for o in ops if o["operator_id"] == operator_id), None)
    if not op:
        return jsonify({"error": "Operator not found"}), 404

    layer2 = get_latest_optimization(layer=2)
    if not layer2:
        return jsonify({"error": "No schedule available. Run Layer 2 first."}), 404

    schedule = layer2.get("departure_schedule", [])
    duties = assign_duties(ops, schedule, shift=op["shift"])
    duty = next((d for d in duties if d["operator_id"] == operator_id), None)

    if not duty:
        return jsonify({
            "operator_id": operator_id,
            "message": "No duty assigned for current schedule",
        })
    return jsonify(duty)


@operators_bp.route("/duties", methods=["GET"])
def all_duties():
    """All operator duties for the current schedule."""
    ops = get_all_operators()
    if not ops:
        ops = generate_operators()
        bulk_upsert_operators(ops)

    layer2 = get_latest_optimization(layer=2)
    if not layer2:
        return jsonify({"error": "No schedule available"}), 404

    schedule = layer2.get("departure_schedule", [])
    early = assign_duties(ops, schedule, "EARLY")
    late = assign_duties(ops, schedule, "LATE")
    return jsonify({"early_shift": early, "late_shift": late})


@operators_bp.route("/leave", methods=["POST"])
def mark_leave():
    """Mark operator on leave and auto-reassign."""
    data = request.get_json()
    if not data or "operator_id" not in data:
        return jsonify({"error": "operator_id required"}), 400

    ops = get_all_operators()
    result = handle_leave(ops, data["operator_id"])

    # Persist changes
    for op in ops:
        upsert_operator(op)

    return jsonify(result)
