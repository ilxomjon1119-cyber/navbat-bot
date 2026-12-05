import math
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

CATEGORIES = {
    "sartarosh": "💈 Sartaroshxona",
    "gozallik": "💅 Go'zallik saloni",
    "stomatolog": "🦷 Stomatolog",
    "avtoservis": "🚗 Avtoservis",
    "shifokor": "👨‍⚕️ Shifokor",
    "oquv": "📚 O'quv markazi",
}
HAFTA = {0:"Dushanba",1:"Seshanba",2:"Chorshanba",3:"Payshanba",4:"Juma",5:"Shanba",6:"Yakshanba"}

def main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Mijozlar uchun", callback_data="menu_client")],
        [InlineKeyboardButton(text="🤝 Hamkorlik uchun", callback_data="menu_partner")],
    ])

def parse_vaqt(txt):
    try:
        h, m = txt.strip().split(":")
        h, m = int(h), int(m)
        if not (0 <= h <= 23 and 0 <= m <= 59): return None
        return h*60+m
    except:
        return None

def vaqtlar_royxati(start, end, slot=45):
    b = parse_vaqt(start); e = parse_vaqt(end)
    if b is None or e is None or e <= b:
        return []  # 09:00-00:00 xatosi shu yerda to'xtatiladi
    nat = []
    cur = b
    while cur + slot <= e:
        nat.append(f"{cur//60:02d}:{cur%60:02d}")
        cur += slot
    return nat

def masofa_km(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = math.radians(lat2-lat1); dlon = math.radians(lon2-lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dlon/2)**2
    return 2*R*math.asin(math.sqrt(a))

def yaqin_hamkorlar(lat, lon, partners):
    nat = []
    for p in partners:
        km = masofa_km(lat, lon, p["lat"], p["lon"])
        if km <= 20:
            p2 = p.copy(); p2["km"] = round(km, 1); nat.append(p2)
    nat.sort(key=lambda x: x["km"])
    return nat
