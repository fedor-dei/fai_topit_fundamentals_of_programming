from datetime import datetime

import pytest

from course_tracker.course import Course
from course_tracker.exceptions import DuplicateEntityError, ValidationError
from course_tracker.models import Laboratory, Student
from course_tracker.storage import course_from_dict, course_to_dict
from course_tracker.transactions import CourseTransaction


def create_course():
    course = Course()

    course.add_student(
        Student("s001", "Анна Смирнова", "P3120")
    )

    course.add_laboratory(
        Laboratory(
            "lab_01",
            "Базовые типы",
            100,
            datetime(2026, 10, 15),
            tags={"python"}
        )
    )

    course.add_laboratory(
        Laboratory(
            "lab_02",
            "Коллекции",
            100,
            datetime(2026, 10, 20),
            tags={"python"}
        )
    )

    return course


def test_course_rejects_duplicate_student_id():
    course = Course()

    course.add_student(
        Student("s001", "Анна Смирнова", "P3120")
    )

    with pytest.raises(DuplicateEntityError):
        course.add_student(
            Student("s001", "Иван Петров", "P3120")
        )


def test_course_rejects_score_above_laboratory_maximum():
    course = create_course()

    with pytest.raises(ValidationError):
        course.submit("s001", "lab_01", 101)


def test_multiple_attempts_and_best_score():
    course = create_course()

    first = course.submit("s001", "lab_01", 70)
    second = course.submit("s001", "lab_01", 92)

    assert first.attempt == 1
    assert second.attempt == 2

    assert course.get_student(
        "s001"
    ).best_score("lab_01") == 92


def test_student_average_score_uses_all_attempts():
    course = create_course()

    course.submit("s001", "lab_01", 70)
    course.submit("s001", "lab_01", 90)

    assert course.get_student(
        "s001"
    ).average_score == pytest.approx(80.0)


def test_missing_laboratories_contains_unaccepted_work():
    course = create_course()

    course.submit("s001", "lab_01", 90)

    first_attempt = course.get_submission(
        "s001",
        "lab_01",
        1
    )

    first_attempt.set_status("accepted")

    assert [
        lab.laboratory_id
        for lab in course.missing_laboratories("s001")
    ] == ["lab_02"]


def test_snapshot_is_independent_and_transaction_rolls_back():
    course = create_course()

    snapshot = course.create_snapshot()

    course.submit("s001", "lab_01", 88)

    assert len(course.get_student("s001")) == 1

    course.restore_snapshot(snapshot)

    assert len(course.get_student("s001")) == 0

    with pytest.raises(RuntimeError):
        with CourseTransaction(course):
            course.submit("s001", "lab_01", 75)
            raise RuntimeError("искусственная ошибка")

    assert len(course.get_student("s001")) == 0


def test_serialization_round_trip_does_not_duplicate_journal_events():
    course = create_course()

    course.submit("s001", "lab_01", 86)

    original_events = len(course.journal)

    restored = course_from_dict(
        course_to_dict(course)
    )

    assert len(restored.journal) == original_events
    assert len(restored.get_student("s001")) == 1

    assert restored.get_submission(
        "s001",
        "lab_01",
        1
    ).score == 86


def test_loader_normalizes_duplicate_or_missing_registration_events():
    course = create_course()

    payload = course_to_dict(course)
    payload["journal"].append(dict(payload["journal"][0]))

    restored = course_from_dict(payload)

    registration_events = [
        event
        for event in restored.journal
        if event.__class__.__name__ == "StudentEvent"
        and event.action == "registered"
    ]

    assert len(registration_events) == 1

    legacy_payload = course_to_dict(course)
    del legacy_payload["journal"]

    legacy_restored = course_from_dict(legacy_payload)

    legacy_registration_events = [
        event
        for event in legacy_restored.journal
        if event.__class__.__name__ == "StudentEvent"
        and event.action == "registered"
    ]

    assert len(legacy_registration_events) == 1