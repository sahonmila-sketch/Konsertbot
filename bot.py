import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession
from config import BOT_TOKEN, PROXY_URL
from database import create_pool, init_db

# Routers
from handlers.admin import admin_router
from handlers.qr_scanner import qr_router
from handlers.user import user_router

async def main():
    logging.basicConfig(level=logging.INFO)
    
    session = None
    if PROXY_URL:
        session = AiohttpSession(proxy=PROXY_URL)
        logging.info(f"Using proxy: {PROXY_URL}")
        
    bot = Bot(token=BOT_TOKEN, session=session)
    dp = Dispatcher(storage=MemoryStorage())
    
    # Init DB
    pool = await create_pool()
    if not pool:
        logging.error("Failed to connect to database. Exiting...")
        return
        
    await init_db(pool)
    
    # Store pool in bot instance to access inside handlers
    bot.db_pool = pool
    
    # Include routers
    dp.include_router(qr_router)
    dp.include_router(admin_router)
    dp.include_router(user_router)
    
    try:
        logging.info("Bot started!")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await pool.close()

if __name__ == '__main__':
    asyncio.run(main())
