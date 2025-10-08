from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import date, timedelta
from models import Student
from utils import format_date_for_display

def date_selection_kb():
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    buttons = [
        [
            InlineKeyboardButton(text="📅 Сегодня", callback_data=f"date_{today}"),
            InlineKeyboardButton(text="📅 Вчера", callback_data=f"date_{yesterday}")
        ],
        [
            InlineKeyboardButton(text="📅 Другая дата", callback_data="other_date"),
            InlineKeyboardButton(text="📆 Календарь", callback_data="calendar_date")
        ],
        [
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def student_selection_kb(students: list[Student]):
    buttons = []
    for student in students:
        button_text = f"{student.last_name} {student.first_name}"
        if student.patronymic:
            button_text += f" {student.patronymic}"
        if student.elder:
            button_text += " 👑"
            
        buttons.append([
            InlineKeyboardButton(
                text=button_text, 
                callback_data=f"student_{student.id}"  # Только ID студента
            )
        ])
    
    buttons.append([
        InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_date"),
        InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def lesson_selection_kb(student_id: int):
    buttons = [
        [
            InlineKeyboardButton(text="🕘 1 пара", callback_data=f"lesson_1_{student_id}"),
            InlineKeyboardButton(text="🕘 2 пара", callback_data=f"lesson_2_{student_id}")
        ],
        [
            InlineKeyboardButton(text="🕘 3 пара", callback_data=f"lesson_3_{student_id}"),
            InlineKeyboardButton(text="🕘 4 пара", callback_data=f"lesson_4_{student_id}")
        ],
        [
            InlineKeyboardButton(text="🌞 Весь день", callback_data=f"lesson_all_{student_id}")
        ],
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_students"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def reason_selection_kb(lesson_data: str):
    buttons = [
        [
            InlineKeyboardButton(text="✅ Уважительная", callback_data=f"reason_valid_{lesson_data}"),
            InlineKeyboardButton(text="❌ Неуважительная", callback_data=f"reason_invalid_{lesson_data}")
        ],
        [
            InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_lesson"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def cancel_kb():
    buttons = [
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)