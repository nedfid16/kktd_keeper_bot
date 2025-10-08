from aiogram import F, Router, types
from aiogram.filters import Command
from services.database import Database
from keyboards import elder_main_menu_kb, student_main_menu_kb

router = Router()
db = Database()

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    student = db.get_student_by_telegram_id(message.from_user.id)
    
    if not student:
        await message.answer(
            "❌ Вы не найдены в системе студентов. Обратитесь к администратору."
        )
        return
    
    if student.elder:
        # Получаем информацию о группе
        group = db.get_group_by_id(student.group_id)
        group_name = group.name if group else "Неизвестная группа"
        
        await message.answer(
            f"👑 Привет, староста {student.first_name}!\n"
            f"📚 Группа: {group_name}\n\n"
            "Выберите действие:",
            reply_markup=elder_main_menu_kb()
        )
    else:
        await message.answer(
            f"👋 Привет, {student.first_name}!\n\n"
            "Выберите действие:",
            reply_markup=student_main_menu_kb()
        )

@router.callback_query(lambda c: c.data == "main_menu")
async def main_menu(callback: types.CallbackQuery):
    student = db.get_student_by_telegram_id(callback.from_user.id)
    
    if not student:
        await callback.answer("❌ Студент не найден!", show_alert=True)
        return
        
    if student.elder:
        # Получаем информацию о группе
        group = db.get_group_by_id(student.group_id)
        group_name = group.name if group else "Неизвестная группа"
        
        await callback.message.edit_text(
            f"👑 Привет, староста {student.first_name}!\n"
            f"📚 Группа: {group_name}\n\n"
            "Выберите действие:",
            reply_markup=elder_main_menu_kb()
        )
    else:
        await callback.message.edit_text(
            f"👋 Привет, {student.first_name}!\n\n"
            "Выберите действие:",
            reply_markup=student_main_menu_kb()
        )
    await callback.answer()
    
    
@router.message(Command("help"))
async def cmd_help(message: types.Message):
    student = db.get_student_by_telegram_id(message.from_user.id)
    
    if not student:
        await message.answer(
            "❌ Вы не найдены в системе студентов. Обратитесь к администратору."
        )
        return
    
    if student.elder:
        await show_elder_help(message)
    else:
        await show_student_help(message)

@router.callback_query(lambda c: c.data == "help")
async def help_callback(callback: types.CallbackQuery):
    student = db.get_student_by_telegram_id(callback.from_user.id)
    
    if not student:
        await callback.answer("❌ Студент не найден!", show_alert=True)
        return
    
    if student.elder:
        await show_elder_help_callback(callback)
    else:
        await show_student_help_callback(callback)

async def show_elder_help(message: types.Message):
    help_text = (
        "👑 <b>Руководство для старосты</b>\n\n"
        
        "📝 <b>Основные функции:</b>\n"
        "• <b>Отметить отсутствие</b> - записать пропуск студента\n"
        "• <b>Отсутствия группы</b> - просмотр сегодняшних пропусков\n"
        "• <b>Управление студентами</b> - добавление, просмотр и редактирование студентов\n"
        "• <b>Мои отсутствия</b> - просмотр ваших собственных пропусков\n\n"
        
        "📋 <b>Как отметить отсутствие:</b>\n"
        "1. Нажмите <b>\"Отметить отсутствие\"</b>\n"
        "2. Выберите дату (сегодня, вчера или другую)\n"
        "3. Выберите студента из списка\n"
        "4. Укажите пару или весь день\n"
        "5. Выберите причину (уважительная/неуважительная)\n\n"
        
        "👥 <b>Управление студентами:</b>\n"
        "• <b>Добавить студентов списком</b> - массовое добавление студентов\n"
        "• <b>Просмотреть всех студентов</b> - список с пагинацией\n"
        "• <b>Статистика группы</b> - общая статистика по пропускам\n\n"
        
        "📝 <b>Формат добавления студентов:</b>\n"
        "<code>НазваниеГруппы\nИмя Фамилия Отчество\nИмя Фамилия Отчество</code>\n\n"
        
        "💡 <b>Советы:</b>\n"
        "• Вы можете редактировать ФИО студентов в детальном просмотре\n"
        "• Назначайте других старост для помощи в управлении\n"
        "• Просматривайте статистику для анализа посещаемости\n"
    )
    
    await message.answer(help_text, parse_mode="HTML")

async def show_student_help(message: types.Message):
    help_text = (
        "👤 <b>Руководство для студента</b>\n\n"
        
        "📝 <b>Основные функции:</b>\n"
        "• <b>Мои отсутствия</b> - просмотр ваших пропусков\n\n"
        
        "📊 <b>Просмотр отсутствий:</b>\n"
        "• Нажмите <b>\"Мои отсутствия\"</b> для просмотра истории пропусков\n"
        "• Вы увидите даты, пары и причины отсутствий\n\n"
        
        "💡 <b>Примечания:</b>\n"
        "• Если вы обнаружили ошибку в записях, обратитесь к старосте\n"
        "• Только старосты могут вносить изменения в записи об отсутствиях\n"
        "• Уважительные причины отмечаются ✅, неуважительные - ❌\n"
    )
    
    await message.answer(help_text, parse_mode="HTML")

async def show_elder_help_callback(callback: types.CallbackQuery):
    help_text = (
        "👑 <b>Руководство для старосты</b>\n\n"
        
        "📝 <b>Основные функции:</b>\n"
        "• <b>Отметить отсутствие</b> - записать пропуск студента\n"
        "• <b>Отсутствия группы</b> - просмотр сегодняшних пропусков\n"
        "• <b>Управление студентами</b> - добавление, просмотр и редактирование студентов\n"
        "• <b>Мои отсутствия</b> - просмотр ваших собственных пропусков\n\n"
        
        "📋 <b>Как отметить отсутствие:</b>\n"
        "1. Нажмите <b>\"Отметить отсутствие\"</b>\n"
        "2. Выберите дату (сегодня, вчера или другую)\n"
        "3. Выберите студента из списка\n"
        "4. Укажите пару или весь день\n"
        "5. Выберите причину (уважительная/неуважительная)\n\n"
        
        "👥 <b>Управление студентами:</b>\n"
        "• <b>Добавить студентов списком</b> - массовое добавление студентов\n"
        "• <b>Просмотреть всех студентов</b> - список с пагинацией\n"
        "• <b>Статистика группы</b> - общая статистика по пропускам\n\n"
        
        "📝 <b>Формат добавления студентов:</b>\n"
        "<code>НазваниеГруппы\nИмя Фамилия Отчество\nИмя Фамилия Отчество</code>\n\n"
        
        "💡 <b>Советы:</b>\n"
        "• Вы можете редактировать ФИО студентов в детальном просмотре\n"
        "• Назначайте других старост для помощи в управлении\n"
        "• Просматривайте статистику для анализа посещаемости\n"
    )
    
    await callback.message.edit_text(
        help_text,
        parse_mode="HTML",
        reply_markup=elder_main_menu_kb()
    )

async def show_student_help_callback(callback: types.CallbackQuery):
    help_text = (
        "👤 <b>Руководство для студента</b>\n\n"
        
        "📝 <b>Основные функции:</b>\n"
        "• <b>Мои отсутствия</b> - просмотр ваших пропусков\n\n"
        
        "📊 <b>Просмотр отсутствий:</b>\n"
        "• Нажмите <b>\"Мои отсутствия\"</b> для просмотра истории пропусков\n"
        "• Вы увидите даты, пары и причины отсутствий\n\n"
        
        "💡 <b>Примечания:</b>\n"
        "• Если вы обнаружили ошибку в записях, обратитесь к старосте\n"
        "• Только старосты могут вносить изменения в записи об отсутствиях\n"
        "• Уважительные причины отмечаются ✅, неуважительные - ❌\n"
    )
    
    await callback.message.edit_text(
        help_text,
        parse_mode="HTML",
        reply_markup=student_main_menu_kb()
    )