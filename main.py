
import asyncio
import os
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import os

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
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("Telegram token sozlanmagan")

bot = Bot(token=TOKEN)
dp = Dispatcher()

conn = sqlite3.connect("navbat.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    city TEXT,
    business TEXT,
    service TEXT,
    booking_time TEXT
)
""")
conn.commit()

users = {}

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📅 Navbat olish")],
        [KeyboardButton(text="ℹ️ Biz haqimizda")]
    ],
    resize_keyboard=True
)

city_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Toshkent")],
        [KeyboardButton(text="Andijon")],
        [KeyboardButton(text="Shahrixon")]
    ],
    resize_keyboard=True
)


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Assalomu alaykum! NAVBAT xizmatiga xush kelibsiz.",
        reply_markup=main_menu
    )


@dp.message(F.text == "ℹ️ Biz haqimizda")
async def about(message: Message):
    await message.answer(
        "NAVBAT — xizmatlarga oldindan navbat olish platformasi."
    )


@dp.message(F.text == "📅 Navbat olish")
async def booking_start(message: Message):
    await message.answer(
        "Shahringizni tanlang:",
        reply_markup=city_menu
    )


@dp.message(F.text.in_(["Toshkent", "Andijon", "Shahrixon"]))
async def choose_city(message: Message):
    users[message.from_user.id] = {"city": message.text}

    await message.answer(
        "Biznesni tanlang:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="NAVBAT Barber")]],
            resize_keyboard=True
        )
    )


@dp.message(F.text == "NAVBAT Barber")
async def choose_business(message: Message):
    uid = message.from_user.id

    if uid not in users:
        await message.answer("Avval /start ni bosing.")
        return

    users[uid]["business"] = message.text

    await message.answer(
        "Xizmatni tanlang:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Soch olish")],
                [KeyboardButton(text="Soqol olish")]
            ],
            resize_keyboard=True
        )
    )


@dp.message(F.text.in_(["Soch olish", "Soqol olish"]))
async def choose_service(message: Message):
    uid = message.from_user.id

    if uid not in users:
        await message.answer("Avval /start ni bosing.")
        return

    users[uid]["service"] = message.text

    await message.answer(
        "Vaqtni tanlang:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="10:00"), KeyboardButton(text="11:00")],
                [KeyboardButton(text="12:00"), KeyboardButton(text="13:00")],
                [KeyboardButton(text="14:00"), KeyboardButton(text="15:00")]
            ],
            resize_keyboard=True
        )
    )


@dp.message(F.text.in_(["10:00", "11:00", "12:00", "13:00", "14:00", "15:00"]))
async def save_booking(message: Message):
    uid = message.from_user.id

    if uid not in users:
        await message.answer("Avval /start ni bosing.")
        return

    data = users[uid]

    cursor.execute(
        """
        INSERT INTO bookings
        (user_id, city, business, service, booking_time)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            uid,
            data["city"],
            data["business"],
            data["service"],
            message.text
        )
    )

    conn.commit()

    await message.answer(
        "✅ Navbatingiz saqlandi!\n\n"
        f"📍 Shahar: {data['city']}\n"
        f"🏢 Biznes: {data['business']}\n"
        f"✂️ Xizmat: {data['service']}\n"
        f"🕒 Vaqt: {message.text}",
        reply_markup=main_menu
    )

    del users[uid]


async def main():
    print("NAVBAT demo bot ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
