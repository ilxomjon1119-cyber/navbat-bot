import asyncio
import os
import sqlite3
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_USERNAME = "@ilxomjon1119"
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
TRIAL_DAYS = 180  # 6 oy bepul
MONTHLY_PRICE = 39000

if not TOKEN:
    raise RuntimeError("Telegram token sozlanmagan")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Render uchun web server
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot ishlayapti!")
    def log_message(self, *args):
        pass

def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()

threading.Thread(target=run_web, daemon=True).start()

# ===== VILOYAT VA TUMANLAR =====
REGIONS = {
    "Toshkent shahri": ["Chilonzor", "Yunusobod", "Mirzo Ulug'bek", "Mirobod", "Sergeli", "Shayxontohur", "Uchtepa", "Olmazor", "Yakkasaroy", "Bektemir", "Yangihayot"],
    "Toshkent viloyati": ["Chirchiq", "Angren", "Bekobod", "Olmaliq", "Yangiyo'l", "Bo'ka", "Parkent", "Qibray", "Zangiota", "Chinoz"],
    "Samarqand": ["Samarqand shahri", "Bulung'ur", "Jomboy", "Kattaqo'rg'on", "Urgut", "Payariq", "Ishtixon", "Narpay"],
    "Farg'ona": ["Farg'ona shahri", "Qo'qon", "Marg'ilon", "Quva", "Farg'ona tumani", "Dang'ara", "Beshariq", "Rishton"],
    "Namangan": ["Namangan shahri", "Chust", "Kosonsoy", "Pop", "Uchqo'rg'on", "To'raqo'rg'on", "Mingbuloq"],
    "Andijon": ["Andijon shahri", "Shahrixon", "Asaka", "Xonobod", "Baliqchi", "Jalaquduq", "Qo'rg'ontepa", "Marhamat"],
}
REGION_LIST = list(REGIONS.keys())

conn = sqlite3.connect("navbat.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS barbers (
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    region TEXT,
    district TEXT,
    price TEXT,
    photo TEXT,
    status TEXT DEFAULT 'pending',
    created_at TEXT,
    trial_end TEXT,
    paid_until TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    barber_id INTEGER,
    region TEXT,
    district TEXT,
    service TEXT,
    booking_time TEXT,
    status TEXT DEFAULT 'new'
)
""")
conn.commit()

states = {}

def make_keyboard(items, back=True):
    kb = []
    for i in range(0, len(items), 2):
        row = [KeyboardButton(text=items[i])]
        if i+1 < len(items):
            row.append(KeyboardButton(text=items[i+1]))
        kb.append(row)
    if back:
        kb.append([KeyboardButton(text="🔙 Orqaga")])
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="💈 Mijozman")],
        [KeyboardButton(text="✂️ Men sartaroshman")],
        [KeyboardButton(text="ℹ️ Biz haqimizda")]
    ],
    resize_keyboard=True
)

@dp.message(CommandStart())
async def start(message: Message):
    states.pop(message.from_user.id, None)
    await message.answer("Assalomu alaykum! NAVBAT ga xush kelibsiz.\n\nSiz kimsiz?", reply_markup=main_menu)

@dp.message(F.text == "ℹ️ Biz haqimizda")
async def about(message: Message):
    await message.answer("NAVBAT — shaharlararo sartaroshlar platformasi.\nMijozlar sartarosh topadi, sartaroshlar mijoz topadi.")

@dp.message(F.text == "🔙 Orqaga")
async def back(message: Message):
    states.pop(message.from_user.id, None)
    await message.answer("Bosh menyu:", reply_markup=main_menu)

@dp.message(F.text == "✂️ Men sartaroshman")
async def barber_start(message: Message):
    uid = message.from_user.id
    cursor.execute("SELECT status, trial_end FROM barbers WHERE user_id=?", (uid,))
    row = cursor.fetchone()
    if row:
        if row[0] == 'pending':
            await message.answer("So'rovingiz ko'rib chiqilmoqda. Admin tasdiqlashini kuting.")
            return
        if row[0] == 'approved':
            await message.answer(f"Siz allaqachon ro'yxatdansiz! ✅\n6 oylik bepul muddat tugashi: {row[1]}\nBuyurtmalar shu yerga keladi.")
            return
        if row[0] == 'blocked':
            await message.answer("Profilingiz to'lov qilinmagani uchun vaqtincha yopilgan.\nAdmin: " + ADMIN_USERNAME)
            return
    states[uid] = {"step": "barber_name"}
    await message.answer("Zo'r! Keling ro'yxatdan o'tamiz.\n\nIsmingizni yozing (masalan: Ali aka):")

@dp.message(F.text == "💈 Mijozman")
async def client_start(message: Message):
    states[message.from_user.id] = {"step": "client_region"}
    await message.answer("Viloyatni tanlang:", reply_markup=make_keyboard(REGION_LIST))

@dp.message()
async def handle_all(message: Message):
    uid = message.from_user.id
    text = message.text or ""
    st = states.get(uid)
    if not st:
        return

    # SARTAROSH: ism
    if st.get("step") == "barber_name":
        st["name"] = text
        st["step"] = "barber_region"
        await message.answer("Viloyatni tanlang:", reply_markup=make_keyboard(REGION_LIST))
        return

    # SARTAROSH: viloyat
    if st.get("step") == "barber_region":
        if text not in REGIONS:
            await message.answer("Iltimos, tugmadan tanlang.")
            return
        st["region"] = text
        st["step"] = "barber_district"
        await message.answer(f"{text} — Shahar / tumanni tanlang:", reply_markup=make_keyboard(REGIONS[text]))
        return

    # SARTAROSH: tuman
    if st.get("step") == "barber_district":
        if text not in REGIONS.get(st["region"], []):
            await message.answer("Iltimos, ro'yxatdan tanlang.")
            return
        st["district"] = text
        st["step"] = "barber_price"
        await message.answer("Soch olish narxingizni yozing (masalan: 50000):", reply_markup=ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True))
        return

    # SARTAROSH: narx
    if st.get("step") == "barber_price":
        st["price"] = text
        st["step"] = "barber_photo"
        await message.answer("Endi ishingiz rasmini yuboring (o'tkazish uchun 'O'tkazish' deb yozing):")
        return

    # SARTAROSH: rasm
    if st.get("step") == "barber_photo":
        photo_id = message.photo[-1].file_id if message.photo else ""
        now = datetime.now()
        trial_end = (now + timedelta(days=TRIAL_DAYS)).strftime("%Y-%m-%d")
        cursor.execute("INSERT OR REPLACE INTO barbers (user_id, name, region, district, price, photo, status, created_at, trial_end) VALUES (?,?,?,?,?,?,?,?,?)",
            (uid, st["name"], st["region"], st["district"], st["price"], photo_id, "pending", now.strftime("%Y-%m-%d"), trial_end))
        conn.commit()
        states.pop(uid, None)
        await message.answer("✅ So'rovingiz yuborildi!\n\nAdmin tasdiqlagach, sizga 6 oy bepul muddat boshlanadi.", reply_markup=main_menu)
        if ADMIN_ID != 0:
            try:
                kb = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_{uid}"),
                     InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_{uid}")]
                ])
                await bot.send_message(ADMIN_ID, f"🔔 Yangi sartarosh!\n\n👤 {st['name']}\n📍 {st['region']} - {st['district']}\n💰 {st['price']} so'm\n🆔 {uid}", reply_markup=kb)
            except Exception as e:
                print(e)
        return

    # MIJOZ: viloyat
    if st.get("step") == "client_region":
        if text not in REGIONS:
            return
        st["region"] = text
        st["step"] = "client_district"
        await message.answer(f"{text} — Shahar / tumanni tanlang:", reply_markup=make_keyboard(REGIONS[text]))
        return

    # MIJOZ: tuman
    if st.get("step") == "client_district":
        if text not in REGIONS.get(st["region"], []):
            return
        st["district"] = text
        cursor.execute("SELECT user_id, name, price FROM barbers WHERE region=? AND district=? AND status='approved'", (st["region"], st["district"]))
        barbers = cursor.fetchall()
        if not barbers:
            await message.answer(f"{st['district']} da hozircha sartarosh yo'q. Tez orada qo'shiladi!", reply_markup=main_menu)
            states.pop(uid, None)
            return
        kb = []
        st["barbers_map"] = {}
        for b_id, b_name, b_price in barbers:
            label = f"{b_name} - {b_price} so'm"
            st["barbers_map"][label] = b_id
            kb.append([KeyboardButton(text=label)])
        kb.append([KeyboardButton(text="🔙 Orqaga")])
        st["step"] = "client_barber"
        await message.answer("Sartaroshni tanlang:", reply_markup=ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True))
        return

    # MIJOZ: sartarosh
    if st.get("step") == "client_barber":
        barber_id = st["barbers_map"].get(text)
        if not barber_id:
            await message.answer("Iltimos, ro'yxatdan tanlang.")
            return
        st["barber_id"] = barber_id
        st["step"] = "client_service"
        await message.answer("Xizmatni tanlang:", reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Soch olish")], [KeyboardButton(text="Soqol olish")], [KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True))
        return

    # MIJOZ: xizmat
    if st.get("step") == "client_service":
        if text not in ["Soch olish", "Soqol olish"]:
            return
        st["service"] = text
        st["step"] = "client_time"
        await message.answer("Vaqtni tanlang:", reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="10:00"), KeyboardButton(text="11:00")],
                      [KeyboardButton(text="12:00"), KeyboardButton(text="13:00")],
                      [KeyboardButton(text="14:00"), KeyboardButton(text="15:00")],
                      [KeyboardButton(text="🔙 Orqaga")]], resize_keyboard=True))
        return

    # MIJOZ: vaqt
    if st.get("step") == "client_time":
        if text not in ["10:00", "11:00", "12:00", "13:00", "14:00", "15:00"]:
            return
        cursor.execute("INSERT INTO bookings (user_id, barber_id, region, district, service, booking_time) VALUES (?,?,?,?,?,?)",
            (uid, st["barber_id"], st["region"], st["district"], st["service"], text))
        conn.commit()
        try:
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="✅ Qabul qilish", callback_data=f"accept_{uid}"),
                 InlineKeyboardButton(text="❌ Rad etish", callback_data=f"deny_{uid}")]
            ])
            await bot.send_message(st["barber_id"], f"🔔 Yangi buyurtma!\n\n📍 {st['region']} - {st['district']}\n✂️ {st['service']}\n🕒 {text}\n👤 Mijoz: @{message.from_user.username or uid}", reply_markup=kb)
        except:
            pass
        await message.answer(f"✅ Buyurtmangiz sartaroshga yuborildi!\n\n📍 {st['region']} - {st['district']}\n✂️ {st['service']}\n🕒 {text}", reply_markup=main_menu)
        states.pop(uid, None)
        return

@dp.callback_query(F.data.startswith("approve_"))
async def approve_barber(cb: CallbackQuery):
    if ADMIN_ID != 0 and cb.from_user.id != ADMIN_ID:
        await cb.answer("Faqat admin!")
        return
    barber_id = int(cb.data.split("_")[1])
    cursor.execute("UPDATE barbers SET status='approved' WHERE user_id=?", (barber_id,))
    conn.commit()
    await cb.message.edit_text(cb.message.text + "\n\n✅ TASDIQLANDI")
    await bot.send_message(barber_id, "🎉 Tabriklayman! Profilingiz tasdiqlandi!\n\nSizga 6 oy bepul muddat boshlandi.\nEndi mijozlar sizni ko'radi.")
    await cb.answer("Tasdiqlandi!")

@dp.callback_query(F.data.startswith("reject_"))
async def reject_barber(cb: CallbackQuery):
    barber_id = int(cb.data.split("_")[1])
    cursor.execute("DELETE FROM barbers WHERE user_id=?", (barber_id,))
    conn.commit()
    await cb.message.edit_text(cb.message.text + "\n\n❌ RAD ETILDI")
    await bot.send_message(barber_id, "Afsus, so'rovingiz rad etildi. Admin: " + ADMIN_USERNAME)
    await cb.answer("Rad etildi!")

@dp.callback_query(F.data.startswith("accept_"))
async def accept_booking(cb: CallbackQuery):
    client_id = int(cb.data.split("_")[1])
    await cb.message.edit_text(cb.message.text + "\n\n✅ QABUL QILINDI")
    await bot.send_message(client_id, "✅ Buyurtmangiz sartarosh tomonidan qabul qilindi!")
    await cb.answer("Qabul qildingiz!")

@dp.callback_query(F.data.startswith("deny_"))
async def deny_booking(cb: CallbackQuery):
    client_id = int(cb.data.split("_")[1])
    await cb.message.edit_text(cb.message.text + "\n\n❌ RAD ETILDI")
    await bot.send_message(client_id, "❌ Sartarosh buyurtmani rad etdi. Boshqa sartaroshni tanlang.")
    await cb.answer("Rad etdingiz!")

async def check_trials():
    while True:
        await asyncio.sleep(3600)
        today = datetime.now().date()
        cursor.execute("SELECT user_id, trial_end, paid_until FROM barbers WHERE status='approved'")
        for uid, trial_end, paid_until in cursor.fetchall():
            try:
                trial_date = datetime.strptime(trial_end, "%Y-%m-%d").date() if trial_end else None
                if trial_date and (trial_date - today).days == 3 and not paid_until:
                    kb = InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="✅ Ha, to'lashga tayyorman", callback_data="pay_yes")],
                        [InlineKeyboardButton(text="📞 Admin bilan bog'lanish", callback_data="pay_admin")]
                    ])
                    await bot.send_message(uid, "👋 Assalomu alaykum!\n\nSizning 6 oylik bepul muddatingiz tugashiga 3 kun qoldi.\n\nIlova sizga yoqdimi? 😊\n\nYoqgan bo'lsa, loyihamiz kelajagi uchun oylik to'lovni to'lashga tayyormisiz? Atigi 39.000 so'm.", reply_markup=kb)
                if trial_date and today > trial_date and not paid_until:
                    cursor.execute("UPDATE barbers SET status='blocked' WHERE user_id=?", (uid,))
                    conn.commit()
                    await bot.send_message(uid, "6 oylik bepul muddat tugadi. Profilingiz vaqtincha yopildi. Admin: " + ADMIN_USERNAME)
            except Exception as e:
                print(e)

@dp.callback_query(F.data == "pay_yes")
async def pay_yes(cb: CallbackQuery):
    await cb.message.answer("Rahmat! 🙏\n\nTo'lov: 39.000 so'm\nKarta: [KARTA_RAQAM]\n\nTo'lov qilib, chekni shu yerga yuboring. Admin tasdiqlagach, profilingiz 1 oyga ochiladi.")
    await cb.answer()

@dp.callback_query(F.data == "pay_admin")
async def pay_admin(cb: CallbackQuery):
    await cb.message.answer(f"Admin bilan bog'laning: {ADMIN_USERNAME}")
    await cb.answer()

async def main():
    print("NAVBAT 3.0 ishga tushdi!")
    asyncio.create_task(check_trials())
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
