import json
import os
import tempfile

from course_tracker.models import (
    Laboratory,
    Student,
    Submission,
    lab_from_dict,
    student_from_dict,
    submission_from_dict,
)


def save_to_json(tracker, filepath):
    """Сохраняет состояние сервиса в JSON-файл атомарно.

    Как работает атомарность:
    1. Создаём временный файл в той же папке, что и целевой.
    2. Записываем все данные во временный файл.
    3. Делаем os.replace() — это атомарная операция замены.
       Либо файл заменится целиком, либо не заменится вообще.
    """
    data = {
        "students": [s.to_dict() for s in tracker.students.values()],
        "labs": [lab.to_dict() for lab in tracker.labs.values()],
        "submissions": [sub.to_dict() for sub in tracker.submissions],
    }

    # Получаем папку, где лежит целевой файл
    dir_name = os.path.dirname(filepath)

    # Создаём временный файл в той же папке (важно, чтобы он был на том же диске!)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=dir_name, suffix=".tmp", delete=False
    ) as tmp_file:
        json.dump(data, tmp_file, ensure_ascii=False, indent=2)
        tmp_name = tmp_file.name

    try:
        # Атомарная замена временного файла на целевой
        os.replace(tmp_name, filepath)
    except Exception:
        # Если замена не удалась, удаляем временный файл
        os.unlink(tmp_name)
        raise


def load_from_json(tracker, filepath):
    """Загружает состояние сервиса из JSON-файла

    Если файла нет — ничего не делаем (считаем, что это первый запуск).
    """
    if not os.path.exists(filepath):
        return

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Очищаем текущее состояние
    tracker.students.clear()
    tracker.labs.clear()
    tracker.submissions.clear()

    # Восстанавливаем студентов
    for s_data in data.get("students", []):
        student = student_from_dict(s_data)
        tracker.students[student.student_id] = student

    # Восстанавливаем лабораторные
    for lab_data in data.get("labs", []):
        lab = lab_from_dict(lab_data)
        tracker.labs[lab.lab_id] = lab

    # Восстанавливаем попытки
    for sub_data in data.get("submissions", []):
        submission = submission_from_dict(sub_data)
        tracker.submissions.append(submission)