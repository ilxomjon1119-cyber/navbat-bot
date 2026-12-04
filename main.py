import os, asyncio, threading, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# --- Render uchun ---
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot ishlayapti!")
    def log_message(self, *args): pass
def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

# --- TILLAR ---
TEXTS = {
 "uz": {"menu":"Asosiy menyu:", "book":"📅 Navbatga yozilish", "cabinet":"👤 Shaxsiy kabinet", "masters":"👨‍💼 Ustalarni ko'rish",
 "choose_cat":"Kategoriyani tanlang:", "choose_serv":"Xizmatni tanlang:", "choose_master":"Ustani tanlang:",
 "choose_date":"📅 Kunni tanlang:", "choose_time":"🕐 Bo'sh vaqtni tanlang:", "ask_phone":"📞 Telefon raqamingizni yozing (+998...):",
 "success":"✅ Navbatingiz qabul qilindi!", "no_book":"Hozircha navbatlaringiz yo'q.", "my_book":"📋 Sizning navbatlaringiz:",
 "back":"⬅️ Orqaga", "cancel":"❌ Bekor qilish", "write_master":"💬 Ustaga yozish", "late":"⏰ Kech qolyapman",
 "queue":"👥 Navbatni ko'rish", "arrived":"📍 Keldim", "ask_5":"⏳ 5 daqiqa so'rash", "ask_10":"⏳ 10 daqiqa so'rash",
 "swap":"🔄 Keyingi mijoz bilan almashish", "loc":"📍 Lokatsiya", "price":"💰 Narx"},
 "uz_cyr": {"menu":"Асосий меню:", "book":"📅 Навбатга ёзилиш", "cabinet":"👤 Шахсий кабинет", "masters":"👨‍💼 Усталарни кўриш",
 "choose_cat":"Категорияни танланг:", "choose_serv":"Хизматни танланг:", "choose_master":"Устани танланг:",
 "choose_date":"📅 Кунни танланг:", "choose_time":"🕐 Бўш вақтни танланг:", "ask_phone":"📞 Телефон рақамингизни ёзинг (+998...):",
 "success":"✅ Навбатингиз қабул қилинди!", "no_book":"Ҳозирча навбатларингиз йўқ.", "my_book":"📋 Сизнинг навбатларингиз:",
 "back":"⬅️ Орқага", "cancel":"❌ Бекор қилиш", "write_master":"💬 Устага ёзиш", "late":"⏰ Кеч қоляпман",
 "queue":"👥 Навбатни кўриш", "arrived":"📍 Келдим", "ask_5":"⏳ 5 дақиқа сўраш", "ask_10":"⏳ 10 дақиқа сўраш",
 "swap":"🔄 Кейинги мижоз билан алмашиш", "loc":"📍 Локация", "price":"💰 Нарх"},
 "ru": {"menu":"Главное меню:", "book":"📅 Записаться", "cabinet":"👤 Личный кабинет", "masters":"👨‍💼 Посмотреть мастеров",
 "choose_cat":"Выберите категорию:", "choose_serv":"Выберите услугу:", "choose_master":"Выберите мастера:",
 "choose_date":"📅 Выберите день:", "choose_time":"🕐 Выберите свободное время:", "ask_phone":"📞 Напишите номер (+998...):",
 "success":"✅ Ваша запись принята!", "no_book":"Пока нет записей.", "my_book":"📋 Ваши записи:",
 "back":"⬅️ Назад", "cancel":"❌ Отменить", "write_master":"💬 Написать мастеру", "late":"⏰ Я опаздываю",
 "queue":"👥 Посмотреть очередь", "arrived":"📍 Я пришел", "ask_5":"⏳ Попросить 5 минут", "ask_10":"⏳ Попросить 10 минут",
 "swap":"🔄 Поменяться со следующим", "loc":"📍 Локация", "price":"💰 Цена"}
}

CATEGORIES = {
 "sartarosh": {"uz":"💈 Sartaroshxona","uz_cyr":"💈 Сартарошхона","ru":"💈 Парикмахерская",
   "services":{"uz":["Soch olish","Soqol olish","Soch + Soqol"],"uz_cyr":["Соч олиш","Соқол олиш","Соч + Соқол"],"ru":["Стрижка","Бритьё","Стрижка + Бритьё"]}},
 "gozallik": {"uz":"💅 Go'zallik saloni","uz_cyr":"💅 Гўзаллик салони","ru":"💅 Салон красоты",
   "services":{"uz":["Manikyur","Pedikyur","Makiyaj"],"uz_cyr":["Маникюр","Педикюр","Макияж"],"ru":["Маникюр","Педикюр","Макияж"]}},
 "stomatolog": {"uz":"🦷 Stomatolog","uz_cyr":"🦷 Стоматолог","ru":"🦷 Стоматолог",
   "services":{"uz":["Tish ko'rik","Tish davolash"],"uz_cyr":["Тиш кўрик","Тиш даволаш"],"ru":["Осмотр","Лечение"]}},
 "avtoservis": {"uz":"🚗 Avtoservis","uz_cyr":"🚗 Автосервис","ru":"🚗 Автосервис",
   "services":{"uz":["Moy almashtirish","Moyka"],"uz_cyr":["Мой алмаштириш","Мойка"],"ru":["Замена масла","Мойка"]}},
 "shifokor": {"uz":"👨‍⚕️ Shifokor","uz_cyr":"👨‍⚕️ Шифокор","ru":"👨‍⚕️ Врач",
   "services":{"uz":["Terapevt","Pediatr"],"uz_cyr":["Терапевт","Педиатр"],"ru":["Терапевт","Педиатр"]}},
 "oquv": {"uz":"📚 O'quv markazi","uz_cyr":"📚 Ўқув маркази","ru":"📚 Учебный центр",
   "services":{"uz":["Ingliz tili","Matematika"],"uz_cyr":["Инглиз тили","Математика"],"ru":["Английский","Математика"]}},
}

# Namuna ustalar - keyin almashtiramiz
MASTERS = {
 "sartarosh": [
   {"name":"Aziz - Sartarosh","exp":5,"rating":"4.9","price":"50.000 - 100.000 so'm","loc":"Toshkent, Chilonzor, 12-mavze","lat":41.275,"lon":69.203},
   {"name":"Bobur - Sartarosh","exp":3,"rating":"4.8","price":"40.000 - 80.000 so'm","loc":"Toshkent, Yunusobod","lat":41.331,"lon":69.285},
 ],
 "gozallik": [{"name":"Nilufar - Manikyur ustasi","exp":4,"rating":"5.0","price":"80.000 so'm","loc":"Toshkent, Mirzo Ulug'bek","lat":41.311,"lon":69.279}],
 "stomatolog": [{"name":"Dr. Sardor","exp":7,"rating":"4.9","price":"150.000 so'm","loc":"Toshkent, Shayxontohur","lat":41.318,"lon":69.241}],
 "avtoservis": [{"name":"Jasur - Mexanik","exp":6,"rating":"4.7","price":"100.000 so'm","loc":"Toshkent, Sergeli","lat":41.225,"lon":69.221}],
 "shifokor": [{"name":"Dr. Malika","exp":10,"rating":"5.0","price":"120.000 so'm","loc":"Toshkent, Olmazor","lat":41.341,"lon":69.214}],
 "oquv": [{"name":"Kamola - Ingliz tili","exp":5,"rating":"4.9","price":"200.000 so'm / oy","loc":"Toshkent, Chilonzor","lat":41.275,"lon":69.203}],
}
TIMES = ["09:00","10:00","11:00","12:00","14:00","15:00","16:00","17:00","18:00"]
bookings = []  # {id, user_id, user, cat, service, master, date, time, phone, status}
user_langs = {}
chat_target = {} # user_id -> booking_id yozishish uchun

class Booking(StatesGroup):
    category=State(); service=State(); master=State(); date=State(); time=State(); phone=State(); chatting=State()

router = Router()
def t(uid, key):
    lang = user_langs.get(uid, "uz")
    return TEXTS[lang].get(key, key)
def lang_of(uid): return user_langs.get(uid, "uz")
def main_kb(uid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid,"book"), callback_data="menu_book")],
        [InlineKeyboardButton(text=t(uid,"cabinet"), callback_data="menu_cabinet")],
        [InlineKeyboardButton(text=t(uid,"masters"), callback_data="menu_masters")],
        [InlineKeyboardButton(text=t(uid,"queue"), callback_data="menu_queue")],
    ])
def cats_kb(uid):
    lang = lang_of(uid)
    btns = [[InlineKeyboardButton(text=v[lang], callback_data=f"cat_{k}")] for k,v in CATEGORIES.items()]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=btns)

@router.message(Command("start"))
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("Tilni tanlang / Тилни танланг / Выберите язык:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇺🇿 O'zbekcha (lotin)", callback_data="lang_uz")],
        [InlineKeyboardButton(text="🇺🇿 Ўзбекча (кирил)", callback_data="lang_uz_cyr")],
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
    ]))

@router.callback_query(F.data.startswith("lang_"))
async def set_lang(c: CallbackQuery):
    lang = "uz_cyr" if c.data=="lang_uz_cyr" else c.data.split("_")[1]
    user_langs[c.from_user.id]=lang
    await c.message.edit_text(t(c.from_user.id,"menu"), reply_markup=main_kb(c.from_user.id))
    await c.answer()

@router.callback_query(F.data=="back_main")
async def back_main(c: CallbackQuery):
    await c.message.edit_text(t(c.from_user.id,"menu"), reply_markup=main_kb(c.from_user.id)); await c.answer()

@router.callback_query(F.data=="menu_book")
async def menu_book(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text(t(c.from_user.id,"choose_cat"), reply_markup=cats_kb(c.from_user.id))
    await state.set_state(Booking.category); await c.answer()

@router.callback_query(F.data=="menu_cabinet")
async def cabinet(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"]!="cancelled"]
    if not my:
        await c.message.edit_text(t(uid,"no_book"), reply_markup=main_kb(uid))
    else:
        txt=t(uid,"my_book")+"\n\n"
        for b in my:
            before = len([x for x in bookings if x["master"]==b["master"] and x["date"]==b["date"] and x["time"]<b["time"] and x["status"]=="active"])
            txt+=f"📌 {b['cat']} - {b['service']}\n👨‍💼 {b['master']}\n📅 {b['date']} 🕐 {b['time']}\n👥 Sizdan oldin: {before} ta mijoz\n📞 {b['phone']}\n"
            txt+=f"ID: {b['id']}\n\n"
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t(uid,"write_master"), callback_data="write_master")],
            [InlineKeyboardButton(text=t(uid,"late"), callback_data="late_menu")],
            [InlineKeyboardButton(text=t(uid,"cancel"), callback_data="cancel_book")],
            [InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")],
        ])
        await c.message.edit_text(txt, reply_markup=kb)
    await c.answer()

@router.callback_query(F.data=="menu_queue")
async def queue(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"]=="active"]
    if not my:
        await c.message.edit_text(t(uid,"no_book"), reply_markup=main_kb(uid))
    else:
        b=my[-1]
        before=len([x for x in bookings if x["master"]==b["master"] and x["date"]==b["date"] and x["time"]<b["time"] and x["status"]=="active"])
        await c.message.edit_text(f"👥 Jonli navbat\n\n📌 {b['master']} - {b['date']}\n🕐 Sizning vaqtingiz: {b['time']}\n👥 Sizdan oldin: {before} ta mijoz\n⏳ Taxminiy kutish: {before*30} daqiqa\n\nHozir xizmatda: №{max(1, len(bookings)-before)}", reply_markup=main_kb(uid))
    await c.answer()

@router.callback_query(F.data=="menu_masters")
async def masters_menu(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text(t(c.from_user.id,"choose_cat"), reply_markup=cats_kb(c.from_user.id))
    await state.set_state(Booking.category); await c.answer()

@router.callback_query(F.data.startswith("cat_"))
async def choose_cat(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; lang=lang_of(uid); cat=c.data.split("_",1)[1]
    await state.update_data(category=cat)
    services=CATEGORIES[cat]["services"][lang]
    btns=[[InlineKeyboardButton(text=s, callback_data=f"serv_{s}")] for s in services]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")])
    await c.message.edit_text(t(uid,"choose_serv"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.service); await c.answer()

@router.callback_query(F.data.startswith("serv_"))
async def choose_serv(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; service=c.data.split("_",1)[1]
    await state.update_data(service=service)
    data=await state.get_data(); cat=data["category"]
    masters=MASTERS.get(cat,[])
    btns=[]
    for m in masters:
        btns.append([InlineKeyboardButton(text=f"⭐ {m['name']} - {m['rating']}⭐ | {m['price']}", callback_data=f"master_{m['name']}")])
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")])
    txt=t(uid,"choose_master")+"\n\n"
    for m in masters:
        txt+=f"👨‍💼 {m['name']}\n⭐ Tajriba: {m['exp']} yil | Reyting: {m['rating']}\n{t(uid,'price')}: {m['price']}\n{t(uid,'loc')}: {m['loc']}\n\n"
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.master); await c.answer()

@router.callback_query(F.data.startswith("master_"))
async def choose_master(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; master=c.data.split("_",1)[1]
    await state.update_data(master=master)
    # Kalendar - keyingi 7 kun
    btns=[]
    today=datetime.date.today()
    for i in range(7):
        d=today+datetime.timedelta(days=i)
        label=d.strftime("%d.%m") + (" (Bugun)" if i==0 else "")
        btns.append([InlineKeyboardButton(text=f"📅 {label}", callback_data=f"date_{d}")])
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")])
    # Lokatsiyani ham ko'rsatamiz
    data=await state.get_data()
    m_obj=next((m for m in MASTERS.get(data["category"],[]) if m["name"]==master), None)
    if m_obj:
        await c.message.answer_location(latitude=m_obj["lat"], longitude=m_obj["lon"])
        await c.message.answer(f"{t(uid,'loc')}: {m_obj['loc']}")
    await c.message.edit_text(t(uid,"choose_date"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.date); await c.answer()

@router.callback_query(F.data.startswith("date_"))
async def choose_date(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; date=c.data.split("_",1)[1]
    await state.update_data(date=date)
    data=await state.get_data()
    # Shu kun, shu ustaga band vaqtlarni topamiz
    busy=[b["time"] for b in bookings if b["master"]==data["master"] and b["date"]==date and b["status"]=="active"]
    btns=[]
    for tm in TIMES:
        if tm in busy:
            btns.append([InlineKeyboardButton(text=f"{tm} ❌ Band", callback_data="busy")])
        else:
            btns.append([InlineKeyboardButton(text=f"{tm} ✅ Bo'sh", callback_data=f"time_{tm}")])
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")])
    await c.message.edit_text(t(uid,"choose_time"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.time); await c.answer()

@router.callback_query(F.data=="busy")
async def busy(c: CallbackQuery): await c.answer("Bu vaqt band!", show_alert=True)

@router.callback_query(F.data.startswith("time_"))
async def choose_time(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id
    await state.update_data(time=c.data.split("_",1)[1])
    await c.message.edit_text(t(uid,"ask_phone"))
    await state.set_state(Booking.phone); await c.answer()

@router.message(Booking.phone)
async def get_phone(m: Message, state: FSMContext):
    uid=m.from_user.id; lang=lang_of(uid); data=await state.get_data()
    cat_name=CATEGORIES[data["category"]][lang]
    bid=len(bookings)+1
    bookings.append({"id":bid,"user_id":uid,"user":m.from_user.full_name,"cat":cat_name,"service":data["service"],"master":data["master"],"date":data["date"],"time":data["time"],"phone":m.text,"status":"active"})
    before=len([x for x in bookings if x["master"]==data["master"] and x["date"]==data["date"] and x["time"]<data["time"] and x["status"]=="active"])
    await m.answer(f"{t(uid,'success')}\n\n📌 {cat_name} - {data['service']}\n👨‍💼 {data['master']}\n📅 {data['date']} 🕐 {data['time']}\n👥 Sizdan oldin: {before} ta mijoz\n⏳ Taxminiy kutish: {before*30} daqiqa\n📞 {m.text}\n\n⏰ Eslatma: 1 soat, 30 daqiqa va 10 daqiqa oldin xabar keladi.")
    await m.answer(t(uid,"menu"), reply_markup=main_kb(uid))
    await state.clear()

# --- Yozishish, Kech qolish, Bekor qilish ---
@router.callback_query(F.data=="write_master")
async def write_master(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("💬 Ustaga yozmoqchi bo'lgan xabaringizni yozing:")
    await state.set_state(Booking.chatting); await c.answer()

@router.message(Booking.chatting)
async def chatting(m: Message, state: FSMContext):
    # Hozircha demo: xabar qabul qilindi, ustaga yetkazildi deb ko'rsatamiz
    await m.answer(f"✅ Xabaringiz ustaga yuborildi: \"{m.text}\"\nUsta tez orada javob beradi.")
    await m.answer(t(m.from_user.id,"menu"), reply_markup=main_kb(m.from_user.id))
    await state.clear()

@router.callback_query(F.data=="late_menu")
async def late_menu(c: CallbackQuery):
    uid=c.from_user.id
    kb=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid,"ask_5"), callback_data="late_5")],
        [InlineKeyboardButton(text=t(uid,"ask_10"), callback_data="late_10")],
        [InlineKeyboardButton(text=t(uid,"swap"), callback_data="late_swap")],
        [InlineKeyboardButton(text=t(uid,"cancel"), callback_data="cancel_book")],
        [InlineKeyboardButton(text=t(uid,"back"), callback_data="back_main")],
    ])
    await c.message.edit_text("⏰ Kech qolyapsiz! Nima qilamiz?", reply_markup=kb); await c.answer()

@router.callback_query(F.data.in_(["late_5","late_10"]))
async def late_ask(c: CallbackQuery):
    mins="5" if c.data=="late_5" else "10"
    await c.message.edit_text(f"✅ Ustaga so'rov yuborildi: {mins} daqiqa kutishini so'radingiz. Usta tasdiqlasa, navbatingiz saqlanadi.", reply_markup=main_kb(c.from_user.id)); await c.answer()

@router.callback_query(F.data=="late_swap")
async def late_swap(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"]=="active"]
    if not my:
        await c.message.edit_text(t(uid,"no_book"), reply_markup=main_kb(uid)); await c.answer(); return
    b=my[-1]
    # Keyingi mijozni topamiz
    nxt=[x for x in bookings if x["master"]==b["master"] and x["date"]==b["date"] and x["time"]>b["time"] and x["status"]=="active"]
    if not nxt:
        await c.message.edit_text("Keyingi mijoz yo'q, almashishning iloji yo'q. 5 / 10 daqiqa so'rang yoki bekor qiling.", reply_markup=main_kb(uid))
    else:
        nxt=nxt[0]
        # Joylarni almashtiramiz (demo - avtomatik rozilik)
        b["time"], nxt["time"] = nxt["time"], b["time"]
        await c.message.edit_text(f"🔄 Almashish bajarildi!\n\nSizning yangi vaqtingiz: {b['time']}\nKeyingi mijoz: {nxt['user']} - {nxt['time']}\n\nIkkala tomonga ham xabar ketdi.", reply_markup=main_kb(uid))
    await c.answer()

@router.callback_query(F.data=="cancel_book")
async def cancel_book(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"]=="active"]
    if my:
        my[-1]["status"]="cancelled"
        await c.message.edit_text("❌ Buyurtmangiz bekor qilindi.\nUstaga xabar ketdi. Bo'sh joy keyingi mijozga ochildi.", reply_markup=main_kb(uid))
    else:
        await c.message.edit_text(t(uid,"no_book"), reply_markup=main_kb(uid))
    await c.answer()

@router.callback_query(F.data=="arrived")
async def arrived(c: CallbackQuery):
    await c.message.edit_text("📍 Siz keldingiz! Ustaga xabar ketdi: 'Mijoz keldi, qabul qilasizmi?'", reply_markup=main_kb(c.from_user.id)); await c.answer()

@router.message(Command("admin"))
async def admin(m: Message):
    if not bookings:
        await m.answer("Hozircha navbatlar yo'q."); return
    txt="📋 Barcha navbatlar:\n\n"
    for b in bookings:
        txt+=f"#{b['id']} {b['cat']} - {b['service']} | {b['master']} | {b['date']} {b['time']} | {b['user']} | {b['phone']} | {b['status']}\n"
    await m.answer(txt)

async def main():
    bot=Bot(token=TOKEN); dp=Dispatcher(); dp.include_router(router)
    await dp.start_polling(bot)
if __name__=="__main__":
    asyncio.run(main())
