from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton
from datetime import datetime, date
from services.database import Database
from keyboards import elder_main_menu_kb
from utils import format_date_for_display
from calendars import calendar_instance

router = Router()
db = Database()


class EditAbsenceStates(StatesGroup):
    waiting_for_new_date = State()
    waiting_for_new_lesson = State()
    waiting_for_new_reason = State()

# Функция для форматирования информации о пропуске


def format_absence_info(absence_date, lesson_number, reason):
    lesson_text = "весь день" if lesson_number is None else f"{lesson_number} пара"
    reason_text = "✅ уважительная" if reason == 'valid' else "❌ неуважительная"
    formatted_date = format_date_for_display(absence_date)
    return f"📅 {formatted_date} - {lesson_text} - {reason_text}"

# Просмотр всех пропусков студента


@router.callback_query(F.data.startswith("view_absences_"))
async def view_student_absences(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут просматривать пропуски!", show_alert=True)
        return

    student_id = int(callback.data.split("_")[-1])
    elder = db.get_student_by_telegram_id(callback.from_user.id)
    target_student = db.get_student_by_id(student_id)

    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
        return

    # Получаем все пропуски студента
    absences = db.get_student_absences_with_ids(student_id)

    if not absences:
        await callback.message.edit_text(
            f"👤 {target_student.last_name} {target_student.first_name}\n"
            "✅ Нет записей об отсутствиях",
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="◀️ Назад", callback_data=f"manage_student_{student_id}")]
            ])
        )
        return

    # Форматируем ФИО студента
    student_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        student_name += f" {target_student.patronymic}"

    text = f"👤 {student_name}\n📊 Все пропуски:\n\n"

    keyboard = []

    for absence_id, abs_date, lesson_num, reason in absences:
        absence_info = format_absence_info(abs_date, lesson_num, reason)
        keyboard.append([
            InlineKeyboardButton(
                text=absence_info,
                callback_data=f"edit_absence_{absence_id}"
            )
        ])

    # Кнопка для добавления нового пропуска
    keyboard.append([
        InlineKeyboardButton(text="➕ Добавить пропуск",
                             callback_data=f"add_absence_{student_id}")
    ])

    keyboard.append([
        InlineKeyboardButton(
            text="◀️ Назад", callback_data=f"manage_student_{student_id}")
    ])

    await callback.message.edit_text(
        text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()

# Редактирование конкретного пропуска


@router.callback_query(F.data.startswith("edit_absence_"))
async def edit_absence(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут редактировать пропуски!", show_alert=True)
        return

    absence_id = int(callback.data.split("_")[-1])
    absence = db.get_absence_by_id(absence_id)

    if not absence:
        await callback.answer("❌ Пропуск не найден!", show_alert=True)
        return

    # Проверяем, что студент из группы старосты
    elder = db.get_student_by_telegram_id(callback.from_user.id)
    target_student = db.get_student_by_id(absence.student_id)

    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Недостаточно прав для редактирования этого пропуска!", show_alert=True)
        return

    # Сохраняем данные в состоянии
    await state.update_data(
        absence_id=absence_id,
        student_id=absence.student_id
    )

    # Форматируем информацию
    student_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        student_name += f" {target_student.patronymic}"

    absence_info = format_absence_info(
        absence.date, absence.lesson_number, absence.reason)

    text = f"👤 {student_name}\n✏️ Редактирование пропуска:\n{absence_info}\n\nВыберите что изменить:"

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="📅 Дата", callback_data="edit_absence_date"),
            InlineKeyboardButton(
                text="🕘 Пара", callback_data="edit_absence_lesson")
        ],
        [
            InlineKeyboardButton(
                text="📋 Причина", callback_data="edit_absence_reason"),
            # Оставляем как есть
            InlineKeyboardButton(
                text="🗑️ Удалить", callback_data=f"delete_absence_{absence_id}")
        ],
        [
            InlineKeyboardButton(
                text="◀️ Назад", callback_data=f"view_absences_{absence.student_id}")
        ]
    ])

    await callback.message.edit_text(
        text,
        reply_markup=keyboard
    )
    await callback.answer()

# Изменение даты пропуска


@router.callback_query(F.data == "edit_absence_date")
async def edit_absence_date_start(callback: types.CallbackQuery, state: FSMContext):
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="❌ Отмена", callback_data="cancel_edit_absence")]
    ])

    await callback.message.edit_text(
        "📅 Введите новую дату в формате ГГГГ-ММ-ДД:",
        reply_markup=keyboard
    )
    await state.set_state(EditAbsenceStates.waiting_for_new_date)
    await callback.answer()


@router.message(EditAbsenceStates.waiting_for_new_date)
async def process_new_absence_date(message: types.Message, state: FSMContext):
    data = await state.get_data()
    absence_id = data.get('absence_id')

    if not absence_id:
        await message.answer("❌ Ошибка: пропуск не найден")
        await state.clear()
        return

    try:
        # Проверяем формат даты
        date.fromisoformat(message.text)
        new_date = message.text

        # Обновляем дату в базе
        db.update_absence(absence_id, date=new_date)

        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Продолжить",
                                  callback_data=f"edit_absence_{absence_id}")]
        ])

        await message.answer("✅ Дата успешно обновлена!", reply_markup=keyboard)
        await state.clear()

    except ValueError:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="❌ Отмена", callback_data="cancel_edit_absence")]
        ])

        await message.answer(
            "❌ Неверный формат даты. Попробуйте снова (ГГГГ-ММ-ДД):",
            reply_markup=keyboard
        )

# Изменение пары


@router.callback_query(F.data == "edit_absence_lesson")
async def edit_absence_lesson_start(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    absence_id = data.get('absence_id')

    if not absence_id:
        await callback.answer("❌ Ошибка: пропуск не найден", show_alert=True)
        return

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🕘 1 пара", callback_data="absence_lesson_1"),
            InlineKeyboardButton(
                text="🕘 2 пара", callback_data="absence_lesson_2")
        ],
        [
            InlineKeyboardButton(
                text="🕘 3 пара", callback_data="absence_lesson_3"),
            InlineKeyboardButton(
                text="🕘 4 пара", callback_data="absence_lesson_4")
        ],
        [
            InlineKeyboardButton(text="🌞 Весь день",
                                 callback_data="absence_lesson_all")
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена", callback_data=f"edit_absence_{absence_id}")
        ]
    ])

    await callback.message.edit_text(
        "🕘 Выберите новую пару:",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("absence_lesson_"))
async def process_new_absence_lesson(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    absence_id = data.get('absence_id')

    if not absence_id:
        await callback.answer("❌ Ошибка: пропуск не найден", show_alert=True)
        return

    lesson_data = callback.data.replace("absence_lesson_", "")
    lesson_number = None if lesson_data == "all" else int(lesson_data)

    # Обновляем пару в базе
    db.update_absence(absence_id, lesson_number=lesson_number)

    await callback.answer("✅ Пара успешно обновлена!")

    # Возвращаемся к редактированию пропуска
    absence = db.get_absence_by_id(absence_id)
    if absence:
        await show_absence_after_edit_callback(callback, absence)

    await state.clear()

# Изменение причины


@router.callback_query(F.data == "edit_absence_reason")
async def edit_absence_reason_start(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    absence_id = data.get('absence_id')

    if not absence_id:
        await callback.answer("❌ Ошибка: пропуск не найден", show_alert=True)
        return

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Уважительная",
                                 callback_data="absence_reason_valid"),
            InlineKeyboardButton(text="❌ Неуважительная",
                                 callback_data="absence_reason_invalid")
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена", callback_data=f"edit_absence_{absence_id}")
        ]
    ])

    await callback.message.edit_text(
        "📋 Выберите новую причину:",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("absence_reason_"))
async def process_new_absence_reason(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    absence_id = data.get('absence_id')

    if not absence_id:
        await callback.answer("❌ Ошибка: пропуск не найден", show_alert=True)
        return

    reason = callback.data.replace("absence_reason_", "")

    # Обновляем причину в базе
    db.update_absence(absence_id, reason=reason)

    await callback.answer("✅ Причина успешно обновлена!")

    # Возвращаемся к редактированию пропуска
    absence = db.get_absence_by_id(absence_id)
    if absence:
        await show_absence_after_edit_callback(callback, absence)

    await state.clear()

# Удаление пропуска


@router.callback_query(F.data.startswith("delete_absence_"))
async def delete_absence_confirm(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут удалять пропуски!", show_alert=True)
        return

    absence_id = int(callback.data.split("_")[-1])
    absence = db.get_absence_by_id(absence_id)
    
    if not absence:
        await callback.answer("❌ Пропуск не найден!", show_alert=True)
        return

    absence_info = format_absence_info(absence.date, absence.lesson_number, absence.reason)
    
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm_delete_absence_{absence_id}"),
            InlineKeyboardButton(text="❌ Нет, отмена", callback_data=f"edit_absence_{absence_id}")
        ]
    ])
    
    await callback.message.edit_text(
        f"🗑️ Вы уверены, что хотите удалить пропуск?\n{absence_info}",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_delete_absence_"))
async def delete_absence(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут удалять пропуски!", show_alert=True)
        return

    absence_id = int(callback.data.split("_")[-1])
    absence = db.get_absence_by_id(absence_id)

    if not absence:
        await callback.answer("❌ Пропуск не найден!", show_alert=True)
        return

    # Удаляем пропуск
    db.delete_absence(absence_id)

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад к пропускам",
                              callback_data=f"view_absences_{absence.student_id}")]
    ])

    await callback.message.edit_text(
        "✅ Пропуск успешно удален!",
        reply_markup=keyboard
    )
    await callback.answer()

# Добавление нового пропуска


@router.callback_query(F.data.startswith("add_absence_"))
async def add_absence_start(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут добавлять пропуски!", show_alert=True)
        return

    student_id = int(callback.data.split("_")[-1])

    # Сохраняем student_id в состоянии
    await state.update_data(student_id=student_id)

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="❌ Отмена", callback_data=f"view_absences_{student_id}")]
    ])

    await callback.message.edit_text(
        "📅 Введите дату пропуска в формате ГГГГ-ММ-ДД:",
        reply_markup=keyboard
    )
    await state.set_state(EditAbsenceStates.waiting_for_new_date)
    await callback.answer()

# Обработка добавления нового пропуска (дата уже введена)


@router.message(EditAbsenceStates.waiting_for_new_date)
async def process_new_absence_date_for_add(message: types.Message, state: FSMContext):
    data = await state.get_data()
    student_id = data.get('student_id')

    if not student_id:
        await message.answer("❌ Ошибка: студент не найден")
        await state.clear()
        return

    try:
        # Проверяем формат даты
        date.fromisoformat(message.text)
        new_date = message.text

        # Сохраняем дату и переходим к выбору пары
        await state.update_data(absence_date=new_date)
        await state.set_state(EditAbsenceStates.waiting_for_new_lesson)

        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🕘 1 пара", callback_data="new_absence_lesson_1"),
                InlineKeyboardButton(
                    text="🕘 2 пара", callback_data="new_absence_lesson_2")
            ],
            [
                InlineKeyboardButton(
                    text="🕘 3 пара", callback_data="new_absence_lesson_3"),
                InlineKeyboardButton(
                    text="🕘 4 пара", callback_data="new_absence_lesson_4")
            ],
            [
                InlineKeyboardButton(text="🌞 Весь день",
                                     callback_data="new_absence_lesson_all")
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отмена", callback_data=f"view_absences_{student_id}")
            ]
        ])

        formatted_date = format_date_for_display(new_date)
        await message.answer(
            f"📅 Дата: {formatted_date}\n🕘 Выберите пару:",
            reply_markup=keyboard
        )

    except ValueError:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="❌ Отмена", callback_data=f"view_absences_{student_id}")]
        ])

        await message.answer(
            "❌ Неверный формат даты. Попробуйте снова (ГГГГ-ММ-ДД):",
            reply_markup=keyboard
        )


@router.callback_query(F.data.startswith("new_absence_lesson_"))
async def process_new_absence_lesson_for_add(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    student_id = data.get('student_id')
    absence_date = data.get('absence_date')

    if not student_id or not absence_date:
        await callback.answer("❌ Ошибка: данные не найдены", show_alert=True)
        return

    lesson_data = callback.data.replace("new_absence_lesson_", "")
    lesson_number = None if lesson_data == "all" else int(lesson_data)

    # Сохраняем номер пары и переходим к выбору причины
    await state.update_data(lesson_number=lesson_number)
    await state.set_state(EditAbsenceStates.waiting_for_new_reason)

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Уважительная",
                                 callback_data="new_absence_reason_valid"),
            InlineKeyboardButton(text="❌ Неуважительная",
                                 callback_data="new_absence_reason_invalid")
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена", callback_data=f"view_absences_{student_id}")
        ]
    ])

    lesson_text = "весь день" if lesson_number is None else f"{lesson_number} пара"
    formatted_date = format_date_for_display(absence_date)

    await callback.message.edit_text(
        f"📅 Дата: {formatted_date}\n"
        f"🕘 Пара: {lesson_text}\n"
        "📋 Выберите причину:",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("new_absence_reason_"))
async def process_new_absence_reason_for_add(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    student_id = data.get('student_id')
    absence_date = data.get('absence_date')
    lesson_number = data.get('lesson_number')

    if not all([student_id, absence_date, lesson_number is not None]):
        await callback.answer("❌ Ошибка: данные не найдены", show_alert=True)
        return

    reason = callback.data.replace("new_absence_reason_", "")

    # Создаем новый пропуск
    db.record_absence(
        student_id=student_id,
        date=absence_date,
        lesson_number=lesson_number,
        reason=reason
    )

    # Получаем информацию о студенте
    target_student = db.get_student_by_id(student_id)
    student_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        student_name += f" {target_student.patronymic}"

    absence_info = format_absence_info(absence_date, lesson_number, reason)

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Все пропуски",
                              callback_data=f"view_absences_{student_id}")]
    ])

    await callback.message.edit_text(
        f"👤 {student_name}\n✅ Новый пропуск добавлен:\n{absence_info}",
        reply_markup=keyboard
    )

    await state.clear()
    await callback.answer()

# Вспомогательные функции для отображения после редактирования


async def show_absence_after_edit_callback(callback: types.CallbackQuery, absence):
    target_student = db.get_student_by_id(absence.student_id)
    student_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        student_name += f" {target_student.patronymic}"

    absence_info = format_absence_info(
        absence.date, absence.lesson_number, absence.reason)

    text = f"👤 {student_name}\n✅ Пропуск обновлен:\n{absence_info}"

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✏️ Продолжить редактирование", callback_data=f"edit_absence_{absence.id}"),
            InlineKeyboardButton(
                text="📋 Все пропуски", callback_data=f"view_absences_{absence.student_id}")
        ]
    ])

    await callback.message.edit_text(
        text,
        reply_markup=keyboard
    )

# Отмена редактирования


@router.callback_query(F.data == "cancel_edit_absence")
async def cancel_edit_absence(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    data = await state.get_data()
    student_id = data.get('student_id')

    if student_id:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="◀️ Назад к пропускам", callback_data=f"view_absences_{student_id}")]
        ])

        await callback.message.edit_text(
            "❌ Добавление пропуска отменено.",
            reply_markup=keyboard
        )
    else:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 Главное меню",
                                  callback_data="main_menu")]
        ])

        await callback.message.edit_text(
            "❌ Редактирование отменено.",
            reply_markup=keyboard
        )
    await callback.answer()
