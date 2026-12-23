import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Laboratory, Student, Submission


# ---------- Тесты Student ----------

def test_student_is_created():
    student = Student("s001", "Анна Смирнова", "P3120")
    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.group == "P3120"
    assert student.is_active is True


def test_student_rejects_empty_id():
    """Пустой идентификатор"""
    with pytest.raises(ValidationError):
        Student("", "Анна Смирнова", "P3120")


def test_student_rejects_id_with_spaces():
    """Идентификатор с пробелами"""
    with pytest.raises(ValidationError):
        Student("s 001", "Анна Смирнова", "P3120")


def test_student_rejects_empty_name():
    """Пустое имя"""
    with pytest.raises(ValidationError):
        Student("s001", "", "P3120")


def test_student_rejects_whitespace_only_name():
    """Имя из одних пробелов"""
    with pytest.raises(ValidationError):
        Student("s001", "   ", "P3120")


def test_student_deactivate_activate():
    """Методы deactivate/activate меняют флаг is_active"""
    student = Student("s001", "Анна Смирнова", "P3120")
    student.deactivate()
    assert student.is_active is False
    student.activate()
    assert student.is_active is True


# ---------- Тесты Laboratory ----------

def test_lab_is_created():
    """Корректная лабораторная создаётся"""
    lab = Laboratory(
        lab_id="lab_01",
        title="Базовые типы",
        description="Описание",
        max_score=100,
        deadline="2026-10-15",
        tags=["python", "types"],
    )
    assert lab.lab_id == "lab_01"
    assert lab.max_score == 100.0
    assert lab.tags == {"python", "types"}


def test_lab_rejects_empty_id():
    """"Пустой id"""
    with pytest.raises(ValidationError):
        Laboratory("", "Title", "desc", 100, "2026-10-15")


def test_lab_rejects_negative_max_score():
    """"Максимальный балл должен быть положительным"""
    with pytest.raises(ValidationError):
        Laboratory("lab_01", "Title", "desc", -10, "2026-10-15")


def test_lab_rejects_invalid_deadline():
    """Неверный формат даты"""
    with pytest.raises(ValidationError):
        Laboratory("lab_01", "Title", "desc", 100, "15-10-2026")


def test_lab_tags_are_normalized():
    """Теги приводятся к нижнему регистру, повторы убираются"""
    lab = Laboratory(
        lab_id="lab_01",
        title="Title",
        description="desc",
        max_score=100,
        deadline="2026-10-15",
        tags=["Python", "PYTHON", "  types  "],
    )
    assert lab.tags == {"python", "types"}

def test_lab_rejects_empty_tag():
    """Пустой тег — ошибка"""
    with pytest.raises(ValidationError):
        Laboratory(
            "lab_01", "Title", "desc", 100, "2026-10-15",
            tags=["python", ""],
        )


def test_lab_tags_deduplicated():
    """Повторы тегов с разным регистром схлопываются."""
    lab = Laboratory(
        "lab_01", "Title", "desc", 100, "2026-10-15",
        tags=["Python", "PYTHON", "python"],
    )
    assert lab.tags == {"python"}


# ---------- Тесты Submission ----------

def test_submission_is_created():
    """Корректная попытка создаётся со статусом 'submitted'"""
    sub = Submission(
        student_id="s001",
        laboratory_id="lab_01",
        attempt=1,
        score=87.5,
        max_score=100,
        comment="Первая попытка",
    )
    assert sub.student_id == "s001"
    assert sub.attempt == 1
    assert sub.score == 87.5
    assert sub.status == "submitted"


def test_submission_rejects_too_large_score():
    """Балл выше максимума"""
    with pytest.raises(ValidationError):
        Submission(
            student_id="s001",
            laboratory_id="lab_01",
            attempt=1,
            score=101,
            max_score=100,
        )


def test_submission_rejects_negative_score():
    """Отрицательный балл"""
    with pytest.raises(ValidationError):
        Submission(
            student_id="s001",
            laboratory_id="lab_01",
            attempt=1,
            score=-5,
            max_score=100,
        )


def test_submission_rejects_zero_attempt():
    """Номер попытки должен быть положительным"""
    with pytest.raises(ValidationError):
        Submission(
            student_id="s001",
            laboratory_id="lab_01",
            attempt=0,
            score=50,
            max_score=100,
        )


def test_submission_rejects_invalid_status():
    """Неизвестный статус — ошибка"""
    with pytest.raises(ValidationError):
        Submission(
            student_id="s001",
            laboratory_id="lab_01",
            attempt=1,
            score=50,
            max_score=100,
            status="unknown",
        )


def test_submission_accept_reject():
    """Методы accept/reject меняют статус"""
    sub = Submission("s001", "lab_01", 1, 80, 100)
    sub.accept()
    assert sub.status == "accepted"
    sub.reject()
    assert sub.status == "rejected"