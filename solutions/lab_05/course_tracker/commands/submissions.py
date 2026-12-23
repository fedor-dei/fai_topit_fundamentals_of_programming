from __future__ import annotations

from ..course import Course
from ..journal import SubmissionStatusEvent

def handle_submit(
    arguments: list[str],
    course: Course
) -> None:
    """Регистрирует попытку сдачи лабораторной работы."""

    if len(arguments) != 4:
        print(
            'Использование: submit <student_id> '
            '<lab_id> <балл> "<комментарий>"'
        )
        return

    student_id = arguments[0]
    laboratory_id = arguments[1]
    score_raw = arguments[2]
    comment = arguments[3]

    # Преобразуем оценку в число
    try:
        score = float(score_raw)
    except ValueError:
        print("Оценка должна быть числом.")
        return

    # Регистрируем попытку
    try:
        submission = course.submit(
            student_id=student_id,
            laboratory_id=laboratory_id,
            score=score,
            comment=comment
        )

    except KeyError as error:
        print(f"Ошибка: студент или лабораторная работа не найдены. {error}")
        return

    except (ValueError, TypeError) as error:
        print(f"Ошибка регистрации попытки: {error}")
        return

    print(
        f"Сохранена попытка № {submission.attempt} "
        f"для студента {student_id}."
    )

    print(f"Оценка: {submission.score:g}")
    print(f"Статус: {submission.status}")
    print(
        f"Дата сдачи: "
        f"{submission.submitted_at:%Y-%m-%d %H:%M:%S}"
    )


def get_submission_from_args(arguments, course):
    student_id, laboratory_id, attempt_raw = arguments[:3]

    try:
        attempt = int(attempt_raw)
    except ValueError:
        raise ValueError("Номер попытки должен быть целым числом")

    if attempt <= 0:
        raise ValueError("Номер попытки должен быть положительным")

    return course.get_submission(
        student_id, laboratory_id, attempt
    )


def handle_submission_accept(arguments, course):
    if len(arguments) != 3:
        print("Использование: submission accept <student_id> <lab_id> <attempt>")
        return

    try:
        submission = get_submission_from_args(arguments, course)
    except (ValueError, KeyError) as error:
        print(f"Ошибка: {error}")
        return

    if submission.status == "accepted":
        print("Эта попытка уже принята.")
        return

    submission.set_status("accepted")

    course.journal.add_event(
        SubmissionStatusEvent(submission, "accepted")
    )

    print(f"Попытка №{submission.attempt} студента {submission.student_id} принята.")


def handle_submission_reject(arguments, course):
    if len(arguments) < 4:
        print('Использование: submission reject <student_id> <lab_id> <attempt> "<причина>"')
        return

    reason = " ".join(arguments[3:]).strip()

    if not reason:
        print("Необходимо указать причину отклонения.")
        return

    try:
        submission = get_submission_from_args(arguments, course)
    except (ValueError, KeyError) as error:
        print(f"Ошибка: {error}")
        return

    if submission.status == "rejected":
        print("Эта попытка уже отклонена.")
        return

    submission.set_status("rejected")
    submission.comment = reason

    course.journal.add_event(
        SubmissionStatusEvent(submission, "rejected", reason)
    )

    print(f"Попытка №{submission.attempt} студента {submission.student_id} отклонена.")
    print(f"Причина: {reason}")


def handle_history(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит историю сдачи лабораторных работ студента."""

    if len(arguments) != 1:
        print("Использование: history <student_id>")
        return

    student_id = arguments[0]

    try:
        student = course.get_student(student_id)

    except KeyError:
        print(f"Студент с ID {student_id!r} не найден.")
        return

    submissions = student.get_sorted_submissions()

    if not submissions:
        print(
            f"У студента {student.full_name} "
            "пока нет попыток сдачи."
        )
        return

    print(f"\nИстория сдачи студента: {student.full_name}")
    print(f"ID: {student.student_id}")
    print("-" * 70)

    for submission in submissions:

        print(f"\nЛабораторная работа: {submission.laboratory_id}")
        print(f"Попытка:             №{submission.attempt}")
        print(f"Оценка:              {submission.score:g}")
        print(f"Статус:              {submission.status}")
        print(
            f"Дата сдачи:          "
            f"{submission.submitted_at:%Y-%m-%d %H:%M:%S}"
        )

        if submission.comment:
            print(f"Комментарий:         {submission.comment}")

        print("-" * 70)

    print(f"Всего попыток: {len(submissions)}")


