import sqlite3
import os
import tempfile
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

from flask import Flask
from flask_socketio import SocketIO

from app.routes.main import main_bp
from app.routes.matches import ACTIVE_MATCHES, PENDING_RESULTS, matches_bp
from app.routes.tournament import tournament_bp
from app.sockets.events import register_socket_events


class AdminGroupsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.groups = []
        self.current = None
        self.in_summary = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "details" and attrs.get("class") == "admin-group":
            self.current = {"title": "", "actions": []}
            self.groups.append(self.current)
        elif tag == "summary" and self.current is not None:
            self.in_summary = True
        elif self.current is not None and tag in ("button", "form"):
            self.current["actions"].append(attrs.get("onclick") or attrs.get("action"))

    def handle_endtag(self, tag):
        if tag == "summary":
            self.in_summary = False
        elif tag == "details":
            self.current = None

    def handle_data(self, data):
        if self.in_summary:
            self.current["title"] += data.strip()


class ClubWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__, template_folder="../templates")
        self.app.secret_key = "test"
        self.app.register_blueprint(main_bp)
        self.app.register_blueprint(matches_bp)
        self.socketio = SocketIO(self.app, async_mode="threading")
        register_socket_events(self.socketio)
        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["coordinator_authenticated"] = True
        ACTIVE_MATCHES.clear()
        PENDING_RESULTS.clear()
        ACTIVE_MATCHES["match"] = {
            "id": "match", "player1": "A", "player2": "B",
            "game_type": "libre", "status": "ready", "claimed_by": None,
            "start_avg1": 1.0, "start_avg2": 1.0
        }

    def tearDown(self):
        ACTIVE_MATCHES.clear()
        PENDING_RESULTS.clear()

    def test_administration_groups_actions_and_omits_stop_server(self):
        with patch("app.routes.main._player_rows", return_value=[
            {"name": "A", "avg_libre": 1.0, "avg_band": 0.5}
        ]):
            response = self.client.get("/coordinator/admin")
        self.assertEqual(response.status_code, 200)
        parser = AdminGroupsParser()
        parser.feed(response.get_data(as_text=True))
        self.assertEqual([group["title"] for group in parser.groups], [
            "Speler administratie", "Rapportage", "Instellingen"
        ])
        self.assertEqual(parser.groups[0]["actions"], [
            "/players/add", None, "updatePlayerAverages()", "deletePlayer(this.dataset.name)"
        ])
        self.assertEqual(parser.groups[1]["actions"], [
            "makeBackup()", "generateReport()", "restoreBackup()", "closeSeason()"
        ])
        self.assertEqual(parser.groups[2]["actions"], ["saveTurns()", "changePassword()"])
        self.assertNotIn("Stop server", response.get_data(as_text=True))

    def test_claimed_match_can_be_taken_over_and_late_results_are_rejected(self):
        claim = self.client.post("/match/claim", json={"match_id": "match"}).get_json()
        token = claim["token"]
        result = {"match_id": "match", "total1": 10, "total2": 3, "turns": 10}

        rejected = self.client.post("/manual/result", json=result)
        self.assertEqual(rejected.status_code, 409)
        self.assertEqual(ACTIVE_MATCHES["match"]["claimed_by"], token)

        with patch("app.routes.matches.save_pending_result") as save:
            accepted = self.client.post("/manual/result", json={**result, "takeover": True})
            self.assertEqual(accepted.status_code, 200)
            self.assertEqual(ACTIVE_MATCHES["match"]["status"], "pending")
            self.assertIsNone(ACTIVE_MATCHES["match"]["claimed_by"])
            late = {**result, "total1": 99, "claim_token": token}
            response = self.client.post("/match/finish", json=late)
            self.assertIn("error", response.get_json())
            socket = self.socketio.test_client(self.app)
            socket.emit("finish_match", late)
            socket.disconnect()
            self.assertEqual(PENDING_RESULTS["match"]["total1"], 10)
            self.assertEqual(save.call_count, 1)

    def test_takeover_cannot_overwrite_a_result_already_sent_by_teller(self):
        token = self.client.post("/match/claim", json={"match_id": "match"}).get_json()["token"]
        result = {"match_id": "match", "total1": 7, "total2": 4, "turns": 10}
        with patch("app.routes.matches.save_pending_result"):
            self.client.post("/match/finish", json={**result, "claim_token": token})
            response = self.client.post("/manual/result", json={**result, "total1": 99, "takeover": True})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(PENDING_RESULTS["match"]["total1"], 7)

    def test_logout_saves_current_players_before_stopping_server(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE players (name TEXT, avg_libre REAL, avg_band REAL);
            CREATE TABLE results (player TEXT, game_type TEXT, total INTEGER, turns INTEGER);
            INSERT INTO players VALUES ('A', 1.0, 0.5);
            INSERT INTO results VALUES ('A', 'libre', 15, 10);
        """)
        self.addCleanup(conn.close)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "biljartspelers.csv")
        with open(path, "w", encoding="utf-8") as file:
            file.write("oud")
        with patch("app.routes.main.get_db", return_value=conn), \
             patch("app.routes.main.PLAYERS_EXPORT_PATH", path), \
             patch("app.routes.main.schedule_server_shutdown") as shutdown:
            export = self.client.get("/players/export.csv")
            self.assertEqual(export.status_code, 200)
            self.assertEqual(self.client.get("/logout").status_code, 200)
            shutdown.assert_not_called()
            response = self.client.post("/logout")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["path"], path)
            with open(path, "rb") as file:
                self.assertEqual(file.read(), export.data)
            self.assertIn(b"A,1.5,0.5", export.data)
            shutdown.assert_called_once()
            self.assertEqual(self.client.post("/logout").status_code, 401)

    def test_export_failure_does_not_log_out_or_stop_server(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE players (name TEXT, avg_libre REAL, avg_band REAL);
            CREATE TABLE results (player TEXT, game_type TEXT, total INTEGER, turns INTEGER);
            INSERT INTO players VALUES ('A', 1.0, 0.5);
        """)
        self.addCleanup(conn.close)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, "biljartspelers.csv")
        with open(path, "w", encoding="utf-8") as file:
            file.write("vorige export")
        with patch("app.routes.main.get_db", return_value=conn), \
             patch("app.routes.main.PLAYERS_EXPORT_PATH", path), \
             patch("app.member_snapshot.os.replace", side_effect=OSError("schrijffout")), \
             patch("app.routes.main.schedule_server_shutdown") as shutdown:
            response = self.client.post("/logout")
            self.assertEqual(response.status_code, 500)
            self.assertIn("server blijft actief", response.get_json()["error"])
            shutdown.assert_not_called()
            with self.client.session_transaction() as session:
                self.assertTrue(session["coordinator_authenticated"])
            with open(path, encoding="utf-8") as file:
                self.assertEqual(file.read(), "vorige export")
            self.assertEqual(os.listdir(directory.name), ["biljartspelers.csv"])


class TournamentLogoutTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__, template_folder="../templates")
        app.secret_key = "test"
        app.register_blueprint(tournament_bp)
        self.client = app.test_client()

    def test_logout_requires_confirmation_and_stops_server(self):
        with patch("app.routes.tournament.schedule_server_shutdown") as shutdown:
            self.assertEqual(self.client.post("/logout").status_code, 401)
            shutdown.assert_not_called()
            with self.client.session_transaction() as session:
                session["coordinator_authenticated"] = True
            page = self.client.get("/logout")
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"Uitloggen en server stoppen", page.data)
            shutdown.assert_not_called()
            response = self.client.post("/logout")
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"De server wordt gestopt", response.data)
            shutdown.assert_called_once()
            self.assertEqual(self.client.post("/logout").status_code, 401)


if __name__ == "__main__":
    unittest.main()
