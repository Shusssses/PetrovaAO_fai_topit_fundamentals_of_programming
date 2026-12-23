"""Модуль с исключениями предметной области"""

class CourseTrackerError(Exception):
    """Базовое исключение для всего приложения
    Все наши исключения наследуются от него
    """
    pass


class ValidationError(CourseTrackerError):
    """Ошибка валидации данных"""
    pass


class NotFoundError(CourseTrackerError):
    """Объект не найден"""
    pass


class DuplicateError(CourseTrackerError):
    """Попытка создать объект с уже существующим идентификатором"""
    pass