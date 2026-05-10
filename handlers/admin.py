from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, BufferedInputFile
from aiogram.fsm.context import FSMContext
from states.admin_states import AddConcert, AddSeats, SellTicket
from keyboards.admin_kb import get_admin_main_kb, cancel_kb, rows_keyboard, seats_keyboard, back_kb, confirm_clear_db_kb
from utils.bot_utils import safe_edit_text
from config import ADMINS
from utils.qr_utils import generate_ticket_qr
import uuid
from datetime import datetime

admin_router = Router()

def is_admin(user_id: int):
    return user_id in ADMINS

@admin_router.callback_query(F.data == "cancel")
async def cancel_handler(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await state.clear()
    await safe_edit_text(callback.message, "Barcha amallar bekor qilindi.", reply_markup=get_admin_main_kb())
    await callback.answer()

# 4.1 Bilet Haqida Kiritish (Add Concert)
@admin_router.callback_query(F.data == "add_concert")
async def add_concert_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await safe_edit_text(callback.message, "📸 Konsert rasmini yuboring:", reply_markup=cancel_kb())
    await state.set_state(AddConcert.photo)
    await callback.answer()

@admin_router.message(AddConcert.photo, F.photo)
async def add_concert_photo(message: Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    await state.update_data(photo=photo_id)
    await message.answer("✅ Rasm saqlandi! 🎤 Nom kiriting:", reply_markup=cancel_kb())
    await state.set_state(AddConcert.name)

@admin_router.message(AddConcert.name, F.text)
async def add_concert_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer(f"🎼 '{message.text}'! 📝 Tavsif (ixtiyoriy):", reply_markup=cancel_kb())
    await state.set_state(AddConcert.description)

@admin_router.message(AddConcert.description, F.text)
async def add_concert_description(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    # Save to db
    pool = bot.db_pool
    async with pool.acquire() as conn:
        # In this simple flow we disable previous concerts and make this active
        await conn.execute("UPDATE concerts SET is_active = FALSE")
        await conn.execute(
            "INSERT INTO concerts(name, description, photo_file_id) VALUES($1, $2, $3)",
            data['name'], message.text, data['photo']
        )
    await state.clear()
    await message.answer("✅ Barcha ma'lumotlar saqlandi!", reply_markup=get_admin_main_kb())

# 4.2 Bilet Kiritish (Add Seats)
@admin_router.callback_query(F.data == "add_seats")
async def add_seats_start(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await safe_edit_text(callback.message, "Necha qator bo'lsin? (Masalan: 30)", reply_markup=cancel_kb())
    await state.set_state(AddSeats.row_count)
    await callback.answer()

@admin_router.message(AddSeats.row_count, F.text)
async def add_seats_row_count(message: Message, state: FSMContext, bot: Bot):
    if not message.text.isdigit():
        return await message.answer("Faqat raqam kiriting.")
    rows = int(message.text)
    await state.update_data(row_count=rows)
    
    pool = bot.db_pool
    async with pool.acquire() as conn:
        configured_rows = await conn.fetch("SELECT DISTINCT row_num FROM seats")
        conf_set = {r['row_num'] for r in configured_rows}
        
    rows_data = [{'row': r, 'configured': r in conf_set} for r in range(1, rows + 1)]
    kb = rows_keyboard(rows_data)
    await message.answer("Qatorni tanlang:", reply_markup=kb)
    await state.set_state(AddSeats.row_choose)

@admin_router.callback_query(AddSeats.row_choose, F.data.startswith('row_'))
async def choose_row_to_configure(callback: CallbackQuery, state: FSMContext):
    row = int(callback.data.split('_')[1])
    await state.update_data(current_row=row)
    await callback.message.answer(f"{row}-qator narxi qancha? (Masalan: 50$)")
    await callback.answer()
    await state.set_state(AddSeats.price)

@admin_router.message(AddSeats.price, F.text)
async def set_row_price(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Faqat raqam kiriting.")
    await state.update_data(price=int(message.text))
    data = await state.get_data()
    await message.answer(f"{data['current_row']}-qatorda necha joy? (Masalan: 40)", reply_markup=cancel_kb())
    await state.set_state(AddSeats.seat_count)

@admin_router.message(AddSeats.seat_count, F.text)
async def set_seat_count(message: Message, state: FSMContext, bot: Bot):
    if not message.text.isdigit():
        return await message.answer("Faqat raqam kiriting.")
    
    seat_count = int(message.text)
    data = await state.get_data()
    row = data['current_row']
    price = data['price']
    
    pool = bot.db_pool
    async with pool.acquire() as conn:
        # INSERT seats
        for i in range(1, seat_count + 1):
            try:
                await conn.execute(
                    "INSERT INTO seats(row_num, seat_num, price) VALUES($1, $2, $3) ON CONFLICT (row_num, seat_num) DO UPDATE SET price = $3",
                    row, i, price
                )
            except Exception as e:
                print(f"Error inserting seat {row}-{i}: {e}")
                pass
                
    await message.answer(f"Natija: {row}-qator * {seat_count} joylari yaratildi!")
    # Show rows again
    pool = bot.db_pool
    async with pool.acquire() as conn:
        configured_rows = await conn.fetch("SELECT DISTINCT row_num FROM seats")
        conf_set = {r['row_num'] for r in configured_rows}
        
    rows_data = [{'row': r, 'configured': r in conf_set} for r in range(1, data['row_count'] + 1)]
    kb = rows_keyboard(rows_data)
    await message.answer("Boshqa qatorni sozlash uchun tanlang:", reply_markup=kb)
    await state.set_state(AddSeats.row_choose)

# 4.3 Bilet Sotish
@admin_router.callback_query(F.data == "sell_ticket")
async def sell_ticket_start(callback: CallbackQuery, state: FSMContext, bot: Bot):
    if not is_admin(callback.from_user.id): return
    pool = bot.db_pool
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT DISTINCT row_num FROM seats ORDER BY row_num")
    if not rows:
        return await safe_edit_text(callback.message, "Bazada o'rinlar topilmadi.", reply_markup=get_admin_main_kb())
    
    kb = rows_keyboard([{'row': r['row_num'], 'configured': True} for r in rows])
    await safe_edit_text(callback.message, "Qaysi qatordan bilet sotasiz?", reply_markup=kb)
    await state.set_state(SellTicket.choose_row)
    await callback.answer()

@admin_router.callback_query(SellTicket.choose_row, F.data.startswith('row_'))
async def sell_ticket_row(callback: CallbackQuery, state: FSMContext, bot: Bot):
    row = int(callback.data.split('_')[1])
    await state.update_data(sell_row=row)
    
    pool = bot.db_pool
    async with pool.acquire() as conn:
        seats = await conn.fetch("SELECT * FROM seats WHERE row_num = $1 ORDER BY seat_num", row)
    
    if not seats:
        return await callback.answer("Bu qatorda joy yo'q.", show_alert=True)
    
    empty_seats = len([s for s in seats if s['status'] == "bo'sh"])
    price = seats[0]['price'] # Assumes all same row have same price
    
    kb = seats_keyboard(seats)
    await safe_edit_text(callback.message, f"{row}-qator narxi: {price}$ | Bo'sh joylar ({empty_seats} ta):", reply_markup=kb)
    await state.set_state(SellTicket.choose_seat)

@admin_router.callback_query(SellTicket.choose_seat, F.data.startswith('seat_'))
async def sell_ticket_seat(callback: CallbackQuery, state: FSMContext, bot: Bot):
    seat_id = int(callback.data.split('_')[1])
    pool = bot.db_pool
    async with pool.acquire() as conn:
        seat = await conn.fetchrow("SELECT * FROM seats WHERE id = $1", seat_id)
        if seat['status'] != "bo'sh":
            return await callback.answer("Bu joy band qilingan!", show_alert=True)
        # lock it temporarily or just mark bron in next step
    
    await state.update_data(sell_seat_id=seat_id, sell_seat_num=seat['seat_num'], price=seat['price'])
    await callback.message.delete()
    await callback.message.answer("Ism-familiya kiriting (Foydalaniwshi uchun):", reply_markup=cancel_kb())
    await state.set_state(SellTicket.enter_name)

@admin_router.message(SellTicket.enter_name, F.text)
async def sell_ticket_name(message: Message, state: FSMContext, bot: Bot):
    name = message.text
    data = await state.get_data()
    seat_id = data['sell_seat_id']
    row = data['sell_row']
    seat_num = data['sell_seat_num']
    
    ticket_id = str(uuid.uuid4())[:8].upper()
    
    pool = bot.db_pool
    async with pool.acquire() as conn:
        active_concert = await conn.fetchrow("SELECT * FROM concerts WHERE is_active = TRUE ORDER BY id DESC LIMIT 1")
        concert_name = active_concert['name'] if active_concert else "Konsert"
        
        async with conn.transaction():
            # Update seat
            await conn.execute("UPDATE seats SET status = 'bron' WHERE id = $1", seat_id)
            # Insert bron
            try:
                await conn.execute(
                    "INSERT INTO bronlar(qr_token, user_name, seat_id, admin_id) VALUES($1, $2, $3, $4)",
                    ticket_id, name, seat_id, message.from_user.id
                )
            except Exception as e:
                # Dupe token very unlikely but still
                print(e)
                return await message.answer("Xatolik. Qayta urinib ko'ring.")
    
    # Generate QR image
    from datetime import datetime
    time_now = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    bio = generate_ticket_qr(ticket_id, concert_name, row, seat_num, name, time_now)
    photo = BufferedInputFile(bio.read(), filename="ticket.png")
    
    await message.answer_photo(
        photo=photo, 
        caption=(
            f"<b>✅ BILET MUVAFFAQIYATLI YARATILDI!</b>\n\n"
            f"👤 <b>Foydalanuvchi:</b> {name.upper()}\n"
            f"📍 <b>Joy:</b> {row}-qator, {seat_num}-joy\n"
            f"🔑 <b>ID:</b> <code>{ticket_id}</code>\n\n"
            f"<i>Ushbu chiptani foydalanuvchiga yuborishingiz mumkin.</i>"
        ),
        parse_mode="HTML",
        reply_markup=get_admin_main_kb()
    )
    await state.clear()

# Back from seats to rows
@admin_router.callback_query(F.data == "back_rows")
async def back_to_rows(callback: CallbackQuery, state: FSMContext, bot: Bot):
    pool = bot.db_pool
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT DISTINCT row_num FROM seats ORDER BY row_num")
    kb = rows_keyboard([{'row': r['row_num'], 'configured': True} for r in rows])
    await safe_edit_text(callback.message, "Qaysi qatordan bilet sotasiz?", reply_markup=kb)
    await state.set_state(SellTicket.choose_row)

@admin_router.callback_query(F.data == "back_main")
async def back_to_main_from_inline(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.message.answer("Asosiy menyu", reply_markup=get_admin_main_kb())

# 4.5 Statistika
@admin_router.callback_query(F.data == "stats")
async def get_statistics(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id): return
    pool = bot.db_pool
    async with pool.acquire() as conn:
        total_seats = await conn.fetchval("SELECT COUNT(*) FROM seats")
        booked_seats = await conn.fetchval("SELECT COUNT(*) FROM seats WHERE status != 'bo''sh'")
        
        entered_users = await conn.fetchval("SELECT COUNT(*) FROM bronlar WHERE status = 'kirgan'")
        
        row_stats = await conn.fetch("SELECT row_num, COUNT(id) as total, SUM(CASE WHEN status != 'bo''sh' THEN 1 ELSE 0 END) as booked FROM seats GROUP BY row_num ORDER BY row_num")
        
    if total_seats == 0:
        return await safe_edit_text(callback.message, "Hali joylar bazada yo'q.", reply_markup=get_admin_main_kb())
        
    percent = (booked_seats / total_seats) * 100
    
    text = f"📊 KONSERT TO'LIQLIGI: {int(percent)}% ({booked_seats}/{total_seats} joy)\n\n"
    for r in row_stats:
        rp = 0 if r['total'] == 0 else (r['booked'] / r['total']) * 100
        empty = r['total'] - r['booked']
        text += f"│ {r['row_num']}-qator │ Bo'sh: {empty} │ Bron: {r['booked']} │ {int(rp)}%\n"
        
    text += f"\nBugun kirgan: {entered_users} ta | Qolgan (kirmagan bron): {booked_seats - entered_users} ta"
    
    await safe_edit_text(callback.message, text, reply_markup=back_kb())
    await callback.answer()

# 4.6 Bazani Tozalash
@admin_router.callback_query(F.data == "clear_db")
async def clear_db_start(callback: CallbackQuery):
    if not is_admin(callback.from_user.id): return
    await safe_edit_text(
        callback.message, 
        "⚠️ <b>DIQQAT! Bazani butunlay tozalashmoqchimisiz?</b>\n\n"
        "Bu amal barcha konsertlar, joylar va bronlarni o'chirib tashlaydi va ortga qaytarib bo'lmaydi!",
        parse_mode="HTML",
        reply_markup=confirm_clear_db_kb()
    )
    await callback.answer()

@admin_router.callback_query(F.data == "confirm_clear_db")
async def clear_db_confirm(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id): return
    pool = bot.db_pool
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("TRUNCATE TABLE bronlar, seats, concerts RESTART IDENTITY CASCADE")
            
    await safe_edit_text(
        callback.message, 
        "✅ <b>Baza muvaffaqiyatli tozalandi!</b>\n\nSiz yangidan konsert va joylarni qo'shishingiz mumkin.",
        parse_mode="HTML",
        reply_markup=get_admin_main_kb()
    )
    await callback.answer()
