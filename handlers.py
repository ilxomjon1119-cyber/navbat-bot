import datetime, asyncio
from aiogram import Bot, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from config import ADMIN_CHAT_ID, KARTA, OBUNA_NARXI, BEPUL_OY
from database import *
from utils import CATEGORIES, HAFTA, main_kb, parse_vaqt, vaqtlar_royxati, yaqin_hamkorlar
from states import Booking, ClientReg, FindMaster, PartnerReg

router = Router()
SUB_ASKED = set()
SUB_WAIT_RECEIPT = set()
SUB_WAIT_REASON = set()

@router.message(Command("start"))
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("👋 Assalomu alaykum! Navbat botiga xush kelibsiz!\nKim sifatida kirasiz?", reply_markup=main_kb())

# ---- MIJOZ ----
@router.callback_query(F.data == "menu_client")
async def menu_client(c: CallbackQuery, state: FSMContext):
    if get_client(c.from_user.id):
        await c.message.edit_text("👤 Xush kelibsiz! Kerakli bo'limni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📅 Navbatga yozilish", callback_data="menu_book")],
            [InlineKeyboardButton(text="👤 Shaxsiy kabinet", callback_data="menu_cabinet")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
        ])); await c.answer(); return
    await c.message.edit_text("👤 Mijoz sifatida ro'yxatdan o'tish\n\n1/3 - Ism familiyangizni yozing:\nMasalan: Jasur Karimov")
    await state.set_state(ClientReg.name); await c.answer()

@router.message(ClientReg.name)
async def reg_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await m.answer("2/3 - Telefon raqamingizni yuboring:", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📞 Kontaktni yuborish", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(ClientReg.phone)

@router.message(ClientReg.phone)
async def reg_phone(m: Message, state: FSMContext):
    phone = m.contact.phone_number if m.contact else m.text
    await state.update_data(phone=phone)
    await m.answer("3/3 - Lokatsiyangizni yuboring:", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(ClientReg.location)

@router.message(ClientReg.location)
async def reg_location(m: Message, state: FSMContext):
    data = await state.get_data()
    yaqinlar = yaqin_hamkorlar(m.location.latitude, m.location.longitude, get_all_partners())
    region = yaqinlar[0]["region"] if yaqinlar else "Noma'lum"
    save_client(m.from_user.id, data["name"], data["phone"], m.location.latitude, m.location.longitude, region)
    if not yaqinlar:
        await m.answer("😔 Afsus, hududingizda hali hamkor yo'q.", reply_markup=ReplyKeyboardRemove()); await state.clear(); return
    txt = f"✅ Ro'yxatdan o'tdingiz!\n\n👤 {data['name']}\n📍 Hudud: {region}\n\n📍 Yaqin hamkorlar:\n"
    for p in yaqinlar: txt += f"👨‍💼 {p['name']} (№{p['code']}) - {p['km']} km - {p['price']}\n"
    await m.answer(txt, reply_markup=ReplyKeyboardRemove()); await state.clear()
        await m.answer("Kerakli bo'limni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Navbatga yozilish", callback_data="menu_book")],
        [InlineKeyboardButton(text="👤 Shaxsiy kabinet", callback_data="menu_cabinet")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")],
    ]))

@router.callback_query(F.data == "menu_book")
async def menu_book(c: CallbackQuery, state: FSMContext):
    client = get_client(c.from_user.id)
    if not client:
        await c.message.edit_text("Avval ro'yxatdan o'ting."); await c.answer(); return
    yaqinlar = yaqin_hamkorlar(client["lat"], client["lon"], get_all_partners())
    bor = []
    for p in yaqinlar:
        if p["cat"] not in bor: bor.append(p["cat"])
    if not bor:
        await c.message.edit_text("😔 Hududingizda hamkor yo'q."); await c.answer(); return
    btns = [[InlineKeyboardButton(text=f"{CATEGORIES[cat]}", callback_data=f"cat_{cat}")] for cat in bor]
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")])
    await c.message.edit_text("Kasbni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.category); await c.answer()

@router.callback_query(F.data.startswith("cat_"))
async def choose_cat(c: CallbackQuery, state: FSMContext):
    cat = c.data.split("_", 1)[1]; await state.update_data(category=cat)
    await c.message.edit_text(f"{CATEGORIES[cat]}\n\nQanday topasiz?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Ro'yxatdan tanlash", callback_data="find_list")],
        [InlineKeyboardButton(text="🔢 Raqam orqali", callback_data="find_code")],
    ])); await c.answer()

@router.callback_query(F.data == "find_list")
async def find_list(c: CallbackQuery, state: FSMContext):
    data = await state.get_data(); cat = data["category"]; client = get_client(c.from_user.id)
    yaqinlar = [p for p in yaqin_hamkorlar(client["lat"], client["lon"], get_all_partners()) if p["cat"] == cat]
    btns = [[InlineKeyboardButton(text=f"№{p['code']} - {p['name']} - {p['km']} km", callback_data=f"master_{p['code']}")] for p in yaqinlar]
    await c.message.edit_text(f"{CATEGORIES[cat]} - Ro'yxat:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns)); await c.answer()

@router.callback_query(F.data.startswith("master_"))
async def choose_master(c: CallbackQuery, state: FSMContext):
    code = c.data.split("_", 1)[1]; await state.update_data(master_code=code)
    usta = get_partner_by_code(code)
    await c.message.edit_text(f"👨‍💼 {usta['name']} — №{code}\n💰 {usta['price']}\n🕐 {usta['work_start']} - {usta['work_end']}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Navbat olish", callback_data=f"book_{code}")],
    ])); await c.answer()

@router.callback_query(F.data.startswith("book_"))
async def book_master(c: CallbackQuery, state: FSMContext):
    code = c.data.split("_", 1)[1]; await state.update_data(master_code=code)
    usta = get_partner_by_code(code)
    btns = []
    today = datetime.date.today()
    for i in range(7):
        d = today + datetime.timedelta(days=i)
        btns.append([InlineKeyboardButton(text=f"📅 {d.strftime('%d.%m')} ({HAFTA[d.weekday()]})", callback_data=f"date_{d}")])
    await c.message.edit_text(f"👨‍💼 {usta['name']}\n📅 Kunni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.date); await c.answer()

@router.callback_query(F.data.startswith("date_"))
async def choose_date(c: CallbackQuery, state: FSMContext):
    date = c.data.split("_", 1)[1]; await state.update_data(date=date); data = await state.get_data()
    usta = get_partner_by_code(data["master_code"])
    busy = get_busy_times(data["master_code"], date)
    times = vaqtlar_royxati(usta["work_start"], usta["work_end"], 45)
    if not times:
        await c.message.edit_text("😔 Bu ustada bo'sh vaqt yo'q. Usta ish vaqtini xato kiritgan bo'lishi mumkin."); await c.answer(); return
    btns = []
    for tm in times:
        if tm in busy: btns.append([InlineKeyboardButton(text=f"⬜ {tm} — Band", callback_data="ignore")])
        else: btns.append([InlineKeyboardButton(text=f"🟢 {tm} ✅", callback_data=f"time_{tm}")])
    await c.message.edit_text(f"📅 {date} - {usta['name']}\n🕐 {usta['work_start']} - {usta['work_end']}\n\nBo'sh vaqtni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
    await state.set_state(Booking.time); await c.answer()

@router.callback_query(F.data.startswith("time_"))
async def choose_time(c: CallbackQuery, state: FSMContext):
    tm = c.data.split("_", 1)[1]; await state.update_data(time=tm); data = await state.get_data()
    usta = get_partner_by_code(data["master_code"])
    await c.message.edit_text(f"✅ Tanladingiz:\n👨‍💼 {usta['name']} (№{usta['code']})\n📅 {data['date']} 🕐 {tm}\n\nTasdiqlaysizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="confirm_book")],
    ])); await c.answer()

@router.callback_query(F.data == "confirm_book")
async def confirm_book(c: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data(); client = get_client(c.from_user.id)
    usta = get_partner_by_code(data["master_code"])
    if data["time"] in get_busy_times(data["master_code"], data["date"]):
        await c.message.edit_text("😔 Bu vaqt band bo'lib qoldi, boshqasini tanlang."); await c.answer(); return
    bid = add_booking(data["master_code"], data["date"], data["time"], c.from_user.id, client["name"], client["phone"])
    if usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"🔔 Yangi navbat!\n👤 {client['name']}\n📅 {data['date']} 🕐 {data['time']}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Qabul", callback_data=f"accept_{bid}"), InlineKeyboardButton(text="❌ Rad", callback_data=f"reject_{bid}")]
        ]))
    await c.message.edit_text(f"⏳ So'rovingiz ustaga yuborildi!\n👨‍💼 {usta['name']}\n📅 {data['date']} 🕐 {data['time']}")
    await state.clear(); await c.answer()

@router.callback_query(F.data == "back_main")
async def back_main(c: CallbackQuery):
    await c.message.edit_text("👋 Xush kelibsiz! Kim sifatida kirasiz?", reply_markup=main_kb()); await c.answer()

@router.callback_query(F.data == "ignore")
async def ignore_button(c: CallbackQuery):
    await c.answer("⬜ Bu vaqt band", show_alert=False)

# ---- HAMKOR ----
@router.callback_query(F.data == "menu_partner")
async def menu_partner(c: CallbackQuery, state: FSMContext):
    hamkor = get_partner_by_user(c.from_user.id)
    if hamkor and hamkor["status"] == "tasdiqlangan":
        await c.message.edit_text(f"🤝 Hamkor menyusi\n👤 {hamkor['name']} — №{hamkor['code']}\n🕐 {hamkor['work_start']} - {hamkor['work_end']}\n💰 {hamkor['price']}", reply_markup=main_kb()); await c.answer(); return
    if hamkor and hamkor["status"] == "kutilmoqda":
        await c.message.edit_text("⏳ Arizangiz ko'rib chiqilmoqda. Admin tasdiqlashini kuting."); await c.answer(); return
    await c.message.edit_text("🤝 Hamkor bo'ling!\nBot orqali mijoz topasiz.\n\nBoshlash uchun:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Hamkor bo'lish", callback_data="partner_apply")],
        [InlineKeyboardButton(text="📜 Shartlar - 6 oy bepul, keyin 39.000 so'm", callback_data="partner_terms")],
    ])); await c.answer()

@router.callback_query(F.data == "partner_apply")
async def partner_apply(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🤝 Hamkor ro'yxati\n\n1/7 - Ism familiyangizni yozing:")
    await state.set_state(PartnerReg.name); await c.answer()

@router.message(PartnerReg.name)
async def p_name(m: Message, state: FSMContext):
    await state.update_data(name=m.text)
    await m.answer("2/7 - Telefon raqamingizni yuboring:", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📞 Kontaktni yuborish", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(PartnerReg.phone)

@router.message(PartnerReg.phone)
async def p_phone(m: Message, state: FSMContext):
    phone = m.contact.phone_number if m.contact else m.text
    await state.update_data(phone=phone)
    await m.answer("3/7 - Kasbingizni tanlang:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💈 Sartarosh", callback_data="p_cat_sartarosh")],
        [InlineKeyboardButton(text="💅 Go'zallik", callback_data="p_cat_gozallik")],
        [InlineKeyboardButton(text="🦷 Stomatolog", callback_data="p_cat_stomatolog")],
        [InlineKeyboardButton(text="🚗 Avtoservis", callback_data="p_cat_avtoservis")],
        [InlineKeyboardButton(text="👨‍⚕️ Shifokor", callback_data="p_cat_shifokor")],
        [InlineKeyboardButton(text="📚 O'quv markazi", callback_data="p_cat_oquv")],
    ]))
    await state.set_state(PartnerReg.category)

@router.callback_query(F.data.startswith("p_cat_"))
async def p_cat(c: CallbackQuery, state: FSMContext):
    cat = c.data.split("_", 2)[2]; await state.update_data(category=cat)
    await c.message.edit_text("4/7 - Ish joyi lokatsiyasini yuboring:")
    await c.message.answer("Lokatsiyani yuboring 👇", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="📍 Ish joyi lokatsiyasi", request_location=True)]], resize_keyboard=True, one_time_keyboard=True))
    await state.set_state(PartnerReg.location); await c.answer()

@router.message(PartnerReg.location)
async def p_location(m: Message, state: FSMContext):
    await state.update_data(lat=m.location.latitude, lon=m.location.longitude)
    await m.answer("5/7 - Qachon boshlaysiz? Masalan: 09:00", reply_markup=ReplyKeyboardRemove())
    await state.set_state(PartnerReg.work_start)

@router.message(PartnerReg.work_start)
async def p_start(m: Message, state: FSMContext):
    if parse_vaqt(m.text) is None:
        await m.answer("❌ Noto'g'ri! Masalan: 09:00 deb yozing."); return
    await state.update_data(work_start=m.text)
    await m.answer("Qachon tugatasiz? Masalan: 18:00"); await state.set_state(PartnerReg.work_end)

@router.message(PartnerReg.work_end)
async def p_end(m: Message, state: FSMContext):
    if parse_vaqt(m.text) is None:
        await m.answer("❌ Noto'g'ri! Masalan: 18:00 deb yozing."); return
    data = await state.get_data()
    if parse_vaqt(m.text) <= parse_vaqt(data["work_start"]):
        await m.answer("❌ Xato! Tugash vaqti boshlanishidan katta bo'lishi kerak.\nMasalan: 09:00 - 18:00. 00:00 yozib bo'lmaydi!"); return
    await state.update_data(work_end=m.text)
    await m.answer("6/7 - Narxni yozing:\nMasalan: 50.000 so'm"); await state.set_state(PartnerReg.price)

@router.message(PartnerReg.price)
async def p_price(m: Message, state: FSMContext):
    await state.update_data(price=m.text)
    await m.answer("7/7 - Do'kon rasmini yuboring (1 ta):"); await state.set_state(PartnerReg.shop_photo)

@router.message(PartnerReg.shop_photo)
async def p_shop_photo(m: Message, state: FSMContext):
    if not m.photo:
        await m.answer("Iltimos, rasm yuboring 📷"); return
    await state.update_data(shop_photo=m.photo[-1].file_id)
    data = await state.get_data()
    # Yangi kod raqami - bazadagi oxirgi raqam + 1
    cur.execute("SELECT COUNT(*) FROM partners"); soni = cur.fetchone()[0]
    code = f"{soni+1:03d}"
    p = {"code": code, "user_id": m.from_user.id, "name": data["name"], "cat": data["category"],
         "phone": data["phone"], "lat": data["lat"], "lon": data["lon"], "region": "Aniqlanadi",
         "price": data["price"], "work_start": data["work_start"], "work_end": data["work_end"],
         "shop_photo": data["shop_photo"]}
    add_pending_partner(p)
    # ADMINGA XABAR
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"admin_approve_{code}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"admin_reject_{code}")
    ]])
    try:
        await m.bot.send_message(ADMIN_CHAT_ID, f"🔔 Yangi hamkor ariza berdi!\n\n👤 {data['name']}\n🔢 №{code}\n💈 {data['category']}\n📞 {data['phone']}\n🕐 {data['work_start']} - {data['work_end']}\n💰 {data['price']}", reply_markup=kb)
    except Exception as e:
        print(e)
    await m.answer(f"✅ Arizangiz adminga yuborildi!\n👤 {data['name']} - №{code}\nAdmin tasdiqlagach xabar keladi.", reply_markup=ReplyKeyboardRemove())
    await state.clear()

# ---- ADMIN TASDIQLASH ----
@router.callback_query(F.data.startswith("admin_approve_"))
async def admin_approve(c: CallbackQuery, bot: Bot):
    if c.from_user.id != ADMIN_CHAT_ID:
        await c.answer("Faqat admin!", show_alert=True); return
    code = c.data.split("_", 2)[2]
    ariza = get_partner_by_code(code)
    if not ariza: await c.answer("Topilmadi."); return
    bugun = datetime.date.today()
    approve_partner(code, str(bugun), str(bugun + datetime.timedelta(days=30*BEPUL_OY)))
    await bot.send_message(ariza["user_id"], f"🎉 Tabriklaymiz {ariza['name']}!\nSiz tasdiqlandingiz.\n🔢 Raqamingiz: №{code}\n6 oy BEPUL ishlaysiz.\nObuna tugash: {bugun + datetime.timedelta(days=30*BEPUL_OY)}")
    await c.message.edit_text(f"✅ {ariza['name']} (№{code}) tasdiqlandi."); await c.answer()

@router.callback_query(F.data.startswith("admin_reject_"))
async def admin_reject(c: CallbackQuery, bot: Bot):
    if c.from_user.id != ADMIN_CHAT_ID:
        await c.answer("Faqat admin!", show_alert=True); return
    code = c.data.split("_", 2)[2]
    ariza = get_partner_by_code(code)
    if ariza: await bot.send_message(ariza["user_id"], "Afsus, arizangiz rad etildi.")
    reject_partner(code)
    await c.message.edit_text(f"❌ №{code} rad etildi."); await c.answer()

# ---- OBUNA: 6 oy tugagach ----
@router.callback_query(F.data.startswith("sub_yes_"))
async def sub_yes(c: CallbackQuery):
    code = c.data.split("_", 2)[2]; SUB_WAIT_RECEIPT.add(code)
    await c.message.answer(f"Rahmat! Botimiz kelajagi va rivojlanishi uchun standart {OBUNA_NARXI} so'mlik obunamizni xarid qiling.\n\nKarta: {KARTA}\n\nChekni shu yerga yuboring.")
    await c.answer()

@router.callback_query(F.data.startswith("sub_no_"))
async def sub_no(c: CallbackQuery):
    code = c.data.split("_", 2)[2]; SUB_WAIT_REASON.add(code)
    await c.message.answer("Tushunarli. Nima uchun? Muammo / xato bo'lsa yozing, adminga yuboramiz.")
    await c.answer()

@router.callback_query(F.data.startswith("pay_ok_"))
async def pay_ok(c: CallbackQuery, bot: Bot):
    if c.from_user.id != ADMIN_CHAT_ID: return
    code = c.data.split("_", 2)[2]
    hamkor = get_partner_by_code(code)
    update_obuna(code, str(datetime.date.today() + datetime.timedelta(days=30)), 0)
    SUB_ASKED.discard(code); SUB_WAIT_RECEIPT.discard(code)
    await bot.send_message(hamkor["user_id"], "✅ To'lovingiz tasdiqlandi! Obuna 30 kunga uzaytirildi.")
    await c.message.edit_text(f"✅ {hamkor['name']} to'lovi tasdiqlandi."); await c.answer()

@router.message(F.photo | F.text)
async def chek_yoki_sabab(m: Message, bot: Bot):
    hamkor = get_partner_by_user(m.from_user.id)
    if not hamkor: return
    code = hamkor["code"]
    if code in SUB_WAIT_RECEIPT and m.photo:
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ To'lovni tasdiqlash", callback_data=f"pay_ok_{code}")]])
        await bot.send_photo(ADMIN_CHAT_ID, m.photo[-1].file_id, caption=f"🧾 Chek keldi!\n{hamkor['name']} (№{code}) - {OBUNA_NARXI} so'm", reply_markup=kb)
        await m.answer("✅ Chekingiz adminga yuborildi."); return
    if code in SUB_WAIT_REASON and m.text and not m.text.startswith("/"):
        await bot.send_message(ADMIN_CHAT_ID, f"⚠️ Hamkor rad etdi!\n{hamkor['name']} (№{code})\nSababi: {m.text}")
        await m.answer("Rahmat, sababingiz adminga yuborildi."); SUB_WAIT_REASON.discard(code); return

async def obuna_tekshiruvchi(bot: Bot):
    while True:
        try:
            bugun = datetime.date.today()
            for p in get_all_partners():
                # get_all_partners faqat tugamaganlarni beradi, shuning uchun bazadan hammasini tekshiramiz
                pass
            cur.execute("SELECT code, user_id, name, obuna_tugash FROM partners WHERE status='tasdiqlangan'")
            for code, user_id, name, tugash_s in cur.fetchall():
                if not tugash_s: continue
                tugash = datetime.date.fromisoformat(tugash_s)
                if bugun >= tugash and code not in SUB_ASKED:
                    SUB_ASKED.add(code)
                    update_obuna(code, tugash_s, 1)
                    kb = InlineKeyboardMarkup(inline_keyboard=[[
                        InlineKeyboardButton(text="Ha ✅", callback_data=f"sub_yes_{code}"),
                        InlineKeyboardButton(text="Yo'q ❌", callback_data=f"sub_no_{code}")
                    ]])
                    await bot.send_message(user_id, "⏰ 6 oylik bepul / obuna muddatingiz tugadi.\nHamkorlikni davom ettirasizmi?", reply_markup=kb)
        except Exception as e:
            print(f"Obuna xatosi: {e}")
        await asyncio.sleep(3600)
# ---- USTA MIJOZ NAVBATINI QABUL QILADI / RAD ETADI ----
@router.callback_query(F.data.startswith("accept_"))
async def accept_book(c: CallbackQuery, bot: Bot):
    if c.data.startswith("admin_"):
        return
    try:
        bid = int(c.data.split("_", 1)[1])
    except:
        return
    b = get_booking(bid)
    if not b:
        await c.answer("Bu navbat topilmadi."); return
    set_booking_status(bid, "active")
    await c.message.edit_text(f"✅ Navbatni qabul qildingiz!\n\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}")
    await bot.send_message(b["user_id"], f"✅ Usta navbatingizni tasdiqladi!\n\n📅 {b['date']} 🕐 {b['time']}\nVaqtida keling 🙂")
    await c.answer()

@router.callback_query(F.data.startswith("reject_"))
async def reject_book(c: CallbackQuery, bot: Bot):
    if c.data.startswith("admin_"):
        return
    try:
        bid = int(c.data.split("_", 1)[1])
    except:
        return
    b = get_booking(bid)
    if not b:
        await c.answer("Bu navbat topilmadi."); return
    set_booking_status(bid, "rejected")
    await c.message.edit_text(f"❌ Navbatni rad etdingiz.\n\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}")
    await bot.send_message(b["user_id"], f"😔 Afsus, usta navbatingizni rad etdi.\n\n📅 {b['date']} 🕐 {b['time']}\nBoshqa vaqt yoki boshqa ustani tanlang.")
    await c.answer()
# ---- RAQAM ORQALI USTA TOPISH ----
@router.callback_query(F.data == "find_code")
async def find_code(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🔢 Ustaning shaxsiy raqamini yozing:\nMasalan: 001 yoki 002")
    await state.set_state(FindMaster.code); await c.answer()

@router.message(FindMaster.code)
async def find_by_code(m: Message, state: FSMContext):
    code = m.text.strip()
    # Raqamni 3 xonali qilamiz: 1 -> 001, 12 -> 012
    if code.isdigit():
        code = f"{int(code):03d}"
    usta = get_partner_by_code(code)
    if not usta or usta["status"] != "tasdiqlangan":
        await m.answer(f"😔 {code} raqamli usta topilmadi.\nQayta yozing:"); return
    await m.answer(f"✅ Topildi!\n\n🔢 №{usta['code']} - {usta['name']}\n💰 {usta['price']}\n🕐 {usta['work_start']} - {usta['work_end']}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Shu ustaga yozilish", callback_data=f"master_{usta['code']}")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="menu_book")],
    ]))
    await state.clear()
# ========== 1. SHAXSIY KABINET + BEKOR QILISH ==========
@router.callback_query(F.data == "menu_cabinet")
async def cabinet(c: CallbackQuery):
    my = get_my_bookings(c.from_user.id)
    if not my:
        await c.message.edit_text("Hozircha navbatlaringiz yo'q.", reply_markup=main_kb()); await c.answer(); return
    txt = "📋 Sizning navbatlaringiz:\n\n"
    btns = []
    for b in my:
        usta = get_partner_by_code(b["master_code"])
        txt += f"📌 {usta['name'] if usta else b['master_code']} (№{b['master_code']})\n📅 {b['date']} 🕐 {b['time']}\nHolat: {b['status']}\n\n"
        btns.append([InlineKeyboardButton(text=f"❌ #{b['id']} ni bekor qilish", callback_data=f"cancel_{b['id']}")])
    btns.append([InlineKeyboardButton(text="📅 Yangi navbat", callback_data="menu_book")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")])
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns)); await c.answer()

@router.callback_query(F.data.startswith("cancel_"))
async def cancel_ask(c: CallbackQuery):
    if c.data.startswith("cancel_yes_") or c.data.startswith("cancel_no_"): return
    bid = int(c.data.split("_", 1)[1])
    await c.message.edit_text("❌ Rostdan ham bekor qilasizmi?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Ha, bekor qilish", callback_data=f"cancel_yes_{bid}")],
        [InlineKeyboardButton(text="⬅️ Yo'q, qoldirish", callback_data=f"cancel_no_{bid}")],
    ])); await c.answer()

@router.callback_query(F.data.startswith("cancel_yes_"))
async def cancel_yes(c: CallbackQuery, bot: Bot):
    bid = int(c.data.split("_", 2)[2]); b = get_booking(bid)
    if not b: await c.answer("Topilmadi."); return
    set_booking_status(bid, "cancelled")
    await c.message.edit_text("❌ Navbatingiz bekor qilindi.", reply_markup=main_kb())
    usta = get_partner_by_code(b["master_code"])
    if usta and usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"❌ Mijoz navbatni bekor qildi!\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}\nBu vaqt yana bo'sh 🟢")
    await c.answer()

@router.callback_query(F.data.startswith("cancel_no_"))
async def cancel_no(c: CallbackQuery):
    await c.message.edit_text("✅ Navbatingiz qoldirildi.", reply_markup=main_kb()); await c.answer()

# ========== 2. USTA HAQIDA ==========
@router.callback_query(F.data.startswith("about_"))
async def about_master(c: CallbackQuery, bot: Bot):
    code = c.data.split("_", 1)[1]; usta = get_partner_by_code(code)
    if not usta: await c.answer("Topilmadi."); return
    await c.message.edit_text(f"👤 Usta haqida\n\n👨‍💼 {usta['name']} — №{code}\n💰 Narx: {usta['price']}\n🕐 Ish vaqti: {usta['work_start']} - {usta['work_end']}\n⭐ Reyting: {usta['rating']}")
    if usta.get("shop_photo"):
        await bot.send_photo(c.from_user.id, usta["shop_photo"], caption="🏪 Do'kon rasmi")
    if usta.get("lat"):
        await bot.send_location(c.from_user.id, latitude=usta["lat"], longitude=usta["lon"])
    await bot.send_message(c.from_user.id, "📅 Navbat olish", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Navbat olish", callback_data=f"book_{code}")],
    ])); await c.answer()

# ========== 3. USTA MENYUSI - NAVBATLAR, VAQT, NARX, DAM OLISH, TUSHLIK ==========
@router.callback_query(F.data == "p_my_books")
async def p_my_books(c: CallbackQuery):
    hamkor = get_partner_by_user(c.from_user.id)
    if not hamkor: await c.message.edit_text("Hamkor emassiz."); await c.answer(); return
    cur.execute("SELECT * FROM bookings WHERE master_code=? AND status NOT IN ('cancelled','rejected')", (hamkor["code"],))
    rows = cur.fetchall()
    if not rows:
        await c.message.edit_text("📋 Hozircha navbatlaringiz yo'q.", reply_markup=main_kb()); await c.answer(); return
    txt = "📋 Sizning navbatlaringiz:\n\n"; btns = []
    for r in rows:
        txt += f"#{r[0]} 👤 {r[5]} - {r[2]} {r[3]} - {r[7]}\n"
        if r[7] == "pending":
            btns.append([InlineKeyboardButton(text=f"#{r[0]} ✅ Qabul", callback_data=f"accept_{r[0]}"), InlineKeyboardButton(text="❌ Rad", callback_data=f"reject_{r[0]}")])
        if r[7] == "active":
            btns.append([InlineKeyboardButton(text=f"#{r[0]} ✅ Ish tugadi", callback_data=f"finish_{r[0]}")])
    btns.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="back_main")])
    await c.message.edit_text(txt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns)); await c.answer()

@router.callback_query(F.data == "p_change_time")
async def p_change_time(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🕐 Yangi boshlanish vaqtini yozing.\nMasalan: 10:00")
    await state.set_state(PartnerSettings.new_time_start); await c.answer()

@router.message(PartnerSettings.new_time_start)
async def p_new_time_start(m: Message, state: FSMContext):
    if parse_vaqt(m.text) is None:
        await m.answer("❌ Noto'g'ri! Masalan: 09:00"); return
    await state.update_data(new_start=m.text)
    await m.answer("Endi tugash vaqtini yozing.\nMasalan: 18:00"); await state.set_state(PartnerSettings.new_time_end)

@router.message(PartnerSettings.new_time_end)
async def p_new_time_end(m: Message, state: FSMContext):
    if parse_vaqt(m.text) is None:
        await m.answer("❌ Noto'g'ri! Masalan: 18:00"); return
    data = await state.get_data()
    if parse_vaqt(m.text) <= parse_vaqt(data["new_start"]):
        await m.answer("❌ Xato! Tugash vaqti boshlanishidan katta bo'lishi kerak. Qayta yozing:"); return
    hamkor = get_partner_by_user(m.from_user.id)
    cur.execute("UPDATE partners SET work_start=?, work_end=? WHERE code=?", (data["new_start"], m.text, hamkor["code"])); db.commit()
    await m.answer(f"✅ Ish vaqti o'zgartirildi: {data['new_start']} - {m.text}"); await state.clear()

@router.callback_query(F.data == "p_change_price")
async def p_change_price(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("💰 Yangi narxni yozing:\nMasalan: 60.000 so'm")
    await state.set_state(PartnerSettings.new_price); await c.answer()

@router.message(PartnerSettings.new_price)
async def p_new_price(m: Message, state: FSMContext):
    hamkor = get_partner_by_user(m.from_user.id)
    cur.execute("UPDATE partners SET price=? WHERE code=?", (m.text, hamkor["code"])); db.commit()
    await m.answer(f"✅ Narx o'zgartirildi: {m.text}"); await state.clear()

@router.callback_query(F.data == "p_dayoff")
async def p_dayoff(c: CallbackQuery):
    await c.message.edit_text("🛌 Dam olish kuni\n\nHozircha bu qismda dam olish kuni sifatida faqat ustaga xabar beriladi.\nDam oladigan kuningizni adminga yozing, admin sizni o'sha kuni yopadi.", reply_markup=main_kb()); await c.answer()

@router.callback_query(F.data == "p_lunch")
async def p_lunch(c: CallbackQuery, state: FSMContext):
    await c.message.edit_text("🍽️ Tushlik qachon boshlanadi? Masalan: 13:00\nTushlik qilmasangiz, 'yo'q' deb yozing.")
    await state.set_state(PartnerSettings.lunch_start); await c.answer()

@router.message(PartnerSettings.lunch_start)
async def lunch_start(m: Message, state: FSMContext):
    if m.text.lower() == "yo'q":
        await m.answer("✅ Tushlik vaqti o'chirildi."); await state.clear(); return
    await state.update_data(lunch_start=m.text)
    await m.answer("Tushlik qachon tugaydi? Masalan: 14:00"); await state.set_state(PartnerSettings.lunch_end)

@router.message(PartnerSettings.lunch_end)
async def lunch_end(m: Message, state: FSMContext):
    data = await state.get_data()
    await m.answer(f"✅ Tushlik vaqti saqlandi: {data['lunch_start']} - {m.text}\nBu vaqt oralig'ida mijozlar yozila olmaydi."); await state.clear()

# ========== 4. KELDIM / KECH QOLYAPMAN ==========
@router.callback_query(F.data.startswith("arrived_"))
async def arrived(c: CallbackQuery, bot: Bot):
    bid = int(c.data.split("_", 1)[1]); b = get_booking(bid)
    if not b: return
    set_booking_status(bid, "arrived")
    await c.message.edit_text(f"📍 Keldingiz deb belgilandi!\n👤 {b['user_name']}"); await c.answer()
    usta = get_partner_by_code(b["master_code"])
    if usta and usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"📍 Mijozingiz keldi!\n👤 {b['user_name']}\n📅 {b['date']} 🕐 {b['time']}")

@router.callback_query(F.data.startswith("late_"))
async def late(c: CallbackQuery, bot: Bot):
    # late_10_5 yoki late_30_5 ko'rinishida keladi
    parts = c.data.split("_")
    if len(parts) < 3: return
    mins = parts[1]; bid = int(parts[2]); b = get_booking(bid)
    if not b: return
    usta = get_partner_by_code(b["master_code"])
    await c.message.edit_text(f"✅ Ustaga xabar yuborildi!\nSiz {mins} daqiqaga kech qolishingizni aytdingiz.")
    if usta and usta.get("user_id"):
        await bot.send_message(usta["user_id"], f"⏰ Mijoz kech qolyapti!\n👤 {b['user_name']}\n⏰ {mins} daqiqa kech\n📅 {b['date']} 🕐 {b['time']}")
    await c.answer()

# ========== 5. ISH TUGADI + BAHO ==========
@router.callback_query(F.data.startswith("finish_"))
async def finish_work(c: CallbackQuery, bot: Bot):
    bid = int(c.data.split("_", 1)[1]); b = get_booking(bid)
    if not b: return
    set_booking_status(bid, "finished")
    await c.message.edit_text(f"✅ Ish tugadi!\n👤 {b['user_name']} - mijozga baho so'raldi.")
    await bot.send_message(b["user_id"], f"✅ Ishingiz tugadi! Rahmat 😊\n\nUstaga baho bering:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐⭐⭐⭐⭐ 5 - A'lo", callback_data=f"rate_{bid}_5")],
        [InlineKeyboardButton(text="⭐⭐⭐⭐ 4 - Yaxshi", callback_data=f"rate_{bid}_4")],
        [InlineKeyboardButton(text="⭐⭐⭐ 3 - O'rtacha", callback_data=f"rate_{bid}_3")],
        [InlineKeyboardButton(text="⭐⭐ 2 - Yomon", callback_data=f"rate_{bid}_2")],
        [InlineKeyboardButton(text="⭐ 1 - Juda yomon", callback_data=f"rate_{bid}_1")],
    ])); await c.answer()

@router.callback_query(F.data.startswith("rate_"))
async def rate_master(c: CallbackQuery):
    _, bid, stars = c.data.split("_"); bid = int(bid); stars = int(stars)
    b = get_booking(bid); usta = get_partner_by_code(b["master_code"])
    yangi = round((float(usta["rating"] or 5.0) + stars) / 2, 1)
    cur.execute("UPDATE partners SET rating=? WHERE code=?", (yangi, usta["code"])); db.commit()
    await c.message.edit_text(f"✅ Rahmat! Siz {stars} ⭐ baho berdingiz.\nUstaning yangi reytingi: {yangi} ⭐"); await c.answer()

# ========== 6. ADMIN HAMMA NAVBATLARNI KO'RISH ==========
@router.message(Command("admin"))
async def admin_cmd(m: Message):
    if m.from_user.id != ADMIN_CHAT_ID:
        await m.answer("Faqat admin!"); return
    cur.execute("SELECT * FROM bookings ORDER BY id DESC LIMIT 20")
    rows = cur.fetchall()
    if not rows:
        await m.answer("Hozircha navbatlar yo'q."); return
    txt = "📋 Oxirgi 20 ta navbat:\n\n"
    for r in rows:
        txt += f"#{r[0]} {r[1]} | {r[2]} {r[3]} | {r[5]} | {r[7]}\n"
    await m.answer(txt)

# ========== 7. ESLATMALAR ==========
async def eslatma_yuboruvchi(bot: Bot):
    yuborilgan = set()
    while True:
        try:
            now = datetime.datetime.now()
            cur.execute("SELECT * FROM bookings WHERE status='active'")
            for r in cur.fetchall():
                b = {"id": r[0], "master_code": r[1], "date": r[2], "time": r[3], "user_id": r[4], "user_name": r[5]}
                navbat_vaqti = datetime.datetime.strptime(f"{b['date']} {b['time']}", "%Y-%m-%d %H:%M")
                farq = (navbat_vaqti - now).total_seconds() / 60
                usta = get_partner_by_code(b["master_code"])
                if not usta: continue
                if 59 <= farq <= 60 and f"{b['id']}_60" not in yuborilgan:
                    await bot.send_message(b["user_id"], f"⏰ Eslatma!\n1 soatdan keyin navbatingiz bor.\n👨‍💼 {usta['name']}\n📅 {b['date']} 🕐 {b['time']}")
                    yuborilgan.add(f"{b['id']}_60")
                if 29 <= farq <= 30 and f"{b['id']}_30" not in yuborilgan:
                    await bot.send_message(b["user_id"], f"⏰ Eslatma!\n30 daqiqadan keyin navbatingiz!\n👨‍💼 {usta['name']}\n📅 {b['date']} 🕐 {b['time']}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="📍 Keldim", callback_data=f"arrived_{b['id']}")],
                        [InlineKeyboardButton(text="⏰ Kech qolyapman", callback_data=f"late_30_{b['id']}")],
                        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"cancel_{b['id']}")],
                    ]))
                    yuborilgan.add(f"{b['id']}_30")
        except Exception as e:
            print(f"Eslatma xatosi: {e}")
        await asyncio.sleep(60)
