import os, asyncio, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher
from config import TOKEN
from database import init_db
from handlers import router, obuna_tekshiruvchi, eslatma_yuboruvchi

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot ishlayapti!")
    def log_message(self, *args): pass

def run_web():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
threading.Thread(target=run_web, daemon=True).start()

async def main():
    init_db()
    bot = Bot(token=TOKEN); dp = Dispatcher(); dp.include_router(router)
    asyncio.create_task(obuna_tekshiruvchi(bot))
asyncio.create_task(eslatma_yuboruvchi(bot))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
