from datetime import datetime

import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Laboratory, Student, Submission


def test_student_is_created():
    student = Student("s001", "Анна Смирнова", "P3120")

    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.group == "P3120"
    assert student.is_active is True


def test_student_rejects_empty_id():
    with pytest.raises(ValidationError):
        Student("", "Анна Смирнова", "P3120")


def test_student_rejects_id_with_spaces():
    with pytest.raises(ValidationError):
        Student("s 001", "Анна Смирнова", "P3120")


def test_student_rejects_empty_name():
    with pytest.raises(ValidationError):
        Student("s001", "  ", "P3120")


def test_laboratory_is_created_and_normalizes_tags():
    laboratory = Laboratory(
        "lab_01",
        "Базовые типы",
        100,
        datetime(2026, 10, 15),
        description=" Основы Python ",
        tags={"Python", " TYPES ", "python"},
    )

    assert laboratory.laboratory_id == "lab_01"
    assert laboratory.description == "Основы Python"
    assert laboratory.tags == {"python", "types"}


def test_laboratory_rejects_non_positive_max_score():
    with pytest.raises(ValidationError):
        Laboratory(
            "lab_01",
            "Базовые типы",
            0,
            datetime(2026, 10, 15)
        )


def test_laboratory_rejects_empty_tag():
    with pytest.raises(ValidationError):
        Laboratory(
            "lab_01",
            "Базовые типы",
            100,
            datetime(2026, 10, 15),
            tags={"python", " "}
        )


def test_submission_rejects_score_above_maximum():
    with pytest.raises(ValidationError):
        Submission("s001", "lab_01", 1, 101)


def test_submission_accepts_custom_laboratory_maximum():
    submission = Submission(
        "s001",
        "lab_02",
        1,
        120,
        maximum_score=150
    )

    assert submission.score == 120
    assert submission.maximum_score == 150