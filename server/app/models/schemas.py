"""
MongoDB document schemas for the Kochi Metro Depot system.

Unlike the original project which used Pydantic models with JSON file storage,
we define MongoDB document structures using Marshmallow for validation and
pymongo for direct document operations.
"""

from marshmallow import Schema, fields, validate, post_load
from enum import Enum


# ── Enums ────────────────────────────────────────────────────────────────────

class CertStatus(str, Enum):
    VALID = "valid"
    EXPIRED = "expired"


class Department(str, Enum):
    ROLLING_STOCK = "rolling_stock"
    SIGNALLING = "signalling"
    TELECOM = "telecom"


class Criticality(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TrainStatus(str, Enum):
    IN_SERVICE = "in_service"
    STANDBY = "standby"
    IBL = "ibl"
    CLEANING = "cleaning"
    PARKING = "parking"


# ── Sub-document Schemas ─────────────────────────────────────────────────────

class FitnessCertSchema(Schema):
    department = fields.Str(
        required=True,
        validate=validate.OneOf([d.value for d in Department]),
    )
    issue_date = fields.Date(required=True)
    expiry_date = fields.Date(required=True)
    status = fields.Str(
        required=True,
        validate=validate.OneOf([s.value for s in CertStatus]),
    )


class JobCardSchema(Schema):
    job_id = fields.Str(required=True)
    description = fields.Str(required=True)
    open_date = fields.Date(required=True)
    criticality = fields.Str(
        required=True,
        validate=validate.OneOf([c.value for c in Criticality]),
    )
    estimated_hours = fields.Float(required=True, validate=validate.Range(min=0))


class BrandingContractSchema(Schema):
    brand = fields.Str(required=True)
    total_exposure_hours = fields.Float(required=True)
    completed_hours = fields.Float(required=True)
    deadline = fields.Date(required=True)
    priority = fields.Int(required=True, validate=validate.Range(min=1, max=10))


class MileageSchema(Schema):
    bogie = fields.Float(required=True)
    brake_pad = fields.Float(required=True)
    hvac = fields.Float(required=True)


class ThresholdsSchema(Schema):
    bogie = fields.Float(load_default=15000)
    brake_pad = fields.Float(load_default=13000)
    hvac = fields.Float(load_default=15000)


# ── Main Document Schemas ────────────────────────────────────────────────────

class TrainSchema(Schema):
    """MongoDB document schema for a train."""
    train_id = fields.Str(required=True)
    fitness_certificates = fields.Dict(
        keys=fields.Str(),
        values=fields.Nested(FitnessCertSchema),
        required=True,
    )
    job_cards = fields.List(fields.Nested(JobCardSchema), load_default=[])
    branding_contracts = fields.List(
        fields.Nested(BrandingContractSchema), load_default=[]
    )
    current_mileage = fields.Nested(MileageSchema, required=True)
    maintenance_thresholds = fields.Nested(ThresholdsSchema, load_default={})
    last_deep_cleaning = fields.Date(required=True)
    cleaning_duration = fields.Int(load_default=3)
    status = fields.Str(
        required=True,
        validate=validate.OneOf([s.value for s in TrainStatus]),
    )
    current_position = fields.Str(required=True)


class DepotSchema(Schema):
    """MongoDB document schema for a depot site."""
    name = fields.Str(required=True)
    location = fields.Str(required=True)
    total_bays = fields.Int(load_default=12)
    ibl_bays = fields.Int(load_default=5)
    parking_tracks = fields.List(fields.Dict(), load_default=[])
    connections = fields.Dict(load_default={})
    exit_points = fields.List(fields.Str(), load_default=["EXIT01", "EXIT02"])
    capacity = fields.Int(load_default=25)


class OperatorSchema(Schema):
    """MongoDB document schema for a train operator."""
    operator_id = fields.Str(required=True)
    name = fields.Str(required=True)
    shift = fields.Str(
        required=True,
        validate=validate.OneOf(["EARLY", "LATE"]),
    )
    is_spare = fields.Bool(load_default=False)
    is_on_leave = fields.Bool(load_default=False)
    assigned_train = fields.Str(allow_none=True, load_default=None)
    contact = fields.Str(load_default="")
    licence_expiry = fields.Date(allow_none=True, load_default=None)


class ParkingAssignmentSchema(Schema):
    """MongoDB document schema for a parking bay assignment."""
    train_id = fields.Str(required=True)
    bay = fields.Str(required=True)
    position = fields.Int(required=True, validate=validate.OneOf([1, 2]))
    assigned_at = fields.DateTime(load_default=None)
    is_active = fields.Bool(load_default=True)


class OptimizationResultSchema(Schema):
    """MongoDB document schema for storing optimization run output."""
    run_id = fields.Str(required=True)
    run_date = fields.DateTime(required=True)
    layer = fields.Int(required=True, validate=validate.OneOf([1, 2]))
    readiness_scores = fields.List(fields.Dict(), load_default=[])
    trains_to_service = fields.List(fields.Str(), load_default=[])
    trains_to_standby = fields.List(fields.Str(), load_default=[])
    trains_to_ibl = fields.List(fields.Str(), load_default=[])
    cleaning_assignments = fields.List(fields.Dict(), load_default=[])
    parking_assignments = fields.List(fields.Dict(), load_default=[])
    departure_slots = fields.List(fields.Dict(), load_default=[])
    total_shunting_moves = fields.Int(load_default=0)
    metadata = fields.Dict(load_default={})
