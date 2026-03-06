from flask import Flask
from flask_cors import CORS
from flask_pymongo import PyMongo
from config import config_map
import os

mongo = PyMongo()


def create_app(config_name=None):
    """Application factory pattern."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # Extensions
    mongo.init_app(app)
    CORS(app, origins=app.config["CORS_ORIGINS"])

    # Ensure upload folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Register blueprints
    from app.routes.health import health_bp
    from app.routes.trains import trains_bp
    from app.routes.optimize import optimize_bp
    from app.routes.schedule import schedule_bp
    from app.routes.whatif import whatif_bp
    from app.routes.onboarding import onboarding_bp
    from app.routes.nightly import nightly_bp
    from app.routes.operators import operators_bp
    from app.routes.predictions import predictions_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(trains_bp, url_prefix="/api/trains")
    app.register_blueprint(optimize_bp, url_prefix="/api/optimize")
    app.register_blueprint(schedule_bp, url_prefix="/api/schedule")
    app.register_blueprint(whatif_bp, url_prefix="/api/whatif")
    app.register_blueprint(onboarding_bp, url_prefix="/api/onboarding")
    app.register_blueprint(nightly_bp, url_prefix="/api/nightly")
    app.register_blueprint(operators_bp, url_prefix="/api/operators")
    app.register_blueprint(predictions_bp, url_prefix="/api/predictions")

    return app
