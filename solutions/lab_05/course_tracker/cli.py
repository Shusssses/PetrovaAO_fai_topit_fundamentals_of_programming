import csv
import json
import os
import shlex
import sys
import tracemalloc

from course_tracker.exceptions import CourseTrackerError
from course_tracker.services import CourseTracker
import time
from contextlib import contextmanager

@contextmanager
def timer():
    """Контекстный менеджер для замера времени выполнения кода"""
    start = time.time()
    print("Выполнение...")
    try:
        yield  # здесь выполняется код внутри блока with
    finally:
        end = time.time()
        print(f"Время выполнения: {end - start:.4f} сек.")

DATA_FILE = "data.json"


def main():
    tracemalloc.start()
    tracker = CourseTracker()

    # Загружаем данные, если файл есть
    if os.path.exists(DATA_FILE) and os.path.getsize(DATA_FILE) > 0:
        tracker.load(DATA_FILE)

    print("CourseTracker 1.0. Введите 'help' для справки")

    while True:
        try:
            line = input("course-tracker> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nПока!")
            break

        if not line:
            continue

        # Разбиваем строку на слова (shlex умеет работать с кавычками)
        try:
            parts = shlex.split(line)
        except ValueError:
            print("Ошибка в кавычках")
            continue

        command = parts[0].lower()
        args = parts[1:]

        # Делаем снимок перед командами, которые что-то меняют
        if command in ("student", "lab", "submit", "submission", "import", "undo"):
            tracker.save_snapshot()

        try:
            with timer():
                run_command(tracker, command, args)
        except CourseTrackerError as e:
            print(f"Ошибка: {e}")
        except Exception as e:
            print(f"Неожиданная ошибка: {e}")

        if command == "exit":
            break


def run_command(tracker, command, args):
    """Распределяем команды по функциям через if/elif"""
    if command == "help":
        print(
            "Команды: help, exit, student, lab, submit, submission, history, report, top, import, export, save, snapshot, undo, memory")
    elif command == "exit":
        tracker.save(DATA_FILE)
        print("Сохранено")
    elif command == "student":
        do_student(tracker, args)
    elif command == "lab":
        do_lab(tracker, args)
    elif command == "submit":
        do_submit(tracker, args)
    elif command == "submission":
        do_submission(tracker, args)
    elif command == "history":
        do_history(tracker, args)
    elif command == "report":
        do_report(tracker, args)
    elif command == "top":
        do_top(tracker, args)
    elif command == "import":
        do_import(tracker, args)
    elif command == "export":
        do_export(tracker, args)
    elif command == "save":
        tracker.save(DATA_FILE)
        print("Сохранено")
    elif command == "snapshot":
        do_snapshot(tracker, args)
    elif command == "undo":
        try:
            tracker.undo()
            print("Отменено")
        except CourseTrackerError as e:
            print(f"Ошибка: {e}")
    elif command == "memory":
        do_memory(tracker)
    else:
        print(f"Неизвестная команда: {command}")


# Обработчики команд

def do_student(tracker, args):
    if not args:
        print("Используй: student add/show/list/deactivate/activate/search")
        return

    action = args[0].lower()
    rest = args[1:]

    if action == "add":
        if len(rest) < 3:
            print("Нужно 3 аргумента: ID ИМЯ ГРУППА")
            return
        tracker.add_student(rest[0], rest[1], rest[2])
        print("Студент добавлен.")
    elif action == "list":
        for s in tracker.list_students():
            status = "активен" if s.is_active else "неактивен"
            print(f"{s.student_id} | {s.full_name} | {s.group} | {status}")
    elif action == "show":
        if not rest: return print("Укажи ID")
        s = tracker.get_student(rest[0])
        print(f"ID: {s.student_id}, Имя: {s.full_name}, Группа: {s.group}")
    elif action == "deactivate":
        if not rest: return print("Укажи ID")
        tracker.deactivate_student(rest[0])
        print("Деактивирован.")
    elif action == "activate":
        if not rest: return print("Укажи ID")
        tracker.activate_student(rest[0])
        print("Активирован.")
    elif action == "search":
        if not rest: return print("Укажи запрос")
        for s in tracker.search_students(" ".join(rest)):
            print(f"{s.student_id} - {s.full_name}")
    else:
        print(f"Неизвестно: student {action}")


def do_lab(tracker, args):
    if not args:
        print("Используй: lab add/show/list/search")
        return

    action = args[0].lower()
    rest = args[1:]

    if action == "add":
        if len(rest) < 4:
            print("Нужно: ID НАЗВАНИЕ МАКС_БАЛЛ ДЕДЛАЙН [ТЕГИ]")
            return
        tags = rest[4].split(",") if len(rest) > 4 else []
        tracker.add_lab(rest[0], rest[1], "", float(rest[2]), rest[3], tags)
        print("Лаба добавлена.")
    elif action == "list":
        for lab in tracker.list_labs():
            print(f"{lab.lab_id} | {lab.title} | {lab.max_score} | {lab.deadline:%Y-%m-%d}")
    elif action == "show":
        if not rest: return print("Укажи ID")
        lab = tracker.get_lab(rest[0])
        print(f"ID: {lab.lab_id}, Название: {lab.title}, Макс: {lab.max_score}")
    elif action == "search":
        if not rest: return print("Укажи запрос")
        for lab in tracker.search_labs(" ".join(rest)):
            print(f"{lab.lab_id} - {lab.title}")
    else:
        print(f"Неизвестно: lab {action}")


def do_submit(tracker, args):
    if len(args) < 3:
        print("Нужно: submit СТУДЕНТ ЛАБА БАЛЛ [КОММЕНТ]")
        return
    score = float(args[2])
    comment = " ".join(args[3:]) if len(args) > 3 else ""
    sub = tracker.submit(args[0], args[1], score, comment)
    print(f"Сохранена попытка № {sub.attempt}.")


def do_submission(tracker, args):
    if len(args) < 4:
        print("Нужно: submission accept/reject СТУДЕНТ ЛАБА НОМЕР [КОММЕНТ]")
        return

    action = args[0].lower()
    attempt = int(args[3])
    comment = " ".join(args[4:]) if len(args) > 4 else ""

    if action == "accept":
        tracker.accept_submission(args[1], args[2], attempt)
        print("Принято.")
    elif action == "reject":
        tracker.reject_submission(args[1], args[2], attempt, comment)
        print("Отклонено.")
    else:
        print("Нужно accept или reject.")


def do_history(tracker, args):
    if not args: return print("Укажи ID студента")
    history = tracker.get_student_history(args[0])
    if not history:
        print("Попыток нет.")
        return
    for s in history:
        print(f"Попытка {s.attempt}: {s.laboratory_id}, балл {s.score}, статус {s.status}")


def do_report(tracker, args):
    if not args: return print("Нужно: report student/group/lab/missing [ID]")

    action = args[0].lower()
    if action == "student":
        if len(args) < 2: return print("Укажи ID")
        rep = tracker.student_report(args[1])
        print(f"Студент: {rep['student'].full_name}")
        print(f"Сдано: {rep['completed_labs']}/{rep['total_labs']}")
        print(f"Лучший балл: {rep['best_score']:.2f}, Средний: {rep['average_score']:.2f}")
    elif action == "group":
        rep = tracker.group_report()
        for group, data in rep.items():
            print(f"Группа {group}: студентов {data['student_count']}, средний балл {data['average_score']:.2f}")
    elif action == "lab":
        if len(args) < 2: return print("Укажи ID лабы")
        rep = tracker.lab_report(args[1])
        print(f"Лаба {rep['lab'].title}: попыток {rep['total_submissions']}, средний балл {rep['average_score']:.2f}")
    elif action == "missing":
        for s in tracker:
            missing = tracker.missing_labs(s.student_id)
            if missing:
                print(f"{s.full_name} не сдал: {', '.join(lab.lab_id for lab in missing)}")
    else:
        print("Неизвестный отчёт.")


def do_top(tracker, args):
    n = int(args[0]) if args else 5
    top = tracker.top_students(n)
    for i, (student, avg) in enumerate(top, 1):
        print(f"{i}. {student.full_name} ({student.group}) — {avg:.2f}")


def do_import(tracker, args):
    if len(args) < 2:
        print("Нужно: import students/submissions ФАЙЛ.csv")
        return

    kind = args[0].lower()
    filepath = args[1]

    if not os.path.exists(filepath):
        print("Файл не найден.")
        return

    accepted = 0
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                try:
                    if kind == "students" and len(row) >= 3:
                        tracker.add_student(row[0], row[1], row[2])
                    elif kind == "submissions" and len(row) >= 3:
                        tracker.submit(row[0], row[1], float(row[2]))
                    accepted += 1
                except Exception:
                    pass  # Пропускаем плохие строки
    except Exception as e:
        print(f"Ошибка чтения: {e}")

    print(f"Импортировано строк: {accepted}")


def do_export(tracker, args):
    if len(args) < 2:
        print("Нужно: export json/csv ФАЙЛ")
        return

    fmt = args[0].lower()
    filepath = args[1]

    if fmt == "json":
        data = {
            "students": [s.to_dict() for s in tracker.students.values()],
            "labs": [lab.to_dict() for lab in tracker.labs.values()],
            "submissions": [sub.to_dict() for sub in tracker.submissions],
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    elif fmt == "csv":
        with open(filepath, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["student_id", "lab_id", "attempt", "score", "status"])
            for sub in tracker.submissions:
                writer.writerow([sub.student_id, sub.laboratory_id, sub.attempt, sub.score, sub.status])

    print(f"Экспортировано в {filepath}")


def do_snapshot(tracker, args):
    if args and args[0].lower() == "create":
        tracker.save_snapshot()
        print("Снимок создан.")
    elif args and args[0].lower() == "restore":
        try:
            tracker.undo()
            print("Восстановлено.")
        except CourseTrackerError as e:
            print(f"Ошибка: {e}")
    else:
        print("Нужно: snapshot create/restore")


def do_memory(tracker):
    print("--- Статистика объектов ---")
    print(f"Студенты: {len(tracker.students)}")
    print(f"Лабы: {len(tracker.labs)}")
    print(f"Попытки: {len(tracker.submissions)}")

    print("\n--- Размеры коллекций (sys.getsizeof) ---")
    print(f"Словарь студентов: {sys.getsizeof(tracker.students)} байт")
    print(f"Список попыток: {sys.getsizeof(tracker.submissions)} байт")

    print("\n--- Использование памяти (tracemalloc) ---")
    current, peak = tracemalloc.get_traced_memory()
    print(f"Текущая память: {current / 1024:.2f} КБ")
    print(f"Пиковая память: {peak / 1024:.2f} КБ")

    # Сравнение списка и генератора
    print("\n--- Сравнение списка и генератора ---")
    if tracker.students:
        # Берём первого студента для теста
        first_student_id = next(iter(tracker.students))

        # 1. Создаём список (загружает всё в память)
        history_list = list(tracker.iter_student_history(first_student_id))
        list_size = sys.getsizeof(history_list)

        # 2. Создаём генератор (ленивый, в памяти только объект-итератор)
        history_gen = tracker.iter_student_history(first_student_id)
        gen_size = sys.getsizeof(history_gen)

        print(f"Размер СПИСКА истории студента: {list_size} байт")
        print(f"Размер ГЕНЕРАТОРА истории студента: {gen_size} байт")
    else:
        print("Нет студентов для сравнения.")