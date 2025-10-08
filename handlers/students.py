from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton
from services.database import Database
from keyboards import elder_main_menu_kb, student_main_menu_kb
from utils import format_date_for_display

router = Router()
db = Database()

class AddStudentsStates(StatesGroup):
    waiting_for_students_list = State()

# Функция для форматирования ФИО в "Фамилия И.О."
def format_student_name(last_name: str, first_name: str, patronymic: str = None) -> str:
    initials = f"{first_name[0]}." if first_name else ""
    if patronymic:
        initials += f"{patronymic[0]}."
    return f"{last_name} {initials}".strip()

# Обработчик для управления студентами
@router.callback_query(F.data == "manage_students")
async def manage_students(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут управлять студентами!", show_alert=True)
        return

    student = db.get_student_by_telegram_id(callback.from_user.id)
    students = db.get_group_students(student.group_id)
    
    keyboard = [
        [InlineKeyboardButton(text="📥 Добавить студентов списком", callback_data="add_students_list")],
        [InlineKeyboardButton(text="👥 Просмотреть всех студентов", callback_data="view_all_students_1")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")]
    ]
    
    await callback.message.edit_text(
        f"👥 Управление студентами группы\n"
        f"📊 Всего студентов: {len(students)}",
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
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel")]
        ])
    )
    await state.set_state(AddStudentsStates.waiting_for_students_list)
    await callback.answer()

# Обработчик для получения списка студентов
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
                errors.append(f"Строка {i}: Недостаточно данных - '{student_line}'")
                continue
                
            if len(parts) == 2:
                first_name, last_name = parts
                patronymic = None
            else:
                first_name, last_name, patronymic = parts[0], parts[1], ' '.join(parts[2:])
            
            try:
                db.add_student(
                    first_name=first_name,
                    last_name=last_name,
                    patronymic=patronymic,
                    elder=False,
                    telegram_id=None,
                    group_id=elder.group_id
                )
                added_count += 1
            except Exception as e:
                errors.append(f"Строка {i}: Ошибка добавления '{student_line}' - {str(e)}")
        
        # Формируем ответ
        response = f"✅ Добавлено студентов: {added_count}\n"
        if errors:
            response += f"\n❌ Ошибки ({len(errors)}):\n" + "\n".join(errors[:5])
            if len(errors) > 5:
                response += f"\n... и еще {len(errors) - 5} ошибок"
        
        keyboard = [
            [InlineKeyboardButton(text="👥 Управление студентами", callback_data="manage_students")],
            [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
        ]
        
        await message.answer(
            response,
            reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
        )
        await state.clear()
        
    except Exception as e:
        await message.answer(f"❌ Произошла ошибка: {str(e)}")
        await state.clear()

# Обработчик для просмотра всех студентов с пагинацией
@router.callback_query(F.data.startswith("view_all_students_"))
async def view_all_students(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут просматривать список студентов!", show_alert=True)
        return

    page = int(callback.data.split("_")[-1])
    student = db.get_student_by_telegram_id(callback.from_user.id)
    all_students = db.get_group_students(student.group_id)
    
    # Пагинация
    per_page = 10
    total_pages = (len(all_students) + per_page - 1) // per_page
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    students_page = all_students[start_idx:end_idx]
    
    # Формируем текст
    text = f"👥 Студенты группы (стр. {page}/{total_pages})\n\n"
    
    for i, student in enumerate(students_page, start_idx + 1):
        formatted_name = format_student_name(student.last_name, student.first_name, student.patronymic)
        elder_mark = " 👑" if student.elder else ""
        text += f"{i}. {formatted_name}{elder_mark}\n"
        
        # Получаем и группируем отсутствия студента
        absences = db.get_student_absences_detailed(student.id)
        if absences:
            # Группируем по дате
            absences_by_date = {}
            for abs_date, lesson_num, reason in absences:
                if abs_date not in absences_by_date:
                    absences_by_date[abs_date] = []
                absences_by_date[abs_date].append((lesson_num, reason))
            
            # Формируем строку с отсутствиями
            absence_text = ""
            for date_key in sorted(absences_by_date.keys())[:2]:  # Показываем только последние 2 даты
                formatted_date = format_date_for_display(date_key)
                lessons = absences_by_date[date_key]
                
                # Группируем пары по причинам
                valid_lessons = [str(ln) for ln, r in lessons if r == 'valid' and ln is not None]
                invalid_lessons = [str(ln) for ln, r in lessons if r == 'invalid' and ln is not None]
                all_day_valid = any(ln is None and r == 'valid' for ln, r in lessons)
                all_day_invalid = any(ln is None and r == 'invalid' for ln, r in lessons)
                
                date_absence = []
                if all_day_valid:
                    date_absence.append("весь день ✅")
                if all_day_invalid:
                    date_absence.append("весь день ❌")
                if valid_lessons:
                    date_absence.append(f"{', '.join(valid_lessons)} пара(ы) ✅")
                if invalid_lessons:
                    date_absence.append(f"{', '.join(invalid_lessons)} пара(ы) ❌")
                
                if date_absence:
                    absence_text += f"   {formatted_date}: {', '.join(date_absence)}\n"
            
            if absence_text:
                text += absence_text
            else:
                text += "   ✅ Нет отсутствий\n"
        else:
            text += "   ✅ Нет отсутствий\n"
        
        text += "\n"
    
    # Формируем клавиатуру пагинации
    keyboard = []
    nav_buttons = []
    
    if page > 1:
        nav_buttons.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"view_all_students_{page-1}"))
    
    if page < total_pages:
        nav_buttons.append(InlineKeyboardButton(text="Вперед ▶️", callback_data=f"view_all_students_{page+1}"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.extend([
        [InlineKeyboardButton(text="📊 Детальная статистика", callback_data="detailed_statistics")],
        [InlineKeyboardButton(text="👥 Управление студентами", callback_data="manage_students")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")]
    ])
    
    await callback.message.edit_text(
        text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()

# Обработчик для детальной статистики
@router.callback_query(F.data.startswith("student_detail_"))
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
            InlineKeyboardButton(
                text="🗑️ Удалить", callback_data=f"delete_student_{student_id}")
        ],
        [InlineKeyboardButton(text="◀️ Назад к списку",
                              callback_data="view_students_1")]
    ]

    await callback.message.edit_text(
        text,
        reply_markup=types.InlineKeyboardMarkup(inline_keyboard=keyboard)
    )
    await callback.answer()