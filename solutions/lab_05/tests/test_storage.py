import os
import tempfile

from course_tracker.exceptions import CourseTrackerError
from course_tracker.services import CourseTracker


def test_save_and_load_json():
    """Данные сохраняются в файл и корректно загружаются обратно"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_lab("lab_01", "L1", "d", 100, "2026-10-15")
    tracker.submit("s001", "lab_01", 90)

    # Создаём временный файл для теста
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        filepath = tmp.name

    try:
        tracker.save(filepath)

        # Создаём новый пустой сервис и загружаем в него данные
        new_tracker = CourseTracker()
        new_tracker.load(filepath)

        assert len(new_tracker) == 1
        assert new_tracker.get_student("s001").full_name == "Анна"
        assert len(new_tracker.submissions) == 1
        assert new_tracker.submissions[0].score == 90
    finally:
        os.unlink(filepath)  # удаляем временный файл


def test_load_nonexistent_file_does_nothing():
    """Загрузка из несуществующего файла не должна вызывать ошибку"""
    tracker = CourseTracker()
    tracker.load("nonexistent_file.json")
    assert len(tracker) == 0


def test_undo_restores_previous_state():
    """Команда undo откатывает сервис к предыдущему состоянию"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")

    # Сохраняем снимок перед изменением
    tracker.save_snapshot()

    tracker.add_student("s002", "Борис", "P3120")
    assert len(tracker) == 2

    # Откатываемся
    tracker.undo()

    assert len(tracker) == 1
    assert "s002" not in tracker
    assert "s001" in tracker


def test_undo_empty_history_raises():
    """Откат при пустой истории должен вызывать ошибку"""
    tracker = CourseTracker()
    try:
        tracker.undo()
    except CourseTrackerError:
        pass  # Ожидаемая ошибка
    else:
        raise AssertionError("Ожидалась ошибка CourseTrackerError при откате пустой истории")


def test_snapshot_is_independent():
    """Снимок должен быть независим от текущего состояния"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    tracker.save_snapshot()

    # Меняем имя студента
    tracker.get_student("s001").full_name = "Анна Иванова"

    # Откатываемся
    tracker.undo()

    # Имя должно вернуться к исходному
    assert tracker.get_student("s001").full_name == "Анна"