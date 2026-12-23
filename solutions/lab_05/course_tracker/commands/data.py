from __future__ import annotations

import csv
import json
from pathlib import Path

from ..course import Course
from ..models import Student
from ..storage import save_course, STATE_FILE
from ..exceptions import PersistenceError

def print_import_summary(accepted, rejected, errors):
    print("\nРЕЗУЛЬТАТЫ ИМПОРТА")
    print("-" * 40)
    print(f"Принято записей:    {accepted}")
    print(f"Отклонено записей:  {rejected}")

    if errors:
        print("\nПричины отклонения:")
        for error in errors:
            print(f"- {error}")

    print("-" * 40)


def handle_import_students(
    arguments: list[str],
    course: Course
) -> None:
    """Импортирует студентов из CSV-файла."""

    if len(arguments) != 1:
        print("Использование: import students <путь_к_файлу>")
        return

    file_path = Path(arguments[0])

    accepted = 0
    rejected = 0
    errors = []

    try:
        with file_path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                print("CSV-файл пуст или не содержит заголовков.")
                return

            # Убираем лишние пробелы из названий столбцов
            reader.fieldnames = [
                name.strip() for name in reader.fieldnames
            ]

            required_fields = {"student_id", "full_name"}
            missing_fields = required_fields - set(reader.fieldnames)

            if missing_fields:
                print(
                    "В CSV отсутствуют обязательные столбцы: "
                    + ", ".join(sorted(missing_fields))
                )
                return

            for row in reader:
                line_number = reader.line_num

                try:
                    if None in row:
                        raise ValueError(
                            "Количество значений превышает количество столбцов"
                        )

                    student_id = (row.get("student_id") or "").strip()
                    full_name = (row.get("full_name") or "").strip()
                    group = (row.get("group") or "").strip()

                    if not student_id:
                        raise ValueError("Пустой идентификатор студента")

                    if not full_name:
                        raise ValueError("Пустое имя студента")

                    student = Student(
                        student_id=student_id,
                        full_name=full_name,
                        group=group or "Не указана"
                    )

                    course.add_student(student)
                    accepted += 1

                except (ValueError, TypeError) as error:
                    rejected += 1
                    errors.append(
                        f"Строка {line_number}: {error}"
                    )

    except (OSError, UnicodeError, csv.Error) as error:
        print(f"Ошибка чтения CSV-файла: {error}")
        return

    print_import_summary(accepted, rejected, errors)


def handle_import_submissions(
    arguments: list[str],
    course: Course
) -> None:
    """Импортирует попытки сдачи из CSV-файла."""

    if len(arguments) != 1:
        print("Использование: import submissions <путь_к_файлу>")
        return

    file_path = Path(arguments[0])

    accepted = 0
    rejected = 0
    errors = []

    try:
        with file_path.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                print("CSV-файл пуст или не содержит заголовков.")
                return

            reader.fieldnames = [
                name.strip() for name in reader.fieldnames
            ]

            required_fields = {
                "student_id",
                "laboratory_id",
                "score"
            }

            missing_fields = required_fields - set(reader.fieldnames)

            if missing_fields:
                print(
                    "В CSV отсутствуют обязательные столбцы: "
                    + ", ".join(sorted(missing_fields))
                )
                return

            for row in reader:
                line_number = reader.line_num

                try:
                    if None in row:
                        raise ValueError(
                            "Количество значений превышает "
                            "количество столбцов"
                        )

                    student_id = (
                        row.get("student_id") or ""
                    ).strip()

                    laboratory_id = (
                        row.get("laboratory_id") or ""
                    ).strip()

                    score_raw = (
                        row.get("score") or ""
                    ).strip()

                    comment = (
                        row.get("comment") or ""
                    ).strip()

                    if not student_id:
                        raise ValueError(
                            "Пустой идентификатор студента"
                        )

                    if not laboratory_id:
                        raise ValueError(
                            "Пустой идентификатор лабораторной"
                        )

                    if not score_raw:
                        raise ValueError("Не указана оценка")

                    try:
                        score = float(score_raw)
                    except ValueError as error:
                        raise ValueError(
                            "Оценка должна быть числом"
                        ) from error

                    submission = course.submit(
                        student_id=student_id,
                        laboratory_id=laboratory_id,
                        score=score,
                        comment=comment
                    )

                    accepted += 1

                except (ValueError, TypeError, KeyError) as error:
                    rejected += 1

                    errors.append(
                        f"Строка {line_number}: {error}"
                    )

    except (OSError, UnicodeError, csv.Error) as error:
        print(f"Ошибка чтения CSV-файла: {error}")
        return

    print_import_summary(accepted, rejected, errors)


def handle_export_json(arguments, course):
    if len(arguments) != 1:
        print("Использование: export json <путь_к_файлу>")
        return

    output_path = Path(arguments[0])

    try:
        report = course.statistics()

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(
                report,
                file,
                ensure_ascii=False,
                indent=4
            )
            file.write("\n")

        print(f"Отчёт успешно сохранён: {output_path}")

    except (OSError, TypeError, ValueError) as error:
        print(f"Ошибка при экспорте JSON: {error}")


def handle_export_csv(arguments, course):
    if len(arguments) != 1:
        print("Использование: export csv <путь_к_файлу>")
        return

    output_path = Path(arguments[0])

    try:
        report = course.statistics()

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=report.keys()
            )

            writer.writeheader()
            writer.writerow(report)

        print(f"Отчёт успешно сохранён: {output_path}")

    except (OSError, TypeError, ValueError, csv.Error) as error:
        print(f"Ошибка при экспорте CSV: {error}")


def handle_save(
    arguments: list[str],
    course: Course
) -> bool:
    """Сохраняет состояние курса и возвращает признак успеха."""

    if arguments:
        print("Использование: save")
        return False

    try:
        save_course(course)
    except (OSError, TypeError, ValueError, PersistenceError) as error:
        print(f"Ошибка сохранения: {error}")
        return False

    print(f"Состояние курса сохранено в {STATE_FILE}.")
    return True


