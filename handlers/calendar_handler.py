from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from datetime import date, datetime
from calendars import calendar_instance
from services.database import Database
from keyboards import student_selection_kb, elder_main_menu_kb

router = Router()
db = Database()

@router.callback_query(F.data == "calendar_date")
async def select_calendar_date(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    # Clear previous selections
    calendar_instance.clear_dates()
    
    # Show calendar
    keyboard = calendar_instance.create_calendar()
    await callback.message.edit_text(
        "📅 Выберите даты отсутствия:\n\n"
        "• Нажмите на дату, чтобы выбрать/отменить\n"
        "• Используйте стрелки для навигации\n"
        "• Нажмите '✅ Выбрать' когда закончите",
        reply_markup=keyboard
    )
    await callback.answer()

@router.callback_query(F.data.startswith("calendar_prev_"))
async def process_calendar_prev(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    parts = callback.data.split('_')
    year, month = int(parts[2]), int(parts[3])
    
    if month == 1:
        month = 12
        year -= 1
    else:
        month -= 1

    keyboard = calendar_instance.create_calendar(year, month)
    await callback.message.edit_reply_markup(reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("calendar_next_"))
async def process_calendar_next(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    parts = callback.data.split('_')
    year, month = int(parts[2]), int(parts[3])
    
    if month == 12:
        month = 1
        year += 1
    else:
        month += 1

    keyboard = calendar_instance.create_calendar(year, month)
    await callback.message.edit_reply_markup(reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data.startswith("calendar_day_"))
async def process_calendar_day(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    parts = callback.data.split('_')
    year, month, day = int(parts[2]), int(parts[3]), int(parts[4])
    selected_date = date(year, month, day)
    
    # Toggle date selection
    calendar_instance.toggle_date(selected_date)
    
    # Update calendar
    keyboard = calendar_instance.create_calendar(year, month)
    await callback.message.edit_reply_markup(reply_markup=keyboard)
    await callback.answer()

@router.callback_query(F.data == "calendar_clear")
async def process_calendar_clear(callback: types.CallbackQuery):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    calendar_instance.clear_dates()
    
    # Get current month from message
    message_text = callback.message.text
    if "Выберите даты отсутствия" in message_text:
        keyboard = calendar_instance.create_calendar()
        await callback.message.edit_reply_markup(reply_markup=keyboard)
    
    await callback.answer("✅ Выбор очищен")

@router.callback_query(F.data == "calendar_done")
async def process_calendar_done(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    selected_dates = calendar_instance.get_selected_dates_iso()
    formatted_dates = calendar_instance.get_selected_dates_formatted()
    
    if not selected_dates:
        await callback.answer("❌ Выберите хотя бы одну дату!", show_alert=True)
        return
    
    # Save dates to state
    await state.update_data(selected_dates=selected_dates)
    
    # Get students for selection
    student = db.get_student_by_telegram_id(callback.from_user.id)
    students = db.get_group_students(student.group_id)
    
    dates_text = "\n".join([f"• {d}" for d in formatted_dates])
    
    await callback.message.edit_text(
        f"📅 Выбранные даты:\n{dates_text}\n\n"
        "👥 Выберите студента:",
        reply_markup=student_selection_kb(students)  # Убрали второй аргумент
    )
    
    calendar_instance.clear_dates()
    await callback.answer()

@router.callback_query(F.data == "calendar_back")
async def process_calendar_back(callback: types.CallbackQuery, state: FSMContext):
    if not db.is_elder(callback.from_user.id):
        await callback.answer("❌ Только старосты могут отмечать отсутствия!", show_alert=True)
        return

    # Clear selected dates from state
    await state.update_data(selected_dates=[])
    
    # Return to date selection
    from keyboards.absence import date_selection_kb
    await callback.message.edit_text(
        "📅 Выберите дату отсутствия:",
        reply_markup=date_selection_kb()
    )
    await callback.answer()

@router.callback_query(F.data == "ignore")
async def ignore_callback(callback: types.CallbackQuery):
    await callback.answer()