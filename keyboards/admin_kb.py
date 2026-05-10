from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_admin_main_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="ℹ️ Konsert Haqida", callback_data="add_concert")
    builder.button(text="⚙️ Joylarni Sozlash", callback_data="add_seats")
    builder.button(text="🎫 Bilet Sotish", callback_data="sell_ticket")
    builder.button(text="🔍 QR Tekshirish", callback_data="qr_scanner")
    builder.button(text="📈 Statistika", callback_data="stats")
    builder.button(text="🗑 Bazani Tozalash", callback_data="clear_db")
    builder.adjust(2, 2, 2)
    return builder.as_markup()

def cancel_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data="cancel")
    return builder.as_markup()

def back_kb(callback_data="back_main"):
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data=callback_data)
    return builder.as_markup()

def rows_keyboard(rows: list):
    """
    rows: list of dicts with structure {'row': int, 'configured': bool}
    """
    builder = InlineKeyboardBuilder()
    for r in rows:
        row_num = r['row']
        icon = "🟢" if r.get('configured', False) else "🔴"
        builder.button(text=f"{row_num}-qator {icon}", callback_data=f"row_{row_num}")
    builder.button(text="🔙 Qaytish", callback_data="back_main")
    builder.adjust(3) # 3 buttons per row
    return builder.as_markup()

def seats_keyboard(seats: list):
    """
    seats: list of dicts/records with keys: id, row_num, seat_num, price, status
    """
    builder = InlineKeyboardBuilder()
    for s in seats:
        # Green circle for empty, red for bron
        icon = "🟢" if s['status'] == "bo'sh" else "🔴"
        builder.button(text=f"{icon} J: {s['seat_num']}", callback_data=f"seat_{s['id']}")
    builder.button(text="🔙 Qaytish", callback_data="back_rows")
    builder.adjust(4) # 4 seats per row
    return builder.as_markup()

def confirm_clear_db_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Ha, hammasini o'chir!", callback_data="confirm_clear_db")
    builder.button(text="❌ Yo'q, bekor qilish", callback_data="cancel")
    builder.adjust(1)
    return builder.as_markup()
