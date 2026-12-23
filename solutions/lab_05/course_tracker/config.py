"""Настройки приложения."""

import os
from pathlib import Path

STATE_FILE = Path(os.environ.get("COURSE_TRACKER_STATE", "data/course_state.json"))
LOG_FILE = Path(os.environ.get("COURSE_TRACKER_LOG", "logs/course_tracker.log"))
