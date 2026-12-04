import os, asyncio, threading, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
    def log_message(self, *args): pass
def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

TEXTS = {
 "uz": {"welcome":"Assalomu alaykum! NAVBAT ga xush kelibsiz! 👋\n\nKim bo'lib kirdingiz?","client":"🙋 Men mijozman","partner":"🤝 Hamkorlik - Usta / Salonman","menu":"Asosiy menyu:","book":"📅 Navbatga yozilish","cabinet":"👤 Shaxsiy kabinet","queue":"👥 Navbatni ko'rish","choose_vil":"📍 Viloyatingizni tanlang:","choose_tum":"Shahar / Tumanni tanlang:","choose_cat":"Qaysi xizmatga yozilasiz?","choose_master":"Ustani tanlang:","choose_date":"📅 Kunni tanlang:","choose_time":"🕐 Bo'sh vaqtni tanlang:","ask_phone":"📞 Telefon raqamingizni yozing:","success":"✅ Qabul qilindi!","no_book":"Hozircha navbatlaringiz yo'q.","my_book":"📋 Sizning navbatlaringiz:","back":"⬅️ Orqaga","choose_prof":"🤝 Hamkorlikka xush kelibsiz!\n\nKasbingizni tanlang:","ask_name":"Ismingizni yozing:","ask_salon":"Salon / Ish joyingiz nomini yozing:","ask_vil_partner":"📍 Qaysi viloyatda ishlaysiz?","no_master":"😔 Bu tumanda hali ro'yxatdan o'tgan usta yo'q.","reg_ok":"✅ Tabriklaymiz! Ro'yxatdan o'tdingiz!"},
 "uz_cyr": {"welcome":"Ассалому алайкум! НАВБАТ га хуш келибсиз! 👋\n\nКим бўлиб кирдингиз?","client":"🙋 Мен мижозман","partner":"🤝 Ҳамкорлик - Уста / Салонман","menu":"Асосий меню:","book":"📅 Навбатга ёзилиш","cabinet":"👤 Шахсий кабинет","queue":"👥 Навбатни кўриш","choose_vil":"📍 Вилоятингизни танланг:","choose_tum":"Шаҳар / Туманни танланг:","choose_cat":"Қайси хизматга ёзиласиз?","choose_master":"Устани танланг:","choose_date":"📅 Кунни танланг:","choose_time":"🕐 Бўш вақтни танланг:","ask_phone":"📞 Телефон рақамингизни ёзинг:","success":"✅ Қабул қилинди!","no_book":"Ҳозирча навбатларингиз йўқ.","my_book":"📋 Сизнинг навбатларингиз:","back":"⬅️ Орқага","choose_prof":"🤝 Ҳамкорликка хуш келибсиз!\n\nКасбингизни танланг:","ask_name":"Исмингизни ёзинг:","ask_salon":"Салон / Иш жойингиз номини ёзинг:","ask_vil_partner":"📍 Қайси вилоятда ишлайсиз?","no_master":"😔 Бу туманда ҳали рўйхатдан ўтган уста йўқ.","reg_ok":"✅ Табриклаймиз! Рўйхатдан ўтдингиз!"},
 "ru": {"welcome":"Здравствуйте! Добро пожаловать в NAVBAT! 👋\n\nКто вы?","client":"🙋 Я клиент","partner":"🤝 Партнёрство - Мастер / Салон","menu":"Главное меню:","book":"📅 Записаться","cabinet":"👤 Личный кабинет","queue":"👥 Посмотреть очередь","choose_vil":"📍 Выберите область:","choose_tum":"Выберите город / район:","choose_cat":"На какую услугу записываетесь?","choose_master":"Выберите мастера:","choose_date":"📅 Выберите день:","choose_time":"🕐 Выберите свободное время:","ask_phone":"📞 Напишите номер телефона:","success":"✅ Запись принята!","no_book":"Пока нет записей.","my_book":"📋 Ваши записи:","back":"⬅️ Назад","choose_prof":"🤝 Добро пожаловать в партнёрство!\n\nВыберите профессию:","ask_name":"Напишите ваше имя:","ask_salon":"Напишите название салона:","ask_vil_partner":"📍 В какой области работаете?","no_master":"😔 В этом районе пока нет мастеров.","reg_ok":"✅ Поздравляем! Вы зарегистрированы!"},
}

# FAQAT 4 TA VILOYAT
VILOYAT_TUMAN = {
 "Toshkent": ["Bektemir","Chilonzor","Yunusobod","Olmazor","Mirzo Ulug'bek","Shayxontohur","Yakkasaroy","Sergeli","Yashnobod","Mirobod","Uchtepa","Angren","Bekobod","Chirchiq","Olmaliq","Yangiyo'l","Chinoz","Bo'ka","Parkent"],
 "Andijon": ["Andijon shahar","Asaka","Shahrixon","Xonobod","Qo'rg'ontepa","Baliqchi","Jalolquduq","Izboskan","Marhamat","Paxtaobod","Xo'jaobod","Bo'z","Ulug'nor","Oltinko'l"],
 "Farg'ona": ["Farg'ona shahar","Marg'ilon","Qo'qon","Quva","Rishton","Oltiariq","Bag'dod","Buvayda","Dang'ara","Furqat","Yozyovon","Uchko'prik","Toshloq","So'x","Beshariq"],
 "Namangan": ["Namangan shahar","Chust","Pop","Kosonsoy","To'raqo'rg'on","Uychi","Yangiqo'rg'on","Chortoq","Mingbuloq","Norin","Uchqo'rg'on"],
}
VILOYATLAR = list(VILOYAT_TUMAN.keys())
CATEGORIES = {"sartarosh": {"uz":"💈 Sartaroshxona","uz_cyr":"💈 Сартарошхона","ru":"💈 Парикмахерская"},"gozallik": {"uz":"💅 Go'zallik saloni","uz_cyr":"💅 Гўзаллик салони","ru":"💅 Салон красоты"},"stomatolog": {"uz":"🦷 Stomatolog","uz_cyr":"🦷 Стоматолог","ru":"🦷 Стоматолог"}}
TIMES = ["09:00","10:00","11:00","12:00","14:00","15:00","16:00","17:00","18:00"]
MASTERS = []
bookings = []
user_lang = {}
user_loc = {}

class S(StatesGroup):
    viloyat=State(); tuman=State(); category=State(); master=State(); date=State(); time=State(); phone=State()
class Reg(StatesGroup):
    profession=State(); name=State(); salon=State(); viloyat=State(); tuman=State(); phone=State()
router = Router()
def t(uid, key): return TEXTS[user_lang.get(uid,"uz")].get(key,key)
def lang_of(uid): return user_lang.get(uid,"uz")
def main_kb(uid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid,"book"), callback_data="go_viloyat")],
        [InlineKeyboardButton(text=t(uid,"cabinet"), callback_data="go_cabinet")],
        [InlineKeyboardButton(text=t(uid,"queue"), callback_data="go_queue")],
    ])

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
    user_lang[c.from_user.id]=lang
    await c.message.edit_text(t(c.from_user.id,"welcome"), reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(c.from_user.id,"client"), callback_data="role_client")],
        [InlineKeyboardButton(text=t(c.from_user.id,"partner"), callback_data="role_partner")],
    ]))
    await c.answer()
@router.callback_query(F.data=="role_client")
async def role_client(c: CallbackQuery):
    await c.message.edit_text(t(c.from_user.id,"menu"), reply_markup=main_kb(c.from_user.id)); await c.answer()
@router.callback_query(F.data=="go_back")
async def go_back(c: CallbackQuery, state: FSMContext):
    await state.clear()
    try: await c.message.edit_text(t(c.from_user.id,"menu"), reply_markup=main_kb(c.from_user.id))
    except: await c.message.answer(t(c.from_user.id,"menu"), reply_markup=main_kb(c.from_user.id))
    await c.answer()

@router.callback_query(F.data=="role_partner")
async def role_partner(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; lang=lang_of(uid)
    btns=[[InlineKeyboardButton(text=v[lang], callback_data=f"reg_{k}")] for k,v in CATEGORIES.items()]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="go_back")])
    await c.message.edit_text(t(uid,"choose_prof"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Reg.profession); await c.answer()
@router.callback_query(F.data.startswith("reg_"))
async def reg_prof(c: CallbackQuery, state: FSMContext):
    await state.update_data(profession=c.data.split("_",1)[1])
    await c.message.edit_text(t(c.from_user.id,"ask_name")); await state.set_state(Reg.name); await c.answer()
@router.message(Reg.name)
async def reg_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await m.answer(t(m.from_user.id,"ask_salon")); await state.set_state(Reg.salon)
@router.message(Reg.salon)
async def reg_salon(m: Message, state: FSMContext):
    await state.update_data(salon=m.text)
    btns=[[InlineKeyboardButton(text=f"📍 {v}", callback_data=f"regvil_{i}")] for i,v in enumerate(VILOYATLAR)]
    await m.answer(t(m.from_user.id,"ask_vil_partner"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Reg.viloyat)
@router.callback_query(F.data.startswith("regvil_"))
async def reg_vil(c: CallbackQuery, state: FSMContext):
    vil=VILOYATLAR[int(c.data.split("_")[1])]
    await state.update_data(viloyat=vil)
    btns=[[InlineKeyboardButton(text=t, callback_data=f"regtum_{i}")] for i,t in enumerate(VILOYAT_TUMAN[vil])]
    await c.message.edit_text(f"📍 {vil} - {t(c.from_user.id,'choose_tum')}", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Reg.tuman); await c.answer()
@router.callback_query(F.data.startswith("regtum_"))
async def reg_tum(c: CallbackQuery, state: FSMContext):
    data=await state.get_data()
    tuman=VILOYAT_TUMAN[data["viloyat"]][int(c.data.split("_")[1])]
    await state.update_data(tuman=tuman)
    await c.message.edit_text(t(c.from_user.id,"ask_phone")); await state.set_state(Reg.phone); await c.answer()
@router.message(Reg.phone)
async def reg_phone(m: Message, state: FSMContext):
    data=await state.get_data(); uid=m.from_user.id; lang=lang_of(uid)
    MASTERS.append({"user_id":uid,"name":data["name"],"salon":data["salon"],"profession":data["profession"],"viloyat":data["viloyat"],"tuman":data["tuman"],"phone":m.text})
    await m.answer(f"{t(uid,'reg_ok')}\n\n📌 {CATEGORIES[data['profession']][lang]}\n👨‍💼 {data['name']}\n🏢 {data['salon']}\n📍 {data['viloyat']} - {data['tuman']}\n📞 {m.text}")
    await m.answer(t(uid,"menu"), reply_markup=main_kb(uid)); await state.clear()

@router.callback_query(F.data=="go_viloyat")
async def go_viloyat(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id
    btns=[[InlineKeyboardButton(text=f"📍 {v}", callback_data=f"vil_{i}")] for i,v in enumerate(VILOYATLAR)]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="go_back")])
    await c.message.edit_text(t(uid,"choose_vil"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(S.viloyat); await c.answer()
@router.callback_query(F.data.startswith("vil_"))
async def choose_vil(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; vil=VILOYATLAR[int(c.data.split("_")[1])]
    await state.update_data(viloyat=vil)
    btns=[[InlineKeyboardButton(text=t, callback_data=f"tum_{i}")] for i,t in enumerate(VILOYAT_TUMAN[vil])]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="go_back")])
    await c.message.edit_text(f"📍 {vil}\n\n{t(uid,'choose_tum')}", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(S.tuman); await c.answer()
@router.callback_query(F.data.startswith("tum_"))
async def choose_tum(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; data=await state.get_data()
    tuman=VILOYAT_TUMAN[data["viloyat"]][int(c.data.split("_")[1])]
    user_loc[uid]=(data["viloyat"], tuman)
    await state.update_data(tuman=tuman)
    lang=lang_of(uid)
    btns=[[InlineKeyboardButton(text=v[lang], callback_data=f"cat_{k}")] for k,v in CATEGORIES.items()]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="go_back")])
    await c.message.edit_text(f"📍 {data['viloyat']} - {tuman}\n\n{t(uid,'choose_cat')}", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(S.category); await c.answer()
@router.callback_query(F.data.startswith("cat_"))
async def choose_cat(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; cat=c.data.split("_",1)[1]
    await state.update_data(category=cat)
    vil, tum = user_loc.get(uid, ("",""))
    masters=[m for m in MASTERS if m["profession"]==cat and m["viloyat"]==vil and m["tuman"]==tum]
    if not masters:
        await c.message.edit_text(t(uid,"no_master"), reply_markup=main_kb(uid)); await c.answer(); return
    btns=[[InlineKeyboardButton(text=f"👨‍💼 {m['name']} - {m['salon']}", callback_data=f"master_{m['user_id']}")] for m in masters]
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="go_back")])
    txt=t(uid,"choose_master")+"\n\n"
    for m in masters: txt+=f"👨‍💼 {m['name']}\n🏢 {m['salon']}\n📍 {m['viloyat']} - {m['tuman']} | 📞 {m['phone']}\n\n"
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(S.master); await c.answer()
@router.callback_query(F.data.startswith("master_"))
async def choose_master(c: CallbackQuery, state: FSMContext):
    await state.update_data(master_id=int(c.data.split("_",1)[1]))
    today=datetime.date.today()
    btns=[]
    for i in range(7):
        d=today+datetime.timedelta(days=i)
        btns.append([InlineKeyboardButton(text=f"📅 {d.strftime('%d.%m')}" + (" (Bugun)" if i==0 else ""), callback_data=f"date_{d}")])
    btns.append([InlineKeyboardButton(text=t(c.from_user.id,"back"), callback_data="go_back")])
    await c.message.edit_text(t(c.from_user.id,"choose_date"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(S.date); await c.answer()
@router.callback_query(F.data.startswith("date_"))
async def choose_date(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; await state.update_data(date=c.data.split("_",1)[1])
    data=await state.get_data()
    busy=[b["time"] for b in bookings if b["date"]==data["date"] and b.get("master_id")==data.get("master_id") and b["status"]=="active"]
    btns=[]
    for tm in TIMES:
        if tm in busy: btns.append([InlineKeyboardButton(text=f"{tm} ❌ Band", callback_data="busy")])
        else: btns.append([InlineKeyboardButton(text=f"{tm} ✅ Bo'sh", callback_data=f"time_{tm}")])
    btns.append([InlineKeyboardButton(text=t(uid,"back"), callback_data="go_back")])
    await c.message.edit_text(t(uid,"choose_time"), reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(S.time); await c.answer()
@router.callback_query(F.data=="busy")
async def busy(c: CallbackQuery): await c.answer("Bu vaqt band!", show_alert=True)
@router.callback_query(F.data.startswith("time_"))
async def choose_time(c: CallbackQuery, state: FSMContext):
    await state.update_data(time=c.data.split("_",1)[1])
    await c.message.edit_text(t(c.from_user.id,"ask_phone")); await state.set_state(S.phone); await c.answer()
@router.message(S.phone)
async def get_phone(m: Message, state: FSMContext):
    data=await state.get_data(); uid=m.from_user.id; lang=lang_of(uid)
    vil, tum = user_loc.get(uid, ("-","-"))
    master=next((x for x in MASTERS if x["user_id"]==data.get("master_id")), None)
    mname=f"{master['name']} - {master['salon']}" if master else "Usta"
    bookings.append({"user_id":uid,"user":m.from_user.full_name,"vil":vil,"tuman":tum,"cat":CATEGORIES.get(data.get("category",""),{}).get(lang,""),"master":mname,"master_id":data.get("master_id"),"date":data.get("date",""),"time":data.get("time",""),"phone":m.text,"status":"active"})
    await m.answer(f"{t(uid,'success')}\n\n📍 {vil} - {tum}\n📌 {CATEGORIES.get(data.get('category',''),{}).get(lang,'')}\n👨‍💼 {mname}\n📅 {data.get('date')} 🕐 {data.get('time')}\n📞 {m.text}")
    await m.answer(t(uid,"menu"), reply_markup=main_kb(uid)); await state.clear()
@router.callback_query(F.data=="go_cabinet")
async def cabinet(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"]=="active"]
    if not my:
        my2=[b for b in bookings if b.get("master_id")==uid and b["status"]=="active"]
        if my2:
            txt="👨‍💼 Sizga yozilgan mijozlar:\n\n"
            for b in my2: txt+=f"👤 {b['user']} - 📅 {b['date']} 🕐 {b['time']} - 📞 {b['phone']}\n"
            await c.message.edit_text(txt, reply_markup=main_kb(uid))
        else: await c.message.edit_text(t(uid,"no_book"), reply_markup=main_kb(uid))
    else:
        txt=t(uid,"my_book")+"\n\n"
        for b in my:
            before=len([x for x in bookings if x["date"]==b["date"] and x["time"]<b["time"] and x["status"]=="active"])
            txt+=f"📍 {b['vil']} - {b['tuman']} - {b['cat']}\n👨‍💼 {b['master']}\n📅 {b['date']} 🕐 {b['time']}\n👥 Sizdan oldin: {before} ta mijoz\n\n"
        await c.message.edit_text(txt, reply_markup=main_kb(uid))
    await c.answer()
@router.callback_query(F.data=="go_queue")
async def queue(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"]=="active"]
    if not my: await c.message.edit_text(t(uid,"no_book"), reply_markup=main_kb(uid))
    else:
        b=my[-1]
        before=len([x for x in bookings if x["date"]==b["date"] and x["time"]<b["time"] and x["status"]=="active"])
        await c.message.edit_text(f"👥 Jonli navbat\n\n📅 {b['date']} 🕐 {b['time']}\n👥 Sizdan oldin: {before} ta mijoz\n⏳ Taxminiy kutish: {before*30} daqiqa", reply_markup=main_kb(uid))
    await c.answer()
@router.message(Command("cancel"))
async def cancel(m: Message):
    my=[b for b in bookings if b["user_id"]==m.from_user.id and b["status"]=="active"]
    if my: my[-1]["status"]="cancelled"; await m.answer("❌ Bekor qilindi.")
    else: await m.answer("Bekor qiladigan navbat yo'q.")
async def main():
    bot=Bot(token=TOKEN); dp=Dispatcher(); dp.include_router(router); await dp.start_polling(bot)
if __name__=="__main__": asyncio.run(main())
