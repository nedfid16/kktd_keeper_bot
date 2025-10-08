from dataclasses import dataclass
from datetime import date
from typing import Optional

@dataclass
class Group:
    id: int
    name: str
    tutor_id: int

@dataclass
class Teacher:
    id: int
    first_name: str
    last_name: str
    patronymic: str
    tutor: bool

@dataclass
class Student:
    id: int
    first_name: str
    last_name: str
    patronymic: str
    elder: bool
    telegram_id: Optional[int]
    group_id: int

@dataclass
class Absence:
    id: int
    student_id: int
    date: str
    lesson_number: Optional[int]
    reason: str