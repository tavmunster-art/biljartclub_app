import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from flask import Flask
from reportlab.platypus import Paragraph, Table

from app.database import close_db_connections, init_db
from app.routes.backup import backup_bp
from app.routes.tournament import generate_tournament_report, tournament_bp


class TournamentManagementTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.db_path = root / "tournament.db"
        self.backup_dir = root / "backups"
        self.report_dir = root / "reports"
        self.backup_dir.mkdir()
        self.report_dir.mkdir()
        for target, value in (
            ("app.database.DB_PATH", str(self.db_path)),
            ("app.routes.backup.DB_FILE", str(self.db_path)),
            ("app.routes.backup.BACKUP_DIR", str(self.backup_dir)),
            ("app.routes.tournament.REPORT_DIR", str(self.report_dir)),
        ):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

        init_db(include_tournament=True)
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.execute("INSERT INTO players (name, avg_libre, avg_band) VALUES ('A', 1.5, 0.7)")
            conn.execute("""
                INSERT INTO tournaments (id, name, game_type, max_turns, status, format)
                VALUES (1, 'Eerste', 'libre', 20, 'groups', 'groups'),
                       (2, 'Tweede', 'band', 20, 'groups', 'knockout')
            """)
            for tournament_id in (1, 2):
                conn.executemany(
                    "INSERT INTO tournament_players VALUES (?, ?, ?, 1)",
                    [(tournament_id, "A", 1.5), (tournament_id, "B", 1.0)]
                )
                conn.execute("""
                    INSERT INTO tournament_matches
                    (tournament_id, group_no, player1, player2, target1, target2, status)
                    VALUES (?, 1, 'A', 'B', 20, 15, 'pending')
                """, (tournament_id,))

        self.app = Flask(__name__, template_folder="../templates")
        self.app.secret_key = "test"
        self.app.teardown_appcontext(close_db_connections)
        self.app.register_blueprint(tournament_bp)
        self.app.register_blueprint(backup_bp)
        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["coordinator_authenticated"] = True

    def test_selection_is_kept_between_screens_and_cleared_on_delete(self):
        page = self.client.get("/tournament/play")
        self.assertIn(b"Kies een toernooi op het scherm", page.data)
        self.assertNotIn(b'tournamentSelect', page.data)
        page = self.client.get("/tournament/play?id=2")
        self.assertIn(b'data-tournament-id="2"', page.data)
        self.assertIn(b'data-tournament-id="2"', self.client.get("/tournament/play").data)
        self.assertIn(b"Gekozen toernooi: <strong>Tweede</strong>", self.client.get("/tournament").data)
        self.client.post("/tournament/2/delete")
        self.assertIn(b'Kies een toernooi op het scherm', self.client.get("/tournament/play").data)

    def test_interim_reports_support_groups_and_knockout(self):
        for tournament_id in (1, 2):
            with self.subTest(tournament_id=tournament_id), \
                 closing(sqlite3.connect(self.db_path)) as conn, \
                 patch("reportlab.platypus.SimpleDocTemplate.build") as build:
                conn.row_factory = sqlite3.Row
                generate_tournament_report(conn, tournament_id)
                elements = build.call_args.args[0]
                text = " ".join(e.getPlainText() for e in elements if isinstance(e, Paragraph))
                self.assertIn("Tussenstand", text)
                self.assertNotIn("Toernooiwinnaar", text)
                matches = [e for e in elements if isinstance(e, Table) and e._cellvalues[0][0] == "Speler 1"]
                self.assertEqual(matches[0]._cellvalues[1][1:], ["-", "B", "-", "-"])
                self.assertIn("Ronde 1" if tournament_id == 2 else "Groep 1", text)

            response = self.client.post(f"/tournament/{tournament_id}/report")
            self.assertEqual(response.status_code, 200)
            name = response.get_json()["file"]
            self.assertIn(name, self.client.get("/reports/list").get_json()["files"])
            pdf = self.client.get("/reports/" + name)
            self.assertEqual(pdf.status_code, 200)
            self.assertTrue(pdf.data.startswith(b"%PDF-"))
            pdf.close()
        self.assertEqual(self.client.post("/tournament/999/report").status_code, 404)

    def test_backup_restore_replaces_database_without_recalculating_moyennes(self):
        self.client.get("/tournament/play?id=1")
        response = self.client.post("/backup/create")
        self.assertEqual(response.status_code, 200)
        name = response.get_json()["file"]
        self.assertIn(name, self.client.get("/backup/list").get_json()["files"])
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.execute("UPDATE tournaments SET name='Gewijzigd' WHERE id=1")
            conn.execute("UPDATE players SET avg_libre=4 WHERE name='A'")
        response = self.client.post("/backup/restore", json={"file": name})
        self.assertEqual(response.get_json()["status"], "ok")
        with closing(sqlite3.connect(self.db_path)) as conn:
            self.assertEqual(conn.execute("SELECT name FROM tournaments WHERE id=1").fetchone()[0], "Eerste")
            self.assertEqual(conn.execute("SELECT avg_libre FROM players WHERE name='A'").fetchone()[0], 1.5)
        self.assertIn(b'Kies een toernooi op het scherm', self.client.get("/tournament/play").data)

    def test_completed_tournaments_generate_reports_for_both_formats(self):
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            conn.execute("""
                UPDATE tournament_matches
                SET status='done', winner='player1', caramboles1=20, caramboles2=10,
                    turns_played=10, points1=2, points2=0
            """)
        for tournament_id in (1, 2):
            with self.subTest(tournament_id=tournament_id):
                result = self.client.post(f"/tournament/{tournament_id}/finish")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.get_json()["champion"], "A")
                report = result.get_json()["report"]
                self.assertTrue((self.report_dir / report).is_file())
                data = self.client.get(f"/tournament/{tournament_id}/data").get_json()
                self.assertEqual(data["champion"], "A")
                self.assertEqual(data["report"], report)

    def test_invalid_backup_does_not_replace_database(self):
        invalid = self.backup_dir / "invalid.db"
        with closing(sqlite3.connect(invalid)) as conn, conn:
            conn.execute("CREATE TABLE players (name TEXT)")
        response = self.client.post("/backup/restore", json={"file": invalid.name})
        self.assertEqual(response.status_code, 400)
        with closing(sqlite3.connect(self.db_path)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM tournaments").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
