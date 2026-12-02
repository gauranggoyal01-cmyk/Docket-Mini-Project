"""
RUN THE APP -- this is the only command you need after setup.py:

    python run.py

Serves the API and the frontend from the same address and opens your
browser to it automatically. Works with any Python you happen to type --
if you're not already running inside the project's virtual environment,
this hands off to it for you, the same way setup.py does. There is
nothing to activate by hand.
==============================================================================
"""
import os
import sys
import subprocess
import webbrowser
from threading import Timer

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(BACKEND_DIR, ".venv")


def venv_python_path():
    if os.name == "nt":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def running_inside_project_venv():
    return os.path.abspath(sys.executable) == os.path.abspath(venv_python_path())


if not running_inside_project_venv():
    if not os.path.exists(venv_python_path()):
        print("No virtual environment found yet.\nRun 'python setup.py' first (just once) -- see README.md.")
        sys.exit(1)
    sys.exit(subprocess.run([venv_python_path(), os.path.abspath(__file__)]).returncode)


# ---------------------------------------------------------------------------
# From here down, we're guaranteed to be running inside .venv.
# ---------------------------------------------------------------------------
from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

from app import create_app

app = create_app()

HOST = os.environ.get("FLASK_RUN_HOST", "127.0.0.1")
PORT = int(os.environ.get("FLASK_RUN_PORT", 5000))


def open_browser():
    webbrowser.open(f"http://{HOST}:{PORT}/")


if __name__ == "__main__":
    # use_reloader=False on purpose: this script already relaunches itself
    # once to get into .venv (see above). Flask's own auto-restart-on-
    # file-change reloader would add a THIRD nested process on top of
    # that, which is exactly the kind of hidden complexity this version
    # is trying to avoid. debug=True still gives you the interactive
    # in-browser error pages -- you just Ctrl+C and re-run after editing
    # a .py file, the same way setup.py or any plain script works.
    print(f"Starting Docket at http://{HOST}:{PORT} ...")
    Timer(1.0, open_browser).start()
    app.run(host=HOST, port=PORT, debug=True, use_reloader=False)
