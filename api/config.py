"""Application configuration and data directories.

Local-first by design: all uploaded STL files live in a workspace data
directory and are never sent to any external service.
"""
import os
from pathlib import Path

# Repo root (parent of the api/ package).
ROOT_DIR = Path(__file__).resolve().parent.parent

# Data directory: overridable, defaults to api/data inside the workspace.
DATA_DIR = Path(os.environ.get("DENTAL_FIXER_DATA", str(ROOT_DIR / "api" / "data")))

UPLOAD_DIR = DATA_DIR / "uploads"
RESULTS_DIR = DATA_DIR / "results"
DB_PATH = DATA_DIR / "dental_fixer.db"

# Built frontend (Vite output).
DIST_DIR = ROOT_DIR / "dist"

# Defaults used when the settings table has no row yet.
DEFAULT_SETTINGS = {
    "max_gap": 0.10,          # mm
    "repair_level": "Medium",  # Low | Medium | High
    "voxel_resolution": 0.02,  # mm
}

MAX_UPLOAD_BYTES = 512 * 1024 * 1024  # 512 MB safety cap


def ensure_dirs() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
