from __future__ import annotations

import logging
from pathlib import Path

from config import REPORTS_DIR

logger = logging.getLogger(__name__)
COLUMNS = ['name', 'roll_number', 'class_section', 'attendance_date', 'attendance_time', 'status']


def export_rows(rows, extension: str) -> Path:
    import pandas as pd

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame([dict(row) for row in rows])
    for column in COLUMNS:
        if column not in frame:
            frame[column] = ''
    frame = frame[COLUMNS]
    path = REPORTS_DIR / f'attendance_{pd.Timestamp.now():%Y%m%d_%H%M%S}.{extension}'
    if extension == 'csv':
        frame.to_csv(path, index=False)
    else:
        frame.to_excel(path, index=False, engine='openpyxl')
    return path
