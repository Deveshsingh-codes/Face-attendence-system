from __future__ import annotations

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*args, **kwargs):
        return False

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DATA_DIR = BASE_DIR / "data"
FACES_DIR = DATA_DIR / "faces"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"
DB_PATH = DATA_DIR / "attendance.db"
CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
FACE_THRESHOLD = float(os.getenv("FACE_THRESHOLD", "75"))
SAMPLE_COUNT = int(os.getenv("FACE_SAMPLE_COUNT", "12"))


def ensure_directories() -> None:
    for directory in (DATA_DIR, FACES_DIR, REPORTS_DIR, LOGS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
