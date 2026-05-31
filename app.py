from flask import Flask, request, render_template_string, session, redirect, url_for, jsonify, send_file
import json
import random
import string
import os
from datetime import datetime, timedelta
import requests

app = Flask(__name__)
app.secret_key = "gapino_super_secret_key_123"

# ==========================================
# تنظیمات مسیر فایل‌ها برای Railway (آدرس‌های نسبی)
# ==========================================
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_FILE = os.path.join(BASE_DIR, "gapino_database.json")
TG_DB_FILE = os.path.join(BASE_DIR, "telegram_db.json") # اصلاح مسیر دیتابیس ربات

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'receipts')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

BOT_TOKEN = "8837612683:AAEWNSvo7EW-r_RUn00534xu8QpNwX1ivig"

# ==========================================
# توابع دیتابیس
# ==========================================
def init_db():
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump({"users": {}, "web_promos": {"WELCOME": {"discount": 20, "limit": 100, "used": 0}}}, f, ensure_ascii=False, indent=4)

def load_db():
    init_db()
    with open(DB_FILE, 'r', encoding='utf-8') as f:
        db = json.load(f)
        if "web_promos" in db:
            for k, v in db["web_promos"].items():
                if isinstance(v, int): db["web_promos"][k] = {"discount": v, "limit": 100, "used": 0}
        return db

def save_db(data):
    with open(DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load_tg_db():
    if os.path.exists(TG_DB_FILE):
        with open(TG_DB_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"users": {}, "promos": {}}

def save_tg_db(data):
    with open(TG_DB_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# ==========================================
# استایل‌ها و اسکریپت‌های مشترک (کاملاً ریسپانسیو و با کنتراست بالا)
# ==========================================
COMMON_CSS = """
    @import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
    * { font-family: 'Vazirmatn', sans-serif !important; box-sizing: border-box; }
    
    /* تنظیمات رنگی جدید برای جداسازی کامل بک‌گراند از کارت‌ها */
    :root { 
        --primary: #0088cc; --gold: #f39c12; --dark-gold: #e67e22; 
        --bg: #e9ecef; /* رنگ پس‌زمینه سایت (طوسی-آبی بسیار روشن) */
        --card-bg: #ffffff; /* رنگ کارت‌ها (سفید خالص) */
        --text-main: #2d3436; --text-muted: #636e72; 
        --card-border: #ced4da; /* حاشیه دور کارت‌ها */
        --telegram: #2AABEE; --bale: #36C684; 
        --header-bg1: #0088cc; --header-bg2: #005f99; 
        --success: #27ae60; --danger: #e74c3c; 
    }
    [data-theme="dark"] { 
        --bg: #090e17; /* رنگ پس‌زمینه تم تاریک (بسیار تیره) */
        --card-bg: #162032; /* رنگ کارت‌ها در تم تاریک (روشن‌تر از پس‌زمینه) */
        --text-main: #f1f5f9; --text-muted: #94a3b8; 
        --card-border: #1e293b; 
        --header-bg1: #0b1120; --header-bg2: #090e17; 
    }
    
    body { background-color: var(--bg); color: var(--text-main); margin: 0; line-height: 1.6; display: flex; flex-direction: column; min-height: 100vh; overflow-x: hidden; transition: background-color 0.5s ease, color 0.5s ease; }
    
    header { text-align: center; padding: 4rem 1rem 6rem 1rem; background: linear-gradient(135deg, var(--header-bg1), var(--header-bg2)); color: white; box-shadow: 0 4px 15px rgba(0,0,0,0.15); position: relative; transition: 0.5s ease; }
    header h1 { margin: 0; font-size: 3rem; letter-spacing: -1px; text-shadow: 0 2px 10px rgba(0,0,0,0.2); }
    header p { font-size: 1.2rem; opacity: 0.9; margin-top: 15px; max-width: 600px; margin-left: auto; margin-right: auto; line-height: 1.8; color: #ffffff !important; }
    
    .status-container { display: flex; justify-content: center; gap: 15px; margin-top: 20px; flex-wrap: wrap; }
    .status-badge { background: rgba(0,0,0,0.2); padding: 5px 15px; border-radius: 20px; font-size: 0.85rem; display: flex; align-items: center; gap: 8px; border: 1px solid rgba(255,255,255,0.1); backdrop-filter: blur(5px); }
    .dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; animation: pulse 2s infinite; }
    .dot.green { background-color: #2ecc71; box-shadow: 0 0 10px #2ecc71; }
    @keyframes pulse { 0% { transform: scale(0.95); opacity: 0.8; } 50% { transform: scale(1.1); opacity: 1; } 100% { transform: scale(0.95); opacity: 0.8; } }

    .theme-toggle { position: absolute; top: 20px; left: 20px; background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.2); border-radius: 50%; width: 45px; height: 45px; cursor: pointer; display: flex; justify-content: center; align-items: center; font-size: 1.4rem; transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); z-index: 100; outline: none; }
    .theme-toggle:hover { transform: rotate(30deg) scale(1.1); }
    
    .auth-btn-header { position: absolute; top: 20px; right: 20px; background: white; color: var(--header-bg1); padding: 8px 15px; border-radius: 8px; text-decoration: none; font-weight: bold; font-size: 0.9rem; transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); box-shadow: 0 4px 10px rgba(0,0,0,0.1); z-index: 100; }
    .auth-btn-header:hover { background: var(--gold); color: white; transform: translateY(-2px); }
    
    .footer-links { display: flex; justify-content: center; gap: 20px; margin-top: 20px; border-top: 1px dashed var(--card-border); padding-top: 15px; flex-wrap: wrap; }
    .footer-links a { color: var(--text-muted); text-decoration: none; font-size: 0.9rem; transition: 0.3s; }
    .footer-links a:hover { color: var(--primary); }

    .faq-container { background: var(--card-bg); border-radius: 16px; padding: 2.5rem 2rem; margin: 2rem auto 4rem auto; max-width: 900px; border: 1px solid var(--card-border); box-shadow: 0 10px 30px rgba(0,0,0,0.05); transition: 0.5s ease; width: 95%; }
    .faq-container h3 { text-align: center; font-size: 1.8rem; margin-top: 0; color: var(--primary); margin-bottom: 2rem; }
    .faq-item { border-bottom: 1px solid var(--card-border); overflow: hidden; }
    .faq-item:last-child { border-bottom: none; }
    .faq-question { padding: 18px 10px; cursor: pointer; font-weight: bold; display: flex; justify-content: space-between; align-items: center; color: var(--text-main); font-size: 1.05rem; transition: all 0.3s ease; }
    .faq-question:hover { color: var(--primary); background: rgba(0,136,204,0.02); }
    .faq-icon { font-size: 1.2rem; color: var(--primary); transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1); }
    .faq-answer { max-height: 0; overflow: hidden; transition: max-height 0.5s cubic-bezier(0.4, 0, 0.2, 1), padding 0.5s cubic-bezier(0.4, 0, 0.2, 1); padding: 0 20px; color: var(--text-muted); font-size: 0.95rem; line-height: 1.8; }
    
    .swal2-popup { font-family: 'Vazirmatn', sans-serif !important; border-radius: 15px !important; }
    
    @media (max-width: 768px) { 
        .auth-btn-header { top: 15px; right: 15px; font-size: 0.85rem; padding: 6px 12px; transform: none; bottom: auto; left: auto; position: absolute; } 
        .theme-toggle { top: 15px; left: 15px; width: 38px; height: 38px; font-size: 1.2rem; }
        header { padding-top: 5rem; padding-bottom: 5rem; }
        header h1 { font-size: 2.2rem; }
        .faq-container { margin: 2rem auto 3rem auto; padding: 1.5rem; width: 92%; } 
    }
"""

COMMON_JS = """
    <script src="https://cdn.jsdelivr.net/npm/sweetalert2@11"></script>
    <script>
    const savedTheme = localStorage.getItem('gapino_theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    function toggleTheme() {
        const htmlElement = document.documentElement;
        const themeBtn = document.getElementById('theme-btn');
        if (htmlElement.getAttribute('data-theme') === 'dark') {
            htmlElement.setAttribute('data-theme', 'light'); localStorage.setItem('gapino_theme', 'light'); themeBtn.innerText = '☀️';
        } else {
            htmlElement.setAttribute('data-theme', 'dark'); localStorage.setItem('gapino_theme', 'dark'); themeBtn.innerText = '🌙';
        }
    }
    window.onload = () => {
        const themeBtn = document.getElementById('theme-btn');
        if(themeBtn) themeBtn.innerText = document.documentElement.getAttribute('data-theme') === 'dark' ? '🌙' : '☀️';
        
        const urlParams = new URLSearchParams(window.location.search);
        if (urlParams.get('status') === 'success') {
            Swal.fire({ icon: 'success', title: 'عالی! 🎉', text: 'سفارش با موفقیت ثبت شد و در صف بررسی قرار گرفت.', confirmButtonColor: '#27ae60', confirmButtonText: 'متوجه شدم' }).then(() => { window.history.replaceState({}, document.title, window.location.pathname); });
        }
        if (urlParams.get('status') === 'error') {
            Swal.fire({ icon: 'error', title: 'خطا ❌', text: 'مشکلی در پردازش سفارش رخ داد.', confirmButtonColor: '#e74c3c', confirmButtonText: 'بستن' }).then(() => { window.history.replaceState({}, document.title, window.location.pathname); });
        }
    }
    function toggleFaq(element) {
        const answer = element.nextElementSibling;
        const icon = element.querySelector('.faq-icon');
        if(answer.style.maxHeight) {
            answer.style.maxHeight = null;
            answer.style.padding = "0 20px";
            icon.style.transform = "rotate(0deg)";
        } else {
            answer.style.maxHeight = answer.scrollHeight + 40 + "px";
            answer.style.padding = "10px 20px 20px 20px";
            icon.style.transform = "rotate(135deg)";
        }
    }
    </script>
"""

# ==========================================
# صفحه اصلی سایت (لندینگ پیج - مینیمال و بدون تکرار)
# ==========================================
@app.route('/')
def home():
    auth_button = '<a href="/dashboard" class="auth-btn-header">👤 پنل کاربری</a>' if 'username' in session else '<a href="/login" class="auth-btn-header">ورود / ثبت‌نام</a>'
    
    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>گپینو | دستیار هوش مصنوعی</title>
        {COMMON_JS}
        <style>
            {COMMON_CSS}
            .hero-buttons {{ display: flex; justify-content: center; gap: 15px; margin-top: 25px; flex-wrap: wrap; }}
            .btn-hero {{ padding: 12px 25px; border-radius: 10px; font-weight: bold; text-decoration: none; font-size: 1.1rem; transition: 0.3s; display: inline-flex; align-items: center; gap: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.2); }}
            .btn-hero.gold {{ background: var(--gold); color: #0f172a; border: 2px solid var(--gold); }}
            .btn-hero.gold:hover {{ background: transparent; color: var(--gold); transform: translateY(-3px); }}
            .btn-hero.outline {{ background: transparent; color: white; border: 2px solid white; }}
            .btn-hero.outline:hover {{ background: white; color: var(--header-bg1); transform: translateY(-3px); }}
            
            .features-grid {{ max-width: 1100px; margin: -3rem auto 3rem auto; padding: 0 15px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; position: relative; z-index: 10; }}
            .feature-box {{ background: var(--card-bg); padding: 30px 20px; border-radius: 15px; text-align: center; box-shadow: 0 10px 30px rgba(0,0,0,0.05); border: 1px solid var(--card-border); transition: 0.3s; }}
            .feature-box:hover {{ transform: translateY(-5px); border-color: var(--primary); box-shadow: 0 15px 40px rgba(0,136,204,0.1); }}
            .feature-icon {{ font-size: 3rem; margin-bottom: 15px; display: inline-block; }}
            .feature-box h3 {{ color: var(--primary); margin: 0 0 10px 0; font-size: 1.2rem; }}
            .feature-box p {{ color: var(--text-muted); font-size: 0.95rem; margin: 0; line-height: 1.6; }}
            
            .how-it-works {{ text-align: center; padding: 2rem 15px 4rem 15px; max-width: 1000px; margin: 0 auto; }}
            .how-it-works h2 {{ color: var(--text-main); font-size: 2rem; margin-bottom: 30px; }}
            .steps-container {{ display: flex; justify-content: space-between; gap: 20px; flex-wrap: wrap; }}
            .step-card {{ flex: 1; min-width: 250px; background: transparent; border: 2px dashed var(--card-border); padding: 25px; border-radius: 15px; text-align: center; }}
            .step-number {{ width: 40px; height: 40px; background: var(--primary); color: white; border-radius: 50%; display: flex; justify-content: center; align-items: center; font-weight: bold; font-size: 1.2rem; margin: 0 auto 15px auto; }}
            .step-card h4 {{ color: var(--text-main); margin: 0 0 10px 0; }}
            .step-card p {{ color: var(--text-muted); font-size: 0.9rem; margin: 0; }}
            
            .cta-section {{ background: linear-gradient(135deg, rgba(243,156,18,0.1), rgba(230,126,34,0.1)); border-top: 1px solid rgba(243,156,18,0.2); border-bottom: 1px solid rgba(243,156,18,0.2); padding: 4rem 15px; text-align: center; margin-bottom: 3rem; }}
            .cta-section h2 {{ color: var(--text-main); font-size: 2.2rem; margin: 0 0 15px 0; }}
            .cta-section p {{ color: var(--text-muted); font-size: 1.1rem; margin-bottom: 25px; }}
            
            footer {{ background-color: var(--card-bg); border-top: 1px solid var(--card-border); padding: 2rem 1rem; text-align: center; margin-top: auto; }}
            
            @media (max-width: 768px) {{ 
                .features-grid {{ grid-template-columns: 1fr; margin-top: -2.5rem; }} 
                .cta-section h2 {{ font-size: 1.8rem; }}
            }}
        </style>
    </head>
    <body>
        <header>
            {auth_button}
            <button id="theme-btn" class="theme-toggle" onclick="toggleTheme()"></button>
            <h1>گپینو (Gapino)</h1>
            <p>دستیار هوشمند شما در تلگرام و بله. بدون نیاز به فیلترشکن، مقاله‌نویسی کن، جزوه‌هایت را خلاصه کن و جواب هر سوالی را سریع بگیر.</p>
            
            <div class="hero-buttons">
                <a href="/plans" class="btn-hero gold">💳 مشاهده تعرفه‌ها</a>
                <a href="https://t.me/Gapino_AI_bot" target="_blank" class="btn-hero outline">🚀 ورود به تلگرام</a>
            </div>
            
            <div class="status-container">
                <div class="status-badge"><span class="dot green"></span> ربات تلگرام: فعال و آنلاین</div>
                <div class="status-badge"><span class="dot green"></span> ربات بله: فعال و آنلاین</div>
            </div>
        </header>
        
        <div class="features-grid">
            <div class="feature-box">
                <div class="feature-icon">📄</div>
                <h3>کالبدشکافی فایل‌ها</h3>
                <p>کافیست فایل PDF یا Word جزوه خود را به ربات بفرستید تا در چند ثانیه آن را تحلیل و خلاصه کند.</p>
            </div>
            <div class="feature-box">
                <div class="feature-icon">🎭</div>
                <h3>شخصی‌سازی لحن</h3>
                <p>ربات را مجبور کنید با لحن طنز، آکادمیک یا کاملاً خودمونی و دوستانه با شما صحبت کند.</p>
            </div>
            <div class="feature-box">
                <div class="feature-icon">⚡</div>
                <h3>بدون قطعی و پرسرعت</h3>
                <p>متصل به قدرتمندترین موتورهای هوش مصنوعی گوگل (Gemini)، همیشه در دسترس.</p>
            </div>
        </div>
        
        <div class="how-it-works">
            <h2>چگونه کار می‌کند؟</h2>
            <div class="steps-container">
                <div class="step-card">
                    <div class="step-number">۱</div>
                    <h4>ربات را استارت کن</h4>
                    <p>در تلگرام یا بله وارد ربات شوید و دکمه Start را بزنید.</p>
                </div>
                <div class="step-card">
                    <div class="step-number">۲</div>
                    <h4>پلن خود را انتخاب کن</h4>
                    <p>یکی از پلن‌های اقتصادی سایت را بر اساس نیازتان تهیه کنید.</p>
                </div>
                <div class="step-card">
                    <div class="step-number">۳</div>
                    <h4>جادو را ببین!</h4>
                    <p>حالا هر سوالی دارید بپرسید یا فایل خود را برای تحلیل ارسال کنید.</p>
                </div>
            </div>
        </div>

        <div class="cta-section">
            <h2>آماده‌ای سرعت کارهایت را ۱۰ برابر کنی؟</h2>
            <p>همین حالا با تهیه پلن مناسب، ربات گپینو را به تسخیر خود درآورید.</p>
            <a href="/plans" class="btn-hero gold" style="font-size: 1.2rem; padding: 15px 35px;">🔥 شروع کنیم</a>
        </div>

        <div class="faq-container" id="faq">
            <h3>❓ سوالات متداول (FAQ)</h3>
            
            <div class="faq-item">
                <div class="faq-question" onclick="toggleFaq(this)">👑 اشتراک طلایی (VIP) چه قابلیت‌های بی‌نظیری دارد؟ <span class="faq-icon">+</span></div>
                <div class="faq-answer">
                    با تهیه اشتراک طلایی، ربات شما به یک دستیار فوق‌حرفه‌ای تبدیل می‌شود:<br><br>
                    ۱. <b>چت کاملاً نامحدود:</b> هیچ توکنی از شما کسر نمی‌شود و بی‌نهایت چت می‌کنید.<br>
                    ۲. <b>ابزار کالبدشکافی فایل:</b> ربات در چند ثانیه فایل‌های PDF و Word را تحلیل و خلاصه می‌کند.<br>
                    ۳. <b>شخصی‌سازی لحن (Tone):</b> ربات لحن پاسخگویی خود را به طنز، آکادمیک و... تغییر می‌دهد.<br>
                    ۴. <b>اولویت در سرور:</b> درخواست‌های کاربران VIP با بالاترین سرعت پردازش می‌شوند.
                </div>
            </div>

            <div class="faq-item">
                <div class="faq-question" onclick="toggleFaq(this)">توکن چیست و دقیقاً چگونه مصرف می‌شود؟ <span class="faq-icon">+</span></div>
                <div class="faq-answer">
                    توکن واحد پول داخلی گپینو برای کاربران عادی است. <br>
                    • هر <b>سوال متنی ساده</b>: ۱ توکن کسر می‌کند.<br>
                    • استفاده از <b>دکمه خلاصه‌ساز سریع (TL;DR)</b>: ۰.۵ توکن کسر می‌کند.<br>
                    * با داشتن اشتراک VIP، این محدودیت‌ها کاملاً لغو می‌شوند.
                </div>
            </div>
            <div class="faq-item">
                <div class="faq-question" onclick="toggleFaq(this)">آیا بسته‌های توکنی تاریخ انقضا دارند؟ <span class="faq-icon">+</span></div>
                <div class="faq-answer">خیر! بسته‌های حجمی ما (برنزی و نقره‌ای) <b>هیچ‌گونه تاریخ انقضایی ندارند</b>. اما اشتراک‌های VIP محدودیت زمانی (مثلا ۳۰ روزه) دارند.</div>
            </div>
            <div class="faq-item">
                <div class="faq-question" onclick="toggleFaq(this)">آیدی عددی تلگرام من چیست و از کجا بیاورم؟ <span class="faq-icon">+</span></div>
                <div class="faq-answer">ربات‌های تلگرامی برای شارژ حساب شما، به آیدی عددی (مثل 123456789) نیاز دارند. در تلگرام <b>userinfobot@</b> را جستجو کنید و دکمه Start را بزنید تا عدد شما را برایتان بفرستد.</div>
            </div>
        </div>

        <footer>
            <div style="display:flex; justify-content:center; gap:15px; flex-wrap:wrap;">
                <a href="https://t.me/Gapino_AI_bot" target="_blank" style="background:var(--telegram); color:white; padding:10px 20px; border-radius:8px; text-decoration:none; font-weight:bold;">ورود به تلگرام</a>
                <a href="https://ble.ir/gapino_ai_bot" target="_blank" style="background:var(--bale); color:white; padding:10px 20px; border-radius:8px; text-decoration:none; font-weight:bold;">ورود به بله</a>
            </div>
            <div class="footer-links">
                <a href="/terms">📜 قوانین و مقررات</a>
                <a href="/prompts">💡 راهنمای پرامپت‌ها</a>
            </div>
            <p style="color:var(--text-muted); font-size:0.8rem; margin-top:20px;">تمامی حقوق برای گپینو محفوظ است © ۲۰۲۶</p>
        </footer>
    </body>
    </html>
    """
    return render_template_string(html)

# ==========================================
# صفحه اختصاصی پلن‌های خرید (/plans)
# ==========================================
@app.route('/plans')
def plans():
    auth_button = '<a href="/dashboard" class="auth-btn-header">👤 پنل کاربری</a>' if 'username' in session else '<a href="/login" class="auth-btn-header">ورود / ثبت‌نام</a>'
    
    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>گپینو | لیست تعرفه‌ها</title>
        {COMMON_JS}
        <style>
            {COMMON_CSS}
            .container {{ max-width: 1250px; width: 100%; margin: -4rem auto 3rem auto; padding: 0 1rem; display: grid; grid-template-columns: repeat(4, 1fr); gap: 1.5rem; flex: 1; z-index: 10; position: relative;}}
            .plan-card {{ background-color: var(--card-bg); border-radius: 16px; padding: 1.5rem 1rem; text-align: center; box-shadow: 0 10px 30px rgba(0,0,0,0.05); position: relative; border: 1px solid var(--card-border); display: flex; flex-direction: column; transition: all 0.4s cubic-bezier(0.25, 0.8, 0.25, 1); }}
            .plan-card:hover {{ transform: translateY(-10px); border-color: var(--primary); box-shadow: 0 15px 40px rgba(0,136,204,0.15); z-index: 11; }}
            .premium {{ border: 2px solid var(--gold); }}
            
            .premium-badge {{ position: absolute; top: -16px; left: 0; right: 0; margin: 0 auto; width: max-content; background: linear-gradient(135deg, var(--gold), var(--dark-gold)); color: white; padding: 6px 15px; border-radius: 20px; font-size: 0.8rem; font-weight: bold; box-shadow: 0 4px 10px rgba(243, 156, 18, 0.3); }}
            
            .plan-title {{ font-size: 1.3rem; color: var(--text-main); margin-bottom: 5px; margin-top: 10px; }}
            .price-container {{ margin: 15px 0; min-height: 85px; display: flex; flex-direction: column; justify-content: center; align-items: center; }}
            
            .old-price {{ text-decoration: line-through; text-decoration-color: rgba(231,76,60,0.8); text-decoration-thickness: 2px; color: #e74c3c; font-size: 1.05rem; font-weight: bold; margin-bottom: 2px; display: inline-block; white-space: nowrap; }}
            
            .price {{ font-size: 1.8rem; color: var(--primary); font-weight: bold; line-height: 1; margin-top: 5px; }}
            .price.gold {{ color: var(--dark-gold); }}
            .price small {{ font-size: 0.9rem; color: var(--text-muted); font-weight: normal; }}
            .features {{ list-style: none; padding: 0; text-align: right; font-size: 0.9rem; color: var(--text-muted); flex-grow: 1; margin-bottom: 25px; }}
            .features li {{ margin-bottom: 12px; padding-bottom: 12px; border-bottom: 1px dashed var(--card-border); line-height: 1.6; }}
            .features li:last-child {{ border-bottom: none; }}
            .features li::before {{ content: '✅ '; font-size: 1rem; }}
            .features.limit li::before {{ content: '🔹 '; }}
            .buy-btn {{ display: block; background-color: var(--primary); color: white; text-decoration: none; padding: 12px 15px; border-radius: 10px; font-size: 1rem; font-weight: bold; transition: 0.3s; width: 100%; text-align: center; border: none; cursor: pointer;}}
            .buy-btn:hover {{ background-color: #0077b3; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(0, 136, 204, 0.3); }}
            .buy-btn.gold-btn {{ background-color: var(--gold); }}
            .buy-btn.gold-btn:hover {{ background-color: var(--dark-gold); box-shadow: 0 5px 15px rgba(243, 156, 18, 0.3); }}
            footer {{ background-color: var(--card-bg); border-top: 1px solid var(--card-border); padding: 2rem 1rem; text-align: center; margin-top: auto; }}
            
            @media (max-width: 1024px) {{ .container {{ grid-template-columns: repeat(2, 1fr); }} }}
            @media (max-width: 768px) {{ .container {{ grid-template-columns: 1fr; margin-top: -2.5rem; }} }}
        </style>
    </head>
    <body>
        <header>
            <a href="/" class="auth-btn-header" style="right: auto; left: 20px;">🔙 صفحه اصلی</a>
            {auth_button}
            <h1>پلن‌های گپینو</h1>
            <p>یکی از بسته‌ها را انتخاب کنید</p>
        </header>
        
        <div class="container" id="plans">
            <div class="plan-card">
                <h3 class="plan-title">بسته برنزی</h3>
                <p style="color:#e74c3c; font-size:0.85rem; font-weight:bold; margin-top:-5px;">⚠️ دارای محدودیت</p>
                <div class="price-container">
                    <div class="price">۲۵,۰۰۰<small> تومان</small></div>
                </div>
                <ul class="features limit"><li>۱۵ توکن مصرفی</li><li>پاسخگویی استاندارد</li></ul>
                <a href="/pay/bronze" class="buy-btn">انتخاب و پرداخت</a>
            </div>
            
            <div class="plan-card">
                <h3 class="plan-title">بسته نقره‌ای</h3>
                <p style="color:#e74c3c; font-size:0.85rem; font-weight:bold; margin-top:-5px;">⚠️ دارای محدودیت</p>
                <div class="price-container">
                    <div class="price">۴۵,۰۰۰<small> تومان</small></div>
                </div>
                <ul class="features limit"><li>۴۰ توکن مصرفی</li><li>پاسخگویی استاندارد</li></ul>
                <a href="/pay/silver" class="buy-btn">انتخاب و پرداخت</a>
            </div>
            
            <div class="plan-card premium">
                <div class="premium-badge">پیشنهاد امتحانات</div>
                <h3 class="plan-title">اشتراک ۷ روزه</h3>
                <p style="color:#27ae60; font-size:0.85rem; font-weight:bold; margin-top:-5px;">🌱 کاملاً نامحدود</p>
                <div class="price-container">
                    <div class="old-price">۷۹,۰۰۰ تومان</div>
                    <div class="price gold">۴۹,۰۰۰<small> تومان</small></div>
                </div>
                <ul class="features"><li>چت متنی <b>نامحدود</b></li><li>تغییر لحن ربات</li><li>ابزار تحلیل PDF و Word</li></ul>
                <a href="/pay/gold7" class="buy-btn gold-btn">انتخاب و پرداخت</a>
            </div>
            
            <div class="plan-card premium">
                <div class="premium-badge">💎 محبوب‌ترین</div>
                <h3 class="plan-title">اشتراک ۳۰ روزه</h3>
                <p style="color:#27ae60; font-size:0.85rem; font-weight:bold; margin-top:-5px;">🔥 کاملاً نامحدود</p>
                <div class="price-container">
                    <div class="old-price">۳۳۹,۰۰۰ تومان</div>
                    <div class="price gold">۱۶۹,۰۰۰<small> تومان</small></div>
                </div>
                <ul class="features"><li>چت متنی <b>نامحدود</b></li><li>تغییر لحن ربات</li><li>ابزار تحلیل PDF و Word</li></ul>
                <a href="/pay/gold30" class="buy-btn gold-btn">انتخاب و پرداخت</a>
            </div>
        </div>

        <footer>
            <div class="footer-links">
                <a href="/terms">📜 قوانین و مقررات</a>
                <a href="/prompts">💡 راهنمای پرامپت‌ها</a>
            </div>
            <p style="color:var(--text-muted); font-size:0.8rem; margin-top:20px;">تمامی حقوق برای گپینو محفوظ است © ۲۰۲۶</p>
        </footer>
    </body>
    </html>
    """
    return render_template_string(html)

# ==========================================
# ورود / ثبت‌نام
# ==========================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ""
    if request.method == 'POST':
        action = request.form.get('action')
        username = request.form.get('username', '').strip().lower()
        password = request.form.get('password', '').strip()
        db = load_db()
        
        if action == 'register':
            if username == 'manipnd':
                error = "ثبت‌نام با این نام کاربری مجاز نیست!"
            elif username in db['users']:
                error = "این نام کاربری قبلاً ثبت شده است!"
            else:
                db['users'][username] = {"password": password, "orders": []}
                save_db(db)
                session['username'] = username
                return redirect(url_for('dashboard'))
        elif action == 'login':
            if username in db['users'] and db['users'][username]['password'] == password:
                session['username'] = username
                return redirect(url_for('dashboard'))
            else:
                error = "نام کاربری یا رمز عبور اشتباه است!"

    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>ورود / ثبت‌نام</title>{COMMON_JS}
    <style>{COMMON_CSS} .auth-box {{ background: var(--card-bg); padding: 30px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); max-width: 400px; width: 95%; margin: 50px auto; border: 1px solid var(--card-border); text-align: center; }} input {{ width: 100%; padding: 12px; margin: 10px 0; border-radius: 8px; border: 1px solid var(--card-border); background: var(--bg); color: var(--text-main); outline: none; font-size: 1rem; font-family: monospace; transition: 0.3s; }} input:focus {{ border-color: var(--primary); box-shadow: 0 0 5px rgba(0,136,204,0.2); }} .btn {{ display: block; width: 100%; padding: 12px; margin-top: 10px; border-radius: 8px; border: none; font-weight: bold; font-size: 1rem; cursor: pointer; transition: 0.3s; }} .btn-login {{ background: var(--primary); color: white; }} .btn-login:hover {{ background: #0077b3; transform:translateY(-2px); }} .btn-reg {{ background: transparent; border: 1px solid var(--primary); color: var(--primary); }} .btn-reg:hover {{ background: rgba(0,136,204,0.05); }} .error {{ color: #e74c3c; font-size: 0.9rem; margin-bottom: 10px; font-weight:bold; }} .tabs {{ display: flex; margin-bottom: 20px; border-bottom: 2px solid var(--card-border); }} .tab {{ flex: 1; padding: 10px; cursor: pointer; font-weight: bold; color: var(--text-muted); transition: 0.3s; }} .tab.active {{ color: var(--primary); border-bottom: 3px solid var(--primary); margin-bottom: -2px; }}</style></head>
    <body>
        <div class="auth-box">
            <h2 style="margin-top:0; color:var(--primary);">حساب کاربری</h2>
            <div class="tabs"><div class="tab active" onclick="switchTab('login')">ورود</div><div class="tab" onclick="switchTab('register')">ثبت‌نام</div></div>
            {f'<div class="error">{error}</div>' if error else ''}
            <form method="POST" id="authForm">
                <input type="hidden" name="action" id="actionField" value="login">
                <input type="text" name="username" placeholder="نام کاربری (انگلیسی)" required autocomplete="off" dir="ltr">
                <input type="password" name="password" placeholder="رمز عبور" required dir="ltr">
                <button type="submit" class="btn btn-login" id="submitBtn">ورود به حساب</button>
            </form>
            <a href="/" style="display:block; margin-top:20px; color:var(--text-muted); font-size:0.9rem; text-decoration:none; transition:0.3s;">بازگشت به سایت</a>
        </div>
        <script>
            function switchTab(type) {{ document.querySelectorAll('.tab').forEach(t => t.classList.remove('active')); event.target.classList.add('active'); document.getElementById('actionField').value = type; document.getElementById('submitBtn').innerText = type === 'login' ? 'ورود به حساب' : 'ایجاد حساب جدید'; document.getElementById('submitBtn').className = type === 'login' ? 'btn btn-login' : 'btn btn-login btn-reg'; }}
        </script>
    </body></html>
    """
    return render_template_string(html)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# ==========================================
# صفحات محتوایی
# ==========================================
@app.route('/terms')
def terms():
    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>شرایط و قوانین گپینو</title>{COMMON_JS}
    <style>{COMMON_CSS} .content-box {{ background: var(--card-bg); border-radius: 15px; padding: 40px; margin: 40px auto; max-width: 800px; border: 1px solid var(--card-border); box-shadow: 0 10px 30px rgba(0,0,0,0.05); width:95%; }} h2 {{ color: var(--primary); border-bottom: 2px solid var(--card-border); padding-bottom: 10px; font-size:1.3rem; margin-top:30px; }} p, li {{ color: var(--text-muted); line-height: 1.8; font-size: 0.95rem; text-align: justify; }} @media (max-width: 768px) {{ .content-box {{ padding: 20px; margin-top: 20px; }} }}</style></head>
    <body><header><a href="/" class="auth-btn-header" style="right: auto; left: 20px;">🔙 صفحه اصلی</a><button id="theme-btn" class="theme-toggle" onclick="toggleTheme()"></button><h1>📜 شرایط و قوانین سایت</h1><p>لطفاً پیش از خرید با دقت مطالعه فرمایید.</p></header>
    <div class="content-box">
        <h2>۱. شرایط لغو و عودت وجه (Refund Policy)</h2>
        <p>به دلیل ماهیت دیجیتال و مصرفی بودن خدمات گپینو، به محض تایید پرداخت و تخصیص منابع، <b>تحت هیچ شرایطی امکان لغو سفارش و بازگشت وجه وجود نخواهد داشت.</b> کاربر موظف است پیش از خرید، در انتخاب پلن دقت لازم را به عمل آورد.</p>
        
        <h2>۲. حریم خصوصی و امنیت اطلاعات (Privacy)</h2>
        <p>گپینو به اطلاعات خصوصی شما احترام گذاشته و از آن‌ها صرفاً جهت ارائه خدمات بهتر استفاده می‌کند. فایل‌های ارسالی شما برای تحلیل، پس از پردازش از سرورهای ما حذف شده و هرگز در اختیار شخص ثالث قرار نمی‌گیرد.</p>
        
        <h2>۳. استفاده منصفانه و موارد ممنوعه</h2>
        <p>استفاده از ربات برای تولید محتوای توهین‌آمیز، مجرمانه، فیشینگ و مغایر با قوانین <b>اکیداً ممنوع</b> است. در صورت مشاهده تخلف، گپینو حق دارد حساب کاربر را برای همیشه مسدود نماید و هیچ‌گونه وجهی مسترد نخواهد شد.</p>

        <h2>۴. تاخیر در تایید سفارشات</h2>
        <p>از آنجا که درگاه‌های پرداخت آنلاین موقتاً غیرفعال بوده و سفارشات کارت‌به‌کارت نیازمند بررسی ادمین هستند، فعال‌سازی حساب‌ها ممکن است بین <b>چند دقیقه تا حداکثر ۲۴ ساعت</b> زمان ببرد.</p>
    </div></body></html>
    """
    return render_template_string(html)

@app.route('/prompts')
def prompts():
    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>ترفندها و پرامپت‌ها</title>{COMMON_JS}
    <style>{COMMON_CSS} .content-box {{ background: var(--card-bg); border-radius: 15px; padding: 40px; margin: 40px auto; max-width: 900px; border: 1px solid var(--card-border); box-shadow: 0 10px 30px rgba(0,0,0,0.05); width:95%; }} .prompt-card {{ background: rgba(0,136,204,0.05); border-right: 4px solid var(--primary); padding: 20px; margin-bottom: 25px; border-radius: 8px; transition: 0.3s; }} .prompt-card:hover {{ background: rgba(0,136,204,0.08); transform: translateY(-3px); }} .prompt-text {{ font-family: monospace; background: var(--bg); padding: 15px; border-radius: 8px; border: 1px dashed var(--card-border); direction: rtl; text-align: right; color: #e67e22; margin-top: 15px; font-size:1rem; line-height:1.7; position: relative; }} .copy-btn {{ position: absolute; left: 10px; top: 10px; background: var(--primary); color: white; border: none; padding: 5px 10px; border-radius: 5px; font-size: 0.8rem; cursor: pointer; opacity: 0.8; transition: 0.3s; }} .copy-btn:hover {{ opacity: 1; }} @media (max-width: 768px) {{ .content-box {{ padding: 20px; margin-top: 20px; }} }}</style></head>
    <body><header><a href="/" class="auth-btn-header" style="right: auto; left: 20px;">🔙 سایت</a><button id="theme-btn" class="theme-toggle" onclick="toggleTheme()"></button><h1>💡 بانک پرامپت‌های جادویی</h1><p>با این دستورات، هوش مصنوعی را به تسخیر خود درآورید!</p></header>
    <div class="content-box">
        
        <h2 style="color:var(--primary); font-size:1.3rem;">📚 خلاصه کردن متون طولانی</h2>
        <div class="prompt-card">
            <strong>پرامپت خلاصه‌ساز آکادمیک:</strong>
            <div class="prompt-text" id="p1">متن زیر را با دقت بخوان. مهم‌ترین نکات کلیدی، تعاریف و نتیجه‌گیری آن را به صورت بولت‌پوینت و با لحن کاملاً رسمی برای من خلاصه کن:<br><br>[متن خود را اینجا قرار دهید]
                <button class="copy-btn" onclick="copyText('p1')">کپی کردن</button>
            </div>
        </div>

        <h2 style="color:var(--primary); font-size:1.3rem;">✍️ تولید محتوای سئو شده برای وب‌سایت</h2>
        <div class="prompt-card">
            <strong>پرامپت مقاله‌نویسی حرفه‌ای:</strong>
            <div class="prompt-text" id="p2">یک مقاله جامع و خوانا در مورد [موضوع مقاله] بنویس. مقاله باید دارای تیترهای اصلی و فرعی (H2, H3) باشد. در پاراگراف اول یک قلاب جذاب داشته باش و در انتها یک نتیجه‌گیری کامل ارائه بده.
                <button class="copy-btn" onclick="copyText('p2')">کپی کردن</button>
            </div>
        </div>
        
    </div>
    <script>
        function copyText(id) {{
            const text = document.getElementById(id).innerText.replace("کپی کردن", "").trim();
            navigator.clipboard.writeText(text);
            Swal.fire({{ icon: 'success', title: 'کپی شد!', text: 'متن با موفقیت کپی شد، حالا در ربات پیست کنید.', timer: 1500, showConfirmButton: false }});
        }}
    </script>
    </body></html>
    """
    return render_template_string(html)

# ==========================================
# داشبورد کاربر
# ==========================================
@app.route('/dashboard')
def dashboard():
    if 'username' not in session: return redirect(url_for('login'))
    if session['username'] == 'manipnd': return redirect('/admin/panel')
    
    username = session['username']
    db = load_db()
    orders = db['users'].get(username, {"orders": []}).get('orders', [])
    
    cards_html = ""
    if not orders:
        cards_html = "<div style='text-align:center; padding:20px; color:var(--text-muted); font-size:1.1rem;'>هنوز سفارشی ثبت نکرده‌اید ☕</div>"
    else:
        for o in reversed(orders):
            status_color = "#f39c12" if o['status'] == 'در انتظار تایید' else ("#27ae60" if o['status'] == 'تایید شده' else "#e74c3c")
            cards_html += f"""
            <div class="order-card">
                <div class="card-row"><span>کد پیگیری:</span> <strong>{o['id']}</strong></div>
                <div class="card-row"><span>پلن:</span> <strong>{o['plan']}</strong></div>
                <div class="card-row"><span>مبلغ:</span> <strong>{o.get('price', 'نامشخص')}</strong></div>
                <div class="card-row"><span>تاریخ:</span> <strong dir="ltr">{o['date']}</strong></div>
                <div class="card-row"><span>وضعیت:</span> <strong style="color:{status_color};">{o['status']}</strong></div>
            </div>
            """

    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>پنل کاربری</title>{COMMON_JS}<style>{COMMON_CSS} 
        .panel-container {{ max-width: 900px; margin: 40px auto; padding: 20px; width: 100%; }} 
        .header-panel {{ background: var(--card-bg); padding: 20px; border-radius: 12px; display: flex; justify-content: space-between; align-items: center; border: 1px solid var(--card-border); margin-bottom: 20px; flex-wrap: wrap; gap: 15px; box-shadow: 0 4px 10px rgba(0,0,0,0.02); transition: 0.3s; }} 
        .btn-buy {{ background: var(--gold); color: white; padding: 10px 20px; border-radius: 8px; text-decoration: none; font-weight: bold; transition: 0.3s; box-shadow: 0 2px 8px rgba(243, 156, 18, 0.2); }} 
        .btn-buy:hover {{ background: var(--dark-gold); transform: translateY(-2px); }}
        .btn-home {{ background: #3498db; color: white; padding: 10px 20px; border-radius: 8px; text-decoration: none; font-weight: bold; transition: 0.3s; box-shadow: 0 2px 8px rgba(52, 152, 219, 0.2); }} 
        .btn-home:hover {{ background: #2980b9; transform: translateY(-2px); }}
        
        .order-card {{ background: var(--card-bg); border: 1px solid var(--card-border); padding: 20px; border-radius: 12px; margin-bottom: 15px; box-shadow: 0 4px 10px rgba(0,0,0,0.05); transition: 0.3s; }}
        .order-card:hover {{ border-color: var(--primary); transform: translateY(-2px); box-shadow: 0 8px 15px rgba(0,136,204,0.1); }}
        .card-row {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px dashed var(--card-border); align-items: center; }}
        .card-row:last-child {{ border-bottom: none; }}
        .card-row span {{ color: var(--text-muted); font-size: 0.9rem; font-weight:bold; }}
        
        @media (max-width: 768px) {{ 
            .panel-container {{ margin: 15px auto; padding: 10px; }} 
            .header-panel {{ flex-direction: column; text-align: center; }} 
            .header-panel > div:last-child {{ width: 100%; display: flex; justify-content: center; }}
        }}</style></head>
    <body>
        <div class="panel-container">
            <div class="header-panel">
                <div><h2 style="margin:0; color:var(--primary);">خوش آمدی، {username}! 🚀</h2><p style="margin:5px 0 0; color:var(--text-muted);">مدیریت حساب و پیگیری سفارشات</p></div>
                <div style="display:flex; gap:10px;"><a href="/plans" class="btn-buy">🛒 لیست پلن‌ها</a><a href="/" class="btn-home">🏠 صفحه اصلی</a></div>
            </div>
            <h3 style="color:var(--text-main); margin-bottom: 15px; border-bottom:2px solid var(--card-border); padding-bottom:10px;">تاریخچه سفارشات</h3>
            {cards_html}
        </div>
    </body></html>
    """
    return render_template_string(html)

# ==========================================
# صفحه پرداخت
# ==========================================
@app.route('/api/check_promo', methods=['POST'])
def check_promo():
    code = request.get_json().get('code', '').upper()
    db = load_db()
    promos = db.get('web_promos', {})
    if code in promos:
        promo_data = promos[code]
        if promo_data['used'] >= promo_data['limit']:
            return jsonify({"status": "limit_reached"})
        return jsonify({"status": "ok", "discount": promo_data['discount']})
    return jsonify({"status": "error"})

@app.route('/pay/<plan_type>')
def choose_payment_method(plan_type):
    if 'username' not in session: return redirect(url_for('login'))
    plan_details = {'bronze': {'name': 'بسته برنزی', 'price': 25000}, 'silver': {'name': 'بسته نقره‌ای', 'price': 45000}, 'gold7': {'name': 'طلایی ۷ روزه', 'price': 49000}, 'gold30': {'name': 'طلایی ۳۰ روزه', 'price': 169000}}
    current_plan = plan_details.get(plan_type, {'name': 'نامشخص', 'price': 0})
    
    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"><title>تایید پرداخت</title>{COMMON_JS}<style>{COMMON_CSS} .checkout-card {{ background: var(--card-bg); padding: 40px; border-radius: 20px; box-shadow: 0 10px 40px rgba(0,0,0,0.1); text-align: center; max-width: 480px; width: 95%; margin: 50px auto; border: 1px solid var(--card-border); transition: 0.3s; }} .invoice-details {{ background: var(--bg); padding: 15px; border-radius: 12px; margin: 20px 0; border: 1px dashed var(--card-border); text-align: right; }} .total-price {{ font-size: 1.5rem; color: var(--primary); text-align: center; margin-top: 15px; font-weight: bold; }} .btn-method {{ display: block; width: 100%; padding: 15px; border-radius: 12px; font-weight: bold; font-size: 1.05rem; cursor: pointer; border: 2px solid transparent; margin-bottom: 12px; transition: 0.3s; }} .btn-online {{ background: #95a5a6; color: white; cursor: not-allowed; opacity: 0.8; }} .btn-card {{ background: transparent; border: 2px solid var(--primary); color: var(--primary); }} .btn-card:hover {{ background: var(--primary); color: white; transform: translateY(-2px); }} .card-transfer-wrap {{ display: none; text-align: right; margin-top: 20px; animation: fadeIn 0.5s; border-top: 1px solid var(--card-border); padding-top: 20px; }} @keyframes fadeIn {{ from{{opacity:0}} to{{opacity:1}} }} .credit-card {{ background: linear-gradient(135deg, #1e3c72, #2a5298); border-radius: 16px; padding: 20px; color: white; margin-bottom: 15px; text-align: left; position: relative; overflow: hidden; box-shadow: 0 8px 20px rgba(30,60,114,0.3); }} .credit-card::before {{ content: ''; position: absolute; top: -50px; right: -50px; width: 100px; height: 100px; background: rgba(255,255,255,0.1); border-radius: 50%; }} .card-chip {{ width: 45px; height: 35px; background: linear-gradient(135deg, #f6d365 0%, #fda085 100%); border-radius: 6px; margin-bottom: 15px; opacity: 0.9; }} .card-number {{ font-size: 1.6rem; letter-spacing: 4px; margin-bottom: 15px; direction: ltr; font-weight: bold; cursor: pointer; text-shadow: 1px 1px 2px rgba(0,0,0,0.5); }} .form-group {{ margin-bottom: 15px; text-align: right; }} .form-group label {{ display: block; font-weight: bold; margin-bottom: 5px; font-size: 0.9rem; }} .form-group input[type="text"] {{ width: 100%; padding: 12px; border-radius: 8px; border: 1px solid var(--card-border); background: var(--bg); color: var(--text-main); font-family: monospace; outline:none; transition: 0.3s; }} .form-group input[type="text"]:focus {{ border-color: var(--primary); box-shadow: 0 0 5px rgba(0,136,204,0.2); }} .form-group input[type="file"] {{ width: 100%; padding: 10px; border-radius: 8px; border: 1px dashed var(--primary); background: rgba(0,136,204,0.05); color: var(--text-main); cursor: pointer; }} .promo-wrap {{ display: flex; gap: 10px; }} .btn-promo {{ background: var(--gold); color: white; border: none; border-radius: 8px; padding: 0 15px; font-weight: bold; cursor: pointer; transition:0.3s; }} .btn-promo:hover {{ background: var(--dark-gold); }} .btn-submit-order {{ background: #27ae60; color: white; width: 100%; padding: 14px; border-radius: 10px; border: none; font-size: 1.1rem; text-align: center; font-weight: bold; transition:0.3s; cursor: pointer; margin-top: 10px; }} .btn-submit-order:hover {{ background: #2ecc71; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(46, 204, 113, 0.3); }} .badge-discount {{ background: #e74c3c; color: white; padding: 3px 8px; border-radius: 10px; font-size: 0.8rem; margin-right: 10px; vertical-align: middle; }} 
        .terms-checkbox-wrap {{ display: flex; align-items: center; justify-content: flex-start; gap: 10px; background: rgba(0,0,0,0.02); padding: 15px; border-radius: 8px; border: 1px dashed var(--card-border); margin-bottom: 15px; }}
        [data-theme="dark"] .terms-checkbox-wrap {{ background: rgba(255,255,255,0.02); }}
        .terms-checkbox-wrap input[type="checkbox"] {{ width: 18px; height: 18px; cursor: pointer; accent-color: var(--primary); flex-shrink: 0; }}
        .terms-checkbox-wrap label {{ font-size: 0.9rem; cursor: pointer; color: var(--text-main); font-weight: bold; margin:0; padding:0; text-align:right; }}
        .terms-link {{ color: #3498db; text-decoration: none; border-bottom: 1px dashed #3498db; transition: 0.3s; }}
        .terms-link:hover {{ color: var(--primary); border-bottom-style: solid; }}
        
        @media (max-width: 480px) {{ .checkout-card {{ padding: 25px 15px; width: 95%; margin-top:30px; }} .card-number {{ font-size: 1.3rem; }} }}</style></head>
    <body><div class="checkout-card"><h2 style="margin: 0 0 5px 0; color:var(--primary);">صورتحساب سفارش</h2><div class="invoice-details"><p>سفارش شما: <strong style="color:var(--gold);">{current_plan['name']}</strong></p><div class="total-price" id="priceDisplay">{current_plan['price']:,} <small>تومان</small></div></div><button onclick="Swal.fire('درگاه غیرفعال','به دلیل قوانین شاپرک، درگاه‌های آنلاین موقتاً بسته شده است. لطفاً کارت به کارت کنید.','info');" class="btn-method btn-online">🌐 پرداخت آنلاین (غیرفعال)</button><button onclick="document.getElementById('cardSection').style.display='block'" class="btn-method btn-card">💳 پرداخت کارت به کارت</button>
    <div id="cardSection" class="card-transfer-wrap"><div class="credit-card"><div class="card-chip"></div><div class="card-number" dir="ltr" onclick="navigator.clipboard.writeText('6219861954734645'); Swal.fire('کپی شد!', 'شماره کارت کپی شد.', 'success');">6219 8619 5473 4645</div><div style="font-size:1rem; display:flex; justify-content:space-between; direction:rtl;"><span>مانی پنداشته</span><span style="font-size:0.8rem; background:rgba(0,0,0,0.3); padding:4px 10px; border-radius:8px; cursor: pointer;" onclick="navigator.clipboard.writeText('6219861954734645'); Swal.fire('کپی شد!', 'شماره کارت کپی شد.', 'success');">کپی کارت</span></div></div>
    <form id="paymentForm" action="/submit_order/{plan_type}" method="POST" enctype="multipart/form-data" onsubmit="return validateForm(event)">
        <input type="hidden" id="finalPriceInput" name="final_price" value="{current_plan['price']}">
        <input type="hidden" id="appliedPromoInput" name="applied_promo" value="">
        <div class="form-group"><label>کد تخفیف (اختیاری):</label><div class="promo-wrap"><input type="text" id="promoCode" dir="ltr" placeholder="مثال: WELCOME"><button type="button" class="btn-promo" onclick="applyPromo()">اعمال</button></div></div>
        
        <div class="form-group"><label>آیدی عددی یا یوزرنیم تلگرام (@): <small style="color:var(--primary);">(جهت شارژ ربات)</small></label><input type="text" name="tg_id" placeholder="مثال: 123456789 یا manipnd@" required dir="ltr"></div>
        
        <div class="form-group"><label>آپلود عکس فیش واریزی:</label><input type="file" name="receipt" accept="image/*" required></div>
        
        <div class="terms-checkbox-wrap">
            <input type="checkbox" id="acceptTerms" name="accept_terms" required>
            <label for="acceptTerms">من <a href="/terms" target="_blank" class="terms-link">شرایط و قوانین سایت گپینو</a> را مطالعه کرده و می‌پذیرم.</label>
        </div>

        <button type="submit" id="submitBtn" class="btn-submit-order">✅ واریز کردم (ثبت و ارسال فیش)</button>
    </form></div>
    <a href="/plans" style="display:block; margin-top:20px; color:var(--text-muted); font-size:0.9rem; text-decoration:none;">🔙 انصراف و بازگشت به پلن‌ها</a></div>
    <script>
        let originalPrice = {current_plan['price']}; let isDiscountApplied = false;
        function applyPromo() {{ 
            if(isDiscountApplied) return Swal.fire('خطا', 'کد تخفیف قبلاً اعمال شده است!', 'error'); 
            const code = document.getElementById('promoCode').value; if(!code) return;
            fetch('/api/check_promo', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{code: code}}) }}).then(r => r.json()).then(data => {{
                if(data.status === 'ok') {{ 
                    const d = data.discount; const n = originalPrice - (originalPrice * d / 100); 
                    document.getElementById('priceDisplay').innerHTML = n.toLocaleString('fa-IR') + ' <small>تومان</small> <span class="badge-discount">' + d + '٪ تخفیف</span>'; 
                    document.getElementById('finalPriceInput').value = n; 
                    document.getElementById('appliedPromoInput').value = code;
                    isDiscountApplied = true; Swal.fire('عالی!', 'کد تخفیف با موفقیت اعمال شد.', 'success');
                }} else if(data.status === 'limit_reached') {{
                     Swal.fire('متاسفیم', 'ظرفیت استفاده از این کد تکمیل شده است!', 'error');
                }} else {{ Swal.fire('نامعتبر', 'کد تخفیف اشتباه است!', 'error'); }} 
            }});
        }}
        function validateForm(e) {{
            const termCheck = document.getElementById('acceptTerms');
            if(!termCheck.checked) {{
                e.preventDefault();
                Swal.fire('توجه', 'برای ثبت سفارش باید قوانین سایت را بپذیرید.', 'warning');
                return false;
            }}
            const btn = document.getElementById('submitBtn'); 
            btn.innerHTML = '⏳ در حال آپلود و پردازش...'; 
            btn.style.opacity = '0.7'; 
            btn.style.pointerEvents = 'none';
            return true;
        }}
    </script></body></html>
    """
    return render_template_string(html)

@app.route('/submit_order/<plan_type>', methods=['POST'])
def submit_order(plan_type):
    if 'username' not in session: return redirect(url_for('login'))
    username = session['username']
    tg_id = request.form.get('tg_id', '').strip()
    final_price = request.form.get('final_price')
    applied_promo = request.form.get('applied_promo', '').strip()
    receipt_file = request.files.get('receipt')
    
    filename = "no_image.jpg"
    try:
        if receipt_file and receipt_file.filename:
            ext = receipt_file.filename.split('.')[-1]
            safe_tg = "".join(x for x in tg_id if x.isalnum())
            filename = f"receipt_{safe_tg}_{random.randint(10000,99999)}.{ext}"
            receipt_file.save(os.path.join(UPLOAD_FOLDER, filename))
        
        plan_names = {'bronze': 'بسته برنزی', 'silver': 'بسته نقره‌ای', 'gold7': 'اشتراک طلایی ۷ روزه', 'gold30': 'اشتراک طلایی ۳۰ روزه'}
        new_order = {"id": "ORD-" + ''.join(random.choices(string.digits, k=6)), "plan": plan_names.get(plan_type, plan_type), "price": f"{int(float(final_price)):,}", "date": datetime.now().strftime("%Y-%m-%d %H:%M"), "status": "در انتظار تایید", "tg_id": tg_id, "receipt_img": filename}
        
        db = load_db()
        if username in db['users']:
            if 'orders' not in db['users'][username]: db['users'][username]['orders'] = []
            db['users'][username]['orders'].append(new_order)
            
        if applied_promo and "web_promos" in db and applied_promo in db["web_promos"]:
            db["web_promos"][applied_promo]["used"] += 1
            
        save_db(db)
        return redirect(url_for('dashboard', status='success'))
    except Exception as e:
        return redirect(url_for('dashboard', status='error'))

# ==========================================
# پنل ادمین
# ==========================================
@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        if request.form.get('username') == 'manipnd' and request.form.get('password') == 'mani1390':
            session['is_admin_logged_in'] = True
            return redirect('/admin/panel')
        else:
            return f"<!DOCTYPE html><html lang='fa' dir='rtl'><head><meta charset='UTF-8'><meta name='viewport' content='width=device-width, initial-scale=1.0'>{COMMON_JS}<style>{COMMON_CSS} body{{background:#0f172a; display:flex; justify-content:center; align-items:center; height:100vh; margin:0; box-sizing:border-box;}} .err-box{{background:#1e293b; border:1px solid #e74c3c; padding:30px; border-radius:10px; text-align:center; box-shadow:0 10px 30px rgba(231,76,60,0.2); width:90%; max-width:400px;}}</style></head><body><div class='err-box'><h3 style='color:#e74c3c; margin:0 0 20px 0;'>❌ نام کاربری یا رمز عبور اشتباه است!</h3><a href='/admin' style='color:#f1f5f9; text-decoration:none; background:#334155; padding:10px 20px; border-radius:5px; display:inline-block; font-weight:bold;'>تلاش مجدد</a></div></body></html>"
            
    if session.get('is_admin_logged_in'): return redirect('/admin/panel')
    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>ورود مدیریت گپینو</title>
        {COMMON_JS}
        <style>
            @import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
            * {{ box-sizing: border-box; font-family: 'Vazirmatn', sans-serif; }}
            body {{ background:#0f172a; display:flex; justify-content:center; align-items:center; height:100vh; margin:0; padding: 20px; }}
            .admin-login-box {{ background:#1e293b; padding:40px 30px; border-radius:15px; border:1px solid #f39c12; box-shadow:0 10px 40px rgba(243,156,18,0.15); width: 100%; max-width: 380px; text-align:center; }}
            .admin-login-box h2 {{ color:#f39c12; margin-top:0; margin-bottom:25px; font-size:1.6rem; }}
            .admin-login-box input {{ width:100%; padding:14px; margin-bottom:15px; background:#0f172a; border:1px solid #334155; color:white; border-radius:8px; outline:none; font-family:monospace; font-size:1rem; transition:0.3s; }}
            .admin-login-box input:focus {{ border-color:#f39c12; box-shadow: 0 0 8px rgba(243,156,18,0.2); }}
            .admin-login-box button {{ width:100%; padding:14px; background:#f39c12; color:#0f172a; border:none; border-radius:8px; font-weight:bold; cursor:pointer; font-size:1.1rem; transition:0.3s; margin-top:5px; }}
            .admin-login-box button:hover {{ background:#e67e22; transform:translateY(-2px); }}
        </style>
    </head>
    <body>
        <div class="admin-login-box">
            <h2>👑 مدیریت مرکزی گپینو</h2>
            <form method="POST">
                <input type="text" name="username" placeholder="Username" required dir="ltr" autocomplete="off">
                <input type="password" name="password" placeholder="Password" required dir="ltr">
                <button type="submit">ورود به پنل</button>
            </form>
            <a href="/" style="display:block; margin-top:20px; color:#94a3b8; text-decoration:none; font-size:0.9rem;">بازگشت به سایت</a>
        </div>
    </body>
    </html>
    """
    return render_template_string(html)

@app.route('/admin/panel')
def admin_panel():
    if not session.get('is_admin_logged_in'): return redirect('/admin')
    db = load_db()
    
    all_orders_html = ""
    for user, data in db['users'].items():
        for order in reversed(data.get('orders', [])):
            if order['status'] == 'در انتظار تایید':
                img_url = url_for('static', filename='receipts/' + order.get('receipt_img', ''))
                user_tg_contact = order.get('tg_id', '')
                
                approve_form = f"""
                <form action="/admin/action/approve/{user}/{order['id']}" method="POST" style="display:flex; flex-wrap:nowrap; gap:5px; align-items:center;">
                    <input type="text" name="numeric_id" value="{user_tg_contact}" placeholder="آیدی عددی" required style="width:130px; padding:8px; border-radius:5px; border:1px solid #334155; background:#0f172a; color:white;" dir="ltr">
                    <button type="submit" class="btn-action btn-success">✅ شارژ</button>
                </form>
                """
                
                all_orders_html += f"""
                <div class="admin-order-card">
                    <div class="card-row"><span>کد سفارش:</span> <strong>{order['id']}</strong></div>
                    <div class="card-row"><span>اکانت سایت:</span> <strong>{user}</strong></div>
                    <div class="card-row"><span>ارتباط کاربری:</span> <strong dir="ltr" style="color:#3498db;">{user_tg_contact}</strong></div>
                    <div class="card-row"><span>پلن:</span> <strong style="color:#f39c12; font-size:1.1rem;">{order['plan']}</strong></div>
                    <div class="card-row" style="border-bottom:none; margin-bottom:10px;"><span>رسید واریزی:</span> <a href="{img_url}" target="_blank" class="receipt-link">👁 مشاهده فیش کامل</a></div>
                    <div class="card-actions">
                        {approve_form}
                        <a href="/admin/action/reject/{user}/{order['id']}" class="btn-action btn-danger" style="padding:10px 15px; text-align:center;">❌ رد و حذف فیش</a>
                    </div>
                </div>
                """
                
    if not all_orders_html:
        all_orders_html = "<div style='text-align:center; padding:30px; color:#94a3b8; background:#1e293b; border-radius:10px; border:1px dashed #334155;'>سفارش بررسی نشده‌ای وجود ندارد. ☕</div>"

    promo_list = ""
    for k, v in db.get("web_promos", {}).items():
        promo_list += f"<div class='promo-badge'><span>{k} ({v['discount']}٪) | {v['used']}/{v['limit']}</span> <a href='/admin/delete_promo/{k}' style='color:#e74c3c; margin-right:8px; text-decoration:none; font-size:1.1rem;' title='حذف کد'>✖</a></div>"
    if not promo_list: promo_list = "<span style='color:#64748b; font-size:0.9rem;'>هیچ کدی فعال نیست.</span>"

    html = f"""
    <!DOCTYPE html>
    <html lang="fa" dir="rtl">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>پنل مدیریت گپینو</title>
        {COMMON_JS}
        <style>
            @import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
            * {{ box-sizing: border-box; font-family: 'Vazirmatn', sans-serif; }}
            body {{ background: #0f172a; color: #f1f5f9; padding: 20px; margin: 0; }}
            .admin-box {{ background: #1e293b; padding: 30px; border-radius: 15px; border: 1px solid #f39c12; max-width: 1000px; margin: auto; box-shadow: 0 10px 40px rgba(243, 156, 18, 0.15); }}
            h2, h3 {{ color: #f39c12; margin-top: 0; }}
            
            .top-bar {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #334155; padding-bottom: 15px; margin-bottom: 25px; flex-wrap: wrap; gap: 15px; }}
            .backup-btns {{ display: flex; gap: 10px; flex-wrap: wrap; }}
            .btn-gold {{ background: #f39c12; color: #0f172a; padding: 10px 20px; border: none; border-radius: 8px; cursor: pointer; font-weight: bold; text-decoration: none; display: inline-block; transition: 0.3s; }}
            .btn-gold:hover {{ background: #e67e22; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(243, 156, 18, 0.3); }}
            .btn-blue {{ background: #3498db; color: white; padding: 10px 20px; border: none; border-radius: 8px; font-weight: bold; text-decoration: none; transition: 0.3s; }}
            .btn-blue:hover {{ background: #2980b9; transform: translateY(-2px); box-shadow: 0 5px 15px rgba(52, 152, 219, 0.3); }}
            
            .btn-action {{ padding: 10px 15px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; text-decoration: none; display: flex; align-items:center; justify-content:center; font-size: 0.95rem; transition: 0.2s; }}
            .btn-success {{ background: #27ae60; color: white; }} .btn-success:hover {{ background: #2ecc71; }}
            .btn-danger {{ background: #e74c3c; color: white; }} .btn-danger:hover {{ background: #c0392b; }}
            
            .input-gold {{ padding: 10px; background: #0f172a; border: 1px solid #334155; color: white; border-radius: 8px; outline: none; transition:0.3s; }}
            .input-gold:focus {{ border-color: #f39c12; }}
            .promo-box {{ background: #0f172a; padding: 20px; border-radius: 12px; border: 1px dashed #f39c12; margin-bottom: 30px; }}
            .promo-badge {{ background: rgba(243, 156, 18, 0.15); color: #f39c12; padding: 8px 15px; border-radius: 20px; border: 1px solid #f39c12; display: inline-flex; align-items: center; margin-top: 10px; margin-left: 10px; }}
            
            .alert-box {{ background: rgba(231, 76, 60, 0.1); border-right: 4px solid #e74c3c; padding: 15px; color: #f1f5f9; margin-bottom: 20px; border-radius: 4px; line-height: 1.6; font-size: 0.95rem; }}
            
            .admin-order-card {{ background: #0f172a; border: 1px solid #334155; border-radius: 12px; padding: 20px; margin-bottom: 20px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); transition: 0.3s; }}
            .admin-order-card:hover {{ border-color: #f39c12; }}
            .card-row {{ display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px dashed #1e293b; align-items: center; }}
            .card-row span {{ color: #94a3b8; font-size: 0.9rem; font-weight: bold; }}
            .receipt-link {{ background: rgba(52,152,219,0.1); color: #3498db; padding: 8px 15px; border-radius: 8px; text-decoration: none; font-weight: bold; font-size:0.9rem; transition:0.3s; }}
            .receipt-link:hover {{ background: #3498db; color: white; }}
            .card-actions {{ display: flex; justify-content: space-between; align-items: center; background: #1e293b; padding: 15px; border-radius: 8px; flex-wrap: wrap; gap: 10px; }}
            
            @media (max-width: 768px) {{
                .admin-box {{ padding: 15px; width: 100%; }}
                .top-bar {{ flex-direction: column; text-align: center; }}
                .backup-btns {{ width: 100%; justify-content: center; }}
                .card-actions {{ flex-direction: column; align-items: stretch; }}
                .card-actions form {{ width: 100%; display: flex; flex-direction: row; justify-content:space-between; }}
                .card-actions form input {{ flex-grow: 1; margin-left: 5px; }}
            }}
        </style>
    </head>
    <body>
        <div class="admin-box">
            <div class="top-bar">
                <h2>👑 داشبورد مدیریت گپینو</h2>
                <div class="backup-btns">
                    <a href="/admin/backup/site" class="btn-gold">📥 دیتابیس سایت</a>
                    <a href="/admin/backup/bot" class="btn-blue">📥 دیتابیس ربات</a>
                </div>
            </div>
            
            <div class="promo-box">
                <h3>🎁 ساخت کد تخفیف محدود</h3>
                <form action="/admin/add_promo" method="POST" style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
                    <input type="text" name="promo_code" placeholder="کد (مثال: YALDA)" class="input-gold" style="width:150px;" required dir="ltr">
                    <input type="number" name="discount_percent" placeholder="درصد (مثال: 50)" class="input-gold" style="width:130px;" required>
                    <input type="number" name="limit_usage" placeholder="ظرفیت (تعداد)" class="input-gold" style="width:130px;" required>
                    <button type="submit" class="btn-gold" style="padding: 10px 15px;">➕ ثبت</button>
                </form>
                <div style="margin-top:15px; font-size:0.95rem;">کدهای فعال فعلی: {promo_list}</div>
            </div>
            
            <div class="alert-box">
                ⚠️ <b>ربات فقط با آیدی عددی (مثل 123456) کار می‌کند.</b> اگر کاربر یوزرنیم (@) گذاشته بود، آیدی او را در کادر اصلاح کنید.<br>
                🗑️ <b>سیستم پاکسازی فضا:</b> به محض زدن تایید یا رد، عکس فیش برای همیشه از هاست حذف می‌شود!
            </div>
            
            <h3>سفارشات در انتظار تایید</h3>
            {all_orders_html}
        </div>
    </body>
    </html>
    """
    return render_template_string(html)

@app.route('/admin/add_promo', methods=['POST'])
def admin_add_promo():
    if not session.get('is_admin_logged_in'): return redirect('/admin')
    code = request.form.get('promo_code', '').strip().upper()
    discount = request.form.get('discount_percent', '').strip()
    limit = request.form.get('limit_usage', '100').strip()
    if code and discount.isdigit() and limit.isdigit():
        db = load_db()
        if "web_promos" not in db: db["web_promos"] = {}
        db["web_promos"][code] = {"discount": int(discount), "limit": int(limit), "used": 0}
        save_db(db)
    return redirect('/admin/panel')

@app.route('/admin/delete_promo/<code>')
def admin_delete_promo(code):
    if not session.get('is_admin_logged_in'): return redirect('/admin')
    db = load_db()
    if "web_promos" in db and code in db["web_promos"]:
        del db["web_promos"][code]
        save_db(db)
    return redirect('/admin/panel')

@app.route('/admin/action/<action_type>/<username>/<order_id>', methods=['POST', 'GET'])
def admin_action(action_type, username, order_id):
    if not session.get('is_admin_logged_in'): return redirect('/admin')
    db = load_db()
    order_found = None
    for o in db['users'][username]['orders']:
        if o['id'] == order_id: order_found = o; break
            
    if order_found and order_found['status'] == 'در انتظار تایید':
        
        # 🗑️ حذف اتوماتیک عکس از سرور برای جلوگیری از پر شدن هاست
        receipt_filename = order_found.get('receipt_img', '')
        if receipt_filename and receipt_filename != "no_image.jpg":
            file_path = os.path.join(UPLOAD_FOLDER, receipt_filename)
            if os.path.exists(file_path):
                try: os.remove(file_path)
                except Exception as e: print("Error deleting file:", e)

        if action_type == 'approve' and request.method == 'POST':
            raw_id = request.form.get('numeric_id', '').strip()
            numeric_id = ''.join(filter(str.isdigit, raw_id)) # استخراج اعداد
            
            order_found['status'] = 'تایید شده'
            save_db(db)
            
            if numeric_id:
                tg_db = load_tg_db()
                if numeric_id not in tg_db['users']:
                    tg_db['users'][numeric_id] = {"tokens": 0, "is_gold": False, "state": "normal"}
                
                plan_name = order_found['plan']
                msg = "🎉 **سفارش شما در سایت تایید شد!**\n\n"
                if "برنز" in plan_name:
                    tg_db['users'][numeric_id]['tokens'] += 15
                    msg += "🪙 ۱۵ توکن به حساب شما اضافه شد."
                elif "نقره" in plan_name:
                    tg_db['users'][numeric_id]['tokens'] += 40
                    msg += "🪙 ۴۰ توکن به حساب شما اضافه شد."
                elif "۷ روزه" in plan_name:
                    tg_db['users'][numeric_id]['is_gold'] = True
                    tg_db['users'][numeric_id]['gold_expire'] = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
                    msg += "👑 اشتراک طلایی (نامحدود) ۷ روزه شما فعال شد!"
                elif "۳۰ روزه" in plan_name:
                    tg_db['users'][numeric_id]['is_gold'] = True
                    tg_db['users'][numeric_id]['gold_expire'] = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
                    msg += "💎 اشتراک طلایی (نامحدود) ۳۰ روزه شما فعال شد!"
                
                tg_db['users'][numeric_id]['has_bought'] = True
                save_tg_db(tg_db)
                requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": numeric_id, "text": msg, "parse_mode": "Markdown"})
                
        elif action_type == 'reject':
            order_found['status'] = 'رد شده'
            save_db(db)
            numeric_id = ''.join(filter(str.isdigit, order_found.get('tg_id', '')))
            if numeric_id:
                requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": numeric_id, "text": "❌ **پرداخت شما تایید نشد!**\n\nرسید واریزی شما توسط مدیریت رد شد. در صورت بروز مشکل به پشتیبانی تلگرام پیام دهید."})
                
    return redirect('/admin/panel')

@app.route('/admin/backup/<db_type>')
def backup_db(db_type):
    if not session.get('is_admin_logged_in'): return redirect('/admin')
    if db_type == 'site' and os.path.exists(DB_FILE): 
        return send_file(DB_FILE, as_attachment=True)
    elif db_type == 'bot':
        # مسیر دقیق دیتابیس ربات
        tg_path = "/home/manipnd/telegram_db.json"
        if os.path.exists(tg_path):
            return send_file(tg_path, as_attachment=True)
        else:
            return f"<h3 style='text-align:center; margin-top:50px; font-family:tahoma; direction:rtl;'>❌ فایل در مسیر {tg_path} یافت نشد!</h3>"
    return redirect('/admin/panel')

if __name__ == '__main__':
    # تنظیم پورت هوشمند برای سرورهای ابری
    port = int(os.environ.get("PORT", 5050))
    app.run(host='0.0.0.0', port=port, debug=False)
