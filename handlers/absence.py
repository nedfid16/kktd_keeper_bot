from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import date, datetime
from services.database import Database
from keyboards import (
    date_selection_kb, student_selection_kb, lesson_selection_kb,
    reason_selection_kb, elder_main_menu_kb, student_main_menu_kb,
    cancel_kb
)
from utils import format_date_for_display  # Добавьте этот импорт

router = Router()
db = Database()


class AbsenceStates(StatesGroup):
    waiting_for_other_date = State()


@router.callback_query(F.data == "record_absence")
async def record_absence_start(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    await callback.message.edit_text(
        "📅 Выберите дату отсутствия:",
        reply_markup=date_selection_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
async def process_date(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    if callback.data == "other_date":
        await callback.message.edit_text(
            "📅 Введите дату в формате ГГГГ-ММ-ДД (например, 2024-01-15):",
            reply_markup=cancel_kb()
        )
        await state.set_state(AbsenceStates.waiting_for_other_date)
    else:
        selected_date = callback.data.replace("date_", "")
        # Сохраняем одну дату в state как список
        await state.update_data(selected_dates=[selected_date])
        
        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)
        
        formatted_date = format_date_for_display(selected_date)
        
        await callback.message.edit_text(
            f"📅 Дата: {formatted_date}\n"
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students)  # Убрали второй аргумент
        )
    await callback.answer()

@router.message(AbsenceStates.waiting_for_other_date)
async def process_other_date(message: types.Message, state: FSMContext):
    if not db.is_elder(message.from_user.id):
        await message.answer("❌ Только старосты могут отмечать отсутствия!")
        await state.clear()
        return

    try:
        date.fromisoformat(message.text)
        selected_date = message.text
        # Сохраняем одну дату в state как список
        await state.update_data(selected_dates=[selected_date])
        
        student = db.get_student_by_telegram_id(message.from_user.id)
        students = db.get_group_students(student.group_id)
        
        formatted_date = format_date_for_display(selected_date)
        
        await message.answer(
            f"📅 Дата: {formatted_date}\n"
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students)  # Убрали второй аргумент
        )
        await state.clear()
    except ValueError:
        await message.answer(
            "❌ Неверный формат даты. Попробуйте снова (ГГГГ-ММ-ДД):",
            reply_markup=cancel_kb()
        )


@router.message(AbsenceStates.waiting_for_other_date)
async def process_other_date(message: types.Message, state: FSMContext):
    if not db.is_elder(message.from_user.id):
        await message.answer("❌ Только старосты могут отмечать отсутствия!")
        await state.clear()
        return

    try:
        date.fromisoformat(message.text)
        selected_date = message.text
        formatted_date = format_date_for_display(
            selected_date)  # Форматируем дату

        student = db.get_student_by_telegram_id(message.from_user.id)
        students = db.get_group_students(student.group_id)

        await message.answer(
            f"📅 Дата: {formatted_date}\n"  # Используем отформатированную дату
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students, selected_date)
        )
        await state.clear()
    except ValueError:
        await message.answer(
            "❌ Неверный формат даты. Попробуйте снова (ГГГГ-ММ-ДД):",
            reply_markup=cancel_kb()
        )


@router.callback_query(F.data.startswith("student_"))
async def process_student(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    if callback.data == "back_to_students":
        # Возврат к выбору студента - получаем даты из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])

        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)

        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        await callback.message.edit_text(
            f"📅 Выбранные даты:\n{dates_text}\n\n"
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students)
        )
    else:
        # Извлекаем только ID студента, без дат
        student_id_str = callback.data.replace("student_", "")
        try:
            student_id = int(student_id_str)
        except ValueError:
            await callback.answer("❌ Ошибка: неверный формат данных студента", show_alert=True)
            return

        student = next((s for s in db.get_group_students(db.get_student_by_telegram_id(callback.from_user.id).group_id)
                       if s.id == student_id), None)

        if not student:
            await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
            return

        student_name = f"{student.last_name} {student.first_name}"
        if student.patronymic:
            student_name += f" {student.patronymic}"

        # Получаем даты из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])

        if not selected_dates:
            await callback.answer("❌ Ошибка: не выбраны даты", show_alert=True)
            return

        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        await callback.message.edit_text(
            f"👤 Студент: {student_name}\n"
            f"📅 Даты:\n{dates_text}\n\n"
            "🕘 Выберите пару:",
            reply_markup=lesson_selection_kb(student_id)
        )
    await callback.answer()


@router.callback_query(F.data == "back_to_date")
async def back_to_date_selection(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    await callback.message.edit_text(
        "📅 Выберите дату отсутствия:",
        reply_markup=date_selection_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("student_"))
async def process_student(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    if callback.data == "back_to_students":
        # Возврат к выбору студента - получаем даты из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])

        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)

        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        await callback.message.edit_text(
            f"📅 Выбранные даты:\n{dates_text}\n\n"
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students)
        )
    else:
        student_id = int(callback.data.replace("student_", ""))

        student = next((s for s in db.get_group_students(db.get_student_by_telegram_id(callback.from_user.id).group_id)
                       if s.id == student_id), None)

        if not student:
            await callback.answer("❌ Студент не найден в вашей группе!", show_alert=True)
            return

        student_name = f"{student.last_name} {student.first_name}"
        if student.patronymic:
            student_name += f" {student.patronymic}"

        # Получаем даты из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])
        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        await callback.message.edit_text(
            f"👤 Студент: {student_name}\n"
            f"📅 Даты:\n{dates_text}\n\n"
            "🕘 Выберите пару:",
            reply_markup=lesson_selection_kb(student_id)
        )
    await callback.answer()


@router.callback_query(F.data.startswith("lesson_"))
async def process_lesson(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    if callback.data == "back_to_lesson":
        # Возврат к выбору пары - получаем данные из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])
        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        message_text = callback.message.text
        student_part = message_text.split("Студент: ")[1].split("\n")[0]

        # Находим студента
        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)
        target_student = next(
            (s for s in students if f"{s.last_name} {s.first_name}" in student_part), None)

        if target_student:
            await callback.message.edit_text(
                f"👤 Студент: {student_part}\n"
                f"📅 Даты:\n{dates_text}\n\n"
                "🕘 Выберите пару:",
                reply_markup=lesson_selection_kb(target_student.id)
            )
    else:
        # Извлекаем данные урока без дат
        lesson_data = callback.data.replace("lesson_", "")
        parts = lesson_data.split("_")

        if len(parts) < 2:
            await callback.answer("❌ Ошибка: неверный формат данных урока", show_alert=True)
            return

        lesson_number_str = parts[0]
        student_id_str = parts[1]

        try:
            lesson_number = None if lesson_number_str == "all" else int(
                lesson_number_str)
            student_id = int(student_id_str)
        except ValueError:
            await callback.answer("❌ Ошибка: неверный формат данных урока", show_alert=True)
            return

        lesson_text = "весь день" if lesson_number is None else f"{lesson_number} пара"

        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)
        target_student = next(
            (s for s in students if s.id == student_id), None)

        if not target_student:
            await callback.answer("❌ Студент не найден!", show_alert=True)
            return

        student_name = f"{target_student.last_name} {target_student.first_name}"
        if target_student.patronymic:
            student_name += f" {target_student.patronymic}"

        # Получаем даты из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])

        if not selected_dates:
            await callback.answer("❌ Ошибка: не выбраны даты", show_alert=True)
            return

        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        # Сохраняем данные урока в state для следующего шага
        await state.update_data(
            lesson_number=lesson_number,
            student_id=student_id
        )

        await callback.message.edit_text(
            f"👤 Студент: {student_name}\n"
            f"📅 Даты:\n{dates_text}\n"
            f"🕘 Пара: {lesson_text}\n\n"
            "📋 Выберите причину:",
            reply_markup=reason_selection_kb(
                f"{lesson_number if lesson_number is not None else 'all'}_{student_id}")
        )
    await callback.answer()


@router.callback_query(F.data.startswith("reason_"))
async def process_reason(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    if callback.data == "back_to_reason":
        await callback.answer("⚠️ Используйте кнопку 'Назад' на предыдущем шаге")
    else:
        # Извлекаем причину и данные урока
        reason_data = callback.data.replace("reason_", "")
        parts = reason_data.split("_", 1)  # Разделяем только на 2 части

        if len(parts) < 2:
            await callback.answer("❌ Ошибка: неверный формат данных причины", show_alert=True)
            return

        reason_type = parts[0]
        lesson_data = parts[1]

        # Получаем данные из state
        data = await state.get_data()
        selected_dates = data.get('selected_dates', [])
        lesson_number = data.get('lesson_number')
        student_id = data.get('student_id')

        if not selected_dates or student_id is None:
            await callback.answer("❌ Ошибка: данные не найдены", show_alert=True)
            return

        reason_text = "уважительная" if reason_type == "valid" else "неуважительная"
        lesson_text = "весь день" if lesson_number is None else f"{lesson_number} пара"

        # Process each date
        success_count = 0

        for date_str in selected_dates:
            db.record_absence(
                student_id=student_id,
                date=date_str,
                lesson_number=lesson_number,
                reason=reason_type
            )
            success_count += 1

        # Get student info for confirmation
        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)
        target_student = next(
            (s for s in students if s.id == student_id), None)

        if not target_student:
            await callback.answer("❌ Студент не найден!", show_alert=True)
            return

        student_name = f"{target_student.last_name} {target_student.first_name}"
        if target_student.patronymic:
            student_name += f" {target_student.patronymic}"

        # Format dates for display
        formatted_dates = [format_date_for_display(d) for d in selected_dates]
        dates_text = "\n".join([f"• {d}" for d in formatted_dates])

        await callback.message.edit_text(
            f"✅ Отсутствия записаны!\n"
            f"👤 Студент: {student_name}\n"
            f"📅 Даты:\n{dates_text}\n"
            f"🕘 Пара: {lesson_text}\n"
            f"📋 Причина: {reason_text}\n\n"
            f"✅ Успешно записано: {success_count} отсутствий",
            reply_markup=elder_main_menu_kb()
        )

        # Очищаем состояние
        await state.clear()
    await callback.answer()

# Остальные обработчики остаются без изменений


@router.callback_query(F.data == "record_absence")
async def record_absence_start(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    await callback.message.edit_text(
        "📅 Выберите дату отсутствия:",
        reply_markup=date_selection_kb()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
async def process_date(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    if callback.data == "other_date":
        await callback.message.edit_text(
            "📅 Введите дату в формате ГГГГ-ММ-ДД (например, 2024-01-15):",
            reply_markup=cancel_kb()
        )
        await state.set_state(AbsenceStates.waiting_for_other_date)
    else:
        selected_date = callback.data.replace("date_", "")
        # Сохраняем одну дату в state как список
        await state.update_data(selected_dates=[selected_date])

        student = db.get_student_by_telegram_id(callback.from_user.id)
        students = db.get_group_students(student.group_id)

        formatted_date = format_date_for_display(selected_date)

        await callback.message.edit_text(
            f"📅 Дата: {formatted_date}\n"
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students)
        )
    await callback.answer()


@router.message(AbsenceStates.waiting_for_other_date)
async def process_other_date(message: types.Message, state: FSMContext):
    if not db.is_elder(message.from_user.id):
        await message.answer("❌ Только старосты могут отмечать отсутствия!")
        await state.clear()
        return

    try:
        date.fromisoformat(message.text)
        selected_date = message.text
        # Сохраняем одну дату в state как список
        await state.update_data(selected_dates=[selected_date])

        student = db.get_student_by_telegram_id(message.from_user.id)
        students = db.get_group_students(student.group_id)

        formatted_date = format_date_for_display(selected_date)

        await message.answer(
            f"📅 Дата: {formatted_date}\n"
            "👥 Выберите студента:",
            reply_markup=student_selection_kb(students)
        )
        await state.clear()
    except ValueError:
        await message.answer(
            "❌ Неверный формат даты. Попробуйте снова (ГГГГ-ММ-ДД):",
            reply_markup=cancel_kb()
        )


@router.callback_query(F.data == "group_absences")
async def show_group_absences(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут просматривать отсутствия группы!", show_alert=True)
        return

    # Показываем только сегодняшние отсутствия
    today = date.today().isoformat()
    student = db.get_student_by_telegram_id(callback.from_user.id)
    absences = db.get_group_absences(student.group_id, today)

    if not absences:
        await callback.message.edit_text(
            "📊 В вашей группе нет отсутствий на сегодня.",
            reply_markup=elder_main_menu_kb()
        )
    else:
        # Группируем отсутствия по студентам
        students_data = {}
        for first_name, last_name, abs_date, lesson_num, reason in absences:
            student_key = f"{last_name} {first_name}"
            if student_key not in students_data:
                students_data[student_key] = []

            students_data[student_key].append((lesson_num, reason))

        absence_text = "📊 Отсутствия в группе на сегодня:\n\n"

        # Обрабатываем каждого студента
        for student_name, lessons in students_data.items():
            absence_text += f"👤 {student_name}\n"

            # Группируем пары по причинам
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

            # Сортируем номера пар
            valid_lessons.sort()
            invalid_lessons.sort()

            # Объединяем последовательные пары в диапазоны
            def merge_lessons(lessons_list):
                if not lessons_list:
                    return []

                ranges = []
                start = lessons_list[0]
                end = lessons_list[0]

                for i in range(1, len(lessons_list)):
                    if lessons_list[i] == end + 1:
                        end = lessons_list[i]
                    else:
                        if start == end:
                            ranges.append(str(start))
                        else:
                            ranges.append(f"{start}-{end}")
                        start = lessons_list[i]
                        end = lessons_list[i]

                if start == end:
                    ranges.append(str(start))
                else:
                    ranges.append(f"{start}-{end}")

                return ranges

            valid_ranges = merge_lessons(valid_lessons)
            invalid_ranges = merge_lessons(invalid_lessons)

            # Формируем строку с отсутствиями
            date_absence = []

            if all_day_valid:
                date_absence.append("весь день ✅")
            elif all_day_invalid:
                date_absence.append("весь день ❌")
            else:
                if valid_ranges:
                    valid_text = ", ".join(valid_ranges)
                    date_absence.append(f"{valid_text} пара(ы) ✅")
                if invalid_ranges:
                    invalid_text = ", ".join(invalid_ranges)
                    date_absence.append(f"{invalid_text} пара(ы) ❌")

            if date_absence:
                absence_text += f"  {', '.join(date_absence)}\n"
            absence_text += "\n"

        await callback.message.edit_text(
            absence_text,
            reply_markup=elder_main_menu_kb()
        )
    await callback.answer()


@router.callback_query(F.data == "my_absences")
async def show_my_absences(callback: types.CallbackQuery):
    student = db.get_student_by_telegram_id(callback.from_user.id)

    if not student:
        await callback.answer("❌ Студент не найден!", show_alert=True)
        return

    absences = db.get_student_absences(student.id)

    if not absences:
        menu_kb = elder_main_menu_kb() if student.elder else student_main_menu_kb()
        await callback.message.edit_text(
            "📊 У вас нет записей об отсутствиях.",
            reply_markup=menu_kb
        )
    else:
        absence_text = "📊 Ваши отсутствия:\n\n"
        for abs_date, lesson_num, reason in absences[:10]:
            lesson_text = "весь день" if lesson_num is None else f"{lesson_num} пара"
            reason_text = "✅ уважительная" if reason == "valid" else "❌ неуважительная"
            formatted_date = format_date_for_display(
                abs_date)  # Форматируем дату
            absence_text += f"📅 {formatted_date} - {lesson_text} - {reason_text}\n"

        menu_kb = elder_main_menu_kb() if student.elder else student_main_menu_kb()
        await callback.message.edit_text(
            absence_text,
            reply_markup=menu_kb
        )
    await callback.answer()


@router.callback_query(F.data == "other_date")
async def process_other_date_callback(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    await callback.message.edit_text(
        "📅 Введите дату в формате ГГГГ-ММ-ДД (например, 2024-01-15):",
        reply_markup=cancel_kb()
    )
    await state.set_state(AbsenceStates.waiting_for_other_date)
    await callback.answer()
