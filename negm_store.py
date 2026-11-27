import http.server
import socketserver
import sqlite3
import json
import os
import re
import time
import uuid
from urllib.parse import unquote, quote

# ==============================================================================
# 1. إعدادات المتجر الأساسية (عدّل أي رقم أو رابط من هنا بسهولة)
# ==============================================================================
PORT = 8080

STORE_INFO = {
    "name": "NEGM STORE | نجم ستور",
    "whatsapp": "01042091016",
    "vodafone_cash": "01042091016",
    "etisalat_cash": "01130021760",
    "proofs_channel": "https://whatsapp.com/channel/0029VbDNWoqG3R3kvnLxli2e",
    "facebook_guarantee": "https://www.facebook.com/share/p/1DYJXPwX55/",
}

# ==============================================================================
# 2. قائمة الألعاب والتطبيقات والباقات (عدّل الأسعار أو أضف باقات من هنا)
# ملاحظة: لوضع لوجو حقيقي لأي لعبة، ضع صورتها في مجلد logos بنفس اسم logo_file
# ==============================================================================
GAMES_CATALOG = [
    {
        "id": "pubg_id",
        "category": "games",
        "title": "ببجي العالمية (شحن بالـ ID)",
        "subtitle": "PUBG Mobile Global • شحن فوري بالمعرّف",
        "badge": "شحن فوري بالـ ID ⚡",
        "logo_file": "pubg.png",
        "accent": "#f59e0b",
        "notice": "اكتب رقم الـ Player ID بدقة — الشحن فوري بدون الحاجة للدخول للحساب.",
        "fields": [
            {"name": "player_id", "label": "معرّف اللاعب (Player ID)", "type": "text", "placeholder": "مثال: 5123456789", "required": True}
        ],
        "packages": [
            {"name": "60 UC", "price": 60},
            {"name": "325 UC", "price": 260},
            {"name": "660 UC", "price": 510},
            {"name": "985 UC", "price": 770},
            {"name": "1320 UC", "price": 1010},
            {"name": "1800 UC", "price": 1220},
            {"name": "2460 UC", "price": 1730},
            {"name": "3850 UC", "price": 2380},
            {"name": "8100 UC", "price": 4780},
            {"name": "16200 UC", "price": 9430},
            {"name": "24300 UC", "price": 14250},
            {"name": "32400 UC", "price": 18890},
            {"name": "40500 UC", "price": 23580},
            {"name": "48600 UC", "price": 28260},
            {"name": "56700 UC", "price": 32900},
        ],
    },
    {
        "id": "pubg_qr",
        "category": "games",
        "title": "ببجي العالمية (أكونت QR)",
        "subtitle": "PUBG Mobile • شحن عبر كود QR بأمان",
        "badge": "أكونت QR ☑",
        "logo_file": "pubg_qr.png",
        "accent": "#eab308",
        "notice": "الشحن يتم عبر مسح كود QR بأمان تام بدون إيميل أو باسورد — بعد إرسال الطلب هيوصلك كود الـ QR على الواتساب فوراً لمسحه وتنفيذ الشحن.",
        "fields": [
            {"name": "account_ref", "label": "اسم الحساب داخل اللعبة أو الـ ID (للتأكيد)", "type": "text", "placeholder": "اكتب اسم حسابك أو الـ ID", "required": True}
        ],
        "packages": [
            {"name": "60 شدة", "price": 55},
            {"name": "325 شدة", "price": 255},
            {"name": "660 شدة", "price": 450},
            {"name": "975 شدة", "price": 680},
            {"name": "1300 شدة", "price": 880},
            {"name": "1800 شدة", "price": 1090},
            {"name": "3850 شدة", "price": 2200},
            {"name": "8100 شدة", "price": 4350},
            {"name": "برايم بلص (أول ما تشحنه بتاخد 660 شدة)", "price": 470, "tag": "عرض مميز 🔥"},
            {"name": "برايم عادي", "price": 110},
        ],
    },
    {
        "id": "ff_id",
        "category": "games",
        "title": "فري فاير (شحن بالـ ID)",
        "subtitle": "Free Fire • جواهر وبويا باس وعضويات",
        "badge": "شحن فوري طلقة ✅",
        "logo_file": "freefire.png",
        "accent": "#f97316",
        "notice": "متاح أي كمية ♥🔥 — الشحن فوري طلقة ✅ عبر الـ Player ID فقط.",
        "fields": [
            {"name": "player_id", "label": "معرّف اللاعب (Player ID)", "type": "text", "placeholder": "مثال: 2345678901", "required": True}
        ],
        "packages": [
            {"name": "110 جوهرة 💎", "price": 60},
            {"name": "231 جوهرة 💎", "price": 115},
            {"name": "341 جوهرة 💎", "price": 180},
            {"name": "391 جوهرة 💎", "price": 230},
            {"name": "451 جوهرة 💎", "price": 250},
            {"name": "583 جوهرة 💎", "price": 300},
            {"name": "814 جوهرة 💎", "price": 410},
            {"name": "1045 جوهرة 💎", "price": 520},
            {"name": "1188 جوهرة 💎", "price": 580},
            {"name": "1529 جوهرة 💎", "price": 750},
            {"name": "1771 جوهرة 💎", "price": 860},
            {"name": "2002 جوهرة 💎", "price": 980},
            {"name": "2420 جوهرة 💎", "price": 1150},
            {"name": "البويا باس (Booyah Pass)", "price": 70, "tag": "Booyah Pass 🔥"},
            {"name": "عضوية أسبوعية", "price": 125},
            {"name": "عضوية شهرية", "price": 550},
        ],
    },
    {
        "id": "ff_acc",
        "category": "games",
        "title": "فري فاير (شحن بالحساب)",
        "subtitle": "Free Fire Account • باقات مخفضة ودروبات",
        "badge": "خصم على الكميات 🎁",
        "logo_file": "freefire_acc.png",
        "accent": "#ef4444",
        "notice": "🎁 متاح خصم خاص على الكميات — بياناتك سرية ومشفرة وتُستخدم لتنفيذ الشحن فقط.",
        "fields": [
            {"name": "login_method", "label": "نوع الربط", "type": "select", "options": ["جوجل (Google)", "فيسبوك (Facebook)", "تويتر (Twitter / X)", "VK"], "required": True},
            {"name": "account_email", "label": "الإيميل أو رقم الهاتف", "type": "text", "placeholder": "اكتب إيميل أو رقم الحساب", "required": True},
            {"name": "account_password", "label": "كلمة المرور (Password)", "type": "password", "placeholder": "اكتب باسورد الحساب", "required": True},
        ],
        "packages": [
            {"name": "310 جوهرة 💎", "price": 150},
            {"name": "520 جوهرة 💎", "price": 220},
            {"name": "1060 جوهرة 💎", "price": 380},
            {"name": "2180 جوهرة 💎", "price": 760},
            {"name": "5600 جوهرة 💎", "price": 1900},
            {"name": "العضوية الأسبوعية", "price": 80},
            {"name": "العضوية الشهرية", "price": 380},
            {"name": "دروب 1$", "price": 50},
            {"name": "دروب 2$", "price": 100},
        ],
    },
    {
        "id": "efootball",
        "category": "games",
        "title": "بيس موبايل (eFootball)",
        "subtitle": "Konami ID • عروض الـ 10 أيام والأسعار الدائمة",
        "badge": "Konami ID ✅",
        "logo_file": "efootball.png",
        "accent": "#3b82f6",
        "notice": "الشحن عبر ربط Konami ID فقط ✅🔥 — أول تعامل كدا كدا هروق عليك ✅♥️",
        "fields": [
            {"name": "link_type", "label": "نوع الربط المتاح", "type": "readonly", "value": "Konami ID"},
            {"name": "device_type", "label": "نوع الجهاز", "type": "select", "options": ["Android", "iPhone"], "required": True},
            {"name": "konami_gmail", "label": "الجيميل (Gmail / Konami ID)", "type": "email", "placeholder": "example@gmail.com", "required": True},
            {"name": "konami_password", "label": "الباسوورد (Password)", "type": "password", "placeholder": "اكتب باسورد حساب كونامي", "required": True},
        ],
        "packages": [
            {"name": "500 كوينز (عرض 10 أيام)", "price": 195, "tag": "عرض 10 أيام 🔥"},
            {"name": "1500 كوينز (عرض 10 أيام)", "price": 495, "tag": "عرض 10 أيام 🔥"},
            {"name": "4500 كوينز (عرض 10 أيام)", "price": 1300, "tag": "عرض 10 أيام 🔥"},
            {"name": "باك الحضري (عرض 10 أيام)", "price": 40, "tag": "عرض 10 أيام 🔥"},
            {"name": "باك كاسياس", "price": 135},
            {"name": "باك سواريز", "price": 65},
            {"name": "100 كوينز", "price": 70},
            {"name": "300 كوينز", "price": 165},
            {"name": "500 كوينز (السعر الدائم)", "price": 280},
            {"name": "1000 كوينز", "price": 475},
            {"name": "2000 كوينز", "price": 900},
            {"name": "3000 كوينز", "price": 1350},
            {"name": "5000 كوينز", "price": 2170},
        ],
    },
    {
        "id": "mlbb",
        "category": "games",
        "title": "موبايل ليجند (MLBB)",
        "subtitle": "Mobile Legends: Bang Bang • جواهر وممرات",
        "badge": "شحن سريع ⚡",
        "logo_file": "mlbb.png",
        "accent": "#a855f7",
        "notice": "اكتب الـ User ID ورقم السيرفر Zone ID (الموجود بين قوسين بجانب الـ ID).",
        "fields": [
            {"name": "user_id", "label": "User ID (معرّف اللاعب)", "type": "text", "placeholder": "مثال: 123456789", "required": True},
            {"name": "zone_id", "label": "Zone ID (رقم السيرفر)", "type": "text", "placeholder": "مثال: 1234", "required": True},
        ],
        "packages": [
            {"name": "Weekly Diamond Pass (+100%)", "price": 95, "tag": "الأكثر طلباً 🔥"},
            {"name": "Twilight Pass", "price": 450},
            {"name": "50 + 50 جوهرة (ضعف)", "price": 70, "tag": "ضعف"},
            {"name": "150 + 150 جوهرة (ضعف)", "price": 155, "tag": "ضعف"},
            {"name": "250 + 250 جوهرة (ضعف)", "price": 245, "tag": "ضعف"},
            {"name": "500 + 500 جوهرة (ضعف)", "price": 490, "tag": "ضعف"},
            {"name": "42 جوهرة", "price": 50},
            {"name": "70 جوهرة", "price": 80},
            {"name": "140 جوهرة", "price": 150},
            {"name": "257 جوهرة", "price": 200},
            {"name": "284 جوهرة", "price": 285},
            {"name": "355 جوهرة", "price": 360},
            {"name": "429 جوهرة", "price": 420},
            {"name": "706 جوهرة", "price": 620},
            {"name": "1084 جوهرة", "price": 1050},
            {"name": "1446 جوهرة", "price": 1380},
            {"name": "2195 جوهرة", "price": 1850},
            {"name": "3688 جوهرة", "price": 3200},
            {"name": "7502 جوهرة", "price": 6900},
        ],
    },
    {
        "id": "roblox",
        "category": "games",
        "title": "روبلوكس (Roblox)",
        "subtitle": "Robux • شحن عبر اسم المستخدم فقط",
        "badge": "باليوزر فقط بدون باسورد 🔒",
        "logo_file": "roblox.png",
        "accent": "#10b981",
        "notice": "الشحن يتم عبر اسم المستخدم (Username) فقط بدون الحاجة لكلمة المرور نهائياً.",
        "fields": [
            {"name": "roblox_username", "label": "اسم المستخدم في روبلوكس (Username)", "type": "text", "placeholder": "اكتب اليوزر نيم بدقة (بدون باسورد)", "required": True}
        ],
        "packages": [
            {"name": "80 Robux", "price": 55},
            {"name": "400 Robux", "price": 265},
            {"name": "800 Robux", "price": 530},
            {"name": "1200 Robux", "price": 795},
            {"name": "1600 Robux", "price": 1060},
            {"name": "2000 Robux", "price": 1325},
            {"name": "2400 Robux", "price": 1590},
            {"name": "2800 Robux", "price": 1855},
            {"name": "3200 Robux", "price": 2120},
        ],
    },
    {
        "id": "tiktok",
        "category": "apps",
        "title": "عملات تيك توك (TikTok)",
        "subtitle": "TikTok Coins • شحن عبر اللينك أو QR Code",
        "badge": "أسرع شحن ⚡",
        "logo_file": "tiktok.png",
        "accent": "#ec4899",
        "notice": "الشحن يتم عن طريق اللينك أو مسح كود QR بأمان تام وبدون باسورد.",
        "fields": [
            {"name": "tiktok_method", "label": "طريقة الشحن", "type": "select", "options": ["عن طريق اللينك (Link)", "عن طريق QR Code"], "required": True},
            {"name": "tiktok_target", "label": "لينك الشحن أو اسم الحساب", "type": "text", "placeholder": "ضع اللينك أو اسم حسابك في تيك توك", "required": True},
        ],
        "packages": [
            {"name": "100 كوين", "price": 100},
            {"name": "350 كوين", "price": 220},
            {"name": "500 كوين", "price": 315},
            {"name": "700 كوين", "price": 440},
            {"name": "1000 كوين", "price": 600},
            {"name": "1500 كوين", "price": 900},
            {"name": "2500 كوين", "price": 1500},
            {"name": "3500 كوين", "price": 2100},
            {"name": "4500 كوين", "price": 2700},
            {"name": "5500 كوين", "price": 3300},
            {"name": "7000 كوين", "price": 4200},
            {"name": "8000 كوين", "price": 4800},
            {"name": "10000 كوين", "price": 6000},
            {"name": "15000 كوين", "price": 9000},
            {"name": "20000 كوين", "price": 12000},
            {"name": "25000 كوين", "price": 15000},
            {"name": "30000 كوين", "price": 18000},
            {"name": "35000 كوين", "price": 21000},
            {"name": "40000 كوين", "price": 24000},
            {"name": "45000 كوين", "price": 27000},
            {"name": "50000 كوين", "price": 30000},
            {"name": "60000 كوين", "price": 36000},
            {"name": "80000 كوين", "price": 48000},
            {"name": "100000 كوين", "price": 59000},
        ],
    },
]

# ==============================================================================
# 3. إعداد المسارات المحلية وقاعدة البيانات
# ==============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGOS_DIR = os.path.join(BASE_DIR, "logos")
RECEIPTS_DIR = os.path.join(BASE_DIR, "receipts")
DB_PATH = os.path.join(BASE_DIR, "negm_orders.db")
LOG_TXT_PATH = os.path.join(BASE_DIR, "orders_log.txt")

os.makedirs(LOGOS_DIR, exist_ok=True)
os.makedirs(RECEIPTS_DIR, exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT,
            created_at TEXT,
            game_id TEXT,
            game_title TEXT,
            package_name TEXT,
            price INTEGER,
            customer_whatsapp TEXT,
            payment_method TEXT,
            account_details TEXT,
            receipt_path TEXT
        )
    """)
    conn.commit()
    conn.close()


# ==============================================================================
# 4. محلل البيانات والملفات المرفوعة (متوافق مع كل إصدارات بايثون 3)
# ==============================================================================
def parse_multipart(body: bytes, content_type: str):
    fields = {}
    files = {}
    match = re.search(r'boundary=([^;]+)', content_type)
    if not match:
        return fields, files
    boundary = match.group(1).strip().strip('"').encode("utf-8")
    delimiter = b"--" + boundary
    parts = body.split(delimiter)
    for part in parts:
        if not part or part in (b"--\r\n", b"--", b"\r\n"):
            continue
        if part.startswith(b"\r\n"):
            part = part[2:]
        if part.endswith(b"\r\n"):
            part = part[:-2]
        if part == b"--":
            continue
        header_end = part.find(b"\r\n\r\n")
        if header_end == -1:
            continue
        raw_headers = part[:header_end].decode("utf-8", errors="replace")
        content = part[header_end + 4:]
        disp_match = re.search(r'Content-Disposition:\s*form-data;\s*name="([^"]+)"(?:;\s*filename="([^"]*)")?', raw_headers, re.I)
        if not disp_match:
            continue
        field_name = disp_match.group(1)
        filename = disp_match.group(2)
        if filename is not None:
            files[field_name] = {"filename": filename, "data": content}
        else:
            fields[field_name] = content.decode("utf-8", errors="replace").strip()
    return fields, files


# ==============================================================================
# 5. واجهة الموقع الكاملة (HTML + CSS + JS)
# ==============================================================================
HTML_PAGE = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NEGM STORE | نجم ستور لشحن الألعاب والتطبيقات</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #070b14;
      --bg-card: #0f172a;
      --bg-card-hover: #162038;
      --border: rgba(255, 255, 255, 0.08);
      --gold: #f59e0b;
      --gold-light: #fbbf24;
      --cyan: #38bdf8;
      --green: #10b981;
      --text: #f8fafc;
      --muted: #94a3b8;
    }
    body {
      position: relative;
      background: radial-gradient(circle at top right, rgba(23, 37, 84, 0.78) 0%, rgba(7, 11, 20, 0.88) 55%);
      color: var(--text);
      min-height: 100vh;
      line-height: 1.6;
    }
    body::before {
      content: "";
      position: fixed;
      inset: 0;
      z-index: -1;
      background: url("/logos/bg_banner.png") center center / cover no-repeat;
      opacity: 0.16;
      pointer-events: none;
    }
    a { text-decoration: none; color: inherit; }

    /* Navbar */
    .navbar {
      position: sticky; top: 0; z-index: 50;
      background: rgba(7, 11, 20, 0.88);
      backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--border);
      padding: 14px 20px;
    }
    .nav-inner {
      max-width: 1200px; margin: 0 auto;
      display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand-icon {
      width: 44px; height: 44px; border-radius: 12px;
      background: linear-gradient(135deg, var(--gold), #d97706);
      display: grid; place-items: center; font-size: 22px; font-weight: 900; color: #000;
      box-shadow: 0 0 20px rgba(245, 158, 11, 0.35);
    }
    .brand-title { font-size: 20px; font-weight: 900; letter-spacing: 0.5px; }
    .brand-sub { font-size: 12px; color: var(--gold-light); display: block; margin-top: -4px; }
    .nav-links { display: flex; gap: 10px; flex-wrap: wrap; }
    .btn-pill {
      padding: 8px 14px; border-radius: 999px; font-size: 13px; font-weight: 700;
      display: inline-flex; align-items: center; gap: 6px;
      border: 1px solid var(--border); background: rgba(255,255,255,0.04);
      transition: 0.2s;
    }
    .btn-pill:hover { transform: translateY(-2px); border-color: var(--gold); }
    .btn-wa { background: rgba(16, 185, 129, 0.15); border-color: rgba(16, 185, 129, 0.4); color: #34d399; }
    .btn-fb { background: rgba(59, 130, 246, 0.15); border-color: rgba(59, 130, 246, 0.4); color: #60a5fa; }

    /* Hero */
    .hero {
      max-width: 1200px; margin: 28px auto 16px; padding: 0 20px; text-align: center;
    }
    .hero-badge {
      display: inline-block; padding: 6px 16px; border-radius: 999px;
      background: rgba(245, 158, 11, 0.12); border: 1px solid rgba(245, 158, 11, 0.35);
      color: var(--gold-light); font-size: 13px; font-weight: 700; margin-bottom: 12px;
    }
    .hero h1 {
      font-size: clamp(26px, 4vw, 40px); font-weight: 900; margin-bottom: 10px;
      background: linear-gradient(to left, #fff, #fbbf24);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .hero p { color: var(--muted); max-width: 650px; margin: 0 auto 20px; font-size: 15px; }

    /* Payment Bar */
    .pay-bar {
      max-width: 900px; margin: 0 auto 26px; padding: 14px 18px;
      background: linear-gradient(135deg, rgba(15, 23, 42, 0.95), rgba(30, 41, 59, 0.8));
      border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 16px;
      display: flex; align-items: center; justify-content: center; gap: 14px; flex-wrap: wrap;
    }
    .pay-chip {
      background: rgba(0, 0, 0, 0.35); border: 1px solid var(--border);
      padding: 8px 14px; border-radius: 12px; display: flex; align-items: center; gap: 10px;
      font-size: 14px;
    }
    .copy-btn {
      background: var(--gold); color: #000; border: none; padding: 4px 10px;
      border-radius: 8px; font-weight: 800; font-size: 12px; cursor: pointer;
    }
    .copy-btn:hover { background: var(--gold-light); }

    /* Filter & Search */
    .controls {
      max-width: 1200px; margin: 0 auto 22px; padding: 0 20px;
      display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap;
    }
    .tabs { display: flex; gap: 8px; flex-wrap: wrap; }
    .tab {
      padding: 8px 18px; border-radius: 12px; border: 1px solid var(--border);
      background: var(--bg-card); color: var(--muted); font-weight: 700; cursor: pointer; transition: 0.2s;
    }
    .tab.active, .tab:hover { background: var(--gold); color: #000; border-color: var(--gold); }
    .search-box {
      padding: 10px 16px; border-radius: 12px; border: 1px solid var(--border);
      background: var(--bg-card); color: var(--text); min-width: 240px; outline: none;
    }
    .search-box:focus { border-color: var(--gold); }

    /* Grid */
    .grid {
      max-width: 1200px; margin: 0 auto 50px; padding: 0 20px;
      display: grid; grid-template-columns: repeat(auto-fill, minmax(265px, 1fr)); gap: 18px;
    }
    .card {
      background: var(--bg-card); border: 1px solid var(--border); border-radius: 18px;
      padding: 18px; cursor: pointer; transition: 0.25s; position: relative; overflow: hidden;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .card:hover {
      transform: translateY(-5px); background: var(--bg-card-hover);
      border-color: var(--gold); box-shadow: 0 12px 30px rgba(0, 0, 0, 0.45);
    }
    .card-top { display: flex; align-items: center; gap: 14px; margin-bottom: 12px; }
    .logo-wrap {
      width: 64px; height: 64px; border-radius: 16px; overflow: hidden; flex-shrink: 0;
      background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.1);
      display: grid; place-items: center;
    }
    .logo-wrap img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .card-badge {
      display: inline-block; font-size: 11px; font-weight: 800; padding: 3px 10px;
      border-radius: 999px; background: rgba(245, 158, 11, 0.14); color: var(--gold-light);
      margin-bottom: 6px;
    }
    .card h3 { font-size: 17px; font-weight: 800; line-height: 1.35; }
    .card-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
    .card-footer {
      margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between;
    }
    .price-start { font-size: 13px; color: var(--muted); }
    .price-start strong { color: var(--gold-light); font-size: 15px; }
    .order-cta {
      background: linear-gradient(135deg, var(--gold), #d97706);
      color: #000; font-weight: 800; font-size: 13px; padding: 6px 14px; border-radius: 10px;
    }

    /* Modal */
    .modal-backdrop {
      position: fixed; inset: 0; background: rgba(2, 6, 23, 0.85);
      backdrop-filter: blur(8px); z-index: 100; display: none;
      align-items: center; justify-content: center; padding: 16px; overflow-y: auto;
    }
    .modal-backdrop.open { display: flex; }
    .modal {
      background: #0f172a; border: 1px solid rgba(245, 158, 11, 0.3);
      border-radius: 22px; width: 100%; max-width: 720px; max-height: 92vh;
      overflow-y: auto; padding: 24px; position: relative;
      box-shadow: 0 25px 60px rgba(0, 0, 0, 0.7);
    }
    .close-modal {
      position: sticky; top: 0; float: left; background: rgba(255,255,255,0.08);
      border: none; color: #fff; width: 36px; height: 36px; border-radius: 10px;
      font-size: 18px; cursor: pointer;
    }
    .modal-header { display: flex; align-items: center; gap: 14px; margin-bottom: 14px; }
    .notice-box {
      background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3);
      color: #fde68a; padding: 10px 14px; border-radius: 12px; font-size: 13px;
      font-weight: 600; margin-bottom: 18px;
    }
    .section-label { font-size: 14px; font-weight: 800; color: var(--gold-light); margin-bottom: 10px; display: block; }
    .pkg-grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(185px, 1fr)); gap: 10px;
      margin-bottom: 20px; max-height: 270px; overflow-y: auto; padding-left: 4px;
    }
    .pkg-item {
      background: #1e293b; border: 2px solid transparent; border-radius: 12px;
      padding: 11px 12px; cursor: pointer; transition: 0.15s; position: relative;
    }
    .pkg-item:hover { border-color: rgba(245, 158, 11, 0.45); }
    .pkg-item.selected { border-color: var(--gold); background: rgba(245, 158, 11, 0.14); }
    .pkg-tag {
      display: inline-block; font-size: 10px; font-weight: 800; background: #dc2626;
      color: #fff; padding: 2px 7px; border-radius: 6px; margin-bottom: 4px;
    }
    .pkg-name { font-size: 13px; font-weight: 800; color: #fff; }
    .pkg-price { font-size: 15px; font-weight: 900; color: var(--gold-light); margin-top: 3px; }

    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-bottom: 16px; }
    @media (max-width: 600px) { .form-grid { grid-template-columns: 1fr; } }
    .field { display: flex; flex-direction: column; gap: 5px; }
    .field.full { grid-column: 1 / -1; }
    .field label { font-size: 13px; font-weight: 700; color: #cbd5e1; }
    .field input, .field select {
      background: #1e293b; border: 1px solid var(--border); color: #fff;
      padding: 10px 12px; border-radius: 10px; font-size: 14px; outline: none;
    }
    .field input:focus, .field select:focus { border-color: var(--gold); }
    .field input[readonly] { opacity: 0.75; cursor: not-allowed; }

    .transfer-guide {
      background: #0b1220; border: 1px dashed rgba(56, 189, 248, 0.4);
      padding: 12px 14px; border-radius: 12px; margin-bottom: 16px; font-size: 13px;
    }
    .submit-btn {
      width: 100%; padding: 14px; border: none; border-radius: 14px;
      background: linear-gradient(135deg, var(--gold), #d97706);
      color: #000; font-size: 16px; font-weight: 900; cursor: pointer; transition: 0.2s;
    }
    .submit-btn:hover { filter: brightness(1.08); }
    .submit-btn:disabled { opacity: 0.6; cursor: wait; }

    /* Success Box */
    .success-box { text-align: center; padding: 16px 8px; }
    .success-box h2 { color: #34d399; font-size: 24px; margin-bottom: 8px; }
    .wa-confirm-btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      margin-top: 16px; background: #10b981; color: #000; font-weight: 900;
      padding: 13px 22px; border-radius: 14px; font-size: 15px;
    }

    /* Footer */
    footer {
      border-top: 1px solid var(--border); padding: 24px 20px; text-align: center;
      color: var(--muted); font-size: 13px;
    }
  </style>
</head>
<body>

  <header class="navbar">
    <div class="nav-inner">
      <div class="brand">
        <div class="brand-icon" style="overflow:hidden;padding:0;">
  <img src="/logos/store_logo.png" alt="NEGM STORE" style="width:100%;height:100%;object-fit:cover;" onerror="this.outerHTML='🦅';" />
</div>
        <div>
          <span class="brand-title" id="storeName">NEGM STORE | نجم ستور</span>
          <span class="brand-sub">أسرع وأأمن شحن ألعاب وتطبيقات في مصر</span>
        </div>
      </div>
      <div class="nav-links">
        <a id="waTopLink" href="#" target="_blank" class="btn-pill btn-wa">💬 تواصل واتساب</a>
        <a id="proofsLink" href="#" target="_blank" class="btn-pill">✅ قناة إثباتات التسليم</a>
        <a id="fbLink" href="#" target="_blank" class="btn-pill btn-fb">👍 بوست الضمان</a>
      </div>
    </div>
  </header>

  <section class="hero">
    <div class="hero-badge">⚡ شحن فوري • أمان 100% • أفضل الأسعار في مصر</div>
    <h1>اشحن لعبتك المفضلة في ثواني مع نجم ستور</h1>
    <p>اختر اللعبة أو التطبيق، حدد الباقة المناسبة، حوّل على فودافون كاش أو اتصالات كاش وارفع صورة الإيصال ليتم التنفيذ فوراً.</p>

    <div class="pay-bar">
      <div class="pay-chip">
        <span>🔴 فودافون كاش: <strong id="vfNum">01042091016</strong></span>
        <button class="copy-btn" onclick="copyText('vfNum', this)">نسخ</button>
      </div>
      <div class="pay-chip">
        <span>🟢 اتصالات كاش: <strong id="etNum">01130021760</strong></span>
        <button class="copy-btn" onclick="copyText('etNum', this)">نسخ</button>
      </div>
    </div>
  </section>

  <div class="controls">
    <div class="tabs">
      <button class="tab active" onclick="setFilter('all', this)">الكل (8)</button>
      <button class="tab" onclick="setFilter('games', this)">🎮 الألعاب</button>
      <button class="tab" onclick="setFilter('apps', this)">📱 التطبيقات</button>
    </div>
    <input type="text" class="search-box" id="searchInput" placeholder="ابحث عن لعبة (ببجي، فري فاير، بيس...)" oninput="renderGrid()" />
  </div>

  <main class="grid" id="gamesGrid"></main>

  <!-- Order Modal -->
  <div class="modal-backdrop" id="orderModal" onclick="if(event.target===this) closeModal()">
    <div class="modal" id="modalContent"></div>
  </div>

  <footer>
    جميع الحقوق محفوظة © <strong>NEGM STORE | نجم ستور</strong> — للدعم والاستفسار: <span id="footerWa">01042091016</span>
  </footer>

  <script>
    const STORE_DATA = __STORE_DATA__;
    const STORE = STORE_DATA.store;
    const GAMES = STORE_DATA.games;

    document.getElementById("storeName").textContent = STORE.name;
    document.getElementById("vfNum").textContent = STORE.vodafone_cash;
    document.getElementById("etNum").textContent = STORE.etisalat_cash;
    document.getElementById("footerWa").textContent = STORE.whatsapp;
    document.getElementById("waTopLink").href = `https://wa.me/2${STORE.whatsapp}`;
    document.getElementById("proofsLink").href = STORE.proofs_channel;
    document.getElementById("fbLink").href = STORE.facebook_guarantee;

    let currentFilter = "all";
    let selectedGame = null;
    let selectedPkgIndex = 0;

    function fallbackSvg(game) {
      const icons = {
        pubg_id: "🪖", pubg_qr: "📲", ff_id: "🔥", ff_acc: "🛡️",
        efootball: "⚽", mlbb: "💎", roblox: "🟥", tiktok: "🎵"
      };
      const em = icons[game.id] || "🎮";
      const svg = `<svg xmlns='http://www.w3.org/2000/svg' width='120' height='120'>
        <defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
          <stop offset='0%' stop-color='${game.accent}'/><stop offset='100%' stop-color='#0f172a'/>
        </linearGradient></defs>
        <rect width='120' height='120' rx='24' fill='url(#g)'/>
        <text x='50%' y='56%' dominant-baseline='middle' text-anchor='middle' font-size='54'>${em}</text>
      </svg>`;
      return "data:image/svg+xml;utf8," + encodeURIComponent(svg);
    }

    function logoHtml(game) {
      return `<div class="logo-wrap">
        <img src="/logos/${game.logo_file}" alt="${game.title}" onerror="this.onerror=null;this.src='${fallbackSvg(game)}';" />
      </div>`;
    }

    function copyText(id, btn) {
      const val = document.getElementById(id).textContent.trim();
      navigator.clipboard.writeText(val);
      const old = btn.textContent;
      btn.textContent = "تم النسخ ✓";
      setTimeout(() => btn.textContent = old, 1500);
    }

    function setFilter(cat, el) {
      currentFilter = cat;
      document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
      el.classList.add("active");
      renderGrid();
    }

    function renderGrid() {
      const q = document.getElementById("searchInput").value.trim().toLowerCase();
      const grid = document.getElementById("gamesGrid");
      const list = GAMES.filter(g => {
        const matchCat = currentFilter === "all" || g.category === currentFilter;
        const matchQ = !q || g.title.toLowerCase().includes(q) || g.subtitle.toLowerCase().includes(q);
        return matchCat && matchQ;
      });
      grid.innerHTML = list.map(g => {
        const minPrice = Math.min(...g.packages.map(p => p.price));
        return `<div class="card" onclick="openGame('${g.id}')">
          <div>
            <div class="card-top">
              ${logoHtml(g)}
              <div>
                <span class="card-badge">${g.badge}</span>
                <h3>${g.title}</h3>
                <div class="card-sub">${g.subtitle}</div>
              </div>
            </div>
          </div>
          <div class="card-footer">
            <span class="price-start">تبدأ من <strong>${minPrice} ج.م</strong></span>
            <span class="order-cta">اشحن الآن ←</span>
          </div>
        </div>`;
      }).join("");
    }

    function openGame(gameId) {
      selectedGame = GAMES.find(g => g.id === gameId);
      selectedPkgIndex = 0;
      renderModalForm();
      document.getElementById("orderModal").classList.add("open");
    }

    function closeModal() {
      document.getElementById("orderModal").classList.remove("open");
    }

    function selectPkg(idx) {
      selectedPkgIndex = idx;
      document.querySelectorAll(".pkg-item").forEach((el, i) => {
        el.classList.toggle("selected", i === idx);
      });
      const pkg = selectedGame.packages[idx];
      document.getElementById("payAmountBadge").textContent = `${pkg.price} ج.م`;
    }

    function renderModalForm() {
      const g = selectedGame;
      const firstPkg = g.packages[0];
      const fieldsHtml = g.fields.map(f => {
        if (f.type === "select") {
          return `<div class="field">
            <label>${f.label}</label>
            <select name="${f.name}" required>
              ${f.options.map(o => `<option value="${o}">${o}</option>`).join("")}
            </select>
          </div>`;
        }
        if (f.type === "readonly") {
          return `<div class="field">
            <label>${f.label}</label>
            <input type="text" name="${f.name}" value="${f.value}" readonly />
          </div>`;
        }
        return `<div class="field">
          <label>${f.label}</label>
          <input type="${f.type}" name="${f.name}" placeholder="${f.placeholder || ''}" ${f.required ? 'required' : ''} />
        </div>`;
      }).join("");

      document.getElementById("modalContent").innerHTML = `
        <button class="close-modal" onclick="closeModal()">✕</button>
        <div class="modal-header">
          ${logoHtml(g)}
          <div>
            <h2 style="font-size:20px;font-weight:900;">${g.title}</h2>
            <p style="font-size:13px;color:var(--muted);">${g.subtitle}</p>
          </div>
        </div>
        <div class="notice-box">${g.notice}</div>

        <span class="section-label">1️⃣ اختر الباقة المطلوبة (${g.packages.length} باقة):</span>
        <div class="pkg-grid">
          ${g.packages.map((p, i) => `
            <div class="pkg-item ${i === 0 ? 'selected' : ''}" onclick="selectPkg(${i})">
              ${p.tag ? `<span class="pkg-tag">${p.tag}</span>` : ''}
              <div class="pkg-name">${p.name}</div>
              <div class="pkg-price">${p.price} ج.م</div>
            </div>
          `).join("")}
        </div>

        <form id="orderForm" onsubmit="submitOrder(event)">
          <span class="section-label">2️⃣ بيانات الشحن والتواصل:</span>
          <div class="form-grid">
            ${fieldsHtml}
            <div class="field">
              <label>رقم الواتساب الخاص بك (للتواصل والمتابعة)</label>
              <input type="tel" name="customer_whatsapp" placeholder="01xxxxxxxxx" required />
            </div>
            <div class="field">
              <label>وسيلة الدفع المستخدمة</label>
              <select name="payment_method" id="payMethodSelect" onchange="updatePayNumber()" required>
                <option value="فودافون كاش (${STORE.vodafone_cash})">فودافون كاش (${STORE.vodafone_cash})</option>
                <option value="اتصالات كاش (${STORE.etisalat_cash})">اتصالات كاش (${STORE.etisalat_cash})</option>
              </select>
            </div>
          </div>

          <div class="transfer-guide">
            💰 المبلغ المطلوب تحويله: <strong id="payAmountBadge" style="color:var(--gold-light);font-size:16px;">${firstPkg.price} ج.م</strong>
            على رقم: <strong id="activePayNum" style="color:#38bdf8;">${STORE.vodafone_cash}</strong>
            <br/>📸 بعد التحويل، ارفع صورة إيصال الدفع (سكرين شوت) بالأسفل:
          </div>

          <div class="field full" style="margin-bottom:16px;">
            <label>صورة إيصال التحويل (إجباري)</label>
            <input type="file" name="receipt" accept="image/*" required />
          </div>

          <button type="submit" class="submit-btn" id="submitBtn">تأكيد وإرسال الطلب الآن ✅</button>
        </form>
      `;
    }

    function updatePayNumber() {
      const val = document.getElementById("payMethodSelect").value;
      const num = val.includes("اتصالات") ? STORE.etisalat_cash : STORE.vodafone_cash;
      document.getElementById("activePayNum").textContent = num;
    }

    async function submitOrder(e) {
      e.preventDefault();
      const btn = document.getElementById("submitBtn");
      btn.disabled = true;
      btn.textContent = "جاري إرسال الطلب وحفظ الإيصال...";

      const form = e.target;
      const fd = new FormData(form);
      const pkg = selectedGame.packages[selectedPkgIndex];
      fd.append("game_id", selectedGame.id);
      fd.append("game_title", selectedGame.title);
      fd.append("package_name", pkg.name);
      fd.append("price", pkg.price);

      const detailsObj = {};
      selectedGame.fields.forEach(f => {
        detailsObj[f.label] = fd.get(f.name) || "";
      });
      fd.append("account_details", JSON.stringify(detailsObj, null, 0));

      try {
        const res = await fetch("/api/order", { method: "POST", body: fd });
        const data = await res.json();
        if (!res.ok || !data.ok) throw new Error(data.error || "حدث خطأ");

        const detailsLines = Object.entries(detailsObj).map(([k, v]) => `• ${k}: ${v}`).join("\n");
        const waMsg = encodeURIComponent(
          `السلام عليكم نجم ستور 🦅\n` +
          `تم تسجيل طلب جديد برقم: *${data.order_code}*\n` +
          `• القسم: ${selectedGame.title}\n` +
          `• الباقة: ${pkg.name} (${pkg.price} ج.م)\n` +
          `${detailsLines}\n` +
          `• وسيلة الدفع: ${fd.get("payment_method")}\n` +
          `• تم رفع صورة الإيصال على الموقع ✅`
        );

        document.getElementById("modalContent").innerHTML = `
          <button class="close-modal" onclick="closeModal()">✕</button>
          <div class="success-box">
            <div style="font-size:52px;margin-bottom:8px;">🎉</div>
            <h2>تم استلام طلبك بنجاح!</h2>
            <p style="color:var(--muted);">رقم الطلب المرجعي: <strong style="color:var(--gold-light);">${data.order_code}</strong></p>
            <p style="margin-top:8px;font-size:14px;">تم حفظ بيانات طلبك وصورة الإيصال بنجاح. اضغط على الزر بالأسفل لإرسال إشعار فوري على واتساب لتسريع التنفيذ:</p>
            <a class="wa-confirm-btn" href="https://wa.me/2${STORE.whatsapp}?text=${waMsg}" target="_blank">
              📲 إرسال تأكيد الطلب على واتساب الآن
            </a>
          </div>
        `;
      } catch (err) {
        alert("تعذر إرسال الطلب: " + err.message);
        btn.disabled = false;
        btn.textContent = "تأكيد وإرسال الطلب الآن ✅";
      }
    }

    renderGrid();
  </script>
</body>
</html>
"""


# ==============================================================================
# 6. سيرفر الويب المحلي الآمن (بدون أي لوحة تحكم على الإنترنت)
# ==============================================================================
class NegmStoreHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return  # إبقاء شاشة الكونسول نظيفة لعرض الطلبات الجديدة فقط

    def send_json(self, status_code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = unquote(self.path.split("?")[0])

        # الصفحة الرئيسية للمتجر
        if path == "/":
            payload_json = json.dumps({"store": STORE_INFO, "games": GAMES_CATALOG}, ensure_ascii=False)
            html_bytes = HTML_PAGE.replace("__STORE_DATA__", payload_json).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_bytes)))
            self.end_headers()
            self.wfile.write(html_bytes)
            return

        # عرض لوجوهات الألعاب من مجلد logos فقط (بحماية ضد اختراق المسارات)
        if path.startswith("/logos/"):
            safe_name = os.path.basename(path)
            ext = os.path.splitext(safe_name)[1].lower()
            allowed_mimes = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".svg": "image/svg+xml",
            }
            full_path = os.path.join(LOGOS_DIR, safe_name)
            if ext in allowed_mimes and os.path.isfile(full_path):
                with open(full_path, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", allowed_mimes[ext])
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path != "/api/order":
            self.send_json(404, {"ok": False, "error": "Not found"})
            return

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length <= 0 or content_length > 10 * 1024 * 1024:
            self.send_json(400, {"ok": False, "error": "حجم الملف غير مسموح (الحد الأقصى 10 ميجا)."})
            return

        content_type = self.headers.get("Content-Type", "")
        raw_body = self.rfile.read(content_length)
        fields, files = parse_multipart(raw_body, content_type)

        receipt = files.get("receipt")
        if not receipt or not receipt["data"]:
            self.send_json(400, {"ok": False, "error": "برجاء رفع صورة إيصال التحويل."})
            return

        orig_ext = os.path.splitext(receipt["filename"])[1].lower()
        if orig_ext not in (".png", ".jpg", ".jpeg", ".webp"):
            orig_ext = ".jpg"

        order_code = f"NEGM-{int(time.time()) % 100000}-{uuid.uuid4().hex[:4].upper()}"
        created_at = time.strftime("%Y-%m-%d %H:%M:%S")
        receipt_filename = f"{order_code}{orig_ext}"
        receipt_full_path = os.path.join(RECEIPTS_DIR, receipt_filename)

        with open(receipt_full_path, "wb") as f:
         f.write(receipt["data"])

     game_id = fields.get("game_id", "")
     game_title = fields.get("game_title", "")
     package_name = fields.get("package_name", "")
     price = int(fields.get("price", 0) or 0)
     customer_whatsapp = fields.get("customer_whatsapp", "")
     payment_method = fields.get("payment_method", "")
     account_details = fields.get("account_details", "{}")

     conn = sqlite3.connect(DB_PATH)
     c = conn.cursor()
     c.execute(
         """
         INSERT INTO orders (
             order_code, created_at, game_id, game_title, package_name,
             price, customer_whatsapp, payment_method, account_details, receipt_path
         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
         """,
         (
             order_code, created_at, game_id, game_title, package_name,
             price, customer_whatsapp, payment_method, account_details, receipt_full_path,
         ),
     )
     conn.commit()
     conn.close()

     summary = (
         f"\n{'='*55}\n"
         f"🔔 طلب جديد وصل الآن! [{order_code}] - {created_at}\n"
         f"🎮 اللعبة/التطبيق: {game_title}\n"
         f"📦 الباقة: {package_name} | السعر: {price} ج.م\n"
         f"📱 واتساب العميل: {customer_whatsapp}\n"
         f"💳 الدفع: {payment_method}\n"
         f"🔑 بيانات الحساب: {account_details}\n"
         f"🖼️ مكان الإيصال: receipts/{receipt_filename}\n"
         f"{'='*55}\n"
     )
     print(summary)
     with open(LOG_TXT_PATH, "a", encoding="utf-8") as log_f:
         log_f.write(summary)

     store_whatsapp = "201042091016"
     wa_message = (
         f"📱 واتساب العميل: {customer_whatsapp}\n"
         f"طلب جديد من NEGM STORE\n"
         f"رقم الطلب: {order_code}\n"
         f"اللعبة/التطبيق: {game_title}\n"
         f"الباقة: {package_name} | السعر: {price} ج.م\n"
         f"واتساب العميل: {customer_whatsapp}\n"
         f"الدفع: {payment_method}\n"
         f"بيانات الحساب: {account_details}"
     )
     whatsapp_url = f"https://wa.me/{store_whatsapp}?text={quote(wa_message)}"

     self.send_json(
         200,
         {
             "ok": True,
             "order_code": order_code,
             "whatsapp_url": whatsapp_url,
         },
     )

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
if __name__ == "__main__":
    init_db()
    print(f"🦅 {STORE_INFO['name']} يعمل الآن على: http://localhost:{PORT}")
    print(f"📁 مجلد اللوجوهات الحقيقية: {LOGOS_DIR}")
    print(f"🧾 مجلد الإيصالات وسجل الطلبات: {RECEIPTS_DIR} | orders_log.txt")
    print("🔒 الوضع الآمن مفعّل: لا توجد أي لوحة تحكم على الويب — كل التعديلات من الكود فقط.")
    server = ThreadingHTTPServer(("0.0.0.0", PORT), NegmStoreHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nتم إيقاف السيرفر.")