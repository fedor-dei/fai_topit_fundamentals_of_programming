from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from collections.abc import Iterator, Callable

from .models import Submission
class CourseEvent(ABC):
    """Базовый абстрактный класс события учебного курса."""

    def __init__(self, created_at: datetime | None = None) -> None:
        """Сохраняет время создания события."""
        self._created_at = created_at or datetime.now()

    @property
    def created_at(self) -> datetime:
        """Возвращает время создания события."""
        return self._created_at

    @property
    @abstractmethod
    def student_id(self) -> str:
        """Возвращает идентификатор студента."""
        pass

    @abstractmethod
    def describe(self) -> str:
        """Возвращает текстовое описание события."""
        pass


class SubmissionEvent(CourseEvent):
    """Событие сдачи лабораторной работы студентом."""

    def __init__(
        self,
        submission: Submission,
        created_at: datetime | None = None
    ) -> None:
        """Создаёт событие сдачи лабораторной работы."""
        super().__init__(created_at)
        self.submission = submission

    @property
    def student_id(self) -> str:
        """Возвращает идентификатор студента."""
        return self.submission.student_id

    def describe(self) -> str:
        """Возвращает описание события сдачи работы."""
        return (
            f"Студент {self.student_id} сдал "
            f"{self.submission.laboratory_id}, "
            f"попытка №{self.submission.attempt}, "
            f"оценка: {self.submission.score}"
        )


class SubmissionStatusEvent(CourseEvent):
    """Событие изменения статуса попытки сдачи."""

    def __init__(
        self,
        submission: Submission,
        status: str,
        comment: str = "",
        created_at: datetime | None = None
    ) -> None:
        super().__init__(created_at)

        if status not in ("accepted", "rejected"):
            raise ValueError("Недопустимый статус попытки")

        self.submission = submission
        self.status = status
        self.comment = comment

    @property
    def student_id(self) -> str:
        return self.submission.student_id

    def describe(self) -> str:
        result = (
            f"Попытка №{self.submission.attempt} "
            f"работы {self.submission.laboratory_id} "
            f"студента {self.student_id}: "
            f"{self.status}"
        )

        if self.comment:
            result += f". Комментарий: {self.comment}"

        return result


class StudentEvent(CourseEvent):
    """Событие регистрации или изменения статуса студента."""

    def __init__(
        self,
        student_id: str,
        action: str,
        created_at: datetime | None = None
    ) -> None:
        super().__init__(created_at)

        allowed_actions = {
            "registered",
            "activated",
            "deactivated"
        }

        if action not in allowed_actions:
            raise ValueError("Неизвестное действие со студентом")

        self._student_id = student_id
        self.action = action

    @property
    def student_id(self) -> str:
        return self._student_id

    def describe(self) -> str:
        descriptions = {
            "registered": "зарегистрирован",
            "activated": "активирован",
            "deactivated": "деактивирован"
        }

        return (
            f"Студент {self.student_id} "
            f"{descriptions[self.action]}."
        )


class AttendanceEvent(CourseEvent):
    """Событие посещения занятия студентом."""

    def __init__(
        self,
        student_id: str,
        lesson_name: str,
        present: bool,
        created_at: datetime | None = None
    ) -> None:
        """Создаёт событие посещения занятия."""
        super().__init__(created_at)
        self._student_id = student_id
        self.lesson_name = lesson_name
        self.present = present

    @property
    def student_id(self) -> str:
        """Возвращает идентификатор студента."""
        return self._student_id

    def describe(self) -> str:
        """Возвращает описание посещения занятия."""
        status = "присутствовал" if self.present else "отсутствовал"

        return (
            f"Студент {self.student_id} {status} "
            f"на занятии «{self.lesson_name}»"
        )


class CommentEvent(CourseEvent):
    """Событие текстовой обратной связи студенту."""

    def __init__(
        self,
        student_id: str,
        comment: str,
        created_at: datetime | None = None
    ) -> None:
        """Создаёт событие с комментарием."""
        super().__init__(created_at)
        self._student_id = student_id
        self.comment = comment

    @property
    def student_id(self) -> str:
        """Возвращает идентификатор студента."""
        return self._student_id

    def describe(self) -> str:
        """Возвращает описание события с комментарием."""
        return (
            f"Комментарий для студента {self.student_id}: "
            f"{self.comment}"
        )


class CourseJournal:
    """Хранит события учебного курса."""

    def __init__(self) -> None:
        """Создаёт пустой журнал."""
        self._events: list[CourseEvent] = []

    def add_event(self, event: CourseEvent) -> None:
        """Добавляет событие в журнал с проверкой типа."""
        if not isinstance(event, CourseEvent):
            raise TypeError("В журнал можно добавлять только CourseEvent")
        self._events.append(event)

    def __len__(self) -> int:
        """Возвращает количество событий."""
        return len(self._events)

    def __iter__(self) -> Iterator[CourseEvent]:
        """Возвращает итератор по событиям."""
        return iter(self._events)

    def __getitem__(
        self,
        index: int | slice
    ) -> CourseEvent | list[CourseEvent]:
        """Возвращает событие по индексу или список событий по срезу."""
        return self._events[index]

    def __str__(self) -> str:
        """Возвращает человекочитаемое содержимое журнала."""
        return "\n".join(
            event.describe() for event in self._events
        )

    def __repr__(self) -> str:
        """Возвращает отладочное представление журнала."""
        return f"CourseJournal(events={len(self._events)})"

    def events_for_student(self, student_id: str) -> Iterator[CourseEvent]:
        """Возвращает события указанного студента."""
        for event in self._events:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type[CourseEvent]) -> Iterator[CourseEvent]:
        """Возвращает события указанного класса."""
        for event in self._events:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict[str, object]:
        """Возвращает сводную статистику журнала."""

        by_type: dict[str, int] = {}
        by_student: dict[str, int] = {}

        for event in self._events:
            # Считаем события каждого типа
            event_name = type(event).__name__
            by_type[event_name] = by_type.get(event_name, 0) + 1

            # Считаем события каждого студента
            student_id = event.student_id
            by_student[student_id] = by_student.get(student_id, 0) + 1

        return {
            "total_events": len(self._events),
            "by_type": by_type,
            "by_student": by_student
        }


class ScoreView:
    """Предоставляет ленивый просмотр оценок из журнала."""

    def __init__(self, journal: CourseJournal) -> None:
        """Сохраняет ссылку на журнал."""
        self._journal = journal

    def __iter__(self) -> Iterator[float]:
        """Возвращает оценки из событий сдачи лабораторных."""
        for event in self._journal:
            if isinstance(event, SubmissionEvent):
                yield event.submission.score


def render_timeline(events) -> str:
    """Формирует временную шкалу, вызывая describe() у каждого события."""
    ordered_events = sorted(events, key=lambda event: event.created_at)

    return "\n".join(
        f"{event.created_at:%Y-%m-%d %H:%M:%S} | {event.describe()}" for event in ordered_events
    )


class DeadlineEvent(CourseEvent):
    """Событие, обозначающее срок сдачи лабораторной работы."""

    def __init__(
        self,
        student_id: str,
        laboratory_id: str,
        deadline: datetime,
        created_at: datetime | None = None
    ) -> None:
        """Создаёт событие с информацией о сроке сдачи."""
        super().__init__(created_at)
        self._student_id = student_id
        self.laboratory_id = laboratory_id
        self.deadline = deadline

    @property
    def student_id(self) -> str:
        """Возвращает идентификатор студента."""
        return self._student_id

    def describe(self) -> str:
        """Возвращает описание срока сдачи лабораторной."""
        return (
            f"Для студента {self.student_id} установлен срок сдачи "
            f"{self.laboratory_id}: "
            f"{self.deadline:%Y-%m-%d %H:%M}"
        )


class FilteredJournalView:
    """Ленивое представление журнала с фильтрацией событий."""

    def __init__(
        self,
        journal: CourseJournal,
        predicate: Callable[[CourseEvent], bool]
    ) -> None:
        """Сохраняет журнал и функцию-фильтр."""
        self._journal = journal
        self._predicate = predicate

    def __iter__(self) -> Iterator[CourseEvent]:
        """Возвращает события, прошедшие фильтрацию."""
        for event in self._journal:
            if self._predicate(event):
                yield event


