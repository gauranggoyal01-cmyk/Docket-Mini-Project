"""
APP FACTORY
==============================================================================
Builds the Flask app: reads settings from environment variables (loaded
from .env by run.py before this module is imported), wires up the
database and JWT auth, registers the one API blueprint, and -- the main
simplification in this version -- serves the frontend's HTML/CSS/JS
directly from this same process.

Why serve the frontend here instead of a second server: with both
frontend and API on the same origin (same host:port), the browser never
makes a cross-origin request, so there's no CORS configuration to get
right, and nothing extra to start. One process, one port, one command.
==============================================================================
"""
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import timedelta

from flask import Flask, send_from_directory, abort
from flask_jwt_extended import JWTManager
from werkzeug.exceptions import HTTPException

from models import db
from routes import api
from utils import error

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BACKEND_DIR, "..", "frontend")


def create_app():
    app = Flask(__name__)

    # ---- Settings (straight from the environment -- see .env.example) -----
    db_user = os.environ.get("DB_USER", "docket_user")
    db_password = os.environ.get("DB_PASSWORD", "")
    db_host = os.environ.get("DB_HOST", "127.0.0.1")
    db_port = os.environ.get("DB_PORT", "3306")
    db_name = os.environ.get("DB_NAME", "docket_db")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    # pool_recycle keeps SQLAlchemy from handing out a connection MySQL has
    # already silently closed for being idle too long.
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_recycle": 280, "pool_pre_ping": True}

    app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-me")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=12)

    # ---- Extensions ---------------------------------------------------------
    db.init_app(app)
    jwt = JWTManager(app)

    # flask-jwt-extended answers a missing/expired/bad token with its own
    # JSON shape ({"msg": ...}) and a 422 for bad ones. These three hooks keep
    # every response in the same {success, message} shape and always a 401 --
    # which is what lets the frontend recognise "your login is no longer
    # valid" and send the person back to the login page.
    @jwt.unauthorized_loader
    def missing_token(reason):
        return error("Please log in to continue", 401)

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return error("Your login is no longer valid. Please log in again.", 401)

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_payload):
        return error("Your session has expired. Please log in again.", 401)

    # ---- Logging: console always, plus a rotating file under backend/logs/ --
    os.makedirs(os.path.join(BACKEND_DIR, "logs"), exist_ok=True)
    file_handler = RotatingFileHandler(
        os.path.join(BACKEND_DIR, "logs", "docket.log"), maxBytes=500_000, backupCount=2
    )
    file_handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s: %(message)s"))
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)

    # ---- Errors: every failure -- expected or not -- comes back as JSON ----
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return error(e.description, e.code)

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        db.session.rollback()
        app.logger.exception("Unhandled error: %s", e)
        return error("Internal server error", 500)

    # ---- API routes ------------------------------------------------------
    app.register_blueprint(api, url_prefix="/api")

    # ---- Frontend: serve the static pages from this same process ---------
    @app.get("/")
    def frontend_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:filename>")
    def frontend_files(filename):
        # Guard against ever trying to serve something under /api/ as a
        # file -- a genuine /api/* request is already handled above by the
        # blueprint and never reaches this route.
        if filename.startswith("api/"):
            abort(404)
        return send_from_directory(FRONTEND_DIR, filename)

    # ---- Make sure the tables exist. Safe to run every startup: it only
    # creates tables that are missing and never touches existing data. ----
    with app.app_context():
        db.create_all()

    return app
