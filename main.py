import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import (
    start_router, 
    absence_router, 
    common_router, 
    student_details_router, 
    calendar_router,
    absence_editing_router
)

async def main():
    logging.basicConfig(level=logging.INFO)
    
    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    dp.include_router(start_router)
    dp.include_router(student_details_router)
    dp.include_router(calendar_router)
    dp.include_router(absence_router)
    dp.include_router(absence_editing_router)
    dp.include_router(common_router)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())