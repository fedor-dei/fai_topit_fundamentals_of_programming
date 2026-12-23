"""Исключения предметной области CourseTracker."""


class CourseTrackerError(Exception):
    """Базовая ошибка приложения."""


class ValidationError(CourseTrackerError, ValueError):
    """Некорректные данные модели или команды."""


class DuplicateEntityError(ValidationError):
    """Попытка зарегистрировать уже существующий объект."""


class EntityNotFoundError(CourseTrackerError, KeyError):
    """Запрошенный студент, лабораторная или попытка не найдены."""


class PersistenceError(CourseTrackerError):
    """Ошибка чтения или записи состояния курса."""


class TransactionError(CourseTrackerError):
    """Ошибка выполнения транзакции."""
