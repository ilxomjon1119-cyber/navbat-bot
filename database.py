import sqlite3

db = sqlite3.connect("bot.db", check_same_thread=False)
cur = db.cursor()

def init_db():
    cur.execute("""CREATE TABLE IF NOT EXISTS clients(
        user_id INTEGER PRIMARY KEY,
        name TEXT, phone TEXT, lat REAL, lon REAL, region TEXT
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS partners(
        code TEXT PRIMARY KEY,
        user_id INTEGER,
        name TEXT, cat TEXT, phone TEXT,
        lat REAL, lon REAL, region TEXT, price TEXT,
        work_start TEXT, work_end TEXT,
        shop_photo TEXT, rating REAL DEFAULT 5.0,
        status TEXT DEFAULT 'kutilmoqda',
        boshlanish TEXT, obuna_tugash TEXT, obuna_tugagan INTEGER DEFAULT 0
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        master_code TEXT, date TEXT, time TEXT,
        user_id INTEGER, user_name TEXT, phone TEXT,
        status TEXT DEFAULT 'pending'
    )""")
    db.commit()

def get_client(uid):
    cur.execute("SELECT name, phone, lat, lon, region FROM clients WHERE user_id=?", (uid,))
    r = cur.fetchone()
    if not r: return None
    return {"name": r[0], "phone": r[1], "lat": r[2], "lon": r[3], "region": r[4]}

def save_client(uid, name, phone, lat, lon, region):
    cur.execute("INSERT OR REPLACE INTO clients VALUES (?,?,?,?,?,?)",
                (uid, name, phone, lat, lon, region))
    db.commit()

def get_partner_by_code(code):
    cur.execute("SELECT * FROM partners WHERE code=?", (code,))
    r = cur.fetchone()
    if not r: return None
    return {
        "code": r[0], "user_id": r[1], "name": r[2], "cat": r[3],
        "phone": r[4], "lat": r[5], "lon": r[6], "region": r[7],
        "price": r[8], "work_start": r[9], "work_end": r[10],
        "shop_photo": r[11], "rating": r[12], "status": r[13],
        "boshlanish": r[14], "obuna_tugash": r[15], "obuna_tugagan": r[16]
    }

def get_partner_by_user(uid):
    cur.execute("SELECT * FROM partners WHERE user_id=?", (uid,))
    r = cur.fetchone()
    if not r: return None
    return get_partner_by_code(r[0])

def get_all_partners():
    cur.execute("SELECT * FROM partners WHERE status='tasdiqlangan' AND obuna_tugagan=0")
    return [get_partner_by_code(r[0]) for r in cur.fetchall()]

def add_pending_partner(p):
    cur.execute("""INSERT OR REPLACE INTO partners
        (code, user_id, name, cat, phone, lat, lon, region, price,
         work_start, work_end, shop_photo, rating, status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (p["code"], p["user_id"], p["name"], p["cat"], p["phone"],
         p["lat"], p["lon"], p["region"], p["price"],
         p["work_start"], p["work_end"], p["shop_photo"], 5.0, "kutilmoqda"))
    db.commit()

def approve_partner(code, boshlanish, obuna_tugash):
    cur.execute("UPDATE partners SET status='tasdiqlangan', boshlanish=?, obuna_tugash=?, obuna_tugagan=0 WHERE code=?",
                (boshlanish, obuna_tugash, code))
    db.commit()

def reject_partner(code):
    cur.execute("DELETE FROM partners WHERE code=?", (code,))
    db.commit()

def update_obuna(code, obuna_tugash, tugagan):
    cur.execute("UPDATE partners SET obuna_tugash=?, obuna_tugagan=? WHERE code=?",
                (obuna_tugash, tugagan, code))
    db.commit()

def add_booking(master_code, date, time, uid, name, phone):
    cur.execute("INSERT INTO bookings (master_code, date, time, user_id, user_name, phone, status) VALUES (?,?,?,?,?,?,?)",
                (master_code, date, time, uid, name, phone, "pending"))
    db.commit()
    return cur.lastrowid

def get_booking(bid):
    cur.execute("SELECT * FROM bookings WHERE id=?", (bid,))
    r = cur.fetchone()
    if not r: return None
    return {"id": r[0], "master_code": r[1], "date": r[2], "time": r[3],
            "user_id": r[4], "user_name": r[5], "phone": r[6], "status": r[7]}

def set_booking_status(bid, status):
    cur.execute("UPDATE bookings SET status=? WHERE id=?", (status, bid))
    db.commit()

def get_busy_times(code, date):
    cur.execute("SELECT time FROM bookings WHERE master_code=? AND date=? AND status IN ('pending','active','arrived')", (code, date))
    return [r[0] for r in cur.fetchall()]

def get_my_bookings(uid):
    cur.execute("SELECT * FROM bookings WHERE user_id=? AND status NOT IN ('cancelled','rejected')", (uid,))
    return [{"id": r[0], "master_code": r[1], "date": r[2], "time": r[3], "status": r[7]} for r in cur.fetchall()]
