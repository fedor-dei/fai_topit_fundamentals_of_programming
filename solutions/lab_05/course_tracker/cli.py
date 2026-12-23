from __future__ import annotations

import logging
from pathlib import Path
import shlex
import tracemalloc

from .course import Course
from .storage import load_course, save_course, course_to_dict, STATE_FILE
from .config import LOG_FILE
from .transactions import CourseTransaction
from .commands.students import (
    handle_student_add, handle_student_list, handle_student_show,
    handle_student_deactivate, handle_student_activate, handle_student_search
)
from .commands.laboratories import (
    handle_lab_add, handle_lab_list, handle_lab_show, handle_lab_search
)
from .commands.submissions import (
    handle_submit, handle_submission_accept, handle_submission_reject, handle_history
)
from .commands.reports import (
    handle_report_student, handle_report_group, handle_report_lab,
    handle_report_missing, handle_top
)
from .commands.data import (
    handle_import_students, handle_import_submissions, handle_export_json,
    handle_export_csv, handle_save
)
from .commands.analytics import handle_memory, handle_journal

logger = logging.getLogger("course_tracker")
def is_mutating_command(args: list[str]) -> bool:
    """Проверяет, изменяет ли команда состояние курса."""

    if not args:
        return False

    command = args[0].casefold()

    if command == "submit":
        return True

    mutating_actions = {
        "student": {"add", "activate", "deactivate"},
        "lab": {"add"},
        "submission": {"accept", "reject"},
        "import": {"students", "submissions"},
        "snapshot": {"restore"}
    }

    if len(args) < 2:
        return False

    action = args[1].casefold()

    return action in mutating_actions.get(command, set())


def show_help() -> None:
    """Выводит список доступных команд."""

    print("""
Доступные команды:

Справка и завершение:
    help
    exit

Управление студентами:
    student add <id> "<имя>" <группа>
    student list [name|group|id]
    student show <id>
    student deactivate <id>
    student activate <id>
    student search <запрос>

Управление лабораторными:
    lab add <id> "<название>" <макс. балл> <дата> <теги> ["<описание>"]
    lab list
    lab show <id>
    lab search <запрос>

Сдача работ:
    submit <student_id> <lab_id> <балл> "<комментарий>"
    submission accept <student_id> <lab_id> <номер>
    submission reject <student_id> <lab_id> <номер> "<причина>"
    history <student_id>

Отчёты:
    report student <id>
    report group
    report lab <id>
    report missing
    top <количество>

Работа с данными:
    import students <файл.csv>
    import submissions <файл.csv>
    export json <путь.json>
    export csv <путь.csv>
    save

Журнал событий:
    journal
    journal timeline
    journal summary
    journal student <student_id>

Дополнительно:
    memory
    memory profile
    snapshot create
    snapshot restore
    undo
""")


def handle_exit(course: Course) -> bool:
    """Сохраняет состояние и завершает работу при успешной записи."""
    if not handle_save([], course):
        print("Завершение отменено: не удалось сохранить состояние.")
        return True
    print("Работа завершена.")
    return False


def run_cli() -> None:
    """Запускает интерактивный консольный интерфейс."""
    # Запускаем трассировку до загрузки состояния, чтобы учесть память
    # объектов курса, а не только временные выделения команды memory.
    if not tracemalloc.is_tracing():
        tracemalloc.start()
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(LOG_FILE),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        encoding="utf-8",
    )

    subcommands = {
        "student": {
            "add": handle_student_add,
            "list": handle_student_list,
            "show": handle_student_show,
            "deactivate": handle_student_deactivate,
            "activate": handle_student_activate,
            "search": handle_student_search,
        },
        "lab": {
            "add": handle_lab_add,
            "list": handle_lab_list,
            "show": handle_lab_show,
            "search": handle_lab_search,
        },
        "submission": {
            "accept": handle_submission_accept,
            "reject": handle_submission_reject,
        },
        "report": {
            "student": handle_report_student,
            "group": handle_report_group,
            "lab": handle_report_lab,
            "missing": handle_report_missing,
        },
        "import": {
            "students": handle_import_students,
            "submissions": handle_import_submissions,
        },
    }

    try:
        course = load_course()
    except Exception as error:
        logger.exception("Не удалось загрузить сохранённое состояние")
        print(f"Ошибка загрузки сохранённого состояния: {error}")
        return

    commands = {
        "help": lambda: (show_help() or True),
        "exit": lambda: handle_exit(course),
    }

    print("CourseTracker 1.0")
    print("Введите help для просмотра команд.")

    running = True
    undo_history: list[Course] = []
    saved_snapshot: Course | None = None

    while running:

        before_command: Course | None = None
        transaction: CourseTransaction | None = None
        command_failed = False
        command_error: BaseException | None = None

        try:
            user_input = input("\ncourse-tracker> ")
            args = shlex.split(user_input)

            if not args:
                continue

            command = args[0].casefold()

            if is_mutating_command(args):
                before_command = course.create_snapshot()
                transaction = CourseTransaction(course, before_command)
                transaction.__enter__()

            # Самостоятельные команды

            if command == "submit":
                handle_submit(args[1:], course)
                continue

            if command == "history":
                handle_history(args[1:], course)
                continue

            if command == "journal":
                handle_journal(args[1:], course)
                continue

            if command == "top":
                handle_top(args[1:], course)
                continue

            if command == "export":

                if len(args) != 3:
                    print("Использование: export json|csv <путь_к_файлу>")
                    continue

                export_type = args[1].casefold()

                if export_type == "json":
                    handle_export_json(args[2:], course)

                elif export_type == "csv":
                    handle_export_csv(args[2:], course)

                else:
                    print(f"Неизвестный формат экспорта: {export_type}")

                continue

            # Команды с подкомандами

            if command in subcommands:

                if len(args) < 2:
                    print(f"Укажите подкоманду {command}.")
                    continue

                handler = subcommands[command].get(args[1].casefold())

                if handler is None:
                    print("Неизвестная подкоманда.")
                    continue

                handler(args[2:], course)
                continue

            if command == "snapshot":

                if len(args) != 2:
                    print("Использование: snapshot create|restore")
                    continue

                action = args[1].casefold()

                match action:

                    case "create":
                        saved_snapshot = course.create_snapshot()
                        print("Снимок состояния курса создан.")

                    case "restore":
                        if saved_snapshot is None:
                            print("Сначала необходимо создать снимок.")
                            continue

                        course.restore_snapshot(saved_snapshot)
                        print("Состояние курса восстановлено.")

                    case _:
                        print("Неизвестная команда snapshot.")

                continue

            if command == "undo":

                if args[1:]:
                    print("Использование: undo")
                    continue

                if not undo_history:
                    print("Нет изменений для отмены.")
                    continue

                previous_state = undo_history.pop()

                course.restore_snapshot(previous_state)

                print("Последнее изменение отменено.")

                continue

            if command == "save":
                handle_save(args[1:], course)
                continue

            if command == "memory":
                handle_memory(args[1:], course)
                continue

            # Обработка общих команд help и exit
            handler = commands.get(command)

            if handler is None:
                print("Неизвестная команда. Введите help.")
                continue

            running = handler()

        except ValueError as error:
            command_failed = True
            command_error = error
            print(f"Ошибка разбора команды: {error}")

        except (KeyboardInterrupt, EOFError) as error:
            command_failed = True
            command_error = error
            print("\nРабота завершена.")
            break

        except Exception as error:
            command_failed = True
            command_error = error
            logger.exception("Ошибка выполнения команды")
            print(f"Ошибка выполнения команды: {error}")

        finally:
            if transaction is not None:
                if command_failed:
                    transaction.__exit__(type(command_error), command_error, None)
                    print("Изменения отменены.")
                else:
                    transaction.__exit__(None, None, None)
            if (
                before_command is not None
                and not command_failed
                and course_to_dict(course) != course_to_dict(before_command)
            ):
                undo_history.append(before_command)


