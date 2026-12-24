import csv
import io
import math
import os
import tempfile

from app.paths import MEMBER_SNAPSHOT_PATH


MAX_SNAPSHOT_BYTES = 1_048_576
MAX_PLAYERS = 500


def parse_players_csv(content, allow_empty=False):
    if len(content) > MAX_SNAPSHOT_BYTES:
        raise ValueError("Het CSV-bestand is groter dan 1 MB.")

    text = content.decode("utf-8-sig")
    first_line = text.splitlines()[0] if text.splitlines() else ""
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    headers = {
        str(header or "").strip().lower(): header
        for header in (reader.fieldnames or [])
    }
    name_header = headers.get("name") or headers.get("naam")
    libre_header = headers.get("avg_libre")
    band_header = headers.get("avg_band")
    if not name_header or not libre_header or not band_header:
        raise ValueError("CSV moet de kolommen name, avg_libre en avg_band bevatten.")

    players = []
    for row_number, row in enumerate(reader, start=2):
        if row_number > MAX_PLAYERS + 1:
            raise ValueError(f"Het CSV-bestand mag maximaal {MAX_PLAYERS} spelers bevatten.")
        name = " ".join((row.get(name_header) or "").split())
        avg_libre = parse_player_average(row.get(libre_header))
        avg_band = parse_player_average(row.get(band_header))
        if not name or len(name) > 100 or avg_libre is None or avg_band is None:
            raise ValueError(f"Ongeldige naam of moyenne op CSV-regel {row_number}.")
        players.append((name, avg_libre, avg_band))

    if not players and not allow_empty:
        raise ValueError("Het CSV-bestand bevat geen spelers.")
    return players


def write_member_snapshot(players, path=MEMBER_SNAPSHOT_PATH):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    descriptor, temporary_path = tempfile.mkstemp(
        prefix=".toernooi_spelers_",
        suffix=".tmp",
        dir=directory
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8-sig", newline="") as file_handle:
            writer = csv.writer(file_handle)
            writer.writerow(["name", "avg_libre", "avg_band"])
            for player in players:
                writer.writerow([
                    player["name"],
                    player["avg_libre"] if player["avg_libre"] is not None else 0.5,
                    player["avg_band"] if player["avg_band"] is not None else 0.5
                ])
            file_handle.flush()
            os.fsync(file_handle.fileno())
        os.replace(temporary_path, path)
    except Exception:
        try:
            os.unlink(temporary_path)
        except OSError:
            pass
        raise


def sync_member_snapshot(conn, path=MEMBER_SNAPSHOT_PATH):
    try:
        with open(path, "rb") as file_handle:
            content = file_handle.read(MAX_SNAPSHOT_BYTES + 1)
    except FileNotFoundError:
        return False

    players = parse_players_csv(content, allow_empty=True)
    try:
        conn.execute("BEGIN")
        conn.execute("DELETE FROM players")
        conn.executemany(
            "INSERT INTO players (name, avg_libre, avg_band) VALUES (?, ?, ?)",
            players
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return True


def upsert_players(conn, players):
    added = 0
    updated = 0
    try:
        conn.execute("BEGIN")
        for player in players:
            existing = conn.execute(
                "SELECT 1 FROM players WHERE name=?",
                (player[0],)
            ).fetchone()
            conn.execute("""
                INSERT INTO players (name, avg_libre, avg_band) VALUES (?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    avg_libre=excluded.avg_libre,
                    avg_band=excluded.avg_band
            """, player)
            if existing:
                updated += 1
            else:
                added += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return added, updated


def parse_player_average(value):
    try:
        average = float(value)
    except (TypeError, ValueError):
        return None
    return average if math.isfinite(average) and average >= 0 else None
