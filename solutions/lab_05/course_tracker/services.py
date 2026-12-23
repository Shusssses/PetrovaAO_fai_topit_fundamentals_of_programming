import copy
import logging
from course_tracker.exceptions import (
    CourseTrackerError,
    DuplicateError,
    NotFoundError,
    ValidationError,
)
from course_tracker.models import Laboratory, Student, Submission
from course_tracker.storage import load_from_json, save_to_json

# Настраиваем логгер: он будет писать все сообщения в файл course_tracker.log
logging.basicConfig(
    filename="course_tracker.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("course_tracker")

def log_call(func):
    """Декоратор: записывает в лог вызов функции и её результат."""
    def wrapper(*args, **kwargs):
        logger.info(f"Вызов функции: {func.__name__}")
        try:
            result = func(*args, **kwargs)
            logger.info(f"Функция {func.__name__} завершилась успешно")
            return result
        except Exception as e:
            logger.error(f"Ошибка в функции {func.__name__}: {e}")
            raise  # пробрасываем ошибку дальше
    return wrapper

class CourseTracker:

    def __init__(self):
        self.students = {}
        self.labs = {}
        self.submissions = []
        self.snapshots = []

    # Студенты
    @log_call
    def add_student(self, student_id, full_name, group):
        """Зарегистрировать нового студента.

        Если студент с таким ID уже есть — бросаем DuplicateError.
        Возвращаем созданный объект Student.
        """
        if student_id in self.students:
            raise DuplicateError(
                f"Студент с ID '{student_id}' уже зарегистрирован"
            )

        # Конструктор Student сам проверит валидность полей
        student = Student(student_id, full_name, group)
        self.students[student_id] = student
        return student

    def get_student(self, student_id):
        """Получить студента по ID. Если нет — NotFoundError."""
        if student_id not in self.students:
            raise NotFoundError(f"Студент '{student_id}' не найден")
        return self.students[student_id]

    def list_students(self, sort_by="name"):
        """Список всех студентов (включая деактивированных)"""
        students = list(self.students.values())

        if sort_by == "name":
            students.sort(key=lambda s: s.full_name.lower())
        elif sort_by == "group":
            students.sort(key=lambda s: (s.group, s.full_name.lower()))
        elif sort_by == "id":
            students.sort(key=lambda s: s.student_id)
        else:
            raise ValidationError(f"Неизвестный ключ сортировки: {sort_by}")

        return students

    def search_students(self, query):
        """Поиск студентов по имени (регистронезависимо)."""
        if not query or not query.strip():
            raise ValidationError("Поисковый запрос не может быть пустым")

        q = query.strip().lower()
        return [
            s for s in self.students.values()
            if q in s.full_name.lower()
        ]

    def deactivate_student(self, student_id):
        """Пометить студента как неактивного."""
        student = self.get_student(student_id)
        student.deactivate()

    def activate_student(self, student_id):
        """Вернуть студента в активное состояние."""
        student = self.get_student(student_id)
        student.activate()

    # Лабораторные работы

    def add_lab(self, lab_id, title, description, max_score, deadline, tags=None):
        """Создать новую лабораторную работу."""
        if lab_id in self.labs:
            raise DuplicateError(
                f"Лабораторная работа '{lab_id}' уже существует"
            )

        lab = Laboratory(lab_id, title, description, max_score, deadline, tags)
        self.labs[lab_id] = lab
        return lab

    def get_lab(self, lab_id):
        """Получить лабораторную работу по ID"""
        if lab_id not in self.labs:
            raise NotFoundError(f"Лабораторная работа '{lab_id}' не найдена")
        return self.labs[lab_id]

    def list_labs(self):
        """Список всех лабораторных работ"""
        return list(self.labs.values())

    def search_labs(self, query):
        """Поиск работ по названию, описанию и тегам (регистронезависимо)."""
        if not query or not query.strip():
            raise ValidationError("Поисковый запрос не может быть пустым")

        q = query.strip().lower()
        results = []
        for lab in self.labs.values():
            if (q in lab.title.lower()
                    or q in lab.description.lower()
                    or any(q in tag for tag in lab.tags)):
                results.append(lab)
        return results

    # Попытки сдачи

    def _next_attempt_number(self, student_id, lab_id):
        """Определить номер следующей попытки для пары (студент, работа)."""
        nums = [
            s.attempt for s in self.submissions
            if s.student_id == student_id and s.laboratory_id == lab_id
        ]
        return max(nums) + 1 if nums else 1

    @log_call
    def submit(self, student_id, lab_id, score, comment=""):
        """Зарегистрировать попытку сдачи."""
        student = self.get_student(student_id)
        lab = self.get_lab(lab_id)

        if not student.is_active:
            raise ValidationError(
                f"Студент '{student_id}' деактивирован и не может сдавать работы"
            )

        attempt = self._next_attempt_number(student_id, lab_id)

        submission = Submission(
            student_id=student_id,
            laboratory_id=lab_id,
            attempt=attempt,
            score=score,
            max_score=lab.max_score,
            comment=comment,
        )
        self.submissions.append(submission)
        return submission

    def get_submission(self, student_id, lab_id, attempt):
        """Найти конкретную попытку."""
        for s in self.submissions:
            if (s.student_id == student_id
                    and s.laboratory_id == lab_id
                    and s.attempt == attempt):
                return s
        raise NotFoundError(
            f"Попытка №{attempt} для студента '{student_id}' "
            f"по работе '{lab_id}' не найдена"
        )

    def accept_submission(self, student_id, lab_id, attempt):
        """Принять попытку."""
        submission = self.get_submission(student_id, lab_id, attempt)
        submission.accept()

    def reject_submission(self, student_id, lab_id, attempt, comment=""):
        """Отклонить попытку с комментарием."""
        submission = self.get_submission(student_id, lab_id, attempt)
        submission.reject()
        submission.comment = comment

    def get_student_history(self, student_id):
        """Все попытки студента, отсортированные по времени сдачи."""
        self.get_student(student_id)  # проверка существования
        return sorted(
            [s for s in self.submissions if s.student_id == student_id],
            key=lambda s: s.submitted_at,
        )

    # Отчёты

    def _student_submissions(self, student_id):
        """Все попытки конкретного студента (внутренний помощник)."""
        return [s for s in self.submissions if s.student_id == student_id]

    def student_report(self, student_id):
        """Отчёт по студенту: прогресс, лучший и средний балл."""
        student = self.get_student(student_id)
        submissions = self._student_submissions(student_id)

        by_lab = {}
        for s in submissions:
            by_lab.setdefault(s.laboratory_id, []).append(s)

        total_labs = len(self.labs)
        completed_labs = 0
        best_scores = []

        for lab_id, subs in by_lab.items():
            if any(s.status == "accepted" for s in subs):
                completed_labs += 1
            best_scores.append(max(s.score for s in subs))

        all_scores = [s.score for s in submissions]
        best_overall = max(all_scores) if all_scores else 0.0
        average = sum(all_scores) / len(all_scores) if all_scores else 0.0

        return {
            "student": student,
            "total_labs": total_labs,
            "completed_labs": completed_labs,
            "total_submissions": len(submissions),
            "best_score": best_overall,
            "average_score": average,
        }

    def group_report(self):
        """Отчёт по группам: число студентов, средний балл."""
        groups = {}
        for student in self.students.values():
            group = student.group
            if group not in groups:
                groups[group] = {"students": [], "scores": []}
            groups[group]["students"].append(student)
            for s in self._student_submissions(student.student_id):
                groups[group]["scores"].append(s.score)

        report = {}
        for group, data in groups.items():
            scores = data["scores"]
            report[group] = {
                "student_count": len(data["students"]),
                "submission_count": len(scores),
                "average_score": sum(scores) / len(scores) if scores else 0.0,
            }
        return report

    def lab_report(self, lab_id):
        """Отчёт по лабораторной работе."""
        lab = self.get_lab(lab_id)
        submissions = [
            s for s in self.submissions if s.laboratory_id == lab_id
        ]

        unique_students = {s.student_id for s in submissions}
        accepted = [s for s in submissions if s.status == "accepted"]
        scores = [s.score for s in submissions]

        return {
            "lab": lab,
            "total_submissions": len(submissions),
            "unique_students": len(unique_students),
            "accepted_count": len(accepted),
            "average_score": sum(scores) / len(scores) if scores else 0.0,
            "best_score": max(scores) if scores else 0.0,
        }

    def missing_labs(self, student_id):
        """Лабораторные, по которым у студента нет принятой попытки."""
        self.get_student(student_id)
        accepted_labs = {
            s.laboratory_id for s in self.submissions
            if s.student_id == student_id and s.status == "accepted"
        }
        return [
            lab for lab in self.labs.values()
            if lab.lab_id not in accepted_labs
        ]

    def top_students(self, n=5):
        """Топ-N студентов по среднему баллу."""
        ratings = []
        for student in self.students.values():
            scores = [s.score for s in self._student_submissions(student.student_id)]
            if not scores:
                continue
            avg = sum(scores) / len(scores)
            ratings.append((student, avg))

        ratings.sort(key=lambda x: (-x[1], x[0].full_name.lower()))
        return ratings[:n]

    # Специальные методы (итерационная модель)

    def __len__(self):
        """Позволяет использовать len(tracker) для получения числа студентов."""
        return len(self.students)

    def __iter__(self):
        """Позволяет использовать цикл for student in tracker."""
        return iter(self.students.values())

    def __contains__(self, student_id):
        """Позволяет использовать оператор in: if 's001' in tracker."""
        return student_id in self.students

    def iter_student_history(self, student_id):
        """Генератор: отдаёт попытки студента по одной, не создавая список"""
        self.get_student(student_id)  # проверка, что студент существует

        for submission in self.submissions:
            if submission.student_id == student_id:
                yield submission

    # Хранилище и снимки состояния

    def save(self, filepath):
        """Сохранить текущее состояние в файл."""
        save_to_json(self, filepath)

    def load(self, filepath):
        """Загрузить состояние из файла."""
        load_from_json(self, filepath)

    def save_snapshot(self):
        """Сохранить снимок текущего состояния для возможного отката"""
        snapshot = {
            "students": copy.deepcopy(self.students),
            "labs": copy.deepcopy(self.labs),
            "submissions": copy.deepcopy(self.submissions),
        }
        self.snapshots.append(snapshot)

    def undo(self):
        """Откатить последнее изменение"""
        if not self.snapshots:
            raise CourseTrackerError("Нечего откатывать: история изменений пуста")

        state = self.snapshots.pop()
        self.students = state["students"]
        self.labs = state["labs"]
        self.submissions = state["submissions"]