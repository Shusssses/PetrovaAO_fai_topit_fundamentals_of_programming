import pytest

from course_tracker.exceptions import (
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from course_tracker.services import CourseTracker


# ---------- Студенты ----------

def test_add_student():
    """Студент добавляется и возвращается"""
    tracker = CourseTracker()
    student = tracker.add_student("s001", "Анна Смирнова", "P3120")
    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"


def test_duplicate_student_rejected():
    """Повторная регистрация того же ID отклоняется"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна Смирнова", "P3120")
    with pytest.raises(DuplicateError):
        tracker.add_student("s001", "Пётр Иванов", "P3120")


def test_get_nonexistent_student_raises():
    """Запрос несуществующего студента — NotFoundError"""
    tracker = CourseTracker()
    with pytest.raises(NotFoundError):
        tracker.get_student("s999")


def test_list_students_sorted_by_name():
    """Список студентов сортируется по имени"""
    tracker = CourseTracker()
    tracker.add_student("s002", "Борис", "P3120")
    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_student("s003", "Виктор", "P3120")

    names = [s.full_name for s in tracker.list_students(sort_by="name")

]
    assert names == ["Анна", "Борис", "Виктор"]


def test_search_students_case_insensitive():
    """Поиск не зависит от регистра"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна Смирнова", "P3120")

    results = tracker.search_students("смИР")
    assert len(results) == 1
    assert results[0].student_id == "s001"


def test_search_students_empty_query_raises():
    """Пустой запрос — ошибка"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    with pytest.raises(ValidationError):
        tracker.search_students("")


def test_deactivate_student():
    """Деактивация меняет флаг is_active"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна Смирнова", "P3120")
    tracker.deactivate_student("s001")

    student = tracker.get_student("s001")
    assert student.is_active is False


# ---------- Лабораторные работы ----------

def test_add_lab():
    """Лабораторная работа добавляется"""
    tracker = CourseTracker()
    lab = tracker.add_lab(
        "lab_01", "Базовые типы", "Описание",
        max_score=100, deadline="2026-10-15", tags=["python", "types"],
    )
    assert lab.lab_id == "lab_01"
    assert lab.tags == {"python", "types"}


def test_duplicate_lab_rejected():
    """Повторный ID работы — ошибка"""
    tracker = CourseTracker()
    tracker.add_lab("lab_01", "L1", "d", 100, "2026-10-15")
    with pytest.raises(DuplicateError):
        tracker.add_lab("lab_01", "L2", "d", 100, "2026-10-15")


def test_search_labs_by_tag():
    """Поиск находит работу по тегу"""
    tracker = CourseTracker()
    tracker.add_lab("lab_01", "L1", "d1", 100, "2026-10-15", tags=["python"])
    tracker.add_lab("lab_02", "L2", "d2", 100, "2026-10-15", tags=["java"])

    results = tracker.search_labs("python")
    assert len(results) == 1
    assert results[0].lab_id == "lab_01"


# ---------- Попытки сдачи ----------

def _make_tracker_with_student_and_lab():
    """Вспомогательная функция: создаёт сервис со студентом и лабой.

    Вынесена отдельно, чтобы не дублировать код в нескольких тестах"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна Смирнова", "P3120")
    tracker.add_lab(
        "lab_01", "Базовые типы", "Описание",
        max_score=100, deadline="2026-10-15",
    )
    return tracker


def test_submit_auto_attempt_number():
    """Номер попытки назначается автоматически"""
    tracker = _make_tracker_with_student_and_lab()

    s1 = tracker.submit("s001", "lab_01", 50)
    s2 = tracker.submit("s001", "lab_01", 70)
    s3 = tracker.submit("s001", "lab_01", 87.5)

    assert s1.attempt == 1
    assert s2.attempt == 2
    assert s3.attempt == 3


def test_submit_to_nonexistent_lab_raises():
    """Сдача несуществующей работы — NotFoundError"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    with pytest.raises(NotFoundError):
        tracker.submit("s001", "lab_999", 50)


def test_submit_score_out_of_range():
    """Балл вне диапазона — ValidationError (проверяется в модели)"""
    tracker = _make_tracker_with_student_and_lab()
    with pytest.raises(ValidationError):
        tracker.submit("s001", "lab_01", 150)


def test_accept_and_reject_submission():
    """Попытку можно принять и отклонить"""
    tracker = _make_tracker_with_student_and_lab()
    tracker.submit("s001", "lab_01", 50)

    tracker.accept_submission("s001", "lab_01", 1)
    sub = tracker.get_submission("s001", "lab_01", 1)
    assert sub.status == "accepted"

    tracker.reject_submission("s001", "lab_01", 1, "Плохо")
    sub = tracker.get_submission("s001", "lab_01", 1)
    assert sub.status == "rejected"
    assert sub.comment == "Плохо"


def test_student_history():
    """История возвращает все попытки студента"""
    tracker = _make_tracker_with_student_and_lab()
    tracker.add_lab("lab_02", "L2", "d", max_score=100, deadline="2026-10-15")

    tracker.submit("s001", "lab_01", 50)
    tracker.submit("s001", "lab_02", 70)
    tracker.submit("s001", "lab_01", 80)

    history = tracker.get_student_history("s001")
    assert len(history) == 3


# ---------- Отчёты ----------

def test_student_report_best_and_average():
    """Отчёт по студенту: лучший и средний балл"""
    tracker = _make_tracker_with_student_and_lab()
    tracker.submit("s001", "lab_01", 50)
    tracker.submit("s001", "lab_01", 90)

    report = tracker.student_report("s001")
    assert report["best_score"] == 90
    # pytest.approx — для сравнения вещественных чисел с допуском
    assert report["average_score"] == pytest.approx(70.0)


def test_missing_labs():
    """Несданные работы — те, по которым нет accepted попытки"""
    tracker = _make_tracker_with_student_and_lab()
    tracker.add_lab("lab_02", "L2", "d", max_score=100, deadline="2026-10-15")

    tracker.submit("s001", "lab_01", 80)
    tracker.accept_submission("s001", "lab_01", 1)

    missing = tracker.missing_labs("s001")
    assert len(missing) == 1
    assert missing[0].lab_id == "lab_02"


def test_topstudents():
    """Топ студентов — по среднему баллу"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_student("s002", "Борис", "P3120")
    tracker.add_student("s003", "Виктор", "P3120")
    tracker.add_lab("lab_01", "L1", "d", 100, "2026-10-15")

    tracker.submit("s001", "lab_01", 60)   # средний 60
    tracker.submit("s002", "lab_01", 90)   # средний 90
    tracker.submit("s003", "lab_01", 75)   # средний 75

    top = tracker.top_students(n=2)
    assert len(top) == 2
    assert top[0][0].student_id == "s002"   # Борис — первый (90)
    assert top[1][0].student_id == "s003"   # Виктор — второй (75)


# ---------- Специальные методы и генераторы (Этап 3) ----------

def test_len_returns_student_count():
    """len(tracker) возвращает количество студентов."""
    tracker = CourseTracker()
    assert len(tracker) == 0

    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_student("s002", "Борис", "P3120")
    assert len(tracker) == 2


def test_iterate_over_tracker():
    """Цикл for по сервису проходит по всем студентам."""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_student("s002", "Борис", "P3120")

    names = [student.full_name for student in tracker]
    assert names == ["Анна", "Борис"]


def test_contains_operator():
    """Оператор in проверяет наличие студента по ID."""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")

    assert "s001" in tracker
    assert "s999" not in tracker


def test_generator_yields_submissions_one_by_one():
    """Генератор отдаёт попытки по одной."""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_lab("lab_01", "L1", "d", 100, "2026-10-15")

    tracker.submit("s001", "lab_01", 50)
    tracker.submit("s001", "lab_01", 80)

    # Получаем генератор (функция ещё не начала работать!)
    history_gen = tracker.iter_student_history("s001")

    # Забираем первую попытку
    first = next(history_gen)
    assert first.score == 50

    # Забираем вторую попытку
    second = next(history_gen)
    assert second.score == 80


def test_generator_independent_traversal():
    """Два генератора работают независимо друг от друга"""
    tracker = CourseTracker()
    tracker.add_student("s001", "Анна", "P3120")
    tracker.add_lab("lab_01", "L1", "d", 100, "2026-10-15")

    tracker.submit("s001", "lab_01", 50)
    tracker.submit("s001", "lab_01", 80)

    gen1 = tracker.iter_student_history("s001")
    gen2 = tracker.iter_student_history("s001")

    first_from_gen1 = next(gen1)
    assert first_from_gen1.score == 50

    first_from_gen2 = next(gen2)
    assert first_from_gen2.score == 50  # А не 80!