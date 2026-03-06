"""Trains blueprint – CRUD operations backed by MongoDB."""

from flask import Blueprint, jsonify, request
from app.models.db import (
    get_all_trains, get_train, upsert_train, bulk_upsert_trains,
)

trains_bp = Blueprint("trains", __name__)


@trains_bp.route("/", methods=["GET"])
def list_trains():
    """List all trains in the fleet."""
    trains = get_all_trains()
    return jsonify({"count": len(trains), "trains": trains})


@trains_bp.route("/<train_id>", methods=["GET"])
def get_single_train(train_id):
    """Get a single train by ID."""
    train = get_train(train_id)
    if not train:
        return jsonify({"error": f"Train {train_id} not found"}), 404
    return jsonify(train)


@trains_bp.route("/", methods=["POST"])
def create_or_update_train():
    """Create or update a single train document."""
    data = request.get_json()
    if not data or "train_id" not in data:
        return jsonify({"error": "train_id is required"}), 400
    upsert_train(data)
    return jsonify({"message": f"Train {data['train_id']} saved"}), 201


@trains_bp.route("/bulk", methods=["POST"])
def bulk_create():
    """Bulk upsert trains."""
    data = request.get_json()
    trains = data if isinstance(data, list) else data.get("trains", [])
    if not trains:
        return jsonify({"error": "Provide a list of train documents"}), 400
    bulk_upsert_trains(trains)
    return jsonify({"message": f"{len(trains)} trains saved"}), 201
