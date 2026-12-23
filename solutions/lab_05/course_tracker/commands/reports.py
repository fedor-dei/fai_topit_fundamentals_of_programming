from __future__ import annotations

from ..course import Course

def handle_report_student(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит индивидуальный отчёт по студенту."""

    if len(arguments) != 1:
        print("Использование: report student <id>")
        return

    student_id = arguments[0]

    try:
        report = course.student_report(student_id)

    except KeyError:
        print(f"Студент с ID {student_id!r} не найден.")
        return

    print("\n" + "=" * 55)
    print("ОТЧЁТ ПО СТУДЕНТУ")
    print("=" * 55)

    print(f"ID:                    {report['student_id']}")
    print(f"ФИО:                   {report['full_name']}")
    print(f"Группа:                {report['group']}")
    print(f"Количество попыток:    {report['attempts_total']}")

    best_score = report["best_score"]

    if best_score is not None:
        print(f"Лучший результат:      {best_score:.2f}")
    else:
        print("Лучший результат:      Нет оценок")

    print(f"Средний балл:          {report['average_score']:.2f}")

    print(
        f"Выполнено лабораторных: "
        f"{report['completed_laboratories']}/"
        f"{report['total_laboratories']}"
    )

    print(f"Прогресс:              {report['progress_percent']:.2f}%")

    print("\nРЕЗУЛЬТАТЫ ПО ЛАБОРАТОРНЫМ:")
    print("-" * 55)

    status_names = {
        "accepted": "Принята",
        "rejected": "Отклонена",
        "submitted": "На проверке",
        "missing": "Не сдана"
    }

    for laboratory_id, result in report["laboratories"].items():

        best_score = result["best_score"]
        score_text = (
            f"{best_score:.2f}"
            if best_score is not None
            else "Нет оценок"
        )

        status = status_names.get(
            result["status"],
            result["status"]
        )

        print(f"\n{laboratory_id} — {result['title']}")
        print(f"  Попыток:        {result['attempts']}")
        print(f"  Лучший балл:    {score_text}")
        print(f"  Статус:         {status}")

    print("\nНЕСДАННЫЕ ЛАБОРАТОРНЫЕ:")
    print("-" * 55)

    missing = report["missing_laboratories"]

    if missing:
        for laboratory_id in missing:
            print(f"- {laboratory_id}")
    else:
        print("Все лабораторные работы приняты.")

    print("\n" + "=" * 55)


def handle_report_group(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит групповую статистику курса."""

    if arguments:
        print("Использование: report group")
        return

    report = course.group_report()

    if not report:
        print("Нет данных для формирования группового отчёта.")
        return

    print("\n" + "=" * 65)
    print("ГРУППОВОЙ ОТЧЁТ")
    print("=" * 65)

    for group_name, statistics in sorted(
        report.items(),
        key=lambda item: item[0].casefold()
    ):
        print(f"\nГруппа: {group_name}")
        print("-" * 50)

        print(
            f"Количество студентов: "
            f"{statistics['students_total']}"
        )

        print(
            f"Активных студентов: "
            f"{statistics['active_students']}"
        )

        print(
            f"Количество попыток: "
            f"{statistics['attempts_total']}"
        )

        print(
            f"Средний балл: "
            f"{statistics['average_score']:.2f}"
        )

        print(
            f"Принято лабораторных: "
            f"{statistics['completed_laboratories']}/"
            f"{statistics['possible_laboratories']}"
        )

        print(
            f"Общий прогресс: "
            f"{statistics['progress_percent']:.2f}%"
        )

    print("\n" + "=" * 65)
    print(f"Всего групп: {len(report)}")


def handle_report_lab(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит отчёт по лабораторной работе."""

    if len(arguments) != 1:
        print("Использование: report lab <id>")
        return

    laboratory_id = arguments[0]

    try:
        report = course.laboratory_report(laboratory_id)

    except KeyError:
        print(
            f"Лабораторная работа "
            f"{laboratory_id!r} не найдена."
        )
        return

    print("\n" + "=" * 60)
    print("ОТЧЁТ ПО ЛАБОРАТОРНОЙ РАБОТЕ")
    print("=" * 60)

    print(f"ID:                  {report['laboratory_id']}")
    print(f"Название:            {report['title']}")

    print(f"Всего студентов:     {report['students_total']}")
    print(f"Сдавали работу:      {report['students_attempted']}")
    print(f"Работа принята у:    {report['students_accepted']}")

    print(f"\nВсего попыток:       {report['attempts_total']}")
    print(f"Принятых попыток:    {report['accepted_attempts']}")
    print(f"Отклонённых попыток: {report['rejected_attempts']}")

    best_score = report["best_score"]

    if best_score is not None:
        print(f"\nЛучший результат:    {best_score:.2f}")
    else:
        print("\nЛучший результат:    Нет оценок")

    print(f"Средний результат:   {report['average_score']:.2f}")

    # Распределение оценок
    print("\nРАСПРЕДЕЛЕНИЕ РЕЗУЛЬТАТОВ:")
    print("-" * 40)

    for score_range, count in report["score_distribution"].items():
        print(f"{score_range:<12} | {count}")

    # Список студентов, не сдавших работу
    print("\nСТУДЕНТЫ, НЕ СДАВШИЕ РАБОТУ:")
    print("-" * 40)

    missing = report["students_missing"]

    if missing:
        for student_id in missing:
            print(f"- {student_id}")
    else:
        print("Все студенты сдали лабораторную.")

    print("\n" + "=" * 60)


def handle_report_missing(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит список несданных лабораторных работ всех студентов."""

    if arguments:
        print("Использование: report missing")
        return

    if len(course) == 0:
        print("В курсе пока нет зарегистрированных студентов.")
        return

    if course.statistics()["laboratories_total"] == 0:
        print("В курсе пока нет зарегистрированных лабораторных работ.")
        return

    found_missing = False

    print("\n" + "=" * 60)
    print("ОТЧЁТ ПО НЕСДАННЫМ ЛАБОРАТОРНЫМ РАБОТАМ")
    print("=" * 60)

    for student in course:

        missing = course.missing_laboratories(student.student_id)

        if not missing:
            continue

        found_missing = True

        print(f"\nСтудент: {student.full_name}")
        print(f"ID:      {student.student_id}")
        print(f"Группа:  {student.group}")

        for laboratory in missing:
            print(
                f"  - {laboratory.laboratory_id}: "
                f"{laboratory.title}"
            )

    if not found_missing:
        print("\nВсе студенты сдали все лабораторные работы.")

    print("\n" + "=" * 60)


def handle_top(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит рейтинг лучших студентов курса."""

    if len(arguments) != 1:
        print("Использование: top <количество>")
        return

    try:
        limit = int(arguments[0])
    except ValueError:
        print("Количество студентов должно быть целым числом.")
        return

    try:
        students = course.top_students(limit)
    except (ValueError, TypeError) as error:
        print(f"Ошибка: {error}")
        return

    if not students:
        print("Нет студентов для отображения рейтинга.")
        return

    print("\n" + "=" * 70)
    print("РЕЙТИНГ ЛУЧШИХ СТУДЕНТОВ")
    print("=" * 70)

    print(
        f"{'Место':<8} | "
        f"{'ID':<12} | "
        f"{'Имя':<25} | "
        f"{'Группа':<12} | "
        f"{'Средний балл'}"
    )

    print("-" * 70)

    previous_score = None
    rank = 0

    for position, student in enumerate(students, start=1):

        score = student.average_score

        if previous_score is None or score != previous_score:
            rank = position

        print(
            f"{rank:<8} | "
            f"{student.student_id:<12} | "
            f"{student.full_name:<25} | "
            f"{student.group:<12} | "
            f"{score:.2f}"
        )

        previous_score = score

    print("\n" + "=" * 70)
    print(f"Показано студентов: {len(students)}")


