"""Совместимый запускатель старого имени файла.

Основной способ запуска проекта: python -m course_tracker
"""

from course_tracker import *  # noqa: F401,F403
from course_tracker.cli import run_cli

if __name__ == "__main__":
    run_cli()
