"""
UTILITIES
==============================================================================
Small helper functions used by controllers.py and routes.py. Grouped here
by purpose so routes.py and controllers.py stay focused on their own job
instead of re-implementing password hashing or JSON formatting each time.
==============================================================================
"""
import re
from datetime import datetime
from functools import wraps

from flask import jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------
def hash_password(raw_password):
    return generate_password_hash(raw_password)


def verify_password(raw_password, password_hash):
    if not raw_password or not password_hash:
        return False
    return check_password_hash(password_hash, raw_password)


# ---------------------------------------------------------------------------
# JWT identity: encoded as "<role>:<id>", e.g. "company:7", so one token
# scheme covers both account types.
# ---------------------------------------------------------------------------
def make_identity(role, user_id):
    return f"{role}:{user_id}"


def parse_identity(identity):
    if not identity or ":" not in identity:
        return None, None
    role, _, raw_id = identity.partition(":")
    try:
        return role, int(raw_id)
    except ValueError:
        return role, None


def current_role_and_id():
    """Call inside a route that has @jwt_required() or @role_required(...)."""
    return parse_identity(get_jwt_identity())


def role_required(*allowed_roles):
    """Route decorator: valid JWT required, AND its role must be allowed."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            role, user_id = parse_identity(get_jwt_identity())
            if role not in allowed_roles or user_id is None:
                return error("You are not authorized to perform this action", 403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def is_valid_email(email):
    return bool(email) and bool(EMAIL_RE.match(email))


def require_fields(data, fields):
    """Returns the list of required field names missing or blank in `data`."""
    if not isinstance(data, dict):
        return list(fields)
    return [f for f in fields if data.get(f) in (None, "")]


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def parse_time(value):
    try:
        return datetime.strptime(value, "%H:%M").time()
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Standard JSON response shape, used by every route:
#   { "success": true,  "data": ... }
#   { "success": false, "message": "..." }
# ---------------------------------------------------------------------------
def success(data=None, message="OK", status=200):
    payload = {"success": True, "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def error(message="Something went wrong", status=400):
    return jsonify({"success": False, "message": message}), status
