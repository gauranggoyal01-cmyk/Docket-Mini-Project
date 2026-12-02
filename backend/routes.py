"""
ROUTES  (the "V" / View layer in MVC -- the HTTP interface to the frontend)
==============================================================================
Every function here does the same three things, in order:
  1. Read whatever the request sent (JSON body, URL piece, JWT identity)
  2. Call ONE controller function to do the actual work
  3. Turn its (result, error) into a JSON response

No database code and no business rules belong here -- see controllers.py
for that. Keeping routes this thin is what makes them easy to scan: every
one reads almost like a sentence.

Only endpoints the frontend actually calls are wired up below. A few more
is ready to go in controllers.py (weekly availability) -- see "Adding a
new endpoint" at the bottom of this file for how to turn it on when you
need it.
==============================================================================
"""
from flask import Blueprint, request
from flask_jwt_extended import jwt_required

import controllers
from utils import success, error, role_required, current_role_and_id

api = Blueprint("api", __name__)


# ===========================================================================
# Auth
# ===========================================================================
@api.post("/auth/register/<role>")
def auth_register(role):
    data = request.get_json(silent=True) or {}
    result, err = controllers.register(role, data)
    return error(err, 400) if err else success(result, "Account created", 201)


@api.post("/auth/login/<role>")
def auth_login(role):
    data = request.get_json(silent=True) or {}
    result, err = controllers.login(role, data.get("email"), data.get("password"))
    return error(err, 401) if err else success(result, "Logged in")


# ===========================================================================
# Interviewers
# ===========================================================================
@api.get("/interviewers")
def interviewers_list():
    """Public: a company needs this list to choose who to book."""
    return success(controllers.list_interviewers())


# ===========================================================================
# Interviews
# ===========================================================================
@api.get("/interviews")
@jwt_required()
def interviews_list():
    role, user_id = current_role_and_id()
    return success(controllers.list_interviews(role, user_id))


@api.get("/interviews/<int:interview_id>")
@jwt_required()
def interviews_get_one(interview_id):
    role, user_id = current_role_and_id()
    result, err = controllers.get_interview(interview_id, role, user_id)
    return error(err, 404 if "not found" in (err or "").lower() else 403) if err else success(result)


@api.post("/interviews")
@role_required("company")
def interviews_create():
    _, company_id = current_role_and_id()
    data = request.get_json(silent=True) or {}
    result, err = controllers.schedule_interview(company_id, data)
    return error(err, 400) if err else success(result, "Interview scheduled", 201)


@api.patch("/interviews/<int:interview_id>/status")
@role_required("company")
def interviews_update_status(interview_id):
    _, company_id = current_role_and_id()
    data = request.get_json(silent=True) or {}
    result, err = controllers.update_interview_status(interview_id, company_id, data.get("status"))
    return error(err, 400) if err else success(result, "Interview updated")


# ===========================================================================
# Feedback
# ===========================================================================
@api.post("/feedback/<int:interview_id>")
@role_required("interviewer")
def feedback_submit(interview_id):
    _, interviewer_id = current_role_and_id()
    data = request.get_json(silent=True) or {}
    result, err = controllers.submit_feedback(interviewer_id, interview_id, data)
    return error(err, 400) if err else success(result, "Feedback submitted")


# ===========================================================================
# Profile + password (both account types -- the login token says which)
# ===========================================================================
@api.get("/profile")
@jwt_required()
def profile_get():
    role, user_id = current_role_and_id()
    result, err = controllers.get_profile(role, user_id)
    return error(err, 404) if err else success(result)


@api.put("/profile")
@jwt_required()
def profile_update():
    role, user_id = current_role_and_id()
    data = request.get_json(silent=True) or {}
    result, err = controllers.update_profile(role, user_id, data)
    return error(err, 400) if err else success(result, "Profile updated")


@api.put("/auth/password")
@jwt_required()
def auth_change_password():
    # A wrong current password is a 400, never a 401: the frontend treats a
    # 401 on a logged-in request as "your session is over" and logs you out.
    role, user_id = current_role_and_id()
    data = request.get_json(silent=True) or {}
    result, err = controllers.change_password(
        role, user_id, data.get("currentPassword"), data.get("newPassword")
    )
    return error(err, 400) if err else success(result, "Password updated")


# ===========================================================================
# Adding a new endpoint -- e.g. turning on weekly availability, which
# controllers.py already has ready as `set_availability_slot`:
#
#   @api.post("/availability")
#   @role_required("interviewer")
#   def availability_set():
#       _, interviewer_id = current_role_and_id()
#       data = request.get_json(silent=True) or {}
#       result, err = controllers.set_availability_slot(interviewer_id, data)
#       return error(err, 400) if err else success(result, "Availability saved")
#
# Same three steps as every route above: read the request, call one
# controller function, return success()/error(). `get_availability` in
# controllers.py reads the saved slots back the same way.
# ===========================================================================
