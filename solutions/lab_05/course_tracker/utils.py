"""Общие инженерные утилиты."""

from __future__ import annotations

from functools import wraps
import logging
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


def log_operation(function: F) -> F:
    """Логирует успешные операции и исключения без изменения результата."""
    @wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        logger = logging.getLogger("course_tracker")
        try:
            result = function(*args, **kwargs)
        except Exception:
            logger.exception("Операция %s завершилась ошибкой", function.__qualname__)
            raise
        logger.info("Операция %s выполнена", function.__qualname__)
        return result

    return wrapper  # type: ignore[return-value]
