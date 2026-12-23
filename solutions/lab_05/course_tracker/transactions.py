"""Контекстный менеджер транзакций для состояния курса."""

from __future__ import annotations

import logging
from typing import Type

from .course import Course


class CourseTransaction:
    """Создаёт снимок при входе и откатывает курс при исключении."""

    def __init__(self, course: Course, snapshot: Course | None = None) -> None:
        self.course = course
        self._snapshot: Course | None = snapshot

    def __enter__(self) -> "CourseTransaction":
        if self._snapshot is None:
            self._snapshot = self.course.create_snapshot()
        return self

    def __exit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object | None,
    ) -> bool:
        if exc_type is not None and self._snapshot is not None:
            self.course.restore_snapshot(self._snapshot)
            logging.getLogger("course_tracker").error(
                "Транзакция отменена из-за ошибки: %s", exc_value
            )
        return False
