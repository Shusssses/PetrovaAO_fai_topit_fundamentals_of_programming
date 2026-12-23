from datetime import datetime

from course_tracker.exceptions import ValidationError

def _validate_student_id(student_id):
    """Проверка идентификатора студента"""
    if not isinstance(student_id, str):
        raise ValidationError("Идентификатор должен быть строкой")
    if not student_id:
        raise ValidationError("Идентификатор не может быть пустым")
    if " " in student_id:
        raise ValidationError("Идентификатор не может содержать пробелы")


def _validate_name(full_name):
    """Проверка полного имени"""
    if not isinstance(full_name, str):
        raise ValidationError("Имя должно быть строкой")
    if not full_name.strip():
        raise ValidationError("Имя не может быть пустым")


def _validate_lab_id(lab_id):
    """Проверка идентификатора лабораторной работы"""
    if not isinstance(lab_id, str) or not lab_id.strip():
        raise ValidationError("Идентификатор работы не может быть пустым")


def _validate_title(title):
    """Проверка названия работы"""
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Название работы не может быть пустым")


def _validate_max_score(max_score):
    """Проверка максимального балла"""
    try:
        value = float(max_score)
    except (TypeError, ValueError):
        raise ValidationError("Максимальный результат должен быть числом")
    if value <= 0:
        raise ValidationError("Максимальный результат должен быть положительным")


def _parse_deadline(deadline):
    """Преобразуем строку вида '2026-10-15' в объект datetime"""
    try:
        return datetime.strptime(deadline, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise ValidationError("Дата дедлайна должна быть в формате ГГГГ-ММ-ДД")


def _normalize_tags(tags):
    """Превращаем список тегов в множество маленьких строк без пустых"""
    if not isinstance(tags, (list, set, tuple)):
        raise ValidationError("Теги должны быть списком или множеством")

    normalized = set()
    for tag in tags:
        if not isinstance(tag, str):
            raise ValidationError("Тег должен быть строкой")
        cleaned = tag.strip().lower()
        if not cleaned:
            raise ValidationError("Тег не может быть пустым")
        normalized.add(cleaned)
    return normalized



class Student:

    def __init__(self, student_id, full_name, group):
        # Вызываем обычные функции для проверки
        _validate_student_id(student_id)
        _validate_name(full_name)

        self.student_id = student_id
        self.full_name = full_name
        self.group = group
        self.registration_date = datetime.now()
        self.is_active = True

    def deactivate(self):
        """Деактивировать студента (остаётся в истории)"""
        self.is_active = False

    def activate(self):
        """Активировать студента обратно"""
        self.is_active = True

    def __repr__(self):
        """Как объект будет выглядеть при print() и в отладчике"""
        return (
            f"Student(id={self.student_id!r}, "
            f"name={self.full_name!r}, group={self.group!r})"
        )
    def to_dict(self):
        return {
            "student_id": self.student_id,
            "full_name": self.full_name,
            "group": self.group,
            "registration_date": self.registration_date.isoformat(),
            "is_active": self.is_active,
        }

def student_from_dict(data):
    """Создаёт студента из словаря (для загрузки из файла)
    Используем __new__, чтобы обойти __init__ и не запускать проверки валидации
    повторно — данные уже были проверены при сохранении."""
    student = Student.__new__(Student)
    student.student_id = data["student_id"]
    student.full_name = data["full_name"]
    student.group = data["group"]
    student.registration_date = datetime.fromisoformat(data["registration_date"])
    student.is_active = data["is_active"]
    return student

class Laboratory:

    def __init__(self, lab_id, title, description, max_score, deadline, tags=None):
        _validate_lab_id(lab_id)
        _validate_title(title)
        _validate_max_score(max_score)

        self.lab_id = lab_id
        self.title = title
        self.description = description
        self.max_score = float(max_score)
        self.deadline = _parse_deadline(deadline)
        self.tags = _normalize_tags(tags or [])

    def __repr__(self):
        return f"Laboratory(id={self.lab_id!r}, title={self.title!r})"

    def to_dict(self):
        return {
            "lab_id": self.lab_id,
            "title": self.title,
            "description": self.description,
            "max_score": self.max_score,
            "deadline": self.deadline.isoformat(),
            "tags": list(self.tags),  # множество превращаем в список для JSON
        }

def lab_from_dict(data):
    """Создаёт лабу из словаря"""
    lab = Laboratory.__new__(Laboratory)
    lab.lab_id = data["lab_id"]
    lab.title = data["title"]
    lab.description = data["description"]
    lab.max_score = data["max_score"]
    lab.deadline = datetime.fromisoformat(data["deadline"])
    lab.tags = set(data["tags"])
    return lab

class Submission:
    VALID_STATUSES = ("submitted", "accepted", "rejected")

    def __init__(self, student_id, laboratory_id, attempt, score,
                 max_score, comment="", status="submitted"):
        if not student_id or not isinstance(student_id, str):
            raise ValidationError("Не указан идентификатор студента")
        if not laboratory_id or not isinstance(laboratory_id, str):
            raise ValidationError("Не указан идентификатор работы")
        if not isinstance(attempt, int) or attempt <= 0:
            raise ValidationError("Номер попытки должен быть положительным целым")
        try:
            score = float(score)
        except (TypeError, ValueError):
            raise ValidationError("Результат должен быть числом")
        if score < 0 or score > max_score:
            raise ValidationError(
                f"Результат {score} вне диапазона [0, {max_score}]"
            )
        if status not in self.VALID_STATUSES:
            raise ValidationError(
                f"Недопустимый статус '{status}'. "
                f"Разрешены: {self.VALID_STATUSES}"
            )

        self.student_id = student_id
        self.laboratory_id = laboratory_id
        self.attempt = attempt
        self.score = score
        self.max_score = max_score
        self.comment = comment
        self.status = status
        self.submitted_at = datetime.now()

    def accept(self):
        """Принять попытку."""
        self.status = "accepted"

    def reject(self):
        """Отклонить попытку."""
        self.status = "rejected"

    def __repr__(self):
        return (
            f"Submission(student={self.student_id!r}, "
            f"lab={self.laboratory_id!r}, "
            f"attempt={self.attempt}, score={self.score})"
        )
    def to_dict(self):
        return {
            "student_id": self.student_id,
            "laboratory_id": self.laboratory_id,
            "attempt": self.attempt,
            "score": self.score,
            "max_score": self.max_score,
            "comment": self.comment,
            "status": self.status,
            "submitted_at": self.submitted_at.isoformat(),
        }

def submission_from_dict(data):
    """Создаёт попытку сдачи из словаря"""
    sub = Submission.__new__(Submission)
    sub.student_id = data["student_id"]
    sub.laboratory_id = data["laboratory_id"]
    sub.attempt = data["attempt"]
    sub.score = data["score"]
    sub.max_score = data["max_score"]
    sub.comment = data["comment"]
    sub.status = data["status"]
    sub.submitted_at = datetime.fromisoformat(data["submitted_at"])
    return sub