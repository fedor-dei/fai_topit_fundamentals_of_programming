from __future__ import annotations

import sys
import tracemalloc
import gc

from ..course import Course
from ..journal import render_timeline

def handle_memory(
    arguments: list[str],
    course: Course
) -> None:
    """Показывает статистику использования памяти."""

    if arguments not in ([], ["profile"]):
        print("Использование: memory [profile]")
        return

    tracing_was_active = tracemalloc.is_tracing()

    if not tracing_was_active:
        tracemalloc.start()

    try:
        # Анализ текущего состояния курса
        if not arguments:
            students_total = len(course)
            laboratories_total = len(course._laboratories)

            submissions_total = sum(
                len(student)
                for student in course
            )

            print("\nАНАЛИЗ ПАМЯТИ")
            print("-" * 50)

            print(f"Студентов:              {students_total}")
            print(f"Лабораторных работ:     {laboratories_total}")
            print(f"Попыток сдачи:          {submissions_total}")

            print("\nРАЗМЕРЫ КОЛЛЕКЦИЙ:")

            print(
                "Словарь студентов:      "
                f"{sys.getsizeof(course._students)} байт"
            )

            print(
                "Словарь лабораторных:   "
                f"{sys.getsizeof(course._laboratories)} байт"
            )

            submissions_size = sum(
                sys.getsizeof(student._submissions)
                for student in course
            )

            print(
                "Списки попыток:         "
                f"{submissions_size} байт"
            )

            tags_size = sum(
                sys.getsizeof(laboratory.tags)
                for laboratory in course._laboratories.values()
            )

            print(
                "Множества тегов:        "
                f"{tags_size} байт"
            )

            current, peak = tracemalloc.get_traced_memory()

            print("\nОТСЛЕЖИВАЕМАЯ ПАМЯТЬ:")
            print(f"Текущая: {current / 1024:.2f} KiB")
            print(f"Пиковая: {peak / 1024:.2f} KiB")

            print("-" * 50)

            return

        # Сравнение списка и генератора
        print("\nСРАВНЕНИЕ СПИСКА И ГЕНЕРАТОРА")
        print("-" * 50)

        # Измеряем память, занятую структурами сразу после их создания.
        # Сам обход генератора выполняется после фиксации размера объекта,
        # чтобы временные расходы выполнения не смешивались с расходами хранения.
        gc.collect()
        list_baseline, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()

        scores_list = [
            submission.score
            for student in course
            for submission in student.submissions
        ]

        list_current, list_peak = tracemalloc.get_traced_memory()
        list_total = sum(scores_list)
        list_size = sys.getsizeof(scores_list)
        list_retained = max(0, list_current - list_baseline)
        list_peak_delta = max(0, list_peak - list_baseline)
        list_count = len(scores_list)

        print("Получение оценок списком:")
        print(f"Количество элементов: {list_count}")
        print(f"Размер списка:        {list_size} байт")
        print(f"Доп. память после создания: {list_retained} байт")
        print(f"Пиковая память создания:    {list_peak_delta} байт")

        del scores_list
        gc.collect()

        # Генератор создаётся лениво и не материализует все оценки.
        generator_baseline, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
        scores_generator = (
            submission.score
            for student in course
            for submission in student.submissions
        )
        generator_current, generator_peak = tracemalloc.get_traced_memory()
        generator_size = sys.getsizeof(scores_generator)
        generator_retained = max(0, generator_current - generator_baseline)
        generator_peak_delta = max(0, generator_peak - generator_baseline)
        generator_total = sum(scores_generator)

        print("\nПолучение оценок генератором:")
        print(f"Размер объекта:       {generator_size} байт")
        print(f"Доп. память после создания: {generator_retained} байт")
        print(f"Пиковая память создания:    {generator_peak_delta} байт")

        print("\nПроверка результатов:")
        print(f"Сумма из списка:      {list_total}")
        print(f"Сумма генератора:     {generator_total}")
        if list_count < 100:
            print("Примечание: на маленькой выборке накладные расходы самого генератора могут быть сопоставимы с размером списка.")

        print("-" * 50)

    finally:
        if not tracing_was_active:
            tracemalloc.stop()


def handle_journal(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит события журнала курса."""

    if not arguments:
        events = list(course.journal)

    elif len(arguments) == 1 and arguments[0] == "summary":
        summary = course.journal.summary()

        print("\nСТАТИСТИКА ЖУРНАЛА")
        print("-" * 45)

        print(f"Всего событий: {summary['total_events']}")

        print("\nПо типам событий:")

        for event_type, count in summary["by_type"].items():
            print(f"{event_type}: {count}")

        print("\nПо студентам:")

        for student_id, count in summary["by_student"].items():
            print(f"{student_id}: {count}")

        return

    elif len(arguments) == 1 and arguments[0] == "timeline":
        events = list(course.journal)

    elif len(arguments) == 2 and arguments[0] == "student":
        student_id = arguments[1]

        if student_id not in course:
            print(f"Студент {student_id!r} не найден.")
            return

        events = list(
            course.journal.events_for_student(student_id)
        )

    else:
        print(
            "Использование:\n"
            "journal\n"
            "journal timeline\n"
            "journal summary\n"
            "journal student <student_id>"
        )
        return

    if not events:
        print("В журнале пока нет событий.")
        return

    print("\nЖУРНАЛ СОБЫТИЙ")
    print("-" * 65)
    print(render_timeline(events))
    print("-" * 65)
    print(f"Всего событий: {len(events)}")


