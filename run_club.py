import os
import threading
import webbrowser

os.environ["BILJART_APP_VARIANT"] = "club"

from app import create_app
from app.sockets.events import socketio

APP_PORT = int(os.environ.get("APP_PORT", "5000"))

app = create_app(tournament_only=False)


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
