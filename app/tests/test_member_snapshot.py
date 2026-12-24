import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from app.member_snapshot import sync_member_snapshot, write_member_snapshot


class MemberSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.snapshot_path = os.path.join(self.directory.name, "players.csv")
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("""
            CREATE TABLE players (
                name TEXT PRIMARY KEY,
                avg_libre REAL,
                avg_band REAL
            )
        """)
        self.conn.execute(
            "INSERT INTO players VALUES (?, ?, ?)",
            ("Toernooi extra", 1.2, 0.8)
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.directory.cleanup()

    def test_snapshot_sync_replaces_old_players(self):
        write_member_snapshot([
            {"name": "Clubspeler", "avg_libre": 2.5, "avg_band": 1.75},
        ], self.snapshot_path)

        sync_member_snapshot(self.conn, self.snapshot_path)
        sync_member_snapshot(self.conn, self.snapshot_path)
        players = {
            row[0]: (row[1], row[2])
            for row in self.conn.execute(
                "SELECT name, avg_libre, avg_band FROM players"
            )
        }
        self.assertEqual(players, {"Clubspeler": (2.5, 1.75)})

    def test_missing_snapshot_leaves_existing_players_unchanged(self):
        sync_member_snapshot(self.conn, self.snapshot_path)
        self.assertEqual(
            self.conn.execute("SELECT COUNT(*) FROM players").fetchone()[0],
            1
        )

    def test_invalid_snapshot_does_not_remove_existing_players(self):
        Path(self.snapshot_path).write_text("not,a,valid,csv\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            sync_member_snapshot(self.conn, self.snapshot_path)
        self.assertEqual(self.conn.execute("SELECT name FROM players").fetchall(), [("Toernooi extra",)])

    def test_failed_import_rolls_back_deletion(self):
        write_member_snapshot([
            {"name": "Clubspeler", "avg_libre": 2.5, "avg_band": 1.75},
        ], self.snapshot_path)
        self.conn.execute("""
            CREATE TRIGGER reject_player BEFORE INSERT ON players
            BEGIN SELECT RAISE(ABORT, 'import failed'); END
        """)
        with self.assertRaises(sqlite3.IntegrityError):
            sync_member_snapshot(self.conn, self.snapshot_path)
        self.assertEqual(self.conn.execute("SELECT name FROM players").fetchall(), [("Toernooi extra",)])

    def test_empty_snapshot_clears_list(self):
        write_member_snapshot([], self.snapshot_path)
        sync_member_snapshot(self.conn, self.snapshot_path)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM players").fetchone()[0], 0)

    def test_logout_exports_shared_list_for_tournament(self):
        root = Path(self.directory.name)
        env = os.environ.copy()
        env.update({
            "BILJART_STORAGE_ROOT": str(root / "storage"),
            "BILJART_LEGACY_DB_PATH": str(root / "missing.db"),
            "USERPROFILE": str(root / "profile"),
            "HOME": str(root / "profile"),
            "COORDINATOR_PASSWORD": "test-password",
            "BILJART_SECRET_KEY": "test-secret",
        })
        env.pop("BILJART_USER_HOME_DIR", None)
        env.pop("BILJART_MEMBER_SNAPSHOT_PATH", None)
        project = Path(__file__).resolve().parents[2]
        club = """
from unittest.mock import patch
from run_club import app
from app.database import get_db
with app.app_context():
    conn = get_db()
    conn.execute("INSERT INTO players (name, avg_libre, avg_band) VALUES ('Clubspeler', 2.5, 1.75)")
    conn.commit()
client = app.test_client()
assert client.post('/login', data={'password': 'test-password'}).status_code == 302
with patch('app.routes.main.schedule_server_shutdown'):
    assert client.post('/logout').status_code == 200
"""
        tournament = """
from app.database import get_db, init_db
init_db(include_tournament=True)
conn = get_db()
conn.execute("INSERT INTO players (name, avg_libre, avg_band) VALUES ('Oude speler', 1, 1)")
conn.execute("INSERT INTO players (name, avg_libre, avg_band) VALUES ('Clubspeler', 0.5, 0.5)")
conn.execute("INSERT INTO tournament_players VALUES (1, 'Oude speler', 1.0, 1)")
conn.commit()
conn.close()
from run_toernooi import app
client = app.test_client()
assert client.post('/login', data={'password': 'test-password'}).status_code == 302
page = client.get('/tournament')
assert page.status_code == 200 and b'Clubspeler' in page.data and b'Oude speler' not in page.data
with app.app_context():
    conn = get_db()
    player = conn.execute("SELECT avg_libre, avg_band FROM players WHERE name='Clubspeler'").fetchone()
    assert tuple(player) == (2.5, 1.75)
    assert conn.execute("SELECT player FROM tournament_players").fetchone()[0] == 'Oude speler'
    conn.execute("INSERT INTO players (name, avg_libre, avg_band) VALUES ('Gastspeler', 1, 1)")
    conn.commit()
assert b'Gastspeler' in client.get('/tournament').data
"""
        restart = """
from run_toernooi import app
from app.database import get_db
with app.app_context():
    conn = get_db()
    assert [row[0] for row in conn.execute('SELECT name FROM players')] == ['Clubspeler']
    assert conn.execute("SELECT player FROM tournament_players").fetchone()[0] == 'Oude speler'
"""
        invalid = """
import os
from pathlib import Path
Path(os.environ['BILJART_STORAGE_ROOT'], 'biljartspelers.csv').write_text('ongeldig', encoding='utf-8')
from run_toernooi import app
from app.database import get_db
with app.app_context():
    assert [row[0] for row in get_db().execute('SELECT name FROM players')] == ['Clubspeler']
client = app.test_client()
client.post('/login', data={'password': 'test-password'})
page = client.get('/tournament')
assert b'Clubleden konden niet worden gesynchroniseerd' in page.data
assert b'De bestaande spelerslijst is behouden' in page.data
"""
        for name, script in (
            ("club", club), ("tournament", tournament),
            ("tournament", restart), ("tournament", invalid)
        ):
            env["BILJART_DATA_DIR"] = str(root / (name + "-db"))
            subprocess.run(
                [sys.executable, "-c", script], cwd=project, env=env,
                check=True, capture_output=True, text=True
            )
        self.assertTrue((root / "storage" / "biljartspelers.csv").is_file())


if __name__ == "__main__":
    unittest.main()
