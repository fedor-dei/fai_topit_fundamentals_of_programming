from __future__ import annotations

from ..course import Course
from ..models import Student
from ..journal import StudentEvent

def handle_student_list(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит список зарегистрированных студентов."""

    if len(arguments) > 1:
        print("Использование: student list [name|group|id]")
        return

    sort_by = arguments[0] if arguments else "name"

    try:
        students = course.list_students(sort_by)
    except ValueError as error:
        print(f"Ошибка: {error}")
        return

    if not students:
        print("Нет зарегистрированных студентов.")
        return

    print(
        f"{'ID':<12} | "
        f"{'Имя':<30} | "
        f"{'Группа':<15} | "
        f"{'Статус'}"
    )

    print("-" * 75)

    for student in students:
        status = "Активен" if student.is_active else "Неактивен"

        print(
            f"{student.student_id:<12} | "
            f"{student.full_name:<30} | "
            f"{student.group:<15} | "
            f"{status}"
        )

    print(f"\nВсего студентов: {len(students)}")


def handle_student_add(arguments: list[str], course: Course) -> None:
    """Регистрирует нового студента через консоль."""

    if len(arguments) not in (2, 3):
        print('Использование: student add <id> "<имя>" <группа>')
        return

    student_id = arguments[0]
    full_name = arguments[1]
    group = arguments[2] if len(arguments) == 3 else "Не указана"

    try:
        student = Student(
            student_id=student_id,
            full_name=full_name,
            group=group
        )

        course.add_student(student)

    except (ValueError, TypeError) as error:
        print(f"Ошибка регистрации: {error}")
        return

    print(
        f"Студент {student.full_name} "
        f"(ID: {student.student_id}) успешно добавлен."
    )


def handle_student_show(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит подробную информацию о студенте."""

    if len(arguments) != 1:
        print("Использование: student show <id>")
        return

    student_id = arguments[0]

    try:
        student = course.get_student(student_id)

    except KeyError:
        print(f"Студент с ID {student_id!r} не найден.")
        return

    status = "Активен" if student.is_active else "Неактивен"

    print("\nИнформация о студенте:")
    print("-" * 45)

    print(f"ID:                 {student.student_id}")
    print(f"ФИО:                {student.full_name}")
    print(f"Группа:             {student.group}")
    print(
        f"Дата регистрации:   "
        f"{student.registration_date:%Y-%m-%d %H:%M:%S}"
    )
    print(f"Статус:             {status}")
    print(f"Количество попыток: {len(student)}")
    print(f"Средний балл:       {student.average_score:.2f}")

    if student.submissions:
        best_score = max(
            submission.score
            for submission in student.submissions
        )
        print(f"Лучший результат:   {best_score:.2f}")
    else:
        print("Лучший результат:   Нет оценок")

    print("\nИстория попыток:")

    if not student.submissions:
        print("Попыток пока нет.")
        return

    for submission in student.get_sorted_submissions():
        print(
            f"\nЛабораторная: {submission.laboratory_id}"
        )
        print(f"Попытка:      №{submission.attempt}")
        print(f"Оценка:       {submission.score}")
        print(f"Статус:       {submission.status}")
        print(
            f"Дата сдачи:   "
            f"{submission.submitted_at:%Y-%m-%d %H:%M:%S}"
        )

        if submission.comment:
            print(f"Комментарий:  {submission.comment}")


def change_student_activity(arguments, course, active):
    if len(arguments) != 1:
        print("Укажите ID студента.")
        return

    student_id = arguments[0]

    try:
        student = course.get_student(student_id)
    except KeyError:
        print(f"Студент {student_id!r} не найден.")
        return

    if student.is_active == active:
        print("Статус студента уже установлен.")
        return

    student.is_active = active

    action = "activated" if active else "deactivated"
    course.journal.add_event(StudentEvent(student_id, action))

    status = "активирован" if active else "деактивирован"
    print(f"Студент {student.full_name} {status}.")


def handle_student_activate(arguments, course):
    change_student_activity(arguments, course, True)


def handle_student_deactivate(arguments, course):
    change_student_activity(arguments, course, False)


def handle_student_search(
    arguments: list[str],
    course: Course
) -> None:
    """Ищет студентов по идентификатору, имени или группе."""

    if not arguments:
        print('Использование: student search "<запрос>"')
        return

    query = " ".join(arguments)

    students = course.search_students(query)

    if not students:
        print(f"По запросу {query!r} ничего не найдено.")
        return

    print(f"\nРезультаты поиска: {query!r}")
    print("-" * 75)

    print(
        f"{'ID':<12} | "
        f"{'Имя':<30} | "
        f"{'Группа':<15} | "
        f"{'Статус'}"
    )

    print("-" * 75)

    for student in students:
        status = "Активен" if student.is_active else "Неактивен"

        print(
            f"{student.student_id:<12} | "
            f"{student.full_name:<30} | "
            f"{student.group:<15} | "
            f"{status}"
        )

    print(f"\nНайдено студентов: {len(students)}")


