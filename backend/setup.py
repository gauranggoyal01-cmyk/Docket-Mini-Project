"""
ONE-TIME SETUP
==============================================================================
Run this once, with whatever Python you normally use:

    python setup.py

It will, in order:
  1. Create a virtual environment in .venv (if one doesn't already exist)
  2. Install everything in requirements.txt into it
  3. Re-launch itself using that virtual environment's Python (so the rest
     of this script can use packages like PyMySQL that only exist there)
  4. Create your .env file, generating secure random secret keys for you
  5. Create the MySQL database and the app's MySQL user
  6. Create the database tables and load sample data

After this finishes, the only command you need from now on is:

    python run.py

You will NOT need to repeat any of the steps above, and you will not need
to manually activate the virtual environment either -- run.py finds it on
its own the same way this script does.
==============================================================================
"""
import getpass
import os
import secrets
import subprocess
import sys
import venv

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(BACKEND_DIR, ".venv")
ENV_PATH = os.path.join(BACKEND_DIR, ".env")


def venv_python_path():
    if os.name == "nt":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def running_inside_project_venv():
    return os.path.abspath(sys.executable) == os.path.abspath(venv_python_path())


# ---------------------------------------------------------------------------
# Step 1-3: virtual environment + dependencies, then hand off to it
# ---------------------------------------------------------------------------
def ensure_running_in_venv():
    if running_inside_project_venv():
        return  # already there -- nothing to do

    if not os.path.isdir(VENV_DIR):
        print("Creating a virtual environment in .venv ...")
        venv.create(VENV_DIR, with_pip=True)

    print("Installing backend dependencies (this can take a minute the first time)...")
    subprocess.run(
        [venv_python_path(), "-m", "pip", "install", "-q", "-r",
         os.path.join(BACKEND_DIR, "requirements.txt")],
        check=True,
    )

    print("Continuing setup inside the virtual environment...\n")
    result = subprocess.run([venv_python_path(), os.path.abspath(__file__)])
    sys.exit(result.returncode)


# ---------------------------------------------------------------------------
# Step 4: .env file, with securely generated secrets
# ---------------------------------------------------------------------------
def ensure_env_file():
    if os.path.exists(ENV_PATH):
        print(".env already exists -- leaving your existing settings as they are.")
        return

    print("\nSetting up your .env file.")
    print("Choose a NEW password for the app's own MySQL user (docket_user).")
    print("This does not need to match your MySQL root password.")
    db_password = getpass.getpass("New password for docket_user: ").strip()

    with open(ENV_PATH, "w") as f:
        f.write(
            "FLASK_RUN_HOST=127.0.0.1\n"
            "FLASK_RUN_PORT=5000\n"
            f"SECRET_KEY={secrets.token_hex(32)}\n"
            f"JWT_SECRET_KEY={secrets.token_hex(32)}\n"
            "DB_HOST=127.0.0.1\n"
            "DB_PORT=3306\n"
            "DB_NAME=docket_db\n"
            "DB_USER=docket_user\n"
            f"DB_PASSWORD={db_password}\n"
        )
    print("Created .env (SECRET_KEY and JWT_SECRET_KEY were generated for you).")


# ---------------------------------------------------------------------------
# Step 5: MySQL database + app user (needs root just for this one step)
# ---------------------------------------------------------------------------
def ensure_database_and_user():
    from dotenv import load_dotenv
    load_dotenv(ENV_PATH)
    import pymysql

    db_host = os.environ["DB_HOST"]
    db_port = int(os.environ["DB_PORT"])
    db_name = os.environ["DB_NAME"]
    db_user = os.environ["DB_USER"]
    db_password = os.environ["DB_PASSWORD"]

    print(f"\nConnecting to MySQL at {db_host}:{db_port} as root to create "
          f"'{db_name}' and the '{db_user}' user.")
    print("(This password is only used once, right now -- it isn't saved anywhere.)")
    root_password = getpass.getpass("MySQL root password: ")

    connection = pymysql.connect(host=db_host, port=db_port, user="root", password=root_password)
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS {db_name} "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            # '@%' (any host) avoids a common gotcha where a user created as
            # '@localhost' can't be reached over a TCP connection to 127.0.0.1.
            cursor.execute(
                f"CREATE USER IF NOT EXISTS '{db_user}'@'%%' IDENTIFIED BY %s", (db_password,)
            )
            cursor.execute(f"GRANT ALL PRIVILEGES ON {db_name}.* TO '{db_user}'@'%'")
            cursor.execute("FLUSH PRIVILEGES")
        connection.commit()
    finally:
        connection.close()
    print(f"Database '{db_name}' and user '{db_user}' are ready.")


# ---------------------------------------------------------------------------
# Step 6: tables + sample data
# ---------------------------------------------------------------------------
def ensure_tables_and_sample_data():
    from app import create_app  # importing this also runs db.create_all()
    from seed import seed_demo_data

    app = create_app()
    with app.app_context():
        seed_demo_data()


def main():
    ensure_running_in_venv()
    # Everything below only ever runs inside .venv, where PyMySQL etc. exist.
    ensure_env_file()
    ensure_database_and_user()
    ensure_tables_and_sample_data()
    print("\nSetup complete! From now on, just run:\n\n    python run.py\n")


if __name__ == "__main__":
    main()
