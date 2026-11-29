import os, time, requests
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask, jsonify, send_from_directory

try:                      # يقرأ المفتاح من ملف .env لو موجود (للتشغيل على جهازك)
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

API = "https://allratestoday.com/api/v1/bank-rates/eg/banquemisr"
KEY = os.environ.get("ALLRATES_API_KEY")
TTL = 30 * 60                                   # طلب جديد كل نصف ساعة كحد أدنى
TZ = ZoneInfo("Africa/Cairo")
WORK_DAYS = {6, 0, 1, 2, 3}                     # الأحد للخميس (الإثنين = 0 في بايثون)
OPEN, CLOSE = (9, 0), (15, 30)                  # من 9:00 ص إلى 3:30 م

BASE = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)   # لا نعرض أي ملف غير الصفحة الرئيسية
cache = {"t": 0, "data": None}

def in_hours(now=None):
    now = now or datetime.now(TZ)
    return now.weekday() in WORK_DAYS and OPEN <= (now.hour, now.minute) <= CLOSE

@app.get("/")
def home():
    return send_from_directory(BASE, "index.html")

@app.get("/api/rates")
def rates():
    closed = not in_hours()
    fresh = cache["data"] and time.time() - cache["t"] < TTL
    # خارج الدوام نعرض آخر أسعار محفوظة، إلا لو مفيش أسعار أصلًا فنطلب مرة واحدة
    if cache["data"] and (fresh or closed):
        return jsonify({**cache["data"], "closed": closed})
    if not KEY:
        return jsonify({"error": "المفتاح ALLRATES_API_KEY غير مضبوط"}), 500
    try:
        r = requests.get(API, headers={"Authorization": f"Bearer {KEY}"}, timeout=10)
        r.raise_for_status()
        cache.update(t=time.time(), data=r.json())
        return jsonify({**cache["data"], "closed": closed})
    except requests.RequestException:
        if cache["data"]:
            return jsonify({**cache["data"], "stale": True, "closed": closed})
        return jsonify({"error": "تعذر جلب الأسعار"}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
