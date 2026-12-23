from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional
@dataclass
class Submission:
    """Попытка сдачи лабораторной работы.
    Attributes:
        student_id: Идентификатор студента.
        laboratory_id: Идентификатор лабораторной.
        attempt: Номер попытки (1, 2, 3, ...).
        score: Балл от 0 до 100.
        comment: Комментарий преподавателя (опционально).
    """
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""

    def __post_init__(self) -> None:
        """Проверяет инварианты после инициализации."""
        if not self.student_id:
            raise ValueError("student_id cannot be empty")
        if not self.laboratory_id:
            raise ValueError("laboratory_id cannot be empty")
        if self.attempt <= 0:
            raise ValueError(f"attempt must be positive")
        if not (0 <= self.score <= 100):
            raise ValueError(f"score must be in [0, 100]")

class Student:
    """Студент, который сдаёт лабораторные работы.
    Хранит приватный список попыток. Внешний код не может
    напрямую изменять этот список — только через add_submission().
    Attributes:
        student_id: Уникальный идентификатор студента.
        name: Имя студента.
    """

    def __init__(self, student_id: str, name: str):
        if not self.is_valid_id(student_id):
            raise ValueError("invalid student_id")
        if not name:
            raise ValueError("name cannot be empty")
        self._student_id = student_id
        self._name = name
        self.submissions

: List[Submission] = []

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def submissions(self) -> tuple:
        # Возвращает копию списка попыток в виде кортежа.
        return tuple(self.submissions

)

    @property
    def average_score(self) -> float:
        # Средний балл по всем попыткам. 0.0, если попыток нет
        if not self.submissions

:
            return 0.0
        return sum(s.score for s in self.submissions

) / len(self.submissions

)

    def add_submission(self, submission: Submission) -> None:
        # Добавляет попытку сдачи. Проверяет, что это попытка данного студента
        if submission.student_id != self._student_id:
            raise ValueError(
                f"Submission for {submission.student_id!r} "
                f"cannot be added to student {self._student_id!r}"
            )
        self.submissions

.append(submission)

    def best_score(self, laboratory_id: str) -> Optional[float]:
        # Лучший балл по конкретной лабораторной. None, если попыток не было
        scores = [s.score for s in self.submissions

 if s.laboratory_id == laboratory_id]
        return max(scores) if scores else None

    def __len__(self) -> int:
        # Количество попыток сдачи
        return len(self.submissions

)

    def __iter__(self):
        # Обход по попыткам сдачи
        return iter(self.submissions

)

    def __str__(self) -> str:
        # Человекочитаемое представление
        return f"Студент {self._name} ({self._student_id}), попыток: {len(self.submissions

)}"

    def __repr__(self) -> str:
        # Отладочное представление
        return f"Student({self._student_id!r}, {self._name!r})"

    # --- Альтернативный конструктор ---
    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> Student:
        # Создаёт студента по полному имени (разделяет на 'Фамилия Имя')
        parts = full_name.strip().split()
        if len(parts) < 2:
            raise ValueError(f"Full name must contain at least 2 words, got {full_name!r}")
        name = f"{parts[0]} {parts[1][0]}."
        return cls(student_id, name)

    @staticmethod
    def is_valid_id(student_id: str) -> bool:
        # Проверяет, что ID состоит из букв/цифр и не пустой
        return bool(student_id) and student_id.replace("_", "").isalnum()


class Course:
    """Учебный курс. Хранит студентов по идентификатору.
    Использует композицию: Course содержит Student, Student содержит Submission.
    """
    def __init__(self, course_id: str):
        if not course_id:
            raise ValueError("course_id cannot be empty")
        self._course_id = course_id
        self.students

: dict[str, Student] = {}

    def add_student(self, student: Student):
        #Регистрирует студента в курсе
        if student.student_id in self.students

:
            raise ValueError(f"Student {student.student_id!r} already registered")
        self.students

[student.student_id] = student

    def get_student(self, student_id: str):
        # Возвращает студента по ID или None
        return self.students

.get(student_id)

    def submit(self, submission: Submission):
        # Добавляет попытку сдачи нужному студенту
        student = self.get_student(submission.student_id)
        if student is None:
            raise ValueError(f"Unknown student: {submission.student_id!r}")
        student.add_submission(submission)

    def top_students(self, limit: int = 3) -> list:
        # Возвращает топ-N студентов по среднему баллу
        sorted_students = sorted(
            self.students

.values(),
            key=lambda s: s.average_score,
            reverse=True
        )
        return sorted_students[:limit]

    def __contains__(self, student_id: str) -> bool:
        # Проверка, зарегистрирован ли студент
        return student_id in self.students



    def __len__(self) -> int:
        # Количество студентов в курсе
        return len(self.students

)

    def __iter__(self):
        # Обход по студентам
        return iter(self.students

.values())

    def __repr__(self) -> str:
        return f"Course({self._course_id!r}, students={len(self.students

)})"

if __name__ == "__main__":
    print("--- Создание курса и студентов ---")
    course = Course("Python-101")

    alice = Student("S001", "Alice")
    bob = Student("S002", "Bob")
    # Альтернативный конструктор
    charlie = Student.from_full_name("S003", "Charlie Brown")

    course.add_student(alice)
    course.add_student(bob)
    course.add_student(charlie)
    print(course)

    print("\n--- Валидация ID ---")
    print(f"'S001' валиден: {Student.is_valid_id('S001')}")
    print(f"'' валиден: {Student.is_valid_id('')}")
    print(f"'a b' валиден: {Student.is_valid_id('a b')}")

    print("\n--- Сдача лабораторных ---")
    submissions = [
        Submission("S001", "lab_01", 1, 80.0, "Хорошо"),
        Submission("S001", "lab_01", 2, 95.0, "Отлично"),
        Submission("S001", "lab_02", 1, 70.0),
        Submission("S002", "lab_01", 1, 60.0),
        Submission("S002", "lab_01", 2, 85.0),
        Submission("S003", "lab_01", 1, 90.0),
    ]
    for s in submissions:
        course.submit(s)

    print("\n--- Информация о студентах ---")
    for student in course:
        print(f"  {student}")
        print(f"    Средний балл: {student.average_score:.2f}")
        print(f"    Лучший по lab_01: {student.best_score('lab_01')}")

    print("\n--- Топ-2 студентов ---")
    for s in course.top_students(limit=2):
        print(f"  {s.name}: {s.average_score:.2f}")

    print("\n--- Проверка __contains__ и __len__ ---")
    print(f"'S001' в курсе: {'S001' in course}")
    print(f"'S999' в курсе: {'S999' in course}")
    print(f"Студентов в курсе: {len(course)}")

    print("\n--- Обход попыток студента ---")
    alice_obj = course.get_student("S001")
    print(f"Попыток у Alice: {len(alice_obj)}")
    for sub in alice_obj:
        print(f"  {sub}")

    print("\n--- Защита внутреннего списка ---")
    subs = alice_obj.submissions
    print(f"Тип submissions: {type(subs).__name__}")
    try:
        subs.append(Submission("S001", "lab_03", 1, 50.0))
    except AttributeError as e:
        print(f"Попытка изменить кортеж: {e}")

    print("\n--- Валидация инвариантов ---")
    bad_cases = [
        ("student_id пустой", lambda: Submission("", "lab_01", 1, 50)),
        ("attempt = 0", lambda: Submission("S001", "lab_01", 0, 50)),
        ("score = 150", lambda: Submission("S001", "lab_01", 1, 150)),
    ]
    for desc, factory in bad_cases:
        try:
            factory()
        except ValueError as e:
            print(f"  {desc}: {e}")

    print("\n--- Сортировка попыток (без изменения исходного списка) ---")
    sorted_subs = sorted(alice_obj.submissions, key=lambda s: (s.attempt, -s.score))
    for s in sorted_subs:
        print(f"  attempt={s.attempt}, score={s.score}")
