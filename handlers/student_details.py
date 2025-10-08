from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton
from datetime import datetime
from services.database import Database
from keyboards import elder_main_menu_kb
from utils import format_date_for_display

router = Router()
db = Database()


class AddStudentsStates(StatesGroup):
    waiting_for_students_list = State()


class EditStudentStates(StatesGroup):
    waiting_for_first_name = State()
    waiting_for_last_name = State()
    waiting_for_patronymic = State()

# Функция для форматирования ФИО в "Фамилия И.О."


def format_student_name(last_name: str, first_name: str, patronymic: str = None) -> str:
    initials = f"{first_name[0]}." if first_name else ""
    if patronymic:
        initials += f"{patronymic[0]}."
    return f"{last_name} {initials}".strip()

# Главное меню управления студентами


@router.callback_query(F.data == "manage_students")
async def student_management(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут управлять студентами!", show_alert=True)
        return

    student = db.get_student_by_telegram_id(callback.from_user.id)
    students = db.get_group_students(student.group_id)

    keyboard = [
        [InlineKeyboardButton(
            text="📥 Добавить студентов списком", callback_data="add_students_list")],
        [InlineKeyboardButton(
            text="👥 Просмотреть всех студентов", callback_data="view_students_1")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")]
    ]

    await callback.message.edit_text(
        f"👥 Управление студентами группы\n"
        f"📊 Всего студентов: {len(students)}",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()

# Просмотр всех студентов с пагинацией


@router.callback_query(F.data.startswith("view_students_"))
async def view_all_students(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут просматривать список студентов!", show_alert=True)
        return

    page = int(callback.data.split("_")[-1])
    elder = db.get_student_by_telegram_id(callback.from_user.id)
    all_students = db.get_group_students(elder.group_id)

    # Пагинация
    per_page = 5
    total_pages = (len(all_students) + per_page - 1) // per_page
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    students_page = all_students[start_idx:end_idx]

    text = f"👥 Студенты группы"

    # text = f"👥 Студенты группы (стр. {page}/{total_pages})\n\n"

    # for i, student in enumerate(students_page, start_idx + 1):
    #     formatted_name = format_student_name(
    #         student.last_name, student.first_name, student.patronymic)
    #     elder_mark = " 👑" if student.elder else ""
    #     text += f"{i}. {formatted_name}{elder_mark}\n"

    # Клавиатура с пагинацией
    keyboard = []

    # Кнопки пагинации
    nav_buttons = []
    if page > 1:
        nav_buttons.append(InlineKeyboardButton(
            text="◀️ Назад", callback_data=f"view_students_{page-1}"))

    if page < total_pages:
        nav_buttons.append(InlineKeyboardButton(
            text="Вперед ▶️", callback_data=f"view_students_{page+1}"))

    # Кнопки действий для каждого студента
    for student in students_page:
        formatted_name = format_student_name(
            student.last_name, student.first_name, student.patronymic)
        keyboard.append([
            InlineKeyboardButton(
                text=f"👤 {formatted_name}",
                # Изменили префикс
                callback_data=f"manage_student_{student.id}"
            )
        ])

    if nav_buttons:
        keyboard.append(nav_buttons)

    keyboard.extend([
        [InlineKeyboardButton(text="📥 Добавить студентов",
                              callback_data="add_students_list")],
        [InlineKeyboardButton(text="📊 Статистика группы",
                              callback_data="group_statistics")],
        [InlineKeyboardButton(
            text="◀️ Назад", callback_data="manage_students")]
    ])

    await callback.message.edit_text(
        text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()

# Детальная информация о студенте


@router.callback_query(F.data.startswith("manage_student_"))
async def student_details(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут просматривать детальную информацию!", show_alert=True)
        return

    student_id = int(callback.data.split("_")[-1])
    elder = db.get_student_by_telegram_id(callback.from_user.id)

    # Получаем студента и проверяем, что он из той же группы
    target_student = db.get_student_by_id(student_id)
    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
        return

    # Получаем все отсутствия студента
    absences = db.get_student_absences_detailed(student_id)

    # Форматируем ФИО
    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    text = f"👤 {full_name}\n"
    if target_student.elder:
        text += "👑 Староста группы\n"

    text += f"\n📊 Отсутствия:\n"

    if not absences:
        text += "✅ Нет записей об отсутствиях\n"
    else:
        # Группируем отсутствия по датам
        absences_by_date = {}
        for abs_date, lesson_num, reason in absences:
            if abs_date not in absences_by_date:
                absences_by_date[abs_date] = []
            absences_by_date[abs_date].append((lesson_num, reason))

        # Сортируем даты по убыванию
        for date_key in sorted(absences_by_date.keys(), reverse=True):
            formatted_date = format_date_for_display(date_key)
            lessons = absences_by_date[date_key]

            # Группируем пары по типам причин
            valid_lessons = []
            invalid_lessons = []
            all_day_valid = False
            all_day_invalid = False

            for lesson_num, reason in lessons:
                if lesson_num is None:
                    if reason == 'valid':
                        all_day_valid = True
                    else:
                        all_day_invalid = True
                else:
                    if reason == 'valid':
                        valid_lessons.append(lesson_num)
                    else:
                        invalid_lessons.append(lesson_num)

            # Сортируем номера пар для красивого отображения
            valid_lessons.sort()
            invalid_lessons.sort()

            # Формируем строку с отсутствиями
            absence_parts = []

            # Обрабатываем случай с отметкой на весь день
            if all_day_valid:
                absence_parts.append("весь день ✅")
            elif all_day_invalid:
                absence_parts.append("весь день ❌")
            else:
                # Обрабатываем отдельные пары
                if valid_lessons:
                    # Объединяем последовательные пары в диапазоны
                    valid_ranges = []
                    start = valid_lessons[0]
                    end = valid_lessons[0]

                    for i in range(1, len(valid_lessons)):
                        if valid_lessons[i] == end + 1:
                            end = valid_lessons[i]
                        else:
                            if start == end:
                                valid_ranges.append(str(start))
                            else:
                                valid_ranges.append(f"{start}-{end}")
                            start = valid_lessons[i]
                            end = valid_lessons[i]

                    if start == end:
                        valid_ranges.append(str(start))
                    else:
                        valid_ranges.append(f"{start}-{end}")

                    valid_text = ", ".join(valid_ranges)
                    absence_parts.append(f"{valid_text} пара(ы) ✅")

                if invalid_lessons:
                    # Объединяем последовательные пары в диапазоны
                    invalid_ranges = []
                    start = invalid_lessons[0]
                    end = invalid_lessons[0]

                    for i in range(1, len(invalid_lessons)):
                        if invalid_lessons[i] == end + 1:
                            end = invalid_lessons[i]
                        else:
                            if start == end:
                                invalid_ranges.append(str(start))
                            else:
                                invalid_ranges.append(f"{start}-{end}")
                            start = invalid_lessons[i]
                            end = invalid_lessons[i]

                    if start == end:
                        invalid_ranges.append(str(start))
                    else:
                        invalid_ranges.append(f"{start}-{end}")

                    invalid_text = ", ".join(invalid_ranges)
                    absence_parts.append(f"{invalid_text} пара(ы) ❌")

            # Если есть что показать, добавляем в текст
            if absence_parts:
                text += f"📅 {formatted_date}: {', '.join(absence_parts)}\n"

    keyboard = [
        [
            InlineKeyboardButton(text="✏️ Редактировать",
                                 callback_data=f"edit_student_{student_id}"),
            # Оставляем как есть
            InlineKeyboardButton(
                text="🗑️ Удалить", callback_data=f"delete_student_{student_id}")
        ],
        [
            InlineKeyboardButton(text="📊 Управление пропусками",
                                 callback_data=f"view_absences_{student_id}")
        ],
        [InlineKeyboardButton(text="◀️ Назад к списку",
                              callback_data="view_students_1")]
    ]

    await callback.message.edit_text(
        text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()

# Начало редактирования студента


@router.callback_query(F.data.startswith("edit_student_"))
async def edit_student_start(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут редактировать студентов!", show_alert=True)
        return

    student_id = int(callback.data.split("_")[-1])
    elder = db.get_student_by_telegram_id(callback.from_user.id)

    # Проверяем, что студент из той же группы
    target_student = db.get_student_by_id(student_id)
    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
        return

    await state.update_data(student_id=student_id)

    keyboard = [
        [
            InlineKeyboardButton(
                text="✏️ Фамилия", callback_data="edit_last_name"),
            InlineKeyboardButton(
                text="✏️ Имя", callback_data="edit_first_name")
        ],
        [
            InlineKeyboardButton(text="✏️ Отчество",
                                 callback_data="edit_patronymic"),
            InlineKeyboardButton(text="👑 Статус старосты",
                                 callback_data="toggle_elder")
        ],
        [InlineKeyboardButton(
            # Изменили здесь
            text="◀️ Назад", callback_data=f"manage_student_{student_id}")]
    ]

    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    await callback.message.edit_text(
        f"✏️ Редактирование студента:\n"
        f"👤 {full_name}\n"
        f"👑 Староста: {'Да' if target_student.elder else 'Нет'}\n\n"
        f"Выберите что хотите изменить:",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()

# Обработчики для редактирования отдельных полей


@router.callback_query(F.data == "edit_last_name")
async def edit_last_name_start(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    student_id = data.get('student_id')

    if not student_id:
        await callback.answer("❌ Ошибка: не найден студент для редактирования", show_alert=True)
        return

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="❌ Отмена", callback_data=f"edit_student_{student_id}")]
    ])

    await callback.message.edit_text(
        "✏️ Введите новую фамилию студента:",
        reply_markup=keyboard
    )
    await state.set_state(EditStudentStates.waiting_for_last_name)
    await callback.answer()


@router.callback_query(F.data == "edit_first_name")
async def edit_first_name_start(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    student_id = data.get('student_id')

    if not student_id:
        await callback.answer("❌ Ошибка: не найден студент для редактирования", show_alert=True)
        return

    await callback.message.edit_text(
        "✏️ Введите новое имя студента:",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="❌ Отмена", callback_data=f"edit_student_{student_id}")]
        ])
    )
    await state.set_state(EditStudentStates.waiting_for_first_name)
    await callback.answer()


@router.callback_query(F.data == "edit_patronymic")
async def edit_patronymic_start(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    student_id = data.get('student_id')

    if not student_id:
        await callback.answer("❌ Ошибка: не найден студент для редактирования", show_alert=True)
        return

    await callback.message.edit_text(
        "✏️ Введите новое отчество студента (или 'нет' чтобы удалить):",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="❌ Отмена", callback_data=f"edit_student_{student_id}")]
        ])
    )
    await state.set_state(EditStudentStates.waiting_for_patronymic)
    await callback.answer()

# Обработчики для получения новых значений


@router.message(EditStudentStates.waiting_for_last_name)
async def process_last_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    student_id = data['student_id']

    if not message.text.strip():
        await message.answer("❌ Фамилия не может быть пустой. Попробуйте снова:")
        return

    db.update_student_last_name(student_id, message.text.strip())

    await message.answer("✅ Фамилия успешно обновлена!")
    await state.clear()

    # Возвращаемся к деталям студента
    target_student = db.get_student_by_id(student_id)

    keyboard = [
        [
            InlineKeyboardButton(text="✏️ Редактировать",
                                 callback_data=f"edit_student_{student_id}"),
            InlineKeyboardButton(
                text="🗑️ Удалить", callback_data=f"delete_student_{student_id}")
        ],
        [InlineKeyboardButton(text="◀️ Назад к списку",
                              callback_data="view_students_1")]
    ]

    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    await message.answer(
        f"👤 {full_name}\n"
        f"✅ Фамилия обновлена!",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.message(EditStudentStates.waiting_for_first_name)
async def process_first_name(message: types.Message, state: FSMContext):
    data = await state.get_data()
    student_id = data['student_id']

    if not message.text.strip():
        await message.answer("❌ Имя не может быть пустым. Попробуйте снова:")
        return

    db.update_student_first_name(student_id, message.text.strip())

    await message.answer("✅ Имя успешно обновлено!")
    await state.clear()

    # Возвращаемся к деталям студента
    target_student = db.get_student_by_id(student_id)

    keyboard = [
        [
            InlineKeyboardButton(text="✏️ Редактировать",
                                 callback_data=f"edit_student_{student_id}"),
            InlineKeyboardButton(
                text="🗑️ Удалить", callback_data=f"delete_student_{student_id}")
        ],
        [InlineKeyboardButton(text="◀️ Назад к списку",
                              callback_data="view_students_1")]
    ]

    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    await message.answer(
        f"👤 {full_name}\n"
        f"✅ Имя обновлено!",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )


@router.message(EditStudentStates.waiting_for_patronymic)
async def process_patronymic(message: types.Message, state: FSMContext):
    data = await state.get_data()
    student_id = data['student_id']

    new_patronymic = message.text.strip() if message.text.strip().lower() != 'нет' else None

    db.update_student_patronymic(student_id, new_patronymic)

    await message.answer("✅ Отчество успешно обновлено!")
    await state.clear()

    # Возвращаемся к деталям студента
    target_student = db.get_student_by_id(student_id)

    keyboard = [
        [
            InlineKeyboardButton(text="✏️ Редактировать",
                                 callback_data=f"edit_student_{student_id}"),
            InlineKeyboardButton(
                text="🗑️ Удалить", callback_data=f"delete_student_{student_id}")
        ],
        [InlineKeyboardButton(text="◀️ Назад к списку",
                              callback_data="view_students_1")]
    ]

    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    await message.answer(
        f"👤 {full_name}\n"
        f"✅ Отчество обновлено!",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )

# Переключение статуса старосты


@router.callback_query(F.data == "toggle_elder")
async def toggle_elder_status(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут изменять статус старосты!", show_alert=True)
        return

    data = await state.get_data()
    student_id = data.get('student_id')

    if not student_id:
        await callback.answer("❌ Ошибка: не найден студент для редактирования", show_alert=True)
        return

    elder = db.get_student_by_telegram_id(callback.from_user.id)
    target_student = db.get_student_by_id(student_id)

    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
        return

    # Не позволяем снять статус старосты с себя
    if target_student.id == elder.id:
        await callback.answer("❌ Вы не можете снять статус старосты с себя!", show_alert=True)
        return

    new_elder_status = not target_student.elder
    db.update_student_elder_status(student_id, new_elder_status)

    status_text = "назначен старостой" if new_elder_status else "снят с должности старосты"

    await callback.message.edit_text(
        f"✅ Студент {status_text}!\n"
        f"👤 {target_student.last_name} {target_student.first_name}",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="◀️ Назад", callback_data=f"student_detail_{student_id}")]
        ])
    )
    await callback.answer()

# Подтверждение удаления студента


@router.callback_query(F.data.startswith("delete_student_"))
async def delete_student_confirm(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут удалять студентов!", show_alert=True)
        return

    student_id = int(callback.data.split("_")[-1])
    elder = db.get_student_by_telegram_id(callback.from_user.id)

    target_student = db.get_student_by_id(student_id)
    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
        return

    # Не позволяем удалить себя
    if target_student.id == elder.id:
        await callback.answer("❌ Вы не можете удалить себя!", show_alert=True)
        return

    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                # Изменили здесь
                text="✅ Да, удалить", callback_data=f"confirm_delete_student_{student_id}"),
            InlineKeyboardButton(text="❌ Нет, отмена",
                                 callback_data=f"manage_student_{student_id}")
        ]
    ])

    await callback.message.edit_text(
        f"🗑️ Вы уверены, что хотите удалить студента?\n"
        f"👤 {full_name}\n\n"
        f"⚠️ Это действие нельзя отменить! Все записи об отсутствиях также будут удалены.",
        reply_markup=keyboard
    )
    await callback.answer()

# Удаление студента


@router.callback_query(F.data.startswith("confirm_delete_student_"))
async def delete_student(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут удалять студентов!", show_alert=True)
        return

    student_id = int(callback.data.split("_")[-1])
    elder = db.get_student_by_telegram_id(callback.from_user.id)

    target_student = db.get_student_by_id(student_id)
    if not target_student or target_student.group_id != elder.group_id:
        await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
        return

    full_name = f"{target_student.last_name} {target_student.first_name}"
    if target_student.patronymic:
        full_name += f" {target_student.patronymic}"

    # Удаляем студента
    db.delete_student(student_id)

    # Создаем клавиатуру правильно - оборачиваем в InlineKeyboardMarkup
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад к списку",
                              callback_data="view_students_1")]
    ])

    await callback.message.edit_text(
        f"✅ Студент удален:\n"
        f"👤 {full_name}",
        reply_markup=keyboard
    )
    await callback.answer()

# Отмена редактирования


@router.callback_query(F.data == "cancel_edit")
async def cancel_edit(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    data = await state.get_data()
    student_id = data.get('student_id')

    if student_id:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад к студенту",
                                  callback_data=f"manage_student_{student_id}")]
        ])

        await callback.message.edit_text(
            "❌ Редактирование отменено.",
            reply_markup=keyboard
        )
    else:
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="◀️ Назад к управлению", callback_data="manage_students")]
        ])

        await callback.message.edit_text(
            "❌ Редактирование отменено.",
            reply_markup=keyboard
        )
    await callback.answer()

# Статистика группы


@router.callback_query(F.data == "group_statistics")
async def group_statistics(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут просматривать статистику!", show_alert=True)
        return

    elder = db.get_student_by_telegram_id(callback.from_user.id)
    all_students = db.get_group_students(elder.group_id)

    total_students = len(all_students)
    total_absences = 0
    valid_absences = 0
    invalid_absences = 0

    # Собираем статистику
    student_stats = []
    for student in all_students:
        absences = db.get_student_absences_detailed(student.id)
        if absences:
            valid_count = sum(
                1 for _, _, reason in absences if reason == 'valid')
            invalid_count = sum(
                1 for _, _, reason in absences if reason == 'invalid')
            total_count = len(absences)

            total_absences += total_count
            valid_absences += valid_count
            invalid_absences += invalid_count

            student_stats.append({
                'name': format_student_name(student.last_name, student.first_name, student.patronymic),
                'total': total_count,
                'valid': valid_count,
                'invalid': invalid_count,
                'elder': student.elder
            })

    # Сортируем по количеству отсутствий
    student_stats.sort(key=lambda x: x['total'], reverse=True)

    text = "📊 Статистика группы\n\n"
    text += f"👥 Всего студентов: {total_students}\n"
    text += f"📈 Всего отсутствий: {total_absences}\n"
    text += f"✅ Уважительных: {valid_absences}\n"
    text += f"❌ Неуважительных: {invalid_absences}\n\n"

    if student_stats:
        text += "📋 Топ по отсутствиям:\n"
        for i, stats in enumerate(student_stats[:10], 1):
            elder_mark = " 👑" if stats['elder'] else ""
            text += f"{i}. {stats['name']}{elder_mark}: {stats['total']} (✅{stats['valid']} ❌{stats['invalid']})\n"

    keyboard = [
        [InlineKeyboardButton(
            text="👥 Просмотреть всех студентов", callback_data="view_students_1")],
        [InlineKeyboardButton(
            text="◀️ Назад", callback_data="manage_students")]
    ]

    await callback.message.edit_text(
        text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()


# Обработчик для начала добавления студентов
@router.callback_query(F.data == "add_students_list")
async def add_students_start(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут добавлять студентов!", show_alert=True)
        return

    await callback.message.edit_text(
        "📝 Отправьте список студентов в формате:\n\n"
        "ИмяГруппы\n"
        "Имя1 Фамилия1 Отчество1\n"
        "Имя2 Фамилия2 Отчество2\n\n"
        "Пример:\n"
        "ИТ-21\n"
        "Иван Иванов Иванович\n"
        "Мария Петрова Сергеевна\n\n"
        "❌ Отправьте /cancel для отмены",
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="❌ Отмена", callback_data="manage_students")]
        ])
    )
    await state.set_state(AddStudentsStates.waiting_for_students_list)
    await callback.answer()


@router.message(AddStudentsStates.waiting_for_students_list)
async def process_students_list(message: types.Message, state: FSMContext):
    if not db.is_elder(message.from_user.id):
        await message.answer("❌ Только старосты могут добавлять студентов!")
        await state.clear()
        return

    try:
        lines = message.text.strip().split('\n')
        if len(lines) < 2:
            await message.answer("❌ Неверный формат. Должна быть указана группа и хотя бы один студент.")
            return

        group_name = lines[0].strip()
        student_lines = [line.strip() for line in lines[1:] if line.strip()]

        # Проверяем, совпадает ли группа с группой старосты
        elder = db.get_student_by_telegram_id(message.from_user.id)
        elder_group = db.get_group_by_id(elder.group_id)

        if elder_group.name != group_name:
            await message.answer(
                f"❌ Группа '{group_name}' не совпадает с вашей группой '{elder_group.name}'. "
                f"Вы можете добавлять студентов только в свою группу."
            )
            return

        added_count = 0
        errors = []

        for i, student_line in enumerate(student_lines, 1):
            parts = student_line.split()
            if len(parts) < 2:
                errors.append(
                    f"Строка {i}: Недостаточно данных - '{student_line}'")
                continue

            if len(parts) == 2:
                last_name, first_name = parts
                patronymic = None
            else:
                last_name, first_name, patronymic = parts[0], parts[1], ' '.join(
                    parts[2:])

            try:
                # Проверяем, существует ли уже студент
                existing_students = db.get_group_students(elder.group_id)
                student_exists = any(
                    s.first_name == first_name and
                    s.last_name == last_name and
                    (s.patronymic == patronymic or (
                        s.patronymic is None and patronymic is None))
                    for s in existing_students
                )

                if not student_exists:
                    db.add_student(
                        first_name=first_name,
                        last_name=last_name,
                        patronymic=patronymic,
                        elder=False,
                        telegram_id=None,
                        group_id=elder.group_id
                    )
                    added_count += 1
                else:
                    errors.append(
                        f"Строка {i}: Студент уже существует - '{student_line}'")
            except Exception as e:
                errors.append(
                    f"Строка {i}: Ошибка добавления '{student_line}' - {str(e)}")

        # Формируем ответ
        response = f"✅ Добавлено студентов: {added_count}\n"
        if errors:
            response += f"\n❌ Ошибки ({len(errors)}):\n" + \
                "\n".join(errors[:5])
            if len(errors) > 5:
                response += f"\n... и еще {len(errors) - 5} ошибок"

        keyboard = [
            [InlineKeyboardButton(
                text="👥 Управление студентами", callback_data="manage_students")],
            [InlineKeyboardButton(text="🏠 Главное меню",
                                  callback_data="main_menu")]
        ]

        await message.answer(
            response,
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
        )
        await state.clear()

    except Exception as e:
        await message.answer(f"❌ Произошла ошибка: {str(e)}")
        await state.clear()
