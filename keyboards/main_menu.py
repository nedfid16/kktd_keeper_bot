from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def elder_main_menu_kb():
    buttons = [
        [
            InlineKeyboardButton(text="📝 Отметить отсутствие",
                                 callback_data="record_absence")
        ],
        [
            InlineKeyboardButton(text="📊 Отсутствия группы",
                                 callback_data="group_absences")
        ],
        [
            InlineKeyboardButton(text="👥 Управление студентами",
                                 callback_data="manage_students"),
        ],
        [
            InlineKeyboardButton(text="👤 Мои отсутствия",
                                 callback_data="my_absences")
        ],
        [
            InlineKeyboardButton(text="❓ Помощь", callback_data="help")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def student_main_menu_kb():
    buttons = [
        [
            InlineKeyboardButton(text="👤 Мои отсутствия",
                                 callback_data="my_absences")
        ],
        [
            InlineKeyboardButton(text="❓ Помощь", callback_data="help")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
