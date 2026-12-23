from __future__ import annotations

from datetime import datetime

from ..course import Course
from ..models import Laboratory

def handle_lab_add(
    arguments: list[str],
    course: Course
) -> None:
    """Регистрирует новую лабораторную работу."""

    if len(arguments) not in (5, 6):
        print(
            'Использование: lab add <id> "<название>" '
            '<макс. балл> <дата> <теги> ["<описание>"]'
        )
        return

    laboratory_id = arguments[0]
    title = arguments[1]
    max_score_raw = arguments[2]
    deadline_raw = arguments[3]
    tags_raw = arguments[4]
    description = arguments[5] if len(arguments) == 6 else ""

    # Преобразуем максимальный балл
    try:
        max_score = float(max_score_raw)
    except ValueError:
        print("Максимальный балл должен быть числом.")
        return

    # Преобразуем дату
    try:
        deadline = datetime.strptime(deadline_raw, "%Y-%m-%d")
    except ValueError:
        print("Дата должна иметь формат ГГГГ-ММ-ДД.")
        return

    # Преобразуем строку тегов в множество
    tags = set(tags_raw.split(","))

    try:
        laboratory = Laboratory(
            laboratory_id=laboratory_id,
            title=title,
            max_score=max_score,
            deadline=deadline,
            description=description,
            tags=tags
        )

        course.add_laboratory(laboratory)

    except (ValueError, TypeError) as error:
        print(f"Ошибка регистрации лабораторной: {error}")
        return

    print(
        f"Лабораторная работа «{laboratory.title}» "
        f"(ID: {laboratory.laboratory_id}) добавлена."
    )


def handle_lab_list(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит список зарегистрированных лабораторных работ."""

    if arguments:
        print("Использование: lab list")
        return

    laboratories = course.list_laboratories()

    if not laboratories:
        print("Лабораторные работы пока не зарегистрированы.")
        return

    print("\nСписок лабораторных работ:")
    print("-" * 100)

    print(
        f"{'ID':<12} | "
        f"{'Название':<25} | "
        f"{'Макс. балл':<12} | "
        f"{'Срок сдачи':<12} | "
        f"{'Теги'}"
    )

    print("-" * 100)

    for laboratory in laboratories:
        tags = ", ".join(sorted(laboratory.tags))

        print(
            f"{laboratory.laboratory_id:<12} | "
            f"{laboratory.title:<25} | "
            f"{laboratory.max_score:<12g} | "
            f"{laboratory.deadline:%Y-%m-%d} | "
            f"{tags}"
        )

    print(f"\nВсего лабораторных работ: {len(laboratories)}")


def handle_lab_show(
    arguments: list[str],
    course: Course
) -> None:
    """Выводит подробную информацию о лабораторной работе."""

    if len(arguments) != 1:
        print("Использование: lab show <id>")
        return

    laboratory_id = arguments[0]

    try:
        laboratory = course.get_laboratory(laboratory_id)

    except KeyError:
        print(
            f"Лабораторная работа с ID "
            f"{laboratory_id!r} не найдена."
        )
        return

    print("\nИнформация о лабораторной работе:")
    print("-" * 50)

    print(f"ID:             {laboratory.laboratory_id}")
    print(f"Название:       {laboratory.title}")
    print(f"Описание:       {laboratory.description}")
    print(f"Макс. результат: {laboratory.max_score:g}")
    print(
        f"Срок сдачи:     "
        f"{laboratory.deadline:%Y-%m-%d %H:%M}"
    )

    tags = ", ".join(sorted(laboratory.tags)) or "Нет тегов"
    print(f"Теги:           {tags}")


def handle_lab_search(
    arguments: list[str],
    course: Course
) -> None:
    """Ищет лабораторные работы по названию, описанию и тегам."""

    if not arguments:
        print('Использование: lab search "<запрос>"')
        return

    query = " ".join(arguments).strip()

    if not query:
        print("Поисковый запрос не может быть пустым.")
        return

    laboratories = course.search_laboratories(query)

    if not laboratories:
        print(f"По запросу {query!r} ничего не найдено.")
        return

    print(f"\nРезультаты поиска: {query!r}")
    print("-" * 85)

    print(
        f"{'ID':<12} | "
        f"{'Название':<25} | "
        f"{'Макс. балл':<12} | "
        f"{'Срок сдачи':<12} | "
        f"Теги"
    )

    print("-" * 85)

    for laboratory in laboratories:
        tags = ", ".join(sorted(laboratory.tags)) or "Нет тегов"

        print(
            f"{laboratory.laboratory_id:<12} | "
            f"{laboratory.title:<25} | "
            f"{laboratory.max_score:<12g} | "
            f"{laboratory.deadline:%Y-%m-%d} | "
            f"{tags}"
        )

    print(f"\nНайдено лабораторных работ: {len(laboratories)}")


