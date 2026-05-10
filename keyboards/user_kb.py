from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_user_main_kb():
    builder = InlineKeyboardBuilder()
    builder.button(text="🎭 Konsert Haqida", callback_data="view_concert")
    builder.button(text="🎟 Bilet Sotib Olish", callback_data="buy_ticket")
    builder.button(text="👨‍💻 Admin Bilan Aloqa", callback_data="contact_admin")
    builder.adjust(2, 1)
    return builder.as_markup()

def user_rows_keyboard(rows: list):
    builder = InlineKeyboardBuilder()
    for r in rows:
        builder.button(text=f"{r.get('row_num')}-qator ({r.get('price')}$)", callback_data=f"user_row_{r.get('row_num')}")
    builder.button(text="🔙 Qaytish", callback_data="user_back_main")
    builder.adjust(2)
    return builder.as_markup()

def user_seats_keyboard(seats: list):
    builder = InlineKeyboardBuilder()
    for s in seats:
        # only show green for bo'sh, others are disabled or red
        if s['status'] == "bo'sh":
            builder.button(text=f"🟢 {s['seat_num']}", callback_data=f"user_seat_{s['id']}")
        else:
            builder.button(text=f"🔴 {s['seat_num']}", callback_data="sold")
    builder.button(text="🔙 Qaytish", callback_data="user_back_rows")
    builder.adjust(4)
    return builder.as_markup()
def user_back_kb(callback_data="user_back_main"):
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 Orqaga", callback_data=callback_data)
    return builder.as_markup()
