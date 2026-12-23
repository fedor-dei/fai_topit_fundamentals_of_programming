# Отчёт по лабораторной работе № 5
# Итоговое консольное приложение CourseTracker

## 1. Цель работы

Разработать многофайловое консольное приложение для управления учебным курсом, студентами, лабораторными работами и попытками их сдачи. В проекте объединены модели предметной области, сервисная логика, коллекции, итераторы и генераторы, обработка исключений, JSON/CSV, транзакции, логирование, анализ памяти и автоматические тесты.

## 2. Архитектура приложения

Приложение запускается командой `python -m course_tracker`. CLI отвечает за получение и разбор команд, вывод и маршрутизацию. Бизнес-правила находятся в моделях и сервисе `Course`; сериализация и файловые операции изолированы в `storage.py`.

### 2.1. Структура проекта

```text
CourseTracker_refactored/
├── course_tracker/
│   ├── __init__.py
│   ├── __main__.py
│   ├── config.py
│   ├── exceptions.py
│   ├── models.py
│   ├── course.py
│   ├── journal.py
│   ├── storage.py
│   ├── transactions.py
│   ├── utils.py
│   ├── cli.py
│   └── commands/
│       ├── __init__.py
│       ├── students.py
│       ├── laboratories.py
│       ├── submissions.py
│       ├── reports.py
│       ├── data.py
│       └── analytics.py
├── tests/
│   ├── test_models.py
│   └── test_services.py
├── README.md
├── REPORT.md
├── pyproject.toml
├── requirements.txt
└── CourseTracker.py
```

`CourseTracker.py` оставлен как совместимый запускатель прежнего имени файла. Основной способ запуска — `python -m course_tracker`.

### 2.2. Диаграмма классов

```mermaid
classDiagram
    class Student {
        +student_id
        +full_name
        +group
        +registration_date
        +is_active
        +submissions
        +average_score
        +best_score(laboratory_id)
        +add_submission(submission)
    }
    class Laboratory {
        +laboratory_id
        +title
        +description
        +max_score
        +deadline
        +tags
    }
    class Submission {
        +student_id
        +laboratory_id
        +attempt
        +score
        +submitted_at
        +status
        +set_status(status)
    }
    class Course {
        -_students
        -_laboratories
        +add_student(student)
        +add_laboratory(laboratory)
        +submit(...)
        +missing_laboratories(student_id)
        +student_report(student_id)
        +group_report()
        +laboratory_report(laboratory_id)
        +top_students(limit)
        +create_snapshot()
        +restore_snapshot(snapshot)
    }
    class CourseJournal {
        -_events
        +add_event(event)
        +events_for_student(student_id)
        +events_by_type(event_type)
        +summary()
    }
    class CourseEvent {
        <<abstract>>
        +created_at
        +student_id
        +describe()
    }
    class SubmissionEvent
    class SubmissionStatusEvent
    class StudentEvent
    class AttendanceEvent
    class CommentEvent
    class DeadlineEvent
    class CourseTransaction {
        +__enter__()
        +__exit__(...)
    }
    Course "1" o-- "*" Student
    Course "1" o-- "*" Laboratory
    Student "1" *-- "*" Submission
    Course "1" o-- "1" CourseJournal
    CourseJournal "1" o-- "*" CourseEvent
    CourseEvent <|-- SubmissionEvent
    CourseEvent <|-- SubmissionStatusEvent
    CourseEvent <|-- StudentEvent
    CourseEvent <|-- AttendanceEvent
    CourseEvent <|-- CommentEvent
    CourseEvent <|-- DeadlineEvent
    CourseTransaction ..> Course : snapshot / rollback
```

### 2.3. Диаграмма зависимостей модулей

```mermaid
flowchart TD
    MAIN[__main__.py] --> CLI[cli.py]
    CLI --> CMDS[commands/*]
    CLI --> COURSE[course.py]
    CLI --> STORE[storage.py]
    CLI --> TX[transactions.py]
    CMDS --> COURSE
    CMDS --> MODELS[models.py]
    CMDS --> JOURNAL[journal.py]
    STORE --> COURSE
    STORE --> MODELS
    STORE --> JOURNAL
    COURSE --> MODELS
    COURSE --> JOURNAL
    COURSE --> EXC[exceptions.py]
    COURSE --> UTILS[utils.py]
    TX --> COURSE
    TESTS[tests/*] --> MODELS
    TESTS --> COURSE
```

## 3. Обоснование выбора коллекций

| Коллекция | Использование | Обоснование |
|---|---|---|
| `dict` | Студенты и лабораторные в `Course` | Поиск объекта по идентификатору в среднем за O(1) |
| `list` | Попытки студента, события журнала, результаты отчётов | Сохраняет порядок добавления, удобна для последовательного обхода |
| `set` | Теги лабораторной и набор уже принятых лабораторных | Уникальность элементов и быстрые проверки вхождения |
| `tuple` | Публичное свойство `Student.submissions` | Не позволяет вызывающему коду менять сам список попыток |
| generator | `ScoreView`, `FilteredJournalView`, фильтрующие методы | Ленивый обход без создания промежуточного списка |

## 4. Анализ алгоритмов

### 4.1. Поиск несданных лабораторных работ

Псевдокод:

```text
получить студента по ID
accepted = пустое множество
для каждой попытки студента:
    если статус попытки accepted:
        добавить ID лабораторной в accepted
missing = пустой список
для каждой лабораторной курса:
    если ID лабораторной отсутствует в accepted:
        добавить лабораторную в missing
вернуть missing
```

Пусть `A` — количество попыток студента, `L` — количество лабораторных работ. Построение множества занимает O(A), проход по лабораторным — O(L), проверка вхождения в множество — O(1) в среднем. Итоговая временная сложность — **O(A + L)**. Дополнительная память — O(U + M), где U — число уникальных принятых работ (не больше A), M — размер результата (не больше L).

### 4.2. Формирование рейтинга

Псевдокод:

```text
получить всех студентов
отсортировать по убыванию среднего результата и затем по имени
если limit = 0: вернуть пустой список
найти средний результат на позиции limit
вернуть всех студентов с результатом не ниже граничного
```

Пусть `S` — число студентов. Сортировка требует O(S log S), дополнительная память для отсортированного списка и результата — O(S). Равные результаты на границе включаются в итог.

## 5. Ссылочная модель и снимки

`Course.create_snapshot()` использует `copy.deepcopy(self)`. Глубокое копирование всего объекта курса одной операцией важно: общий механизм memo сохраняет внутренние связи между студентами, попытками и событиями журнала.

```text
Текущий Course
  ├── _students ──> Student ──> Submission
  ├── _laboratories ──> Laboratory
  └── journal ──> SubmissionEvent ──┐
                                   └──> та же Submission
             |
             | copy.deepcopy(Course)
             v
Независимый снимок с соответствующей внутренней структурой ссылок
```

`CourseTransaction` создаёт снимок при входе в контекст. Если внутри блока возникает исключение, `__exit__` восстанавливает прежнее состояние. CLI использует снимок перед изменяющими командами; при успешном изменении он также сохраняет снимок в стеке `undo`.

Снимки и история отмены существуют только в памяти текущего запуска. Они не сериализуются в JSON.

## 6. Анализ потребления памяти

Используются `sys.getsizeof()` и `tracemalloc`. `sys.getsizeof()` показывает поверхностный размер объекта, а `tracemalloc` фиксирует дополнительную Python-память при создании структур. В обычном запуске CLI трассировка включается до загрузки JSON-состояния, поэтому учитываются выделения при построении объектов курса.

Контрольный запуск `memory profile` выполнен на искусственном курсе с 1 студентом и 1000 попытками. Среда измерения: Python 3.13.5. Значения могут меняться в другой среде.

| Показатель | Список из 1000 оценок | Генератор оценок |
|---|---:|---:|
| `sys.getsizeof()` объекта, байт | 8856 | 208 |
| Дополнительная память после создания, байт | 8912 | 560 |
| Пиковая память создания, байт | 17072 | 560 |
| Сумма значений | 49545.0 | 49545.0 |

На данном объёме генератор потребовал существенно меньше дополнительной памяти. Для очень маленького набора размер генераторного кадра может превысить память списка; сравнивать результаты нужно на достаточно большой выборке и в одинаковой среде.

## 7. Иерархия исключений

```text
Exception
└── CourseTrackerError
    ├── ValidationError (также ValueError)
    │   └── DuplicateEntityError
    ├── EntityNotFoundError (также KeyError)
    ├── PersistenceError
    └── TransactionError
```

Модели сообщают о некорректных данных через `ValidationError`. Повторная регистрация использует `DuplicateEntityError`, отсутствие объекта — `EntityNotFoundError`. Ошибки чтения и записи оборачиваются в `PersistenceError`. Стандартные `TypeError`, `OSError`, `csv.Error` и исключения JSON также обрабатываются на соответствующем уровне.

## 8. Сохранение и транзакции

Сохранение выполняется в следующем порядке:

```text
Course
  -> course_to_dict()
  -> JSON во временный файл <имя>.tmp
  -> flush() и fsync()
  -> os.replace(временный, основной)
```

Временный файл создаётся в той же папке. Замена через `os.replace` обеспечивает атомарную подмену имени файла на поддерживаемых файловых системах. При ошибке временный файл удаляется, а основное состояние не заменяется незавершённой записью.

Загрузка сначала восстанавливает лабораторные, затем студентов и их попытки, затем журнал. Это позволяет связывать события журнала с теми же объектами попыток, которые находятся у студента. Исправлена повторная генерация событий регистрации поверх сохранённого журнала.

## 9. Тестирование

Тесты размещены в двух файлах и работают напрямую с моделями и сервисами, без интерактивного CLI и без реальных файлов.

| № | Сценарий | Проверка |
|---|---|---|
| 1 | Создание студента | Поля и начальный статус |
| 2 | Пустой ID студента | `ValidationError` |
| 3 | ID с пробелами | `ValidationError` |
| 4 | Пустое имя | `ValidationError` |
| 5 | Создание лабораторной | Нормализация тегов |
| 6 | Нулевой максимальный балл | `ValidationError` |
| 7 | Пустой тег | `ValidationError` |
| 8 | Оценка выше максимума модели | `ValidationError` |
| 9 | Повторный ID студента | `DuplicateEntityError` |
| 10 | Оценка выше максимума лабораторной | `ValidationError` |
| 11 | Несколько попыток | Последовательная нумерация |
| 12 | Лучший результат | Возвращается максимум |
| 13 | Средний результат | `pytest.approx()` |
| 14 | Несданные работы | Возвращается работа без accepted-попытки |
| 15 | Снимок и транзакция | Независимость снимка и откат |
| 16 | Сериализация в памяти | Журнал не дублируется после восстановления |
| 17 | Устаревший журнал | Дубликаты событий регистрации нормализуются, пропущенная регистрация восстанавливается |

Фактический результат проверки командой `python -m pytest -q` в подготовленном проекте:

```text
17 passed
```

## Вывод

CourseTracker организован как многофайловое приложение с отдельными моделями, сервисным слоем, журналом событий, хранилищем, обработчиками команд и CLI. Основные операции управления студентами, лабораторными и попытками, поиск, отчёты, импорт/экспорт, JSON-сохранение, снимки, отмена, транзакционный откат, логирование и анализ памяти реализованы. Подготовлены модульные тесты, и в контрольном запуске все 17 тестов завершились успешно.
