"""
DEMO DATA
==============================================================================
Adds a handful of sample companies, interviewers, candidates, and
interviews, so the app has something to show the moment it starts --
no need to register an account before you can see what it does.

Safe to call more than once: it checks whether any companies already
exist first, and does nothing if so. setup.py calls this once during the
one-time setup; it's not called again automatically after that.
==============================================================================
"""
from datetime import date, timedelta, time

from models import db, Company, Interviewer, Candidate, Interview, Feedback
from utils import hash_password

DEMO_PASSWORD = "password123"


def seed_demo_data():
    if Company.query.count() > 0:
        print("Sample data already present -- skipping.")
        return

    pw = hash_password(DEMO_PASSWORD)

    companies = [
        Company(name="TechNova Solutions", contact_name="Aditi Sharma",
                email="aditi@technova.example", password_hash=pw,
                industry="Software / IT", company_size="51-200"),
        Company(name="Bluepeak Systems", contact_name="Vikram Nair",
                email="vikram@bluepeak.example", password_hash=pw,
                industry="Software / IT", company_size="11-50"),
    ]
    interviewers = [
        Interviewer(full_name="Neha Kapoor", email="neha.kapoor@example.com",
                    password_hash=pw, expertise="Frontend Development", years_experience=7),
        Interviewer(full_name="Arvind Rao", email="arvind.rao@example.com",
                    password_hash=pw, expertise="Backend Development (Java)", years_experience=6),
        Interviewer(full_name="Sanjay Gupta", email="sanjay.gupta@example.com",
                    password_hash=pw, expertise="Data Science", years_experience=8),
    ]
    db.session.add_all(companies + interviewers)
    db.session.flush()  # assigns .id to everything above without a full commit yet

    candidates = [
        Candidate(name="Priya Sharma", position_applied="Frontend Developer"),
        Candidate(name="Rohit Verma", position_applied="Backend Developer (Java)"),
        Candidate(name="Arjun Nair", position_applied="Software Engineer Intern"),
    ]
    db.session.add_all(candidates)
    db.session.flush()

    technova, bluepeak = companies
    neha, arvind, sanjay = interviewers
    priya, rohit, arjun = candidates
    today = date.today()

    interviews = [
        Interview(candidate_id=priya.id, company_id=technova.id, interviewer_id=neha.id,
                  position="Frontend Developer", interview_type="Technical",
                  scheduled_date=today + timedelta(days=2), scheduled_time=time(10, 0),
                  duration_minutes=45, status="confirmed"),
        Interview(candidate_id=rohit.id, company_id=technova.id, interviewer_id=arvind.id,
                  position="Backend Developer (Java)", interview_type="Technical",
                  scheduled_date=today + timedelta(days=2), scheduled_time=time(14, 30),
                  duration_minutes=60, status="confirmed"),
        Interview(candidate_id=arjun.id, company_id=technova.id, interviewer_id=neha.id,
                  position="Software Engineer Intern", interview_type="Technical",
                  scheduled_date=today - timedelta(days=3), scheduled_time=time(15, 0),
                  duration_minutes=45, status="completed"),
    ]
    db.session.add_all(interviews)
    db.session.flush()

    db.session.add(Feedback(
        interview_id=interviews[2].id, rating=4,
        strengths="Strong fundamentals in JavaScript, communicated clearly.",
        improvements="Could go deeper on system design basics.",
        recommendation="Hire",
    ))

    db.session.commit()
    print(f"Sample data loaded. Demo password for every seeded account: {DEMO_PASSWORD}")
