from __future__ import annotations

from collections.abc import Iterator, Callable
from math import isfinite
import copy
import logging

from .models import Student, Laboratory, Submission
from .journal import CourseJournal, SubmissionEvent, SubmissionStatusEvent, StudentEvent
from .exceptions import ValidationError, DuplicateEntityError, EntityNotFoundError
from .utils import log_operation

logger = logging.getLogger("course_tracker")
class Course:
    """Представляет учебный курс и зарегистрированных студентов."""

    def __init__(self) -> None:
        """Создаёт курс с пустым списком студентов."""
        self._students: dict[str, Student] = {}
        self._laboratories: dict[str, Laboratory] = {}
        self.journal = CourseJournal()

    @log_operation
    def add_student(self, student: Student, *, record_event: bool = True) -> None:
        """Добавляет студента; при обычной работе записывает событие регистрации."""
        if not isinstance(student, Student):
            raise TypeError("Ожидается объект Student")
        if student.student_id in self._students:
            raise DuplicateEntityError(f"Студент {student.student_id!r} уже зарегистрирован")

        self._students[student.student_id] = student
        if record_event:
            self.journal.add_event(StudentEvent(student.student_id, "registered"))

    def get_student(self, student_id: str) -> Student:
        """Возвращает студента по идентификатору."""
        if not isinstance(student_id, str) or not student_id.strip():
            raise ValidationError("Идентификатор студента не может быть пустым")
        try:
            return self._students[student_id.strip()]
        except KeyError:
            raise EntityNotFoundError(f"Студент {student_id!r} не зарегистрирован") from None

    @log_operation
    def add_laboratory(self, laboratory: Laboratory) -> None:
        """Регистрирует лабораторную работу на курсе."""
        if not isinstance(laboratory, Laboratory):
            raise TypeError("Ожидается объект Laboratory")
        if laboratory.laboratory_id in self._laboratories:
            raise DuplicateEntityError(
                f"Лабораторная работа {laboratory.laboratory_id!r} уже зарегистрирована"
            )
        self._laboratories[laboratory.laboratory_id] = laboratory

    def search_students(self, query: str) -> list[Student]:
        """Ищет студентов по ID, имени или группе."""

        query = query.strip().casefold()

        if not query:
            return []

        found = [
            student
            for student in self._students.values()
            if query in student.student_id.casefold()
            or query in student.full_name.casefold()
            or query in student.group.casefold()
        ]

        return sorted(
            found,
            key=lambda student: student.full_name.casefold()
        )

    def list_students(self, sort_by: str = "name") -> list[Student]:
        """Возвращает список студентов с выбранной сортировкой."""

        sort_keys: dict[str, Callable[[Student], tuple[str, ...]]] = {
            "name": lambda student: (
                student.full_name.casefold(),
                student.student_id.casefold()
            ),
            "group": lambda student: (
                student.group.casefold(),
                student.full_name.casefold(),
                student.student_id.casefold()
            ),
            "id": lambda student: (
                student.student_id.casefold(),
            )
        }

        sort_by = sort_by.casefold()

        if sort_by not in sort_keys:
            raise ValueError(
                "Сортировка должна быть name, group или id"
            )

        return sorted(
            self._students.values(),
            key=sort_keys[sort_by]
        )

    def get_laboratory(self, laboratory_id: str) -> Laboratory:
        """Возвращает лабораторную работу по идентификатору."""

        if not isinstance(laboratory_id, str) or not laboratory_id.strip():
            raise ValueError("Идентификатор не может быть пустым")

        laboratory_id = laboratory_id.strip()

        try:
            return self._laboratories[laboratory_id]
        except KeyError as error:
            raise EntityNotFoundError(
                f"Лабораторная работа {laboratory_id!r} не зарегистрирована"
            ) from error

    def search_laboratories(self, query: str) -> list[Laboratory]:
        """Ищет студентов по ID, имени или группе."""

        query = query.strip().casefold()

        if not query:
            return []

        found = [
            laboratory
            for laboratory in self._laboratories.values()
            if query in laboratory.laboratory_id.casefold()
               or query in laboratory.title.casefold()
               or query in laboratory.description.casefold()
               or any(query in tag for tag in laboratory.tags)
        ]

        return sorted(
            found,
            key=lambda laboratory: laboratory.title.casefold()
        )

    def list_laboratories(self) -> list[Laboratory]:
        """Возвращает список лабораторных работ, отсортированный по названию."""

        return sorted(
            self._laboratories.values(),
            key=lambda laboratory: (
                laboratory.title.casefold(),
                laboratory.laboratory_id.casefold()
            )
        )



    @log_operation
    def submit(
            self,
            student_id: str,
            laboratory_id: str,
            score: float,
            comment: str = ""
    ) -> Submission:

        student = self.get_student(student_id)
        laboratory = self.get_laboratory(laboratory_id)

        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise TypeError("Оценка должна быть числом")

        if not isfinite(score) or not 0 <= score <= laboratory.max_score:
            raise ValidationError("Оценка выходит за допустимые пределы")

        previous_attempts = (
            submission.attempt
            for submission in student.submissions
            if submission.laboratory_id == laboratory_id
        )

        next_attempt = max(previous_attempts, default=0) + 1

        submission = Submission(
            student_id=student_id,
            laboratory_id=laboratory_id,
            attempt=next_attempt,
            score=score,
            comment=comment,
            maximum_score=laboratory.max_score,
        )

        student.add_submission(submission)

        self.journal.add_event(SubmissionEvent(submission))

        return submission

    def get_submission(
            self,
            student_id: str,
            laboratory_id: str,
            attempt: int
    ) -> Submission:
        """Возвращает конкретную попытку сдачи."""

        student = self.get_student(student_id)
        self.get_laboratory(laboratory_id)

        for submission in student.submissions:
            if (
                    submission.laboratory_id == laboratory_id
                    and submission.attempt == attempt
            ):
                return submission

        raise EntityNotFoundError(
            f"Попытка №{attempt} лабораторной "
            f"{laboratory_id!r} студента {student_id!r} не найдена"
        )


    def statistics(self) -> dict[str, int]:
        """Возвращает общую статистику курса."""

        submissions = [
            submission
            for student in self._students.values()
            for submission in student.submissions
        ]

        return {
            "students_total": len(self._students),
            "active_students": sum(
                student.is_active for student in self._students.values()
            ),
            "laboratories_total": len(self._laboratories),
            "submissions_total": len(submissions),
            "accepted_submissions": sum(
                item.status == "accepted" for item in submissions
            ),
            "rejected_submissions": sum(
                item.status == "rejected" for item in submissions
            ),
        }

    def missing_laboratories(self, student_id: str) -> list[Laboratory]:
        """Возвращает лабораторные работы, которые студент ещё не сдал."""

        student = self.get_student(student_id)

        accepted_laboratories = {
            submission.laboratory_id
            for submission in student.submissions
            if submission.status == "accepted"
        }

        return [
            laboratory
            for laboratory in self._laboratories.values()
            if laboratory.laboratory_id not in accepted_laboratories
        ]

    def student_report(self, student_id: str) -> dict[str, object]:
        """Формирует отчёт по конкретному студенту."""

        student = self.get_student(student_id)
        submissions = student.submissions

        laboratory_results = {}
        completed_laboratories = 0

        for laboratory in self._laboratories.values():

            attempts = [
                submission
                for submission in submissions
                if submission.laboratory_id == laboratory.laboratory_id
            ]

            best_score = max(
                (submission.score for submission in attempts),
                default=None
            )

            accepted = any(
                submission.status == "accepted"
                for submission in attempts
            )

            latest_attempt = max(
                attempts,
                key=lambda submission: submission.attempt,
                default=None
            )

            if accepted:
                status = "accepted"
                completed_laboratories += 1
            elif latest_attempt is not None:
                status = latest_attempt.status
            else:
                status = "missing"

            laboratory_results[laboratory.laboratory_id] = {
                "title": laboratory.title,
                "attempts": len(attempts),
                "best_score": best_score,
                "status": status
            }

        total_laboratories = len(self._laboratories)

        progress = (
            completed_laboratories / total_laboratories * 100
            if total_laboratories
            else 0.0
        )

        return {
            "student_id": student.student_id,
            "full_name": student.full_name,
            "group": student.group,
            "attempts_total": len(submissions),
            "best_score": max(
                (submission.score for submission in submissions),
                default=None
            ),
            "average_score": student.average_score,
            "completed_laboratories": completed_laboratories,
            "total_laboratories": total_laboratories,
            "progress_percent": progress,
            "laboratories": laboratory_results,
            "missing_laboratories": [
                laboratory.laboratory_id
                for laboratory in self.missing_laboratories(student_id)
            ]
        }

    def group_report(self) -> dict[str, dict[str, object]]:
        """Формирует статистику по учебным группам."""

        groups: dict[str, list[Student]] = {}

        for student in self._students.values():
            groups.setdefault(student.group, []).append(student)

        report = {}

        for group_name, students in groups.items():
            submissions = [
                submission
                for student in students
                for submission in student.submissions
            ]

            completed_pairs = sum(
                len({
                    submission.laboratory_id
                    for submission in student.submissions
                    if submission.status == "accepted"
                })
                for student in students
            )

            possible_pairs = len(students) * len(self._laboratories)

            average_score = (
                sum(submission.score for submission in submissions)
                / len(submissions)
                if submissions
                else 0.0
            )

            report[group_name] = {
                "students_total": len(students),
                "active_students": sum(
                    student.is_active for student in students
                ),
                "attempts_total": len(submissions),
                "average_score": average_score,
                "completed_laboratories": completed_pairs,
                "possible_laboratories": possible_pairs,
                "progress_percent": (
                    completed_pairs / possible_pairs * 100
                    if possible_pairs
                    else 0.0
                )
            }

        return report

    def laboratory_report(
            self,
            laboratory_id: str
    ) -> dict[str, object]:
        """Формирует отчёт по конкретной лабораторной работе."""

        laboratory = self.get_laboratory(laboratory_id)

        submissions = [
            submission
            for student in self._students.values()
            for submission in student.submissions
            if submission.laboratory_id == laboratory_id
        ]

        distribution = {
            "0-59%": 0,
            "60-69%": 0,
            "70-79%": 0,
            "80-89%": 0,
            "90-100%": 0
        }

        for submission in submissions:
            percentage = submission.score / laboratory.max_score * 100

            if percentage < 60:
                distribution["0-59%"] += 1
            elif percentage < 70:
                distribution["60-69%"] += 1
            elif percentage < 80:
                distribution["70-79%"] += 1
            elif percentage < 90:
                distribution["80-89%"] += 1
            else:
                distribution["90-100%"] += 1

        accepted_students = {
            submission.student_id
            for submission in submissions
            if submission.status == "accepted"
        }

        attempted_students = {
            submission.student_id
            for submission in submissions
        }

        return {
            "laboratory_id": laboratory.laboratory_id,
            "title": laboratory.title,
            "students_total": len(self._students),
            "students_attempted": len(attempted_students),
            "students_accepted": len(accepted_students),
            "students_missing": [
                student.student_id
                for student in self._students.values()
                if student.student_id not in accepted_students
            ],
            "attempts_total": len(submissions),
            "accepted_attempts": sum(
                submission.status == "accepted"
                for submission in submissions
            ),
            "rejected_attempts": sum(
                submission.status == "rejected"
                for submission in submissions
            ),
            "best_score": max(
                (submission.score for submission in submissions),
                default=None
            ),
            "average_score": (
                sum(submission.score for submission in submissions)
                / len(submissions)
                if submissions
                else 0.0
            ),
            "score_distribution": distribution
        }

    def top_students(self, limit: int = 3) -> list[Student]:
        """Возвращает лидеров курса, включая студентов с одинаковым результатом."""

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise TypeError("Количество студентов должно быть целым числом")

        if limit < 0:
            raise ValueError(
                "Количество студентов не может быть отрицательным"
            )

        sorted_students = sorted(
            self._students.values(),
            key=lambda student: (
                -student.average_score,
                student.full_name.casefold()
            )
        )

        if limit == 0:
            return []

        if limit >= len(sorted_students):
            return sorted_students

        cutoff_score = sorted_students[limit - 1].average_score

        return [
            student
            for student in sorted_students
            if student.average_score >= cutoff_score
        ]

    def __contains__(self, student_id: object) -> bool:
        """Проверяет наличие студента на курсе по идентификатору."""
        return student_id in self._students

    def __len__(self) -> int:
        """Возвращает количество зарегистрированных студентов."""
        return len(self._students)

    def __iter__(self) -> Iterator[Student]:
        """Возвращает итератор по зарегистрированным студентам."""
        return iter(self._students.values())

    def create_snapshot(self) -> "Course":
        """Создаёт независимый снимок состояния курса."""
        return copy.deepcopy(self)

    def restore_snapshot(self, snapshot: "Course") -> None:
        """Восстанавливает состояние курса из снимка."""

        if not isinstance(snapshot, Course):
            raise TypeError("Ожидается снимок класса Course")

        restored = copy.deepcopy(snapshot)

        self._students = restored._students
        self._laboratories = restored._laboratories
        self.journal = restored.journal


