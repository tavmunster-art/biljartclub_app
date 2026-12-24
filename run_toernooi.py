import os
import sys
import threading
import webbrowser
from pathlib import Path

APP_PORT = int(os.environ.get("APP_PORT", "5001"))

# Eigen database en gegevensmap, los van de club-app; moet vóór het importeren van app staan.
os.environ["BILJART_APP_VARIANT"] = "tournament"
if not getattr(sys, "frozen", False):
    os.environ.setdefault(
        "BILJART_DATA_DIR",
        str(Path(__file__).resolve().parent / "tournament_data")
    )
from app import create_app
from app.sockets.events import socketio

app = create_app(tournament_only=True)


def open_browser():
    webbrowser.open(f"http://127.0.0.1:{APP_PORT}/")


if __name__ == "__main__":
    threading.Timer(1, open_browser).start()
    socketio.run(
        app,
        host=os.environ.get("APP_HOST", "0.0.0.0"),
        port=APP_PORT,
        debug=False,
        allow_unsafe_werkzeug=True
    )
