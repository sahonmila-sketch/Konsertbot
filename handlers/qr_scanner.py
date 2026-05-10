from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from states.admin_states import QRScanner
from utils.qr_utils import decode_ticket_qr
from utils.bot_utils import safe_edit_text
from keyboards.admin_kb import get_admin_main_kb, back_kb
from config import ADMINS
import io

qr_router = Router()

def is_admin(user_id: int):
    return user_id in ADMINS

@qr_router.callback_query(F.data == "qr_scanner")
async def start_scanner(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id): return
    await callback.message.answer("Konsert eshigi oldida foydalanuvchi QR'ini \n📱 suratga oling va yuboring:", reply_markup=back_kb())
    await state.set_state(QRScanner.waiting_for_photo)
    await callback.answer()

@qr_router.message(QRScanner.waiting_for_photo, F.photo)
async def process_qr_photo(message: Message, state: FSMContext, bot: Bot):
    photo_id = message.photo[-1].file_id
    
    msg = await message.answer("Skanerlanmoqda... ⏳")
    
    # Download photo
    file = await bot.get_file(photo_id)
    file_bytes = io.BytesIO()
    await bot.download_file(file.file_path, file_bytes)
    
    # Decode
    qr_data = decode_ticket_qr(file_bytes.getvalue())
    if not qr_data or not qr_data.startswith("TICKET_"):
        await safe_edit_text(msg, "❌ QR o'qilmadi yoki yaroqsiz format! Qayta urining.")
        return
        
    token = qr_data.split('_')[1]
    
    pool = bot.db_pool
    async with pool.acquire() as conn:
        async with conn.transaction():
            # FOR UPDATE guarantees lock
            bron = await conn.fetchrow("SELECT b.*, s.row_num, s.seat_num FROM bronlar b JOIN seats s ON b.seat_id = s.id WHERE b.qr_token = $1 FOR UPDATE", token)
            
            if not bron:
                await safe_edit_text(msg, "❌ SOXTA QR KOD!\n   Bazada topilmadi!")
                return
                
            if bron['status'] == 'kirgan':
                await safe_edit_text(msg, f"❌ BU BILET ALLAQACHON \n   KIRGAN! (ID: #{token})\n\nKirgan vaqti: {bron['kirish_vaqti'].strftime('%Y-%m-%d %H:%M:%S') if bron['kirish_vaqti'] else 'Noma''lum'}")
                return
            
            # Update to kirgan
            await conn.execute("UPDATE bronlar SET status = 'kirgan', kirish_vaqti = CURRENT_TIMESTAMP WHERE id = $1", bron['id'])
            
            await safe_edit_text(msg, f"✅ KIRISH RUXSAT ETILDI!\n👤 {bron['user_name']}\nQator: {bron['row_num']}  Joy: {bron['seat_num']}\nBron qilingan: {bron['created_at'].strftime('%Y-%m-%d %H:%M')}")
            
    # Keep state active for next scanning
    await message.answer("Navbatdagi QR ni yuborishingiz mumkin.", reply_markup=get_admin_main_kb())
