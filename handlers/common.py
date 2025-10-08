from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from services.database import Database
from keyboards import elder_main_menu_kb, student_main_menu_kb
from handlers.student_details import AddStudentsStates  # Добавьте этот импорт

router = Router()
db = Database()

@router.callback_query(F.data == "cancel")
async def cancel_handler(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    
    student = db.get_student_by_telegram_id(callback.from_user.id)
    
    if not student:
        await callback.answer("❌ Студент не найден!", show_alert=True)
        return
        
    if student.elder:
        await callback.message.edit_text(
            "❌ Действие отменено.",
            reply_markup=elder_main_menu_kb()
        )
    else:
        await callback.message.edit_text(
            "❌ Действие отменено.",
            reply_markup=student_main_menu_kb()
        )
    await callback.answer()

# Добавим обработчик команды /cancel для любого состояния
@router.message(F.text == "/cancel")
async def cancel_command(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is not None:
        await state.clear()
    
    student = db.get_student_by_telegram_id(message.from_user.id)
    
    if not student:
        await message.answer("❌ Студент не найден!")
        return
        
    if student.elder:
        await message.answer(
            "❌ Действие отменено.",
            reply_markup=elder_main_menu_kb()
        )
    else:
        await message.answer(
            "❌ Действие отменено.",
            reply_markup=student_main_menu_kb()
        )

# Добавим обработчик для отмены в состоянии добавления студентов
@router.message(AddStudentsStates.waiting_for_students_list, F.text == "/cancel")
async def cancel_add_students(message: types.Message, state: FSMContext):
    await state.clear()
    
    student = db.get_student_by_telegram_id(message.from_user.id)
    
    if not student:
        await message.answer("❌ Студент не найден!")
        return
        
    if student.elder:
        await message.answer(
            "❌ Добавление студентов отменено.",
            reply_markup=elder_main_menu_kb()
        )
    else:
        await message.answer(
            "❌ Действие отменено.",
            reply_markup=student_main_menu_kb()
        )