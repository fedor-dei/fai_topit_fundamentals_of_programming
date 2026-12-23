"""Сериализация и атомарное хранение состояния курса."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json
import os
from typing import Any

from .models import Student, Laboratory, Submission
from .course import Course
from .journal import (
    CourseEvent,
    SubmissionEvent,
    SubmissionStatusEvent,
    StudentEvent,
    AttendanceEvent,
    CommentEvent,
    DeadlineEvent,
)
from .config import STATE_FILE
from .exceptions import PersistenceError


def event_to_dict(event: CourseEvent) -> dict[str, Any]:
    """Преобразует событие журнала в JSON-совместимый словарь."""
    data: dict[str, Any] = {"created_at": event.created_at.isoformat()}

    if isinstance(event, SubmissionEvent):
        data.update({
            "type": "submission",
            "student_id": event.submission.student_id,
            "laboratory_id": event.submission.laboratory_id,
            "attempt": event.submission.attempt,
        })
    elif isinstance(event, SubmissionStatusEvent):
        data.update({
            "type": "submission_status",
            "student_id": event.submission.student_id,
            "laboratory_id": event.submission.laboratory_id,
            "attempt": event.submission.attempt,
            "status": event.status,
            "comment": event.comment,
        })
    elif isinstance(event, StudentEvent):
        data.update({"type": "student", "student_id": event.student_id, "action": event.action})
    elif isinstance(event, AttendanceEvent):
        data.update({
            "type": "attendance",
            "student_id": event.student_id,
            "lesson_name": event.lesson_name,
            "present": event.present,
        })
    elif isinstance(event, CommentEvent):
        data.update({"type": "comment", "student_id": event.student_id, "comment": event.comment})
    elif isinstance(event, DeadlineEvent):
        data.update({
            "type": "deadline",
            "student_id": event.student_id,
            "laboratory_id": event.laboratory_id,
            "deadline": event.deadline.isoformat(),
        })
    else:
        raise TypeError(f"Неподдерживаемый тип события: {type(event).__name__}")
    return data


def course_to_dict(course: Course) -> dict[str, Any]:
    """Преобразует курс в словарь для сохранения."""
    return {
        "journal": [event_to_dict(event) for event in course.journal],
        "laboratories": [
            {
                "laboratory_id": lab.laboratory_id,
                "title": lab.title,
                "max_score": lab.max_score,
                "deadline": lab.deadline.isoformat(),
                "description": lab.description,
                "tags": sorted(lab.tags),
            }
            for lab in course._laboratories.values()
        ],
        "students": [
            {
                "student_id": student.student_id,
                "full_name": student.full_name,
                "group": student.group,
                "registration_date": student.registration_date.isoformat(),
                "is_active": student.is_active,
                "submissions": [
                    {
                        "student_id": submission.student_id,
                        "laboratory_id": submission.laboratory_id,
                        "attempt": submission.attempt,
                        "score": submission.score,
                        "comment": submission.comment,
                        "submitted_at": submission.submitted_at.isoformat(),
                        "status": submission.status,
                    }
                    for submission in student.submissions
                ],
            }
            for student in course
        ],
    }


def event_from_dict(data: dict[str, Any], course: Course) -> CourseEvent:
    """Восстанавливает событие и связывает его с объектами курса."""
    if not isinstance(data, dict):
        raise ValueError("Некорректное событие журнала")
    event_type = data["type"]
    created_at = datetime.fromisoformat(data["created_at"])

    if event_type in ("submission", "submission_status"):
        submission = course.get_submission(
            data["student_id"], data["laboratory_id"], int(data["attempt"])
        )
        if event_type == "submission":
            return SubmissionEvent(submission, created_at)
        return SubmissionStatusEvent(
            submission, data["status"], data.get("comment", ""), created_at
        )
    if event_type == "student":
        return StudentEvent(data["student_id"], data["action"], created_at)
    if event_type == "attendance":
        return AttendanceEvent(
            data["student_id"], data["lesson_name"], data["present"], created_at
        )
    if event_type == "comment":
        return CommentEvent(data["student_id"], data["comment"], created_at)
    if event_type == "deadline":
        return DeadlineEvent(
            data["student_id"],
            data["laboratory_id"],
            datetime.fromisoformat(data["deadline"]),
            created_at,
        )
    raise ValueError(f"Неизвестный тип события: {event_type}")


def course_from_dict(data: dict[str, Any]) -> Course:
    """Восстанавливает курс из словаря без дублирования событий журнала."""
    if not isinstance(data, dict):
        raise ValueError("Некорректный формат файла состояния")

    course = Course()
    for item in data.get("laboratories", []):
        lab = Laboratory(
            laboratory_id=item["laboratory_id"],
            title=item["title"],
            max_score=item["max_score"],
            deadline=datetime.fromisoformat(item["deadline"]),
            description=item.get("description", ""),
            tags=set(item.get("tags", [])),
        )
        course.add_laboratory(lab)

    for item in data.get("students", []):
        student = Student(
            student_id=item["student_id"],
            full_name=item["full_name"],
            group=item.get("group", "Не указана"),
            registration_date=datetime.fromisoformat(item["registration_date"]),
            is_active=item.get("is_active", True),
        )
        course.add_student(student, record_event=False)

        for submission_data in item.get("submissions", []):
            laboratory = course.get_laboratory(submission_data["laboratory_id"])
            submission = Submission(
                student_id=submission_data.get("student_id", student.student_id),
                laboratory_id=submission_data["laboratory_id"],
                attempt=int(submission_data["attempt"]),
                score=submission_data["score"],
                comment=submission_data.get("comment", ""),
                submitted_at=datetime.fromisoformat(submission_data["submitted_at"]),
                status=submission_data.get("status", "submitted"),
                maximum_score=laboratory.max_score,
            )
            student.add_submission(submission)

    # В старых сохранениях событие регистрации могло отсутствовать или
    # дублироваться из-за прежнего алгоритма загрузки. Нормализуем только
    # события регистрации, сохраняя порядок остальных событий журнала.
    registered_ids: set[str] = set()
    if "journal" in data:
        for event_data in data.get("journal", []):
            event = event_from_dict(event_data, course)
            if isinstance(event, StudentEvent) and event.action == "registered":
                if event.student_id in registered_ids:
                    continue
                registered_ids.add(event.student_id)
            course.journal.add_event(event)

    for student in course:
        if student.student_id not in registered_ids:
            course.journal.add_event(StudentEvent(student.student_id, "registered"))
        if "journal" not in data:
            for submission in student.submissions:
                course.journal.add_event(SubmissionEvent(submission))

    return course


def save_course(course: Course, path: str | Path = STATE_FILE) -> None:
    """Атомарно сохраняет состояние через временный файл."""
    target = Path(path)
    temporary = target.with_name(target.name + ".tmp")
    target.parent.mkdir(parents=True, exist_ok=True)
    data = course_to_dict(course)

    try:
        with temporary.open("w", encoding="utf-8", newline="") as file:
            json.dump(data, file, ensure_ascii=False, indent=4)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, target)
    except (OSError, TypeError, ValueError) as error:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise PersistenceError(f"Не удалось сохранить состояние: {error}") from error


def load_course(path: str | Path = STATE_FILE) -> Course:
    """Загружает сохранённое состояние или создаёт пустой курс."""
    source = Path(path)
    if not source.exists():
        return Course()
    try:
        with source.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return course_from_dict(data)
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        raise PersistenceError(f"Не удалось загрузить состояние: {error}") from error
