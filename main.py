import os, asyncio, threading, datetime, math
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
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

# --- Ma'lumotlar ---
clients = {}
PARTNERS = []
bookings = []
user_langs = {}
sent_reminders = {}
HAFTA_KUNLARI = {0:"Dushanba",1:"Seshanba",2:"Chorshanba",3:"Payshanba",4:"Juma",5:"Shanba",6:"Yakshanba"}

CATEGORIES = {
    "sartarosh": "💈 Sartaroshxona",
    "gozallik": "💅 Go'zallik saloni",
    "stomatolog": "🦷 Stomatolog",
    "avtoservis": "🚗 Avtoservis",
    "shifokor": "👨‍⚕️ Shifokor",
    "oquv": "📚 O'quv markazi",
}

def lang_of(uid): return user_langs.get(uid, "uz")
def main_kb(uid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Mijozlar uchun", callback_data="menu_client")],
        [InlineKeyboardButton(text="🤝 Hamkorlik uchun", callback_data="menu_partner")],
    ])
def partner_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Mening navbatlarim", callback_data="p_my_books")],
        [InlineKeyboardButton(text="🕐 Ish vaqtini o'zgartirish", callback_data="p_change_time")],
        [InlineKeyboardButton(text="💰 Narxni o'zgartirish", callback_data="p_change_price")],
        [InlineKeyboardButton(text="📷 Mening rasmlarim", callback_data="p_my_photos")],
        [InlineKeyboardButton(text="🛌 Dam olish kuni", callback_data="p_dayoff")],
        [InlineKeyboardButton(text="🍽️ Tushlik vaqti", callback_data="p_lunch")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
    ])
def masofa_km(lat1, lon1, lat2, lon2):
    R=6371
    dlat=math.radians(lat2-lat1); dlon=math.radians(lon2-lon1)
    a=math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return 2*R*math.asin(math.sqrt(a))
def yaqin_hamkorlar(lat, lon, radius_km=20):
    nat=[]
    for p in PARTNERS:
        km=masofa_km(lat, lon, p["lat"], p["lon"])
        if km<=radius_km:
            p2=p.copy(); p2["km"]=round(km,1); nat.append(p2)
    nat.sort(key=lambda x: x["km"])
    return nat
def vaqtlar_royxati(start, end, slot=45):
    nat=[]
    h1,m1=map(int,start.split(":"))
    h2,m2=map(int,end.split(":"))
    cur=h1*60+m1; oxiri=h2*60+m2
    while cur+slot<=oxiri+1:
        if cur>oxiri: break
        nat.append(f"{cur//60:02d}:{cur%60:02d}")
        cur+=slot
    return nat
def eslatma_tugmalari(bid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📍 Keldim", callback_data=f"arrived_{bid}")],
        [InlineKeyboardButton(text="⏰ Kech qolyapman", callback_data=f"late_{bid}")],
        [InlineKeyboardButton(text="❌ Buyurtmani bekor qilish", callback_data=f"cancel_{bid}")],
    ])

class Booking(StatesGroup):
    category=State(); date=State(); time=State()
class ClientReg(StatesGroup):
    name=State(); phone=State(); location=State()
class FindMaster(StatesGroup):
    code=State()
class PartnerReg(StatesGroup):
    name=State(); phone=State(); category=State(); location=State(); work_start=State(); work_end=State(); price=State(); shop_photo=State(); work_photos=State()
class PartnerSettings(StatesGroup):
    lunch_start=State(); lunch_end=State()

router=Router()

# ========== START + TIL ==========
@router.message(Command("start"))
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("👋 Assalomu alaykum!\nNavbat botiga xush kelibsiz! 🎉\n\nTilni tanlang / Тилни танланг / Выберите язык:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇺🇿 O'zbekcha (lotin)", callback_data="lang_uz")],
        [InlineKeyboardButton(text="🇺🇿 Ўзбекча (кирил)", callback_data="lang_uz_cyr")],
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru")],
    ]))
@router.callback_query(F.data.startswith("lang_"))
async def set_lang(c: CallbackQuery):
    lang="uz_cyr" if c.data=="lang_uz_cyr" else c.data.split("_")[1]
    user_langs[c.from_user.id]=lang
    hello={"uz":"✅ Til tanlandi!\n\n👋 Xush kelibsiz! Kim sifatida kirasiz?","uz_cyr":"✅ Тил танланди!\n\n👋 Хуш келибсиз! Ким сифатида кирасиз?","ru":"✅ Язык выбран!\n\n👋 Добро пожаловать! Как вы заходите?"}[lang]
    await c.message.edit_text(hello, reply_markup=main_kb(c.from_user.id)); await c.answer()
@router.callback_query(F.data=="back_main")
async def back_main(c: CallbackQuery):
    await c.message.edit_text("👋 Xush kelibsiz! Kim sifatida kirasiz?", reply_markup=main_kb(c.from_user.id)); await c.answer()
@router.callback_query(F.data=="ignore")
async def ignore_button(c: CallbackQuery):
    await c.answer("⬜ Bu vaqt band", show_alert=False)
@router.callback_query(F.data=="busy")
async def busy_button(c: CallbackQuery):
    await c.answer("❌ Bu vaqt band!", show_alert=True)
    # ========== MIJOZ RO'YXATI ==========
@router.callback_query(F.data=="menu_client")
async def menu_client(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id
    if uid in clients:
        await c.message.edit_text("👤 Xush kelibsiz!\n\nKerakli bo'limni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📅 Navbatga yozilish", callback_data="menu_book")],
            [InlineKeyboardButton(text="👤 Shaxsiy kabinet", callback_data="menu_cabinet")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
        ])); await c.answer(); return
    await c.message.edit_text("👤 Mijoz sifatida ro'yxatdan o'tish\n\n1/3 - qadam\n\nIsm familiyangizni yozing:\nMasalan: Jasur Karimov")
    await state.set_state(ClientReg.name); await c.answer()
@router.message(ClientReg.name)
async def reg_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await m.answer("2/3 - qadam\n\n📞 Telefon raqamingizni yuboring:", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📞 Kontaktni yuborish", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(ClientReg.phone)
@router.message(ClientReg.phone)
async def reg_phone(m: Message, state: FSMContext):
    phone=m.contact.phone_number if m.contact else m.text
    await state.update_data(phone=phone)
    await m.answer("3/3 - qadam\n\n📍 Lokatsiyangizni yuboring:\nShu orqali sizga eng yaqin ustalarni topib beraman.", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(ClientReg.location)
@router.message(ClientReg.location)
async def reg_location(m: Message, state: FSMContext):
    uid=m.from_user.id; data=await state.get_data()
    yaqinlar=yaqin_hamkorlar(m.location.latitude, m.location.longitude)
    clients[uid]={"name":data["name"],"phone":data["phone"],"lat":m.location.latitude,"lon":m.location.longitude,"region":yaqinlar[0]["region"] if yaqinlar else "Noma'lum"}
    if not yaqinlar:
        await m.answer("😔 Afsus, sizning hududingizda hali hamkorlar yo'q.\nYangi hamkor qo'shilishi bilan xabar beramiz.", reply_markup=ReplyKeyboardRemove()); await state.clear(); return
    txt=f"✅ Ro'yxatdan o'tdingiz!\n\n👤 {data['name']}\n📍 Hudud: {clients[uid]['region']}\n\n📍 Yaqin hamkorlar ({len(yaqinlar)} ta):\n\n"
    for p in yaqinlar: txt+=f"👨‍💼 {p['name']} (№{p['code']})\n📍 {p['region']} - {p['km']} km\n💰 {p['price']}\n\n"
    await m.answer(txt, reply_markup=ReplyKeyboardRemove())
    await m.answer("Kerakli bo'limni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Navbatga yozilish", callback_data="menu_book")],
        [InlineKeyboardButton(text="👤 Shaxsiy kabinet", callback_data="menu_cabinet")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
    ])); await state.clear()

# Shaxsiy kabinet
@router.callback_query(F.data=="menu_cabinet")
async def cabinet(c: CallbackQuery):
    uid=c.from_user.id
    my=[b for b in bookings if b["user_id"]==uid and b["status"] not in ("cancelled","rejected")]
    if not my:
        await c.message.edit_text("Hozircha navbatlaringiz yo'q.", reply_markup=main_kb(uid)); await c.answer(); return
    txt="📋 Sizning navbatlaringiz:\n\n"
    for b in my:
        usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None)
        txt+=f"📌 {usta['name'] if usta else b['master_code']} (№{b['master_code']})\n📅 {b['date']} 🕐 {b['time']} - 45 daqiqa\nHolat: {b['status']}\n\n"
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Yangi navbat", callback_data="menu_book")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
    ])); await c.answer()

# ========== KASB -> RO'YXAT / RAQAM ==========
@router.callback_query(F.data=="menu_book")
async def menu_book(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; client=clients.get(uid)
    if not client:
        await c.message.edit_text("Avval ro'yxatdan o'ting. 'Mijozlar uchun' ni bosing."); await c.answer(); return
    yaqinlar=yaqin_hamkorlar(client["lat"], client["lon"])
    bor=[]
    for p in yaqinlar:
        if p["cat"] not in bor: bor.append(p["cat"])
    if not bor:
        await c.message.edit_text("😔 Sizning hududingizda hali hamkorlar yo'q."); await c.answer(); return
    btns=[]
    for cat in bor:
        soni=len([p for p in yaqinlar if p["cat"]==cat])
        btns.append([InlineKeyboardButton(text=f"{CATEGORIES[cat]} ({soni} ta)", callback_data=f"cat_{cat}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")])
    await c.message.edit_text(f"📍 Hudud: {client['region']}\n\nKasbni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.category); await c.answer()
@router.callback_query(F.data.startswith("cat_"))
async def choose_cat(c: CallbackQuery, state: FSMContext):
    cat=c.data.split("_",1)[1]; await state.update_data(category=cat)
    await c.message.edit_text(f"{CATEGORIES[cat]}\n\nQanday topasiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Ro'yxatdan tanlash", callback_data="find_list")],
        [InlineKeyboardButton(text="🔢 Raqam orqali topish", callback_data="find_code")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="menu_book")],
    ])); await c.answer()
@router.callback_query(F.data=="find_list")
async def find_list(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; data=await state.get_data(); cat=data["category"]; client=clients[uid]
    yaqinlar=[p for p in yaqin_hamkorlar(client["lat"], client["lon"]) if p["cat"]==cat]
    btns=[]; txt=f"{CATEGORIES[cat]} - Ro'yxat:\n\n"
    for p in yaqinlar:
        txt+=f"🔢 №{p['code']} - {p['name']}\n💰 {p['price']} | 📍 {p['km']} km | ⭐ {p.get('rating',5.0)}\n\n"
        btns.append([InlineKeyboardButton(text=f"№{p['code']} - {p['name']} - {p['km']} km", callback_data=f"master_{p['code']}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"cat_{cat}")])
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns)); await c.answer()
@router.callback_query(F.data=="find_code")
async def find_code(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🔢 Ustaning shaxsiy raqamini yozing:\nMasalan: 001 yoki 163")
    await state.set_state(FindMaster.code); await c.answer()
@router.message(FindMaster.code)
async def find_by_code(m: Message, state: FSMContext):
    uid=m.from_user.id; data=await state.get_data(); cat=data["category"]; code=m.text.strip(); client=clients[uid]
    yaqinlar=yaqin_hamkorlar(client["lat"], client["lon"])
    top=None
    for p in yaqinlar:
        if p["cat"]==cat and p["code"]==code: top=p; break
    if not top:
        await m.answer(f"😔 {code} raqamli usta hududingizda topilmadi.\nQayta yozing:"); return
    await m.answer(f"✅ Topildi!\n\n🔢 №{top['code']} - {top['name']}\n📍 {top['region']} - {top['km']} km\n💰 {top['price']}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Shu ustaga yozilish", callback_data=f"master_{top['code']}")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"cat_{cat}")],
    ])); await state.clear()
    # ========== USTA: HAQIDA / NAVBAT ==========
@router.callback_query(F.data.startswith("master_"))
async def choose_master(c: CallbackQuery, state: FSMContext):
    code=c.data.split("_",1)[1]; await state.update_data(master_code=code)
    usta=next((p for p in PARTNERS if p["code"]==code), None)
    await c.message.edit_text(f"👨‍💼 {usta['name']} — №{usta['code']}\n⭐ Reyting: {usta.get('rating',5.0)}\n💰 Narx: {usta['price']}\n\nNimani ko'rasiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Usta haqida", callback_data=f"about_{code}")],
        [InlineKeyboardButton(text="📅 Navbat olish", callback_data=f"book_{code}")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="find_list")],
    ])); await c.answer()
@router.callback_query(F.data.startswith("about_"))
async def about_master(c: CallbackQuery, bot: Bot):
    code=c.data.split("_",1)[1]; usta=next((p for p in PARTNERS if p["code"]==code), None); uid=c.from_user.id; client=clients.get(uid)
    km=f" — sizdan {masofa_km(client['lat'],client['lon'],usta['lat'],usta['lon']):.1f} km" if client else ""
    await c.message.edit_text(f"👤 Usta haqida\n\n👨‍💼 {usta['name']} — №{usta['code']}\n💈 Kasb: {CATEGORIES.get(usta['cat'],usta['cat'])}\n⭐ Reyting: {usta.get('rating',5.0)}\n💰 Narx: {usta['price']}\n🕐 Ish vaqti: {usta['work_start']} - {usta['work_end']}\n⏳ Har bir navbat: 45 daqiqa\n📍 {usta['region']}{km}\n\nRasmlar quyida 👇")
    if usta.get("shop_photo"): await bot.send_photo(uid, usta["shop_photo"], caption="🏪 Do'kon / Salon rasmi")
    for i,ph in enumerate(usta.get("work_photos",[]),1): await bot.send_photo(uid, ph, caption=f"💈 Qilgan ishi {i}")
    await bot.send_location(uid, latitude=usta["lat"], longitude=usta["lon"])
    await bot.send_message(uid, "📍 Ustaning ish joyi — shu lokatsiya bo'yicha kelasiz.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Navbat olish", callback_data=f"book_{code}")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"master_{code}")],
    ])); await c.answer()

# ========== KALENDAR + VAQT (45 daqiqa, dam olish, tushlik) ==========
@router.callback_query(F.data.startswith("book_"))
async def book_master(c: CallbackQuery, state: FSMContext):
    code=c.data.split("_",1)[1]; await state.update_data(master_code=code)
    usta=next((p for p in PARTNERS if p["code"]==code), None); dam=usta.get("dayoff",[])
    btns=[]; today=datetime.date.today()
    for i in range(7):
        d=today+datetime.timedelta(days=i); hk=d.weekday()
        label=d.strftime("%d.%m")+f" ({HAFTA_KUNLARI[hk]})"
        if i==0: label+=" (Bugun)"
        if hk in dam: btns.append([InlineKeyboardButton(text=f"⬜ {label} — Dam olish", callback_data="ignore")])
        else: btns.append([InlineKeyboardButton(text=f"📅 {label}", callback_data=f"date_{d}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"master_{code}")])
    lunch=usta.get("lunch"); lunch_txt=f"{lunch[0]} - {lunch[1]}" if lunch else "Yo'q"
    await c.message.edit_text(f"👨‍💼 {usta['name']} — №{code}\n🕐 Ish vaqti: {usta['work_start']} - {usta['work_end']}\n🍽️ Tushlik: {lunch_txt}\n\n📅 Kunni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.date); await c.answer()
@router.callback_query(F.data.startswith("date_"))
async def choose_date(c: CallbackQuery, state: FSMContext):
    date=c.data.split("_",1)[1]; await state.update_data(date=date); data=await state.get_data()
    usta=next((p for p in PARTNERS if p["code"]==data["master_code"]), None)
    busy=[b["time"] for b in bookings if b["master_code"]==data["master_code"] and b["date"]==date and b["status"] in ("active","pending","arrived")]
    times=vaqtlar_royxati(usta["work_start"], usta["work_end"], 45); lunch=usta.get("lunch")
    def tushlik(tm):
        return lunch and lunch[0]<=tm<lunch[1]
    btns=[]
    for tm in times:
        if tm in busy: btns.append([InlineKeyboardButton(text=f"⬜ {tm} — Band", callback_data="ignore")])
        elif tushlik(tm): btns.append([InlineKeyboardButton(text=f"⬜ {tm} — Tushlik 🍽️", callback_data="ignore")])
        else: btns.append([InlineKeyboardButton(text=f"🟢 {tm} ✅", callback_data=f"time_{tm}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"master_{data['master_code']}")])
    lunch_txt=f"{lunch[0]} - {lunch[1]}" if lunch else "Yo'q"
    await c.message.edit_text(f"📅 {date} - {usta['name']}\n🕐 {usta['work_start']} - {usta['work_end']} | 🍽️ Tushlik: {lunch_txt}\n⏳ Har bir navbat: 45 daqiqa\n\n🟢 — Bo'sh\n⬜ — Band\n\nBo'sh vaqtni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.time); await c.answer()
@router.callback_query(F.data.startswith("time_"))
async def choose_time(c: CallbackQuery, state: FSMContext):
    tm=c.data.split("_",1)[1]; await state.update_data(time=tm); data=await state.get_data()
    usta=next((p for p in PARTNERS if p["code"]==data["master_code"]), None)
    await c.message.edit_text(f"✅ Siz tanladingiz:\n\n👨‍💼 {usta['name']} (№{usta['code']})\n📅 {data['date']} 🕐 {tm} - 45 daqiqa\n💰 {usta['price']}\n\nNavbatni tasdiqlaysizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="confirm_book")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="back_main")],
    ])); await c.answer()

# Tasdiqlash -> Ustaga so'rov
@router.callback_query(F.data=="confirm_book")
async def confirm_book(c: CallbackQuery, state: FSMContext, bot: Bot):
    uid=c.from_user.id; data=await state.get_data(); client=clients[uid]
    usta=next((p for p in PARTNERS if p["code"]==data["master_code"]), None)
    bid=len(bookings)+1
    bookings.append({"id":bid,"master_code":data["master_code"],"date":data["date"],"time":data["time"],"user_id":uid,"user_name":client["name"],"phone":client["phone"],"status":"pending"})
    if usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"🔔 Yangi navbat so'rovi!\n\n👤 Mijoz: {client['name']}\n📞 {client['phone']}\n📅 {data['date']} 🕐 {data['time']} - 45 daqiqa\n💰 {usta['price']}\n\nQabul qilasizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"accept_{bid}")],
            [InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_{bid}")],
        ]))
    await c.message.edit_text(f"⏳ So'rovingiz ustaga yuborildi!\n\n👨‍💼 {usta['name']} (№{usta['code']})\n📅 {data['date']} 🕐 {data['time']}\n\nUsta tasdiqlashi bilan xabar beramiz.", reply_markup=main_kb(uid))
    await state.clear(); await c.answer()

# Usta qabul / rad
@router.callback_query(F.data.startswith("accept_"))
async def accept_book(c: CallbackQuery, bot: Bot):
    if c.data.startswith("accept_arrived_"): return
    bid=int(c.data.split("_",1)[1]); b=next((x for x in bookings if x["id"]==bid), None)
    if not b or b["status"]!="pending": await c.answer("Bu so'rov allaqachon ko'rib chiqilgan.", show_alert=True); return
    bor=[x for x in bookings if x["master_code"]==b["master_code"] and x["date"]==b["date"] and x["time"]==b["time"] and x["status"]=="active"]
    if bor:
        b["status"]="rejected"; await c.message.edit_text("⚠️ Bu vaqtni boshqa mijoz allaqachon oldi.")
        await bot.send_message(b["user_id"], "😔 Afsus, tanlagan vaqtingiz band bo'lib qoldi. Boshqa vaqt tanlang."); await c.answer(); return
    b["status"]="active"; usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None)
    await c.message.edit_text(f"✅ Siz qabul qildingiz!\n\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}")
    await bot.send_message(b["user_id"], f"✅ Navbatingiz tasdiqlandi!\n\n👨‍💼 {usta['name']} (№{usta['code']})\n📅 {b['date']} 🕐 {b['time']} - 45 daqiqa\n💰 {usta['price']}\n📍 {usta['region']}\n\nQuyida ustaning lokatsiyasi 👇")
    await bot.send_location(b["user_id"], latitude=usta["lat"], longitude=usta["lon"])
    await bot.send_message(b["user_id"], "📍 Shu lokatsiya bo'yicha keling!\nLokatsiyani bossangiz, xaritada yo'lni ko'rsatadi.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📍 Keldim", callback_data=f"arrived_{bid}")],
        [InlineKeyboardButton(text="⏰ Kech qolyapman", callback_data=f"late_{bid}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancel_{bid}")],
    ])); await c.answer()
@router.callback_query(F.data.startswith("reject_"))
async def reject_book(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",1)[1]); b=next((x for x in bookings if x["id"]==bid), None)
    if not b or b["status"]!="pending": await c.answer("Bu so'rov allaqachon ko'rib chiqilgan.", show_alert=True); return
    b["status"]="rejected"
    await c.message.edit_text(f"❌ Siz rad etdingiz.\n\n👤 {b['user_name']} - {b['date']} {b['time']}")
    await bot.send_message(b["user_id"], f"😔 Afsus, usta {b['date']} {b['time']} dagi so'rovingizni rad etdi.\nBoshqa vaqt tanlab ko'ring."); await c.answer()
    # ========== KELDIM / KECH / BEKOR ==========
@router.callback_query(F.data.startswith("arrived_"))
async def arrived_click(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",1)[1]); b=next((x for x in bookings if x["id"]==bid), None)
    if not b or b["status"] not in ("active","pending"): await c.answer("Bu navbat allaqachon tugagan.", show_alert=True); return
    usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None); b["status"]="arrived"
    if usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"📍 Mijoz keldi!\n\n👤 {b['user_name']}\n📞 {b['phone']}\n📅 {b['date']} 🕐 {b['time']}\n\nQabul qilasizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"accept_arrived_{bid}")],
            [InlineKeyboardButton(text="⏳ Biroz kuting", callback_data=f"wait_arrived_{bid}")],
        ]))
    await c.message.edit_text("✅ Ustaga xabar yuborildi!\n\n📍 Siz keldingiz.\nUsta qabul qilishini kuting.", reply_markup=main_kb(c.from_user.id)); await c.answer()
@router.callback_query(F.data.startswith("accept_arrived_"))
async def accept_arrived(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",2)[2]); b=next((x for x in bookings if x["id"]==bid), None); b["status"]="in_progress"
    await c.message.edit_text(f"✅ Siz qabul qildingiz!\n\n👤 {b['user_name']} - ish boshlandi.\n\nIsh tugagach, quyidagini bosing:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Ish tugadi", callback_data=f"finish_{bid}")]]))
    await bot.send_message(b["user_id"], f"✅ Usta sizni qabul qildi!\n\nKiring, navbatingiz boshlandi 😊\n⏳ 45 daqiqa vaqtingiz bor."); await c.answer()
@router.callback_query(F.data.startswith("wait_arrived_"))
async def wait_arrived(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",2)[2]); b=next((x for x in bookings if x["id"]==bid), None)
    await c.message.edit_text(f"⏳ Mijozga 'kuting' dedingiz.\n\n👤 {b['user_name']}")
    await bot.send_message(b["user_id"], "⏳ Usta hozir band, biroz kuting.\nBo'shashi bilan chaqiradi."); await c.answer()
@router.callback_query(F.data.startswith("late_"))
async def late_choose(c: CallbackQuery):
    if c.data.startswith("late_min_") or c.data.startswith("late_ok_") or c.data.startswith("late_no_"): return
    bid=int(c.data.split("_",1)[1])
    await c.message.edit_text("⏰ Necha daqiqaga kech qolyapsiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏳ 5 daqiqa", callback_data=f"late_min_{bid}_5")],
        [InlineKeyboardButton(text="⏳ 10 daqiqa", callback_data=f"late_min_{bid}_10")],
        [InlineKeyboardButton(text="⏳ 15 daqiqa", callback_data=f"late_min_{bid}_15")],
        [InlineKeyboardButton(text="⏳ 30 daqiqa", callback_data=f"late_min_{bid}_30")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"back_book_{bid}")],
    ])); await c.answer()
@router.callback_query(F.data.startswith("late_min_"))
async def late_min_confirm(c: CallbackQuery, bot: Bot):
    _,_,bid,mins=c.data.split("_"); bid=int(bid); mins=int(mins)
    b=next((x for x in bookings if x["id"]==bid), None); usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None)
    if usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"⚠️ Mijoz kech qolyapti!\n\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}\n⏰ Kechikish: {mins} daqiqa\n\nKutasizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Kutaman", callback_data=f"late_ok_{bid}")],
            [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"late_no_{bid}")],
        ]))
    await c.message.edit_text(f"✅ Ustaga xabar yuborildi!\n\n⏰ Siz {mins} daqiqaga kech qolishingizni aytdingiz.\nUsta javobini kuting.", reply_markup=main_kb(c.from_user.id)); await c.answer()
@router.callback_query(F.data.startswith("late_ok_"))
async def late_ok(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",2)[2]); b=next((x for x in bookings if x["id"]==bid), None)
    await c.message.edit_text(f"✅ Kutishga rozi bo'ldingiz.\n\n👤 {b['user_name']}")
    await bot.send_message(b["user_id"], "✅ Usta sizni kutishga rozi bo'ldi! Tezroq keling 🙂"); await c.answer()
@router.callback_query(F.data.startswith("late_no_"))
async def late_no(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",2)[2]); b=next((x for x in bookings if x["id"]==bid), None); b["status"]="cancelled"
    await c.message.edit_text(f"❌ Navbat bekor qilindi.\n\n👤 {b['user_name']}")
    await bot.send_message(b["user_id"], "😔 Afsus, usta kutolmasligini aytdi. Navbat bekor qilindi."); await c.answer()
@router.callback_query(F.data.startswith("cancel_"))
async def cancel_ask(c: CallbackQuery):
    if c.data.startswith("cancel_yes_") or c.data.startswith("cancel_no_"): return
    bid=int(c.data.split("_",1)[1])
    await c.message.edit_text("❌ Rostdan ham bekor qilasizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Ha, bekor qilish", callback_data=f"cancel_yes_{bid}")],
        [InlineKeyboardButton(text="⬅️ Yo'q, qoldirish", callback_data=f"cancel_no_{bid}")],
    ])); await c.answer()
@router.callback_query(F.data.startswith("cancel_yes_"))
async def cancel_yes(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",2)[2]); b=next((x for x in bookings if x["id"]==bid), None)
    usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None); b["status"]="cancelled"
    await c.message.edit_text("❌ Navbatingiz bekor qilindi.\nUstaga xabar ketdi.", reply_markup=main_kb(c.from_user.id))
    if usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"❌ Mijoz navbatni bekor qildi!\n\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}\nBu vaqt yana bo'sh 🟢")
    await c.answer()
@router.callback_query(F.data.startswith("cancel_no_"))
async def cancel_no(c: CallbackQuery):
    await c.message.edit_text("✅ Navbatingiz qoldirildi.", reply_markup=main_kb(c.from_user.id)); await c.answer()
@router.callback_query(F.data.startswith("back_book_"))
async def back_book(c: CallbackQuery):
    bid=int(c.data.split("_",2)[2])
    await c.message.edit_text("Tanlang 👇", reply_markup=eslatma_tugmalari(bid)); await c.answer()

# ========== ISH TUGADI + BAHO ==========
@router.callback_query(F.data.startswith("finish_"))
async def finish_work(c: CallbackQuery, bot: Bot):
    bid=int(c.data.split("_",1)[1]); b=next((x for x in bookings if x["id"]==bid), None)
    usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None); b["status"]="finished"
    await c.message.edit_text(f"✅ Ish tugadi!\n\n👤 {b['user_name']} - mijozga baho so'raldi.")
    await bot.send_message(b["user_id"], f"✅ Ishingiz tugadi! Rahmat 😊\n\n👨‍💼 {usta['name']} ga baho bering:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐⭐⭐⭐⭐ 5 - A'lo", callback_data=f"rate_{bid}_5")],
        [InlineKeyboardButton(text="⭐⭐⭐⭐ 4 - Yaxshi", callback_data=f"rate_{bid}_4")],
        [InlineKeyboardButton(text="⭐⭐⭐ 3 - O'rtacha", callback_data=f"rate_{bid}_3")],
        [InlineKeyboardButton(text="⭐⭐ 2 - Yomon", callback_data=f"rate_{bid}_2")],
        [InlineKeyboardButton(text="⭐ 1 - Juda yomon", callback_data=f"rate_{bid}_1")],
    ])); await c.answer()
@router.callback_query(F.data.startswith("rate_"))
async def rate_master(c: CallbackQuery):
    _,bid,stars=c.data.split("_"); bid=int(bid); stars=int(stars)
    b=next((x for x in bookings if x["id"]==bid), None); usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None)
    eski=float(usta.get("rating",5.0)); usta["rating"]=round((eski+stars)/2,1); b["rating"]=stars
    await c.message.edit_text(f"✅ Rahmat! Siz {stars} ⭐ baho berdingiz.\nUstaning yangi reytingi: {usta['rating']} ⭐"); await c.answer()
# ========== HAMKOR RO'YXATI (7 qadam) ==========
@router.callback_query(F.data=="menu_partner")
async def menu_partner(c: CallbackQuery):
    uid=c.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
    if hamkor:
        await c.message.edit_text(f"🤝 Hamkor menyusi\n\n👤 {hamkor['name']} — №{hamkor['code']}\n🕐 Ish vaqti: {hamkor['work_start']} - {hamkor['work_end']}\n💰 Narx: {hamkor['price']}\n⭐ Reyting: {hamkor.get('rating',5.0)}", reply_markup=partner_kb()); await c.answer(); return
    await c.message.edit_text("🤝 Biz bilan hamkor bo'ling!\n\nBot orqali mijozlar topasiz:\n✅ Navbatlar avtomatik keladi\n✅ Eslatmalar o'zi yuboriladi\n✅ Mijozlar sizni hudud bo'yicha topadi\n\nHamkor bo'lish uchun ro'yxatdan o'ting:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Hamkor bo'lish", callback_data="partner_apply")],
        [InlineKeyboardButton(text="📜 Shartlar", callback_data="partner_terms")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
    ])); await c.answer()
@router.callback_query(F.data=="partner_terms")
async def partner_terms(c: CallbackQuery):
    await c.message.edit_text("📜 Hamkorlik shartlari:\n\n1. Ish vaqtingizni o'zingiz belgilaysiz\n2. Har bir navbat 45 daqiqa\n3. Mijoz so'rovini o'zingiz tasdiqlaysiz / rad etasiz\n4. Mijoz kech qolsa, kutish yoki bekor qilishni hal qilasiz\n\nRozimisiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Roziman, ro'yxatdan o'tish", callback_data="partner_apply")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="menu_partner")],
    ])); await c.answer()
@router.callback_query(F.data=="partner_apply")
async def partner_apply(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🤝 Hamkor sifatida ro'yxatdan o'tish\n\n1/7 - qadam\n\nIsm familiyangizni yozing:\nMasalan: Aziz Karimov")
    await state.set_state(PartnerReg.name); await c.answer()
@router.message(PartnerReg.name)
async def p_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await m.answer("2/7 - qadam\n\n📞 Telefon raqamingizni yuboring:", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📞 Kontaktni yuborish", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(PartnerReg.phone)
@router.message(PartnerReg.phone)
async def p_phone(m: Message, state: FSMContext):
    phone=m.contact.phone_number if m.contact else m.text
    await state.update_data(phone=phone)
    await m.answer("3/7 - qadam\n\nKasbingizni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💈 Sartarosh", callback_data="p_cat_sartarosh")],
        [InlineKeyboardButton(text="💅 Go'zallik saloni", callback_data="p_cat_gozallik")],
        [InlineKeyboardButton(text="🦷 Stomatolog", callback_data="p_cat_stomatolog")],
        [InlineKeyboardButton(text="🚗 Avtoservis", callback_data="p_cat_avtoservis")],
        [InlineKeyboardButton(text="👨‍⚕️ Shifokor", callback_data="p_cat_shifokor")],
        [InlineKeyboardButton(text="📚 O'quv markazi", callback_data="p_cat_oquv")],
    ]))
    await state.set_state(PartnerReg.category)
@router.callback_query(F.data.startswith("p_cat_"))
async def p_cat(c: CallbackQuery, state: FSMContext):
    cat=c.data.split("_",2)[2]; await state.update_data(category=cat)
    await c.message.edit_text("4/7 - qadam\n\n📍 Ish joyingizning lokatsiyasini yuboring!\n\n⚠️ Diqqat: Uy lokatsiyasi emas, do'kon / salon lokatsiyasi bo'lishi kerak.\nMijozlar aynan shu yerga keladi.")
    await c.message.answer("Lokatsiyani yuboring 👇", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📍 Ish joyi lokatsiyasi", request_location=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(PartnerReg.location); await c.answer()
@router.message(PartnerReg.location)
async def p_location(m: Message, state: FSMContext):
    await state.update_data(lat=m.location.latitude, lon=m.location.longitude)
    await m.answer("5/7 - qadam - Ish vaqti\n\nErkin grafik — o'zingiz tanlaysiz.\n\nQachon boshlaysiz? Soat bilan yozing.\nMasalan: 09:00", reply_markup=ReplyKeyboardRemove())
    await state.set_state(PartnerReg.work_start)
@router.message(PartnerReg.work_start)
async def p_start(m: Message, state: FSMContext):
    data=await state.get_data()
    if data.get("edit_mode")=="time":
        uid=m.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
        hamkor["work_start"]=m.text
        await m.answer(f"✅ Ish boshlanishi o'zgartirildi: {m.text}\nEndi tugash vaqtini yozing:"); await state.set_state(PartnerReg.work_end); return
    await state.update_data(work_start=m.text)
    await m.answer("Qachon tugatasiz?\nMasalan: 23:00"); await state.set_state(PartnerReg.work_end)
@router.message(PartnerReg.work_end)
async def p_end(m: Message, state: FSMContext):
    data=await state.get_data()
    if data.get("edit_mode")=="time":
        uid=m.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
        hamkor["work_end"]=m.text
        await m.answer(f"✅ Ish vaqti o'zgartirildi: {hamkor['work_start']} - {hamkor['work_end']}"); await state.clear(); return
    await state.update_data(work_end=m.text)
    await m.answer("6/7 - qadam\n\n💰 Xizmatingiz narxini yozing:\nMasalan: 50.000 so'm\nYoki: 50.000 - 100.000 so'm")
    await state.set_state(PartnerReg.price)
@router.message(PartnerReg.price)
async def p_price(m: Message, state: FSMContext):
    data=await state.get_data()
    if data.get("edit_mode")=="price":
        uid=m.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
        hamkor["price"]=m.text
        await m.answer(f"✅ Narx o'zgartirildi: {m.text}"); await state.clear(); return
    await state.update_data(price=m.text)
    await m.answer("7/7 - qadam - Rasmlar\n\n🏪 Avval do'koningiz / salonningiz rasmini yuboring (1 ta):")
    await state.set_state(PartnerReg.shop_photo)
@router.message(PartnerReg.shop_photo)
async def p_shop_photo(m: Message, state: FSMContext):
    if not m.photo: await m.answer("Iltimos, rasm yuboring 📷"); return
    await state.update_data(shop_photo=m.photo[-1].file_id)
    await m.answer("✅ Do'kon rasmi qabul qilindi!\n\nEndi qilgan ishlaringizdan bir nechta rasm yuboring (3-4 ta).\n\nHamma rasmini yuborib bo'lgach, /tugat deb yozing.")
    await state.set_state(PartnerReg.work_photos); await state.update_data(work_photos=[])
@router.message(PartnerReg.work_photos)
async def p_work_photos(m: Message, state: FSMContext):
    data=await state.get_data(); photos=data.get("work_photos",[])
    if m.text=="/tugat":
        code=f"{len(PARTNERS)+1:03d}"
        PARTNERS.append({"code":code,"name":data["name"],"cat":data["category"],"lat":data["lat"],"lon":data["lon"],"region":"Aniqlanadi","price":data["price"],"work_start":data["work_start"],"work_end":data["work_end"],"slot_minutes":45,"phone":data["phone"],"user_id":m.from_user.id,"shop_photo":data["shop_photo"],"work_photos":photos,"rating":5.0,"dayoff":[],"lunch":None})
        await m.answer(f"🎉 Tabriklaymiz! Siz hamkor bo'ldingiz!\n\n👤 {data['name']}\n🔢 Shaxsiy raqamingiz: №{code}\n💈 Kasb: {data['category']}\n🕐 Ish vaqti: {data['work_start']} - {data['work_end']}\n💰 Narx: {data['price']}\n\nMijozlaringizga ayting:\n\"Botga kirib {code} ni yozsang men chiqaman\"", reply_markup=ReplyKeyboardRemove())
        await state.clear(); return
    if m.photo:
        photos.append(m.photo[-1].file_id); await state.update_data(work_photos=photos)
        await m.answer(f"✅ {len(photos)} ta rasm qabul qilindi. Yana yuboring yoki /tugat deb yozing.")
    else: await m.answer("Rasm yuboring yoki /tugat deb yozing.")

# Hamkor menyusi
@router.callback_query(F.data=="p_my_books")
async def p_my_books(c: CallbackQuery):
    uid=c.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
    mine=[b for b in bookings if b["master_code"]==hamkor["code"] and b["status"]!="cancelled"]
    if not mine: await c.message.edit_text("📋 Hozircha navbatlaringiz yo'q.", reply_markup=partner_kb()); await c.answer(); return
    txt="📋 Sizning navbatlaringiz:\n\n"; btns=[]
    for b in mine:
        holat={"pending":"⏳ Kutilmoqda","active":"✅ Tasdiqlangan","arrived":"📍 Keldi","in_progress":"🔧 Ish ketmoqda","finished":"✅ Tugagan"}.get(b["status"],b["status"])
        txt+=f"#{b['id']} 👤 {b['user_name']} - {b['date']} {b['time']} - {holat}\n"
        if b["status"]=="pending": btns.append([InlineKeyboardButton(text=f"#{b['id']} ✅ Qabul", callback_data=f"accept_{b['id']}"), InlineKeyboardButton(text="❌ Rad", callback_data=f"reject_{b['id']}")])
        if b["status"]=="arrived": btns.append([InlineKeyboardButton(text=f"#{b['id']} ✅ Qabul qilish", callback_data=f"accept_arrived_{b['id']}")])
        if b["status"]=="in_progress": btns.append([InlineKeyboardButton(text=f"#{b['id']} ✅ Ish tugadi", callback_data=f"finish_{b['id']}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="menu_partner")])
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns)); await c.answer()
@router.callback_query(F.data=="p_change_time")
async def p_change_time(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🕐 Ish vaqtini o'zgartirish\n\nYangi boshlanish vaqtini yozing.\nMasalan: 10:00")
    await state.set_state(PartnerReg.work_start); await state.update_data(edit_mode="time"); await c.answer()
@router.callback_query(F.data=="p_change_price")
async def p_change_price(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("💰 Yangi narxni yozing:\nMasalan: 60.000 so'm")
    await state.set_state(PartnerReg.price); await state.update_data(edit_mode="price"); await c.answer()
@router.callback_query(F.data=="p_my_photos")
async def p_my_photos(c: CallbackQuery, bot: Bot):
    uid=c.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
    await c.message.edit_text("📷 Sizning rasmlaringiz:")
    if hamkor.get("shop_photo"): await bot.send_photo(uid, hamkor["shop_photo"], caption="🏪 Do'koningiz rasmi")
    for i,ph in enumerate(hamkor.get("work_photos",[]),1): await bot.send_photo(uid, ph, caption=f"💈 Ish {i}")
    await c.message.answer("Yangi rasm qo'shmoqchimisiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Rasm qo'shish", callback_data="p_add_photo")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="menu_partner")],
    ])); await c.answer()
@router.callback_query(F.data=="p_add_photo")
async def p_add_photo(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("📷 Yangi ish rasmini yuboring:"); await state.set_state(PartnerReg.work_photos); await c.answer()
# Dam olish + Tushlik
@router.callback_query(F.data=="p_dayoff")
async def p_dayoff(c: CallbackQuery):
    uid=c.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None); dam=hamkor.get("dayoff",[])
    btns=[]
    for nr,nomi in HAFTA_KUNLARI.items():
        belgi="✅" if nr in dam else "⬜"
        btns.append([InlineKeyboardButton(text=f"{belgi} {nomi}", callback_data=f"dayoff_{nr}")])
    btns.append([InlineKeyboardButton(text="✅ Saqlash", callback_data="menu_partner")])
    hozirgi=", ".join([HAFTA_KUNLARI[d] for d in dam]) if dam else "Dam olish kuni yo'q"
    await c.message.edit_text(f"🛌 Dam olish kuni\n\nHozirgi: {hozirgi}\n\nDam oladigan kunlaringizni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns)); await c.answer()
@router.callback_query(F.data.startswith("dayoff_"))
async def dayoff_toggle(c: CallbackQuery):
    kun=int(c.data.split("_",1)[1]); uid=c.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None); dam=hamkor.get("dayoff",[])
    if kun in dam: dam.remove(kun)
    else: dam.append(kun)
    hamkor["dayoff"]=dam; await p_dayoff(c)
@router.callback_query(F.data=="p_lunch")
async def p_lunch(c: CallbackQuery, state: FSMContext):
    uid=c.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None); hozirgi=hamkor.get("lunch")
    txt=f"{hozirgi[0]} - {hozirgi[1]}" if hozirgi else "Belgilanmagan"
    await c.message.edit_text(f"🍽️ Tushlik vaqti\n\nHozirgi: {txt}\n\nTushlik qachon boshlanadi? Masalan: 13:00\n\nTushlik qilmasangiz, 'yo'q' deb yozing.")
    await state.set_state(PartnerSettings.lunch_start); await c.answer()
@router.message(PartnerSettings.lunch_start)
async def lunch_start(m: Message, state: FSMContext):
    if m.text.lower()=="yo'q":
        uid=m.from_user.id; hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None); hamkor["lunch"]=None
        await m.answer("✅ Tushlik vaqti o'chirildi.", reply_markup=ReplyKeyboardRemove()); await state.clear(); return
    await state.update_data(lunch_start=m.text); await m.answer("Tushlik qachon tugaydi?\nMasalan: 14:00"); await state.set_state(PartnerSettings.lunch_end)
@router.message(PartnerSettings.lunch_end)
async def lunch_end(m: Message, state: FSMContext):
    uid=m.from_user.id; data=await state.get_data(); hamkor=next((p for p in PARTNERS if p.get("user_id")==uid), None)
    hamkor["lunch"]=(data["lunch_start"], m.text)
    await m.answer(f"✅ Tushlik vaqti saqlandi: {data['lunch_start']} - {m.text}\nBu vaqt oralig'ida mijozlar yozila olmaydi.", reply_markup=ReplyKeyboardRemove()); await state.clear()

# ========== ESLATMALAR ==========
async def eslatma_yuboruvchi(bot: Bot):
    while True:
        try:
            now=datetime.datetime.now()
            for b in bookings:
                if b["status"]!="active": continue
                navbat_vaqti=datetime.datetime.strptime(f"{b['date']} {b['time']}", "%Y-%m-%d %H:%M")
                farq=(navbat_vaqti-now).total_seconds()/60
                usta=next((p for p in PARTNERS if p["code"]==b["master_code"]), None)
                if not usta: continue
                bid=b["id"]
                if bid not in sent_reminders: sent_reminders[bid]=[]
                if 59<=farq<=60 and "60" not in sent_reminders[bid]:
                    await bot.send_message(b["user_id"], f"⏰ Eslatma!\n\n1 soatdan keyin navbatingiz bor.\n👨‍💼 {usta['name']} (№{usta['code']})\n📅 {b['date']} 🕐 {b['time']} - 45 daqiqa\nTayyorlanib chiqing 🙂")
                    sent_reminders[bid].append("60")
                if 29<=farq<=30 and "30" not in sent_reminders[bid]:
                    await bot.send_message(b["user_id"], f"⏰ Eslatma!\n\n30 daqiqadan keyin navbatingiz!\n👨‍💼 {usta['name']}\n📅 {b['date']} 🕐 {b['time']}\n\nYo'lga chiqdizmi? Tanlang 👇", reply_markup=eslatma_tugmalari(bid))
                    sent_reminders[bid].append("30")
                if 9<=farq<=10 and "10" not in sent_reminders[bid]:
                    await bot.send_message(b["user_id"], f"⏰ Eslatma!\n\n10 daqiqadan keyin navbatingiz!\n👨‍💼 {usta['name']}\n📅 {b['date']} 🕐 {b['time']}\n\nTanlang 👇", reply_markup=eslatma_tugmalari(bid))
                    if usta.get("user_id"):
                        await bot.send_message(usta["user_id"], f"🔔 10 daqiqadan keyin mijozingiz keladi!\n\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}")
                    sent_reminders[bid].append("10")
        except Exception as e: print(f"Eslatma xatosi: {e}")
        await asyncio.sleep(60)

@router.message(Command("admin"))
async def admin(m: Message):
    if not bookings: await m.answer("Hozircha navbatlar yo'q."); return
    txt="📋 Barcha navbatlar:\n\n"
    for b in bookings: txt+=f"#{b['id']} {b['master_code']} | {b['date']} {b['time']} | {b['user_name']} | {b['phone']} | {b['status']}\n"
    await m.answer(txt)

async def main():
    bot=Bot(token=TOKEN); dp=Dispatcher(); dp.include_router(router)
    asyncio.create_task(eslatma_yuboruvchi(bot))
    await dp.start_polling(bot)
if __name__=="__main__":
    asyncio.run(main())
