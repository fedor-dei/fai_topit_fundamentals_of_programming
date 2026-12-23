"""Модели предметной области CourseTracker."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from collections.abc import Iterator
from math import isfinite

from .exceptions import ValidationError


@dataclass
class Laboratory:
    """Лабораторная работа учебного курса."""

    laboratory_id: str
    title: str
    max_score: float
    deadline: datetime
    description: str = ""
    tags: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not isinstance(self.laboratory_id, str) or not self.laboratory_id.strip():
            raise ValidationError("Идентификатор лабораторной работы не может быть пустым")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValidationError("Название лабораторной работы не может быть пустым")
        if isinstance(self.max_score, bool) or not isinstance(self.max_score, (int, float)):
            raise TypeError("Максимальный результат должен быть числом")
        if not isfinite(self.max_score) or self.max_score <= 0:
            raise ValidationError("Максимальный результат должен быть положительным конечным числом")
        if not isinstance(self.deadline, datetime):
            raise TypeError("Срок сдачи должен быть объектом datetime")
        if not isinstance(self.description, str):
            raise TypeError("Описание лабораторной работы должно быть строкой")
        if isinstance(self.tags, str) or not isinstance(self.tags, (set, frozenset, list, tuple)):
            raise TypeError("Теги должны передаваться набором строк")
        if any(not isinstance(tag, str) for tag in self.tags):
            raise TypeError("Каждый тег должен быть строкой")
        if any(not tag.strip() for tag in self.tags):
            raise ValidationError("Тег не может быть пустым")

        self.laboratory_id = self.laboratory_id.strip()
        self.title = self.title.strip()
        self.description = self.description.strip()
        self.tags = {tag.strip().casefold() for tag in self.tags}


@dataclass
class Submission:
    """Попытка сдачи лабораторной работы.

    maximum_score нужен для проверки объекта без обращения к Course.
    При создании напрямую он равен 100; Course передаёт максимум конкретной работы.
    """

    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""
    submitted_at: datetime = field(default_factory=datetime.now)
    status: str = "submitted"
    maximum_score: float = field(default=100.0, repr=False, compare=False)

    STATUSES = frozenset({"submitted", "accepted", "rejected"})

    def __post_init__(self) -> None:
        if not isinstance(self.student_id, str) or not self.student_id.strip():
            raise ValidationError("Идентификатор студента не может быть пустым")
        if not isinstance(self.laboratory_id, str) or not self.laboratory_id.strip():
            raise ValidationError("Идентификатор лабораторной работы не может быть пустым")
        if not isinstance(self.attempt, int) or isinstance(self.attempt, bool) or self.attempt <= 0:
            raise ValidationError("Номер попытки должен быть положительным целым числом")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)):
            raise TypeError("Оценка должна быть числом")
        if isinstance(self.maximum_score, bool) or not isinstance(self.maximum_score, (int, float)):
            raise TypeError("Максимальный результат должен быть числом")
        if not isfinite(self.maximum_score) or self.maximum_score <= 0:
            raise ValidationError("Максимальный результат должен быть положительным")
        if not isfinite(self.score) or not 0 <= self.score <= self.maximum_score:
            raise ValidationError(
                f"Оценка должна находиться в диапазоне от 0 до {self.maximum_score:g}"
            )
        if not isinstance(self.comment, str):
            raise TypeError("Комментарий должен быть строкой")
        if not isinstance(self.submitted_at, datetime):
            raise TypeError("Дата сдачи должна быть объектом datetime")
        if self.status not in self.STATUSES:
            raise ValidationError("Статус должен быть submitted, accepted или rejected")

        self.student_id = self.student_id.strip()
        self.laboratory_id = self.laboratory_id.strip()
        self.comment = self.comment.strip()

    def set_status(self, status: str) -> None:
        if status not in self.STATUSES:
            raise ValidationError("Статус должен быть submitted, accepted или rejected")
        self.status = status


class Student:
    """Студент курса и его история попыток сдачи."""

    def __init__(
        self,
        student_id: str,
        full_name: str,
        group: str = "Не указана",
        registration_date: datetime | None = None,
        is_active: bool = True,
    ) -> None:
        if not self.is_valid_student_id(student_id):
            raise ValidationError("Некорректный идентификатор студента")
        if not isinstance(full_name, str) or not full_name.strip():
            raise ValidationError("Имя студента не может быть пустым")
        if not isinstance(group, str):
            raise TypeError("Учебная группа должна быть строкой")
        if registration_date is not None and not isinstance(registration_date, datetime):
            raise TypeError("Дата регистрации должна быть объектом datetime")
        if not isinstance(is_active, bool):
            raise TypeError("Признак активности должен быть bool")

        self.student_id = student_id.strip()
        self.full_name = full_name.strip()
        self.group = group.strip() or "Не указана"
        self.registration_date = registration_date or datetime.now()
        self.is_active = is_active
        self._submissions: list[Submission] = []

    def deactivate(self) -> None:
        self.is_active = False

    def activate(self) -> None:
        self.is_active = True

    def add_submission(self, submission: Submission) -> None:
        if not isinstance(submission, Submission):
            raise TypeError("Ожидается объект Submission")
        if submission.student_id != self.student_id:
            raise ValidationError("Работа принадлежит другому студенту")
        if any(
            old.laboratory_id == submission.laboratory_id and old.attempt == submission.attempt
            for old in self._submissions
        ):
            raise ValidationError("Такая попытка уже зарегистрирована")
        self._submissions.append(submission)

    @property
    def submissions(self) -> tuple[Submission, ...]:
        return tuple(self._submissions)

    @property
    def average_score(self) -> float:
        return sum(item.score for item in self._submissions) / len(self._submissions) if self._submissions else 0.0

    def best_score(self, laboratory_id: str) -> float | None:
        return max(
            (item.score for item in self._submissions if item.laboratory_id == laboratory_id),
            default=None,
        )

    def __len__(self) -> int:
        return len(self._submissions)

    def __iter__(self) -> Iterator[Submission]:
        return iter(self._submissions)

    def __str__(self) -> str:
        return f"Студент: {self.full_name}, ID: {self.student_id}, попыток: {len(self)}"

    def __repr__(self) -> str:
        return f"Student(student_id={self.student_id!r}, full_name={self.full_name!r}, submissions={self._submissions!r})"

    @staticmethod
    def is_valid_student_id(student_id: str) -> bool:
        return (
            isinstance(student_id, str)
            and bool(student_id.strip())
            and not any(char.isspace() for char in student_id)
        )

    def get_sorted_submissions(self) -> tuple[Submission, ...]:
        return tuple(sorted(self._submissions, key=lambda item: (item.attempt, item.score)))
