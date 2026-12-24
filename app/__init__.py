import os
import sqlite3
import sys
from pathlib import Path

from flask import Flask

from app.auth import get_session_secret
from app.database import close_db_connections, init_db
from app.paths import DB_PATH
from app.sockets.events import socketio, register_socket_events


def _migrate_legacy_database(tournament_only=True):
    if os.path.exists(DB_PATH):
        return

    configured_path = os.environ.get("BILJART_LEGACY_DB_PATH")
    if configured_path:
        candidates = [configured_path]
    elif getattr(sys, "frozen", False):
        program_files_dirs = [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        ]
        app_names = (
            [("BiljartApps", "ToernooiApp"), ("BiljartToernooiApp",),
             ("BiljartApps", "ClubApp"), ("BiljartClubApp",)]
            if tournament_only else
            [("BiljartApps", "ClubApp"), ("BiljartClubApp",)]
        )
        candidates = [
            os.path.join(program_files, *app_name, "instance", "biljart.db")
            for app_name in app_names
            for program_files in program_files_dirs
        ]
    else:
        project_dir = Path(__file__).resolve().parent.parent
        candidates = [os.path.join(project_dir, "instance", "biljart.db")]

    source_path = next(
        (os.path.abspath(path) for path in candidates
         if os.path.abspath(path) != DB_PATH and os.path.isfile(path)),
        None
    )
    if source_path is None:
        return

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    source = sqlite3.connect(source_path)
    destination = sqlite3.connect(DB_PATH)
    try:
        source.backup(destination)
    except Exception:
        destination.close()
        source.close()
        try:
            os.remove(DB_PATH)
        except OSError:
            pass
        raise
    else:
        destination.close()
        source.close()


def create_app(tournament_only=False):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = get_session_secret()
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    app.teardown_appcontext(close_db_connections)

    if tournament_only or getattr(sys, "frozen", False):
        _migrate_legacy_database(tournament_only)

    init_db(include_tournament=tournament_only)

    from app.routes.backup import backup_bp
    app.register_blueprint(backup_bp)

    if tournament_only:
        from app.routes.tournament import initialize_club_players, tournament_bp
        initialize_club_players(app)
        app.register_blueprint(tournament_bp)
    else:
        from app.routes.main import main_bp
        from app.routes.matches import matches_bp, restore_pending_results

        restore_pending_results()
        app.register_blueprint(main_bp)
        app.register_blueprint(matches_bp)

    socketio.init_app(app, async_mode="threading")
    if not tournament_only:
        register_socket_events(socketio)

    return app
