"""
Database helpers – thin wrappers around PyMongo so route code stays clean.
"""

from app import mongo
from bson import ObjectId
from datetime import datetime


def _serialize(doc):
    """Convert MongoDB document to JSON-safe dict (ObjectId → str)."""
    if doc is None:
        return None
    doc["_id"] = str(doc["_id"])
    return doc


def _serialize_list(cursor):
    return [_serialize(d) for d in cursor]


# ── Trains ───────────────────────────────────────────────────────────────────

def get_all_trains():
    return _serialize_list(mongo.db.trains.find())


def get_train(train_id: str):
    return _serialize(mongo.db.trains.find_one({"train_id": train_id}))


def upsert_train(train_doc: dict):
    """Insert or update a train document (keyed on train_id)."""
    mongo.db.trains.update_one(
        {"train_id": train_doc["train_id"]},
        {"$set": train_doc},
        upsert=True,
    )


def bulk_upsert_trains(trains: list):
    from pymongo import UpdateOne
    if not trains:
        return
    ops = [
        UpdateOne({"train_id": t["train_id"]}, {"$set": t}, upsert=True)
        for t in trains
    ]
    mongo.db.trains.bulk_write(ops)


# ── Depots ───────────────────────────────────────────────────────────────────

def get_depots():
    return _serialize_list(mongo.db.depots.find())


def upsert_depot(depot_doc: dict):
    mongo.db.depots.update_one(
        {"name": depot_doc["name"]},
        {"$set": depot_doc},
        upsert=True,
    )


def delete_depot(name: str):
    result = mongo.db.depots.delete_one({"name": name})
    return result.deleted_count > 0


# ── Operators ────────────────────────────────────────────────────────────────

def get_all_operators():
    return _serialize_list(mongo.db.operators.find())


def get_operator(operator_id: str):
    return _serialize(mongo.db.operators.find_one({"operator_id": operator_id}))


def upsert_operator(op_doc: dict):
    mongo.db.operators.update_one(
        {"operator_id": op_doc["operator_id"]},
        {"$set": op_doc},
        upsert=True,
    )


def bulk_upsert_operators(ops: list):
    from pymongo import UpdateOne
    if not ops:
        return
    ops_list = [
        UpdateOne({"operator_id": o["operator_id"]}, {"$set": o}, upsert=True)
        for o in ops
    ]
    mongo.db.operators.bulk_write(ops_list)


# ── Parking Assignments ─────────────────────────────────────────────────────

def get_parking_assignments(active_only=True):
    query = {"is_active": True} if active_only else {}
    return _serialize_list(mongo.db.parking_assignments.find(query))


def upsert_parking(assignment: dict):
    assignment.setdefault("assigned_at", datetime.utcnow())
    assignment.setdefault("is_active", True)
    mongo.db.parking_assignments.update_one(
        {"train_id": assignment["train_id"]},
        {"$set": assignment},
        upsert=True,
    )


def release_parking(train_id: str):
    mongo.db.parking_assignments.update_one(
        {"train_id": train_id},
        {"$set": {"is_active": False}},
    )


# ── Optimization Results ────────────────────────────────────────────────────

def save_optimization_result(result_doc: dict):
    result_doc["run_date"] = datetime.utcnow()
    mongo.db.optimization_results.insert_one(result_doc)


def get_latest_optimization(layer: int = 1):
    doc = mongo.db.optimization_results.find_one(
        {"layer": layer}, sort=[("run_date", -1)]
    )
    return _serialize(doc)


# ── Historical Snapshots ────────────────────────────────────────────────────

def save_snapshot(snapshot: dict):
    snapshot["created_at"] = datetime.utcnow()
    mongo.db.historical_snapshots.insert_one(snapshot)


def get_snapshots(limit=10):
    return _serialize_list(
        mongo.db.historical_snapshots.find().sort("created_at", -1).limit(limit)
    )
