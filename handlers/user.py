from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from keyboards.user_kb import get_user_main_kb, user_rows_keyboard, user_seats_keyboard, user_back_kb
from utils.bot_utils import safe_edit_text
from config import ADMINS

user_router = Router()

@user_router.message(CommandStart())
async def start_cmd(message: Message):
    if message.from_user.id in ADMINS:
        from keyboards.admin_kb import get_admin_main_kb
        await message.answer("<b>👨‍💼 Admin Paneliga xush kelibsiz!</b>\n\nNima ish bajaramiz?", parse_mode="HTML", reply_markup=get_admin_main_kb())
    else:
        text = "<b>🎫 Konsert Chiptalari Botiga Xush Kelibsiz!</b>\n\nBu yerda konsert haqida bilishingiz va bilet sotib olishingiz mumkin."
        await message.answer(text, parse_mode="HTML", reply_markup=get_user_main_kb())

@user_router.callback_query(F.data == "view_concert")
async def view_concert(callback: CallbackQuery, bot: Bot):
    pool = bot.db_pool
    async with pool.acquire() as conn:
        concert = await conn.fetchrow("SELECT * FROM concerts WHERE is_active = TRUE ORDER BY id DESC LIMIT 1")
    
    if not concert:
        return await safe_edit_text(callback.message, "Hozircha faol konsert yo'q.", reply_markup=user_back_kb())
        
    text = f"🎤 <b>{concert['name']}</b>\n\n📝 {concert['description']}"
    # Remove previous message to send photo cleanly (can't easily edit text into photo message)
    await callback.message.delete()
    if concert['photo_file_id']:
        await callback.message.answer_photo(photo=concert['photo_file_id'], caption=text, parse_mode="HTML", reply_markup=user_back_kb())
    else:
        await callback.message.answer(text, parse_mode="HTML", reply_markup=user_back_kb())
    await callback.answer()

@user_router.callback_query(F.data == "buy_ticket")
async def buy_ticket(callback: CallbackQuery, bot: Bot):
    pool = bot.db_pool
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT DISTINCT row_num, price FROM seats ORDER BY row_num")
        
    if not rows:
        if callback.message.photo:
            await callback.message.delete()
            return await callback.message.answer("O'rinlar mavjud emas.", reply_markup=user_back_kb())
        else:
            return await safe_edit_text(callback.message, "O'rinlar mavjud emas.", reply_markup=user_back_kb())
        
    kb = user_rows_keyboard(rows)
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer("Bilet xarid qilish uchun qatorni tanlang:", reply_markup=kb)
    else:
        await safe_edit_text(callback.message, "Bilet xarid qilish uchun qatorni tanlang:", reply_markup=kb)
    await callback.answer()

@user_router.callback_query(F.data.startswith('user_row_'))
async def view_seats_user(callback: CallbackQuery, bot: Bot):
    row = int(callback.data.split('_')[2])
    pool = bot.db_pool
    async with pool.acquire() as conn:
        seats = await conn.fetch("SELECT * FROM seats WHERE row_num = $1 ORDER BY seat_num", row)
        
    if not seats:
        return await callback.answer("Joylar yo'q.", show_alert=True)
        
    price = seats[0]['price']
    kb = user_seats_keyboard(seats)
    text = (
        f"<b>📍 {row}-qatorni tanladingiz</b>\n"
        f"💰 <b>Narxi:</b> {price}$\n\n"
        f"<i>Status:</i> 🟢 - Bo'sh | 🔴 - Band\n"
        f"Bilet olish uchun bo'sh joyni tanlang:"
    )
    await safe_edit_text(callback.message, text, parse_mode="HTML", reply_markup=kb)

@user_router.callback_query(F.data.startswith('user_seat_'))
async def user_seat_click(callback: CallbackQuery):
    await callback.answer()
    
    admin_contact = "@MrBarsikBr" # You can dynamically load this if needed
    await callback.message.answer(f"Ushbu joyni bron qilish uchun admin bilan bog'laning: {admin_contact}", reply_markup=user_back_kb())

@user_router.callback_query(F.data == "sold")
async def seat_sold_click(callback: CallbackQuery):
    await callback.answer("Bu joy band qilingan!", show_alert=True)

@user_router.callback_query(F.data == "user_back_main")
async def user_back_main(callback: CallbackQuery):
    text = "<b>🎫 Konsert Chiptalari Botiga Xush Kelibsiz!</b>\n\nBu yerda konsert haqida bilishingiz va bilet sotib olishingiz mumkin."
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer(text, parse_mode="HTML", reply_markup=get_user_main_kb())
    else:
        await safe_edit_text(callback.message, text, parse_mode="HTML", reply_markup=get_user_main_kb())
    await callback.answer()

@user_router.callback_query(F.data == "user_back_rows")
async def user_back_rows(callback: CallbackQuery, bot: Bot):
    pool = bot.db_pool
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT DISTINCT row_num, price FROM seats ORDER BY row_num")
    kb = user_rows_keyboard(rows)
    await safe_edit_text(callback.message, "Bilet xarid qilish uchun qatorni tanlang:", reply_markup=kb)
    await callback.answer()

@user_router.callback_query(F.data == "contact_admin")
async def contact_admin(callback: CallbackQuery):
    if callback.message.photo:
        await callback.message.delete()
        await callback.message.answer("📞 Admin bilan bog'lanish: @MrBarsikBr", reply_markup=user_back_kb())
    else:
        await safe_edit_text(callback.message, "📞 Admin bilan bog'lanish: @MrBarsikBr", reply_markup=user_back_kb())
    await callback.answer()
