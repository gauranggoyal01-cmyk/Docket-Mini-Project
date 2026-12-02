"""
MODELS  (the "M" in MVC)
==============================================================================
Every database table is defined here as a Python class. SQLAlchemy turns
each class into a table and each instance into a row -- you read/write
Python objects, and it handles the SQL underneath.

`db` is created here (not in app.py) because models need it to define
columns, and app.py, controllers.py, and seed.py all need to import it too.
Defining it in this one place avoids a circular import between files.
==============================================================================
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


# ---------------------------------------------------------------------------
# Company -- a recruiting/HR account. Schedules interviews.
# ---------------------------------------------------------------------------
class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    contact_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    industry = db.Column(db.String(100))
    company_size = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Convert to a plain dict for JSON responses. Never expose password_hash."""
        return {
            "id": self.id,
            "name": self.name,
            "contactName": self.contact_name,
            "email": self.email,
            "industry": self.industry,
            "companySize": self.company_size,
        }


# ---------------------------------------------------------------------------
# Interviewer -- conducts interviews, exposes weekly availability.
# ---------------------------------------------------------------------------
class Interviewer(db.Model):
    __tablename__ = "interviewers"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    expertise = db.Column(db.String(150))
    years_experience = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.full_name,
            "email": self.email,
            "expertise": self.expertise,
            "yearsExperience": self.years_experience,
        }


# ---------------------------------------------------------------------------
# Candidate -- doesn't log in; created automatically when a company
# schedules an interview for someone new.
# ---------------------------------------------------------------------------
class Candidate(db.Model):
    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150))
    position_applied = db.Column(db.String(150))


# ---------------------------------------------------------------------------
# Interview -- the central record: links a Candidate, a Company, and an
# Interviewer to one scheduled slot.
# ---------------------------------------------------------------------------
class Interview(db.Model):
    __tablename__ = "interviews"

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey("candidates.id"), nullable=False)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=False)
    interviewer_id = db.Column(db.Integer, db.ForeignKey("interviewers.id"), nullable=False)

    position = db.Column(db.String(150), nullable=False)
    interview_type = db.Column(db.String(50), default="Technical")
    scheduled_date = db.Column(db.Date, nullable=False)
    scheduled_time = db.Column(db.Time, nullable=False)
    duration_minutes = db.Column(db.Integer, default=45)
    mode = db.Column(db.String(50), default="Online")
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")  # pending/confirmed/completed/cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # relationship shortcuts so `interview.candidate.name` etc. just work
    candidate = db.relationship("Candidate")
    company = db.relationship("Company")
    interviewer = db.relationship("Interviewer")
    feedback = db.relationship("Feedback", backref="interview", uselist=False)

    def to_dict(self):
        return {
            "id": self.id,
            "candidate": self.candidate.name if self.candidate else None,
            "position": self.position,
            "interviewer": self.interviewer.full_name if self.interviewer else None,
            "interviewerId": self.interviewer_id,
            "company": self.company.name if self.company else None,
            "date": self.scheduled_date.isoformat() if self.scheduled_date else None,
            "time": self.scheduled_time.strftime("%H:%M") if self.scheduled_time else None,
            "duration": self.duration_minutes,
            "type": self.interview_type,
            "mode": self.mode,
            "notes": self.notes,
            "status": self.status,
            "hasFeedback": self.feedback is not None,
        }


# ---------------------------------------------------------------------------
# Availability -- one weekly recurring slot an interviewer has open.
# day_of_week: 0=Monday ... 6=Sunday
# ---------------------------------------------------------------------------
class Availability(db.Model):
    __tablename__ = "availability_slots"

    id = db.Column(db.Integer, primary_key=True)
    interviewer_id = db.Column(db.Integer, db.ForeignKey("interviewers.id"), nullable=False)
    day_of_week = db.Column(db.SmallInteger, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    is_available = db.Column(db.Boolean, default=True)


# ---------------------------------------------------------------------------
# Feedback -- one per interview, submitted by the interviewer afterward.
# ---------------------------------------------------------------------------
class Feedback(db.Model):
    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)
    interview_id = db.Column(db.Integer, db.ForeignKey("interviews.id"), nullable=False, unique=True)
    rating = db.Column(db.SmallInteger)  # 1-5
    strengths = db.Column(db.Text)
    improvements = db.Column(db.Text)
    recommendation = db.Column(db.String(50))

    def to_dict(self):
        return {
            "rating": self.rating,
            "strengths": self.strengths,
            "improvements": self.improvements,
            "recommendation": self.recommendation,
        }
