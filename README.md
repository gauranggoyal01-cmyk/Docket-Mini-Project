# Docket — Interview Scheduling System

One-time setup, then one command, every time after that.

## First time only

```bash
cd backend
python setup.py
```

It asks two questions — a new password for the app's MySQL user, and your
MySQL root password (used once, right then, to create that user) — then
creates everything on its own: a virtual environment, all dependencies,
your `.env` file, the database, the tables, and sample data to log in with
immediately.

## Every time after that

```bash
cd backend
python run.py
```

Your browser opens to the app automatically. Nothing to activate, nothing
else to start — this one command runs both the API and the frontend, since
they're now the same process.

Demo login: **aditi@technova.example** (company) or
**arvind.rao@example.com** (interviewer), password **`password123`** for
either — or register a new account from the app.

---

## What's simpler than before

- **One process, not two.** `app.py` now serves the frontend's HTML/CSS/JS
  files directly alongside the API, on the same address. That also removes
  CORS from the picture entirely — frontend and API share an origin, so the
  browser never makes a cross-origin request in the first place.
- **`setup.py` replaces a page of manual steps.** Creating the virtual
  environment, installing dependencies, writing `.env`, creating the MySQL
  database and user, creating tables, and loading sample data all used to
  be separate things you did by hand. Now they're one command, asked twice
  (once for a password to set, once for your existing root password) and
  otherwise fully automatic.
- **`run.py` finds the virtual environment on its own.** Type `python
  run.py` with any Python — system or otherwise — and it detects whether
  it's already running inside `.venv` and, if not, hands off to it
  automatically. You never type an `activate` command.
- **8 backend files instead of 29.** Same Model → Controller → View
  separation as before, just not split into a folder per layer with a file
  per entity. `models.py` has all six tables, `controllers.py` has all the
  business logic, `routes.py` has all the endpoints — each one organized
  into clearly commented sections instead of spread across small files.
- **Sample data is plain Python (`seed.py`)**, not a `.sql` file with a
  password hash pasted into it. It calls the same `hash_password()`
  function the real registration flow uses, so there's only one source of
  truth for how passwords get hashed.

## Project layout

```
docket/
├── docket.sln              ← open this in Visual Studio
├── .vscode/                ← open the docket/ folder in VS Code
├── frontend/                 9 pages, one stylesheet, one script
└── backend/
    ├── setup.py               ONE-TIME
    ├── run.py                 EVERY TIME
    ├── app.py                 Flask factory: config, frontend serving, errors, logging
    ├── models.py               Model layer — all 6 tables
    ├── controllers.py          Controller layer — validation + business logic
    ├── routes.py                View layer — the API endpoints
    ├── utils.py                  security / validation / response helpers
    ├── seed.py                    demo data
    ├── requirements.txt
    ├── .env.example                reference only — setup.py writes the real one
    └── sql/schema.sql               reference only — setup.py creates tables for you
```

## Opening it in an IDE

**VS Code (any OS):** `File > Open Folder` → the `docket/` root. Run the
task **"Docket: One-time setup"** once (`Terminal > Run Task…`), then
press **F5** any time after that — it's wired to `run.py` with the right
interpreter already selected.

**Visual Studio (Windows only):** open `docket.sln`. Requires the
**Python Development** workload (Visual Studio Installer → Modify). The
one-time setup doesn't have a natural "run once, don't debug" button in
Visual Studio, so for that first step open a terminal in `backend/` and
run `python setup.py` directly — after that, **F5** runs `run.py` normally
every time.

> Visual Studio's Python tooling is Windows-only. On macOS or Linux, use
> VS Code — the code itself runs identically everywhere either way.

## If something goes wrong

- **MySQL error during `setup.py`** — make sure MySQL is actually running,
  and that you typed your real root password.
- **"No virtual environment found" from `run.py`** — you haven't run
  `python setup.py` yet, or you're running this from somewhere other than
  `backend/`.
- **Port 5000 already in use** — change `FLASK_RUN_PORT` in `backend/.env`
  and run again.
- **Start over from scratch** — delete `backend/.env` and re-run `python
  setup.py`. It asks the same two questions again; it won't touch data
  already in MySQL (tables are only ever created, never dropped).

## API reference

JSON responses throughout: `{ "success": true, "data": ... }` or
`{ "success": false, "message": "..." }`. 🔒 = needs an `Authorization:
Bearer <token>` header, from `/auth/login`.

| Method | Path | Notes |
|---|---|---|
| POST | `/api/auth/register/<role>` | `role` is `company` or `interviewer` |
| POST | `/api/auth/login/<role>` | returns a JWT |
| GET | `/api/interviewers` | public roster |
| 🔒 GET | `/api/interviews` | yours, inferred from the token |
| 🔒 POST | `/api/interviews` | schedule one (company only) |
| 🔒 GET | `/api/interviews/<id>` | one interview's details |
| 🔒 PATCH | `/api/interviews/<id>/status` | change status (company only) |
| 🔒 POST | `/api/feedback/<interview_id>` | submit feedback (interviewer only) |
| 🔒 GET | `/api/profile` | your own profile (company or interviewer, from the token) |
| 🔒 PUT | `/api/profile` | update your profile |
| 🔒 PUT | `/api/auth/password` | change your password (needs the current one) |

Weekly availability (`set_availability_slot` in `controllers.py`) is ready
but not wired to a route yet — see the comment at the bottom of `routes.py`
for the three-line pattern to turn it on.
