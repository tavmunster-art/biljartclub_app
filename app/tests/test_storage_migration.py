import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app import _migrate_legacy_database


class StorageMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.old = self.root / "profile" / "BiljartClup"
        self.new = self.root / "BiljartClub"
        self.env = os.environ.copy()
        for key in ("BILJART_USER_HOME_DIR", "BILJART_MEMBER_SNAPSHOT_PATH",
                    "COORDINATOR_PASSWORD", "BILJART_SECRET_KEY"):
            self.env.pop(key, None)
        self.env.update({
            "USERPROFILE": str(self.root / "profile"),
            "HOME": str(self.root / "profile"),
            "PROGRAMDATA": str(self.root / "programdata"),
            "BILJART_STORAGE_ROOT": str(self.new),
            "BILJART_LEGACY_DB_PATH": str(self.root / "missing.db"),
        })
        self.write(self.old / "Backups" / "club.db", "club-backup")
        self.write(self.old / "Rapporten" / "club.pdf", "club-report")
        self.write(self.old / "coordinator.password", "club-password")
        self.write(self.old / "session.secret", "club-secret")
        self.write(self.old / "biljartspelers.csv", "club-csv")
        self.write(self.old / "toernooi_spelers.csv", "shared-csv")
        os.utime(self.old / "biljartspelers.csv", (2000000000, 2000000000))
        os.utime(self.old / "toernooi_spelers.csv", (1000000000, 1000000000))
        self.write(self.old / "ToernooiApp" / "Backups" / "tournament.db", "tournament-backup")
        self.write(self.old / "ToernooiApp" / "Rapporten" / "tournament.pdf", "tournament-report")
        self.write(self.old / "ToernooiApp" / "coordinator.password", "tournament-password")
        self.write(self.old / "ToernooiApp" / "session.secret", "tournament-secret")
        self.write(self.new / "ClubApp" / "Rapporten" / "club.pdf", "new-report")

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")

    def assert_migrated(self):
        for path, value in {
            "ClubApp/Backups/club.db": "club-backup",
            "ClubApp/Rapporten/club.pdf": "new-report",
            "ClubApp/coordinator.password": "club-password",
            "ClubApp/session.secret": "club-secret",
            "ToernooiApp/Backups/tournament.db": "tournament-backup",
            "ToernooiApp/Rapporten/tournament.pdf": "tournament-report",
            "ToernooiApp/coordinator.password": "tournament-password",
            "ToernooiApp/session.secret": "tournament-secret",
            "biljartspelers.csv": "club-csv",
        }.items():
            self.assertEqual((self.new / path).read_text(encoding="utf-8-sig"), value)
        self.assertEqual((self.old / "Rapporten" / "club.pdf").read_text(), "club-report")

    def test_source_entrypoints_migrate_separately_and_keep_existing_files(self):
        project = Path(__file__).resolve().parents[2]
        for name in ("club", "toernooi"):
            env = self.env.copy()
            env["BILJART_DATA_DIR"] = str(self.root / ("db-" + name))
            subprocess.run(
                [sys.executable, "-c", "import run_" + name],
                cwd=project, env=env, check=True, capture_output=True, text=True
            )
        self.assert_migrated()

    def test_existing_club_export_is_shared_without_overwriting(self):
        project = Path(__file__).resolve().parents[2]
        old_export = self.new / "ClubApp" / "biljartspelers.csv"
        shared = self.new / "biljartspelers.csv"
        self.write(old_export, "recent-club-export")
        os.utime(old_export, (2100000000, 2100000000))
        self.env["BILJART_DATA_DIR"] = str(self.root / "tournament-db")
        subprocess.run(
            [sys.executable, "-c", "import run_toernooi"],
            cwd=project, env=self.env, check=True, capture_output=True, text=True
        )
        self.assertEqual(shared.read_text(), "recent-club-export")
        self.write(shared, "already-shared")
        subprocess.run(
            [sys.executable, "-c", "import run_toernooi"],
            cwd=project, env=self.env, check=True, capture_output=True, text=True
        )
        self.assertEqual(shared.read_text(), "already-shared")
        self.assertEqual(old_export.read_text(), "recent-club-export")

    def test_old_shared_season_snapshot_is_migrated(self):
        project = Path(__file__).resolve().parents[2]
        old_snapshot = self.new / "toernooi_spelers.csv"
        self.write(old_snapshot, "season-snapshot")
        os.utime(old_snapshot, (2100000000, 2100000000))
        self.env["BILJART_DATA_DIR"] = str(self.root / "tournament-db")
        subprocess.run(
            [sys.executable, "-c", "import run_toernooi"],
            cwd=project, env=self.env, check=True, capture_output=True, text=True
        )
        self.assertEqual((self.new / "biljartspelers.csv").read_text(), "season-snapshot")
        self.assertEqual(old_snapshot.read_text(), "season-snapshot")

    def test_existing_installed_databases_are_copied_without_replacement(self):
        program_files = self.root / "program-files"
        for app, value in (("BiljartClubApp", "club"), ("BiljartToernooiApp", "tournament")):
            path = program_files / app / "instance" / "biljart.db"
            path.parent.mkdir(parents=True)
            with closing(sqlite3.connect(path)) as conn:
                with conn:
                    conn.execute("CREATE TABLE marker (value TEXT)")
                    conn.execute("INSERT INTO marker VALUES (?)", (value,))
        for tournament, value in ((False, "club"), (True, "tournament")):
            destination = self.root / ("new-" + value) / "instance" / "biljart.db"
            env = {"ProgramFiles": str(program_files), "ProgramFiles(x86)": str(program_files)}
            with patch.dict(os.environ, env, clear=True), \
                 patch("app.DB_PATH", str(destination)), patch("app.sys.frozen", True, create=True):
                _migrate_legacy_database(tournament)
                with closing(sqlite3.connect(destination)) as conn:
                    with conn:
                        self.assertEqual(conn.execute("SELECT value FROM marker").fetchone()[0], value)
                        conn.execute("UPDATE marker SET value = 'existing'")
                _migrate_legacy_database(tournament)
                with closing(sqlite3.connect(destination)) as conn:
                    self.assertEqual(conn.execute("SELECT value FROM marker").fetchone()[0], "existing")

    def test_standalone_apps_prefer_matching_combined_install_database(self):
        program_files = self.root / "program-files"
        for folder, value in (("ClubApp", "club"), ("ToernooiApp", "tournament")):
            path = program_files / "BiljartApps" / folder / "instance" / "biljart.db"
            path.parent.mkdir(parents=True)
            with closing(sqlite3.connect(path)) as conn, conn:
                conn.execute("CREATE TABLE marker (value TEXT)")
                conn.execute("INSERT INTO marker VALUES (?)", (value,))
        for tournament, value in ((False, "club"), (True, "tournament")):
            destination = self.root / ("standalone-" + value) / "instance" / "biljart.db"
            env = {"ProgramFiles": str(program_files), "ProgramFiles(x86)": str(program_files)}
            with patch.dict(os.environ, env, clear=True), \
                 patch("app.DB_PATH", str(destination)), patch("app.sys.frozen", True, create=True):
                _migrate_legacy_database(tournament)
                with closing(sqlite3.connect(destination)) as conn:
                    self.assertEqual(conn.execute("SELECT value FROM marker").fetchone()[0], value)
                self.assertTrue((program_files / "BiljartApps" /
                                 ("ToernooiApp" if tournament else "ClubApp") /
                                 "instance" / "biljart.db").is_file())

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell required")
    def test_installer_setup_copies_both_apps_without_overwriting(self):
        source = Path(__file__).resolve().parents[2] / "setup_windows.ps1"
        script = self.root / "setup_windows.ps1"
        shutil.copyfile(source, script)
        for app in ("BiljartClubApp", "BiljartToernooiApp"):
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(script), "-AppName", app, "-MigrationOnly", "-Installed"],
                env=self.env, check=True, capture_output=True, text=True
            )
        self.assert_migrated()

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell required")
    def test_tournament_installer_migrates_existing_club_export(self):
        script = Path(__file__).resolve().parents[2] / "setup_windows.ps1"
        old_export = self.new / "ClubApp" / "biljartspelers.csv"
        shared = self.new / "biljartspelers.csv"
        self.write(old_export, "recent-club-export")
        os.utime(old_export, (2100000000, 2100000000))
        command = [
            "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(script), "-AppName", "BiljartToernooiApp", "-MigrationOnly", "-Installed"
        ]
        subprocess.run(command, env=self.env, check=True, capture_output=True, text=True)
        self.assertEqual(shared.read_text(), "recent-club-export")
        self.write(shared, "already-shared")
        subprocess.run(command, env=self.env, check=True, capture_output=True, text=True)
        self.assertEqual(shared.read_text(), "already-shared")
        self.assertEqual(old_export.read_text(), "recent-club-export")

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell required")
    def test_silent_setup_creates_credentials_without_exposing_them(self):
        source = Path(__file__).resolve().parents[2] / "setup_windows.ps1"
        script = self.root / "setup_windows.ps1"
        shutil.copyfile(source, script)
        env = self.env.copy()
        env["USERPROFILE"] = str(self.root / "empty-profile")
        for app, folder in (("BiljartClubApp", "ClubApp"), ("BiljartToernooiApp", "ToernooiApp")):
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                 "-File", str(script), "-AppName", app, "-MigrationOnly", "-Installed"],
                env=env, check=True, capture_output=True, text=True
            )
            for name in ("coordinator.password", "session.secret"):
                value = (self.new / folder / name).read_text(encoding="utf-8-sig").strip()
                self.assertTrue(value)
                self.assertNotIn(value, result.stdout)
                self.assertNotIn(value, result.stderr)
        self.assertNotEqual(
            (self.new / "ClubApp" / "session.secret").read_bytes(),
            (self.new / "ToernooiApp" / "session.secret").read_bytes()
        )

    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell.exe"), "Windows PowerShell required")
    def test_setup_fails_if_storage_root_is_not_a_directory(self):
        source = Path(__file__).resolve().parents[2] / "setup_windows.ps1"
        script = self.root / "setup_windows.ps1"
        shutil.copyfile(source, script)
        blocked = self.root / "blocked"
        blocked.write_text("unchanged", encoding="utf-8")
        env = self.env.copy()
        env["BILJART_STORAGE_ROOT"] = str(blocked)
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", str(script), "-AppName", "BiljartClubApp", "-MigrationOnly", "-Installed"],
            env=env, capture_output=True, text=True
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(blocked.read_text(encoding="utf-8"), "unchanged")
        self.assertEqual((self.old / "Backups" / "club.db").read_text(), "club-backup")


if __name__ == "__main__":
    unittest.main()
