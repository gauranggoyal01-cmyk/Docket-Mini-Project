"""
CONTROLLERS  (the "C" in MVC)
==============================================================================
Business logic lives here: validation, checking rules, talking to Models.
Every function returns (result, error_message) -- exactly one is None --
so routes.py never has to guess how a function reports failure.

Routes.py calls these; these call models.py; these never touch
`request` or `jsonify` directly, which is what keeps them independent of
the web layer (you could reuse them from a script or a test with no
changes).
==============================================================================
"""
from flask_jwt_extended import create_access_token

from models import db, Company, Interviewer, Candidate, Interview, Availability, Feedback
from utils import (
    hash_password, verify_password, make_identity,
    is_valid_email, require_fields, parse_date, parse_time,
)

ROLE_MODELS = {"company": Company, "interviewer": Interviewer}


# ---------------------------------------------------------------------------
# Small helpers shared by registration and profile editing
# ---------------------------------------------------------------------------
def _clean_text(value, label, max_len, required=False):
    """Trim a text field and check it fits the column. Returns (text, error)."""
    text = str(value).strip() if value is not None else ""
    if required and not text:
        return None, f"{label} can't be empty"
    if len(text) > max_len:
        return None, f"{label} must be {max_len} characters or fewer"
    return (text or None), None


def _parse_years(value):
    """A whole number of years from 0 to 60, or None if it isn't one."""
    try:
        years = int(value)
    except (TypeError, ValueError):
        return None
    return years if 0 <= years <= 60 else None


# ===========================================================================
# Auth
# ===========================================================================
def register(role, data):
    model = ROLE_MODELS.get(role)
    if model is None:
        return None, "Role must be 'company' or 'interviewer'"

    required = ["name", "contactName", "email", "password"] if role == "company" \
        else ["fullName", "email", "password"]
    missing = require_fields(data, required)
    if missing:
        return None, f"Missing required field(s): {', '.join(missing)}"

    email = data["email"].strip().lower()
    if not is_valid_email(email):
        return None, "Enter a valid email address"
    if len(data["password"]) < 6:
        return None, "Password must be at least 6 characters"
    years = 0
    if role == "interviewer":
        years = _parse_years(data.get("experience") or 0)
        if years is None:
            return None, "Years of experience must be a whole number from 0 to 60"
    if model.query.filter_by(email=email).first():
        return None, "An account with this email already exists"

    if role == "company":
        user = Company(
            name=data["name"].strip(),
            contact_name=data["contactName"].strip(),
            email=email,
            password_hash=hash_password(data["password"]),
            industry=data.get("industry"),
            company_size=data.get("companySize"),
        )
    else:
        user = Interviewer(
            full_name=data["fullName"].strip(),
            email=email,
            password_hash=hash_password(data["password"]),
            expertise=data.get("expertise"),
            years_experience=years,
        )

    db.session.add(user)
    db.session.commit()
    return _auth_result(role, user), None


def login(role, email, password):
    model = ROLE_MODELS.get(role)
    if model is None:
        return None, "Role must be 'company' or 'interviewer'"
    if not email or not password:
        return None, "Email and password are required"

    user = model.query.filter_by(email=email.strip().lower()).first()
    if not user or not verify_password(password, user.password_hash):
        return None, "Incorrect email or password"

    return _auth_result(role, user), None


def _auth_result(role, user):
    token = create_access_token(identity=make_identity(role, user.id))
    return {"token": token, "role": role, "user": user.to_dict()}


# ===========================================================================
# Interviewers (roster + availability)
# ===========================================================================
def list_interviewers():
    return [i.to_dict() for i in Interviewer.query.order_by(Interviewer.full_name).all()]


def get_availability(interviewer_id):
    slots = Availability.query.filter_by(interviewer_id=interviewer_id).all()
    return [
        {
            "dayOfWeek": s.day_of_week,
            "startTime": s.start_time.strftime("%H:%M"),
            "endTime": s.end_time.strftime("%H:%M"),
            "isAvailable": bool(s.is_available),
        }
        for s in slots
    ]


def set_availability_slot(interviewer_id, data):
    missing = require_fields(data, ["dayOfWeek", "startTime", "endTime"])
    if missing:
        return None, f"Missing required field(s): {', '.join(missing)}"

    start_time, end_time = parse_time(data["startTime"]), parse_time(data["endTime"])
    if not start_time or not end_time:
        return None, "startTime and endTime must be in HH:MM format"

    try:
        day = int(data["dayOfWeek"])
        assert 0 <= day <= 6
    except (TypeError, ValueError, AssertionError):
        return None, "dayOfWeek must be an integer between 0 and 6"

    slot = Availability.query.filter_by(
        interviewer_id=interviewer_id, day_of_week=day, start_time=start_time
    ).first() or Availability(interviewer_id=interviewer_id, day_of_week=day, start_time=start_time)

    slot.end_time = end_time
    slot.is_available = bool(data.get("isAvailable", True))
    db.session.add(slot)
    db.session.commit()
    return {"dayOfWeek": day, "isAvailable": slot.is_available}, None


# ===========================================================================
# Profiles + password (both account types -- the login token says which)
# ===========================================================================
def get_profile(role, user_id):
    model = ROLE_MODELS.get(role)
    user = model.query.get(user_id) if model else None
    if not user:
        return None, "Account not found"
    return user.to_dict(), None


def update_profile(role, user_id, data):
    if role == "company":
        return update_company_profile(user_id, data)
    if role == "interviewer":
        return update_interviewer_profile(user_id, data)
    return None, "Unknown account type"


def update_company_profile(company_id, data):
    company = Company.query.get(company_id)
    if not company:
        return None, "Company not found"

    # Check every field that was sent BEFORE changing anything, so a bad
    # value never leaves the record half-updated.
    # (request field, column, label for error messages, max length, required)
    changes = {}
    for field, column, label, max_len, required in (
        ("name", "name", "Company name", 150, True),
        ("contactName", "contact_name", "HR contact name", 150, True),
        ("industry", "industry", "Industry", 100, False),
        ("companySize", "company_size", "Company size", 50, False),
    ):
        if field in data:
            text, err = _clean_text(data[field], label, max_len, required)
            if err:
                return None, err
            changes[column] = text

    for column, value in changes.items():
        setattr(company, column, value)
    db.session.commit()
    return company.to_dict(), None


def update_interviewer_profile(interviewer_id, data):
    interviewer = Interviewer.query.get(interviewer_id)
    if not interviewer:
        return None, "Interviewer not found"

    changes = {}
    for field, column, label, max_len, required in (
        ("fullName", "full_name", "Name", 150, True),
        ("expertise", "expertise", "Expertise", 150, False),
    ):
        if field in data:
            text, err = _clean_text(data[field], label, max_len, required)
            if err:
                return None, err
            changes[column] = text
    if "experience" in data:
        years = _parse_years(data["experience"])
        if years is None:
            return None, "Years of experience must be a whole number from 0 to 60"
        changes["years_experience"] = years

    for column, value in changes.items():
        setattr(interviewer, column, value)
    db.session.commit()
    return interviewer.to_dict(), None


def change_password(role, user_id, current_password, new_password):
    model = ROLE_MODELS.get(role)
    user = model.query.get(user_id) if model else None
    if not user:
        return None, "Account not found"
    if not isinstance(current_password, str) or not verify_password(
        current_password, user.password_hash
    ):
        return None, "Your current password is incorrect"
    if not isinstance(new_password, str) or len(new_password) < 6:
        return None, "New password must be at least 6 characters"
    user.password_hash = hash_password(new_password)
    db.session.commit()
    return {"updated": True}, None


# ===========================================================================
# Interviews
# ===========================================================================
def list_interviews(role, user_id):
    column = Interview.company_id if role == "company" else Interview.interviewer_id
    rows = Interview.query.filter(column == user_id) \
        .order_by(Interview.scheduled_date, Interview.scheduled_time).all()
    return [i.to_dict() for i in rows]


def get_interview(interview_id, role, user_id):
    interview = Interview.query.get(interview_id)
    if not interview:
        return None, "Interview not found"
    owns_it = (role == "company" and interview.company_id == user_id) or \
              (role == "interviewer" and interview.interviewer_id == user_id)
    if not owns_it:
        return None, "You don't have access to this interview"
    return interview.to_dict(), None


def schedule_interview(company_id, data):
    required = ["candidateName", "position", "interviewerId", "date", "time"]
    missing = require_fields(data, required)
    if missing:
        return None, f"Missing required field(s): {', '.join(missing)}"

    interviewer = Interviewer.query.get(data["interviewerId"])
    if not interviewer:
        return None, "Selected interviewer does not exist"

    scheduled_date, scheduled_time = parse_date(data["date"]), parse_time(data["time"])
    if not scheduled_date:
        return None, "date must be in YYYY-MM-DD format"
    if not scheduled_time:
        return None, "time must be in HH:MM format"

    clash = Interview.query.filter_by(
        interviewer_id=interviewer.id, scheduled_date=scheduled_date, scheduled_time=scheduled_time
    ).filter(Interview.status != "cancelled").first()
    if clash:
        return None, "This interviewer already has an interview at that time"

    candidate = Candidate.query.filter_by(name=data["candidateName"].strip()).first()
    if not candidate:
        candidate = Candidate(name=data["candidateName"].strip(), position_applied=data["position"])
        db.session.add(candidate)
        db.session.flush()

    interview = Interview(
        candidate_id=candidate.id,
        company_id=company_id,
        interviewer_id=interviewer.id,
        position=data["position"],
        interview_type=data.get("type", "Technical"),
        scheduled_date=scheduled_date,
        scheduled_time=scheduled_time,
        duration_minutes=int(data.get("duration", 45)),
        mode=data.get("mode", "Online"),
        notes=data.get("notes"),
    )
    db.session.add(interview)
    db.session.commit()
    return interview.to_dict(), None


def update_interview_status(interview_id, company_id, new_status):
    if new_status not in ("pending", "confirmed", "completed", "cancelled"):
        return None, "Invalid status value"
    interview = Interview.query.get(interview_id)
    if not interview:
        return None, "Interview not found"
    if interview.company_id != company_id:
        return None, "You don't have access to this interview"
    interview.status = new_status
    db.session.commit()
    return interview.to_dict(), None


# ===========================================================================
# Feedback
# ===========================================================================
def submit_feedback(interviewer_id, interview_id, data):
    missing = require_fields(data, ["recommendation"])
    if missing:
        return None, f"Missing required field(s): {', '.join(missing)}"

    interview = Interview.query.get(interview_id)
    if not interview:
        return None, "Interview not found"
    if interview.interviewer_id != interviewer_id:
        return None, "You can only leave feedback on your own interviews"

    feedback = Feedback.query.filter_by(interview_id=interview_id).first() \
        or Feedback(interview_id=interview_id)

    feedback.rating = data.get("rating")
    feedback.strengths = data.get("strengths")
    feedback.improvements = data.get("improvements")
    feedback.recommendation = data["recommendation"]
    interview.status = "completed"

    db.session.add(feedback)
    db.session.commit()
    return feedback.to_dict(), None
