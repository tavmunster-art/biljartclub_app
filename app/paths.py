import os
import shutil
import sys
from pathlib import Path


def get_base_dir():
    configured = os.environ.get("BILJART_DATA_DIR")
    if configured:
        return os.path.abspath(configured)

    # In packaged mode use the executable directory, in source mode use project root.
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))

    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def get_user_data_dir():
    configured = os.environ.get("BILJART_USER_HOME_DIR")
    if configured:
        return os.path.abspath(configured)

    app_folder = "ToernooiApp" if os.environ.get("BILJART_APP_VARIANT") == "tournament" else "ClubApp"
    return os.path.join(STORAGE_ROOT, app_folder)


def get_storage_root():
    configured = os.environ.get("BILJART_STORAGE_ROOT")
    if configured:
        return os.path.abspath(configured)
    if os.name == "nt":
        return r"C:\BiljartClub"
    return os.path.join(str(Path.home()), "BiljartClub")


def _copy_if_missing(source, destination):
    if not os.path.isfile(source):
        return
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    try:
        with open(destination, "xb") as target:
            try:
                with open(source, "rb") as original:
                    shutil.copyfileobj(original, target)
            except Exception:
                target.close()
                os.unlink(destination)
                raise
    except FileExistsError:
        pass


def migrate_legacy_data(legacy_root, destination, tournament=False):
    legacy_app = os.path.join(legacy_root, "ToernooiApp") if tournament else legacy_root
    for folder in ("Backups", "Rapporten"):
        source_folder = os.path.join(legacy_app, folder)
        if not os.path.isdir(source_folder):
            continue
        for root, _dirs, files in os.walk(source_folder, followlinks=False):
            relative = os.path.relpath(root, source_folder)
            for filename in files:
                _copy_if_missing(
                    os.path.join(root, filename),
                    os.path.join(destination, folder, relative, filename)
                )
    for filename in ("coordinator.password", "session.secret"):
        _copy_if_missing(os.path.join(legacy_app, filename), os.path.join(destination, filename))


BASE_DIR = get_base_dir()
STORAGE_ROOT = get_storage_root()
USER_DATA_DIR = get_user_data_dir()
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
DB_PATH = os.path.join(INSTANCE_DIR, "biljart.db")
BACKUP_DIR = os.path.join(USER_DATA_DIR, "Backups")
REPORT_DIR = os.path.join(USER_DATA_DIR, "Rapporten")
MEMBER_SNAPSHOT_PATH = os.path.abspath(os.environ.get(
    "BILJART_MEMBER_SNAPSHOT_PATH",
    os.path.join(STORAGE_ROOT, "biljartspelers.csv")
))
PLAYERS_EXPORT_PATH = MEMBER_SNAPSHOT_PATH

legacy_root = os.path.join(str(Path.home()), "BiljartClup")
snapshot_candidates = [
    os.path.join(STORAGE_ROOT, "ClubApp", "biljartspelers.csv"),
    os.path.join(STORAGE_ROOT, "toernooi_spelers.csv"),
]
if not os.environ.get("BILJART_USER_HOME_DIR"):
    migrate_legacy_data(
        legacy_root,
        USER_DATA_DIR,
        tournament=os.environ.get("BILJART_APP_VARIANT") == "tournament"
    )
    snapshot_candidates.extend([
        os.path.join(legacy_root, "biljartspelers.csv"),
        os.path.join(legacy_root, "toernooi_spelers.csv"),
    ])

if not os.path.exists(MEMBER_SNAPSHOT_PATH):
    existing_snapshots = [path for path in snapshot_candidates if os.path.isfile(path)]
    if existing_snapshots:
        _copy_if_missing(max(existing_snapshots, key=os.path.getmtime), MEMBER_SNAPSHOT_PATH)

os.makedirs(INSTANCE_DIR, exist_ok=True)
os.makedirs(BACKUP_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)
