from aiogram.fsm.state import StatesGroup, State

class AddConcert(StatesGroup):
    photo = State()
    name = State()
    description = State()

class AddSeats(StatesGroup):
    row_count = State()
    row_choose = State() # to choose a row to add seats to
    price = State()
    seat_count = State()

class SellTicket(StatesGroup):
    choose_row = State()
    choose_seat = State()
    enter_name = State()

class QRScanner(StatesGroup):
    waiting_for_photo = State()
