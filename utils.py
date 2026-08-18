from __future__ import annotations

import logging
import re
from datetime import datetime

from config import ensure_directories


def setup_logging() -> None:
    ensure_directories()
    logging.basicConfig(
        filename=str(__import__('config').LOGS_DIR / 'app.log'),
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
        encoding='utf-8',
    )


def valid_email(value: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()))


def now_values() -> tuple[str, str]:
    current = datetime.now()
    return current.strftime('%Y-%m-%d'), current.strftime('%H:%M:%S')
