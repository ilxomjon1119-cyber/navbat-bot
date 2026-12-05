from aiogram.fsm.state import State, StatesGroup

class Booking(StatesGroup):
    category = State(); date = State(); time = State()

class ClientReg(StatesGroup):
    name = State(); phone = State(); location = State()

class FindMaster(StatesGroup):
    code = State()

class PartnerReg(StatesGroup):
    name = State(); phone = State(); category = State()
    location = State(); work_start = State(); work_end = State()
    price = State(); shop_photo = State(); work_photos = State()
class PartnerSettings(StatesGroup):
    lunch_start = State(); lunch_end = State()
    new_time_start = State(); new_time_end = State()
    new_price = State()
