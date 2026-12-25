import telebot
from telebot import types
import os
import time
import threading
import urllib.request
from flask import Flask
from threading import Thread
import psycopg2
import logging
import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ==========================================
# 1. إعدادات السيرفر والتنشيط
# ==========================================
app = Flask('')
@app.route('/')
def home(): return "Forge is lit. Bot is alive."
def run(): app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))

def self_ping():
    while True:
        try:
            time.sleep(60)
            url = "https://forge-bot-8m1e.onrender.com"
            urllib.request.urlopen(url, timeout=15)
        except Exception:
            pass

def keep_alive():
    t = Thread(target=run)
    t.start()
    Thread(target=self_ping, daemon=True).start()

# ==========================================
# 2. إعدادات البوت والقناة
# ==========================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9299875540:AAGklBiqDgoiqsMoKtQjxomSGo4WRL8rDQM")
ADMIN_ID = 7118133252
CHANNEL_USERNAME = "@htpphhh"
BINANCE_ID = "1271317532"

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres.fjuvxbwnhdwikzsajboa:qetuoadgjl2007@aws-0-ap-northeast-1.pooler.supabase.com:6543/postgres")

bot = telebot.TeleBot(BOT_TOKEN)

# ==========================================
# 3. قاعدة البيانات
# ==========================================
def get_db_connection():
    return psycopg2.connect(DATABASE_URL, sslmode='require')

def init_db():
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users
                     (user_id BIGINT PRIMARY KEY, username TEXT, first_name TEXT, joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        c.execute('''CREATE TABLE IF NOT EXISTS orders
                     (order_id TEXT PRIMARY KEY, user_id BIGINT, product_name TEXT, price NUMERIC, status TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        conn.commit()
        conn.close()
        logging.info("DB connected")
    except Exception as e:
        logging.error(f"DB error: {e}")

def add_user(user_id, username, first_name):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT INTO users (user_id, username, first_name) VALUES (%s, %s, %s) ON CONFLICT (user_id) DO NOTHING",
                  (user_id, username, first_name))
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"add_user error: {e}")

def get_all_users():
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT user_id FROM users")
        users = c.fetchall()
        conn.close()
        return [u[0] for u in users]
    except Exception:
        return []

def create_order(order_id, user_id, product_name, price):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT INTO orders (order_id, user_id, product_name, price, status) VALUES (%s, %s, %s, %s, 'pending')",
                  (order_id, user_id, product_name, price))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logging.error(f"create_order error: {e}")
        return False

def update_order_status(order_id, status):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("UPDATE orders SET status = %s WHERE order_id = %s", (status, order_id))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logging.error(f"update_order error: {e}")
        return False

def get_order(order_id):
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT user_id, product_name, price, status, created_at FROM orders WHERE order_id = %s", (order_id,))
        order = c.fetchone()
        conn.close()
        return order
    except Exception:
        return None

# ==========================================
# 4. المنتجات
# ==========================================
PRODUCTS = {
    "tg_0.50": {"name": "حساب تليجرام", "price": 0.50, "stock": "متوفر 10", "category": "telegram", "auto": False},
    "tg_1": {"name": "حساب تليجرام", "price": 1.00, "stock": "متوفر 10", "category": "telegram", "auto": False},
    "tg_2": {"name": "حساب تليجرام", "price": 2.00, "stock": "متوفر 10", "category": "telegram", "auto": False},
    "tg_3": {"name": "حساب تليجرام", "price": 3.00, "stock": "متوفر 10", "category": "telegram", "auto": False},
    "tg_ma": {"name": "رقم تليجرام المغرب 🇲🇦", "price": 0.70, "stock": "متوفر 1", "category": "telegram", "auto": False},

    "wa_ye": {"name": "رقم واتساب اليمن 🇾🇪", "price": 1.00, "stock": "متوفر كمية", "category": "whatsapp", "auto": False},
    "wa_us": {"name": "رقم واتساب أمريكا 🇺🇸", "price": 1.00, "stock": "متوفر كمية", "category": "whatsapp", "auto": False},
    "wa_eg": {"name": "رقم واتساب مصر 🇪🇬", "price": 0.90, "stock": "متوفر كمية", "category": "whatsapp", "auto": False},
    "wa_jo": {"name": "رقم واتساب الأردن 🇯🇴", "price": 1.00, "stock": "متوفر كمية", "category": "whatsapp", "auto": False},
    "wa_iq": {"name": "رقم واتساب العراق 🇮🇶", "price": 1.00, "stock": "متوفر كمية", "category": "whatsapp", "auto": False},
    "wa_rand": {"name": "رقم واتساب عشوائي", "price": 0.70, "stock": "متوفر كمية", "category": "whatsapp", "auto": False},

    "stars_50": {"name": "نجوم تليجرام 50 ⭐", "price": 1.20, "stock": "متوفر 5", "category": "stars", "auto": False},
    "stars_75": {"name": "نجوم تليجرام 75 ⭐", "price": 1.70, "stock": "متوفر 5", "category": "stars", "auto": False},
    "stars_100": {"name": "نجوم تليجرام 100 ⭐", "price": 2.35, "stock": "متوفر 5", "category": "stars", "auto": False},

    "pubg_60": {"name": "ببجي موبايل 60 شده", "price": 1.20, "stock": "متوفر", "category": "games", "auto": False},
    "pubg_300": {"name": "ببجي موبايل 300 شده", "price": 5.50, "stock": "متوفر", "category": "games", "auto": False},
    "pubg_600": {"name": "ببجي موبايل 600 شده", "price": 10.80, "stock": "متوفر", "category": "games", "auto": False},
    "ff_100": {"name": "فري فاير 100 جوهرة", "price": 1.20, "stock": "متوفر", "category": "games", "auto": False},
    "ff_200": {"name": "فري فاير 200 جوهرة", "price": 1.30, "stock": "متوفر", "category": "games", "auto": False},
    "ff_500": {"name": "فري فاير 500 جوهرة", "price": 5.50, "stock": "متوفر", "category": "games", "auto": False},
    "ff_1000": {"name": "فري فاير 1000 جوهرة", "price": 11.00, "stock": "متوفر", "category": "games", "auto": False},

    "visa_card": {"name": "بطاقة فيزا كارد", "price": 3.00, "stock": "متوفر حسب الطلب", "category": "other", "auto": False},
    "tiktok_2k": {"name": "حساب تيك توك (3k متابع)", "price": 7.00, "stock": "متوفر 1", "category": "other", "auto": False},
    "tiktok_1k": {"name": "حساب تيك توك (1300 متابع)", "price": 2.50, "stock": "متوفر 1", "category": "other", "auto": True},
    "insta_1200": {"name": "حساب انستجرام (1200 متابع)", "price": 3.00, "stock": "متوفر 1", "category": "other", "auto": False},
    "insta_1300": {"name": "حساب انستجرام (1300 متابع)", "price": 2.50, "stock": "متوفر 1", "category": "other", "auto": False},
}

TIKTOK_AUTO_USER = "s.x.x.x21"
TIKTOK_AUTO_PASS = "@mnbvcx12"

# ==========================================
# 5. التحقق من الاشتراك
# ==========================================
def check_subscription(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logging.warning(f"sub check failed: {e}")
        return False

# ==========================================
# 6. أوامر البوت
# ==========================================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_id = message.from_user.id
    add_user(user_id, message.from_user.username, message.from_user.first_name)

    if not check_subscription(user_id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 اشترك في القناة أولاً", url="https://t.me/htpphhh"))
        markup.add(types.InlineKeyboardButton("✅ تحقق من الاشتراك", callback_data="check_sub"))
        bot.reply_to(message, "عشان تستخدم البوت والمتجر، لازم تشترك في قناتنا أولاً:", reply_markup=markup)
        return

    show_main_menu(message.chat.id)

def show_main_menu(chat_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("🚀 خدمات الرشق", callback_data="cat_rush"))
    markup.add(
        types.InlineKeyboardButton("🟢 أرقام واتساب", callback_data="cat_whatsapp"),
        types.InlineKeyboardButton("🔵 حسابات تليجرام", callback_data="cat_telegram")
    )
    markup.add(
        types.InlineKeyboardButton("⭐ نجوم تليجرام", callback_data="cat_stars"),
        types.InlineKeyboardButton("🎮 شحن الألعاب", callback_data="cat_games")
    )
    markup.add(
        types.InlineKeyboardButton("🛒 منتجات أخرى", callback_data="cat_other"),
        types.InlineKeyboardButton("🔄 تبادل (ببجي / بيس)", callback_data="trade")
    )
    bot.send_message(chat_id, "أهلاً بك في المتجر! اختر القسم اللي تبيه:", reply_markup=markup)

def show_category(chat_id, message_id, category):
    markup = types.InlineKeyboardMarkup()

    if category == "rush":
        markup.add(types.InlineKeyboardButton("رشق تيك توك", callback_data="rush_tiktok"))
        markup.add(types.InlineKeyboardButton("رشق انستجرام", callback_data="rush_insta"))
        markup.add(types.InlineKeyboardButton("رشق واتساب", callback_data="rush_wa"))
        markup.add(types.InlineKeyboardButton("رشق تليجرام", callback_data="rush_tg"))
        markup.add(types.InlineKeyboardButton("رشق فيسبوك", callback_data="rush_fb"))
        markup.add(types.InlineKeyboardButton("🔙 رجوع للقائمة الرئيسية", callback_data="back_main"))

        bot.delete_message(chat_id, message_id)
        bot.send_photo(chat_id, "https://i.postimg.cc/V6kGbFGw/20261118-210921.jpg", caption="اختر المنصة لرشقها:", reply_markup=markup)
        return

    for key, prod in PRODUCTS.items():
        if prod["category"] == category:
            auto_tag = " ⚡ شراء تلقائي" if prod.get("auto") else ""
            text = f"{prod['name']} — {prod['price']}${auto_tag} ({prod['stock']})"
            markup.add(types.InlineKeyboardButton(text=text, callback_data=f"buy:{key}"))

    markup.add(types.InlineKeyboardButton("🔙 رجوع للأقسام", callback_data="back_main"))
    bot.edit_message_text("اختر المنتج اللي تبيه:", chat_id, message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "back_main")
def handle_back_main(call):
    bot.delete_message(call.message.chat.id, call.message.message_id)
    show_main_menu(call.message.chat.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith('cat_'))
def handle_category(call):
    category = call.data.split("_")[1]
    show_category(call.message.chat.id, call.message.message_id, category)

@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def handle_check_sub(call):
    if check_subscription(call.from_user.id):
        bot.answer_callback_query(call.id, "✅ تم التحقق بنجاح!")
        bot.delete_message(call.message.chat.id, call.message.message_id)
        show_main_menu(call.message.chat.id)
    else:
        bot.answer_callback_query(call.id, "❌ أنت لم تشترك في القناة بعد!", show_alert=True)

@bot.callback_query_handler(func=lambda call: call.data.startswith('buy:'))
def handle_buy(call):
    product_key = call.data.split(":")[1]
    product = PRODUCTS.get(product_key)
    if not product:
        return

    bot.answer_callback_query(call.id)
    order_id = str(int(time.time()))[-6:]
    price = product['price']

    create_order(order_id, call.from_user.id, product['name'], price)

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ لقد قمت بالتحويل", callback_data=f"paid:{order_id}"))
    markup.add(types.InlineKeyboardButton("🔙 رجوع", callback_data="back_main"))

    text = (
        f"🛒 *طلبك جاهز للدفع* 🛒\n\n"
        f"المنتج: {product['name']}\n"
        f"السعر: {price}$\n\n"
        f"💳 *طريقة الدفع (بينانس):*\n"
        f"يرجى تحويل المبلغ إلى الآيدي التالي:\n"
        f"`{BINANCE_ID}`\n\n"
        f"🧾 *معرف الطلب الخاص بك:*\n"
        f"`{order_id}`\n\n"
        f"⚠️ *تنبيه:* الطلب صالح لمدة 10 دقائق فقط.\n"
        f"بعد إتمام التحويل، اضغط زر (لقد قمت بالتحويل) بالأسفل."
    )

    bot.send_message(call.message.chat.id, text, parse_mode="Markdown", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('paid:'))
def handle_paid(call):
    order_id = call.data.split(":")[1]
    order = get_order(order_id)

    if not order:
        bot.answer_callback_query(call.id, "❌ هذا الطلب غير موجود.", show_alert=True)
        return

    order_time = order[4]
    now = datetime.datetime.now(datetime.timezone.utc)
    diff = (now - order_time).total_seconds() / 60

    if diff > 10:
        update_order_status(order_id, 'expired')
        bot.answer_callback_query(call.id, "❌ عذراً، انتهت صلاحية هذا الطلب (10 دقائق). يرجى إنشاء طلب جديد.", show_alert=True)
        return

    update_order_status(order_id, 'awaiting_proof')

    msg = bot.send_message(
        call.message.chat.id,
        f"✅ تم استلام طلبك رقم `{order_id}`.\n\n"
        f"📝 *الخطوة الأخيرة:* يرجى إرسال *رقم عملية التحويل (Transaction ID)* هنا في الشات.\n"
        f"(الرقم الطويل اللي يطلع لك في إيصال بينانس).",
        parse_mode="Markdown"
    )

    bot.register_next_step_handler(msg, process_transaction_id, order_id)

def process_transaction_id(message, order_id):
    tx_id = message.text.strip()

    order = get_order(order_id)
    if not order:
        bot.reply_to(message, "❌ حدث خطأ، الطلب غير موجود.")
        return

    # إشعار المالك مع رقم العملية وأزرار التحكم
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ تأكيد الطلب وإرسال الحساب", callback_data=f"confirm_order:{order_id}"))
    markup.add(types.InlineKeyboardButton("❌ رفض الطلب", callback_data=f"reject_order:{order_id}"))

    try:
        bot.send_message(
            ADMIN_ID,
            f"🔔 *تنبيه إداري:*\n"
            f"المستخدم @{message.from_user.username} (ID: {message.from_user.id}) أرسل رقم عملية تحويل:\n"
            f"معرف الطلب: `{order_id}`\n"
            f"رقم العملية (TXID): `{tx_id}`\n"
            f"المنتج: {order[1]}\n"
            f"السعر: {order[2]}$\n\n"
            f"الرجاء التحقق من بينانس، ثم اضغط (تأكيد الطلب) لإرسال الحساب للعميل.",
            parse_mode="Markdown",
            reply_markup=markup
        )

        # إعلام العميل
        bot.reply_to(
            message,
            f"✅ تم استلام رقم العملية بنجاح.\n\n"
            f"طلبك الآن (قيد المراجعة) من قبل الإدارة. سيتم إرسال الحساب فور التأكد من التحويل.",
        )

    except Exception as e:
        logging.error(f"error sending to admin: {e}")
        bot.reply_to(message, "❌ حدث خطأ، يرجى المحاولة لاحقاً.")

@bot.callback_query_handler(func=lambda call: call.data.startswith('confirm_order:'))
def handle_confirm_order(call):
    if str(call.from_user.id) != str(ADMIN_ID):
        bot.answer_callback_query(call.id, "❌ هذا الزر خاص بالمالك فقط.", show_alert=True)
        return

    order_id = call.data.split(":")[1]
    order = get_order(order_id)

    if not order:
        bot.answer_callback_query(call.id, "❌ الطلب غير موجود.", show_alert=True)
        return

    update_order_status(order_id, 'completed')

    auto_text = (
        f"✅ *تم تأكيد الدفع بنجاح!*\n\n"
        f"تفضل بيانات حسابك:\n"
        f"👤 *اسم المستخدم:* `{TIKTOK_AUTO_USER}`\n"
        f"🔑 *كلمة المرور:* `{TIKTOK_AUTO_PASS}`\n\n"
        f"نتمنى لك تجربة ممتازة. شكراً لثقتك!"
    )

    try:
        bot.send_message(order[0], auto_text, parse_mode="Markdown")
        bot.send_message(ADMIN_ID, f"✅ تم تأكيد الطلب `{order_id}` وإرسال الحساب للعميل.")
    except Exception as e:
        bot.send_message(ADMIN_ID, f"❌ فشل إرسال الحساب للعميل: {e}")

    bot.edit_message_text(
        f"✅ تم تأكيد الطلب `{order_id}` بنجاح.",
        call.message.chat.id,
        call.message.message_id
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('reject_order:'))
def handle_reject_order(call):
    if str(call.from_user.id) != str(ADMIN_ID):
        bot.answer_callback_query(call.id, "❌ هذا الزر خاص بالمالك فقط.", show_alert=True)
        return

    order_id = call.data.split(":")[1]
    order = get_order(order_id)

    if not order:
        bot.answer_callback_query(call.id, "❌ الطلب غير موجود.", show_alert=True)
        return

    update_order_status(order_id, 'rejected')

    try:
        bot.send_message(order[0], f"❌ نعتذر، تم رفض طلبك رقم `{order_id}`. تأكد من التحويل أو تواصل مع المالك: @Hanialakhali", parse_mode="Markdown")
    except:
        pass

    bot.edit_message_text(
        f"❌ تم رفض الطلب `{order_id}`.",
        call.message.chat.id,
        call.message.message_id
    )

@bot.message_handler(content_types=['photo'])
def handle_photo_proof(message):
    try:
        bot.reply_to(message, "✅ تم استلام صورة الإثبات. المالك سيقوم بمراجعتها قريباً، شكراً لك.")
        bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
        bot.send_message(ADMIN_ID, f"📸 صورة إثبات تحويل جديدة من @{message.from_user.username} (ID: {message.from_user.id})")
    except Exception as e:
        logging.error(f"photo proof error: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('rush_'))
def handle_rush(call):
    platform = call.data.split('_')[1]

    rush_images = {
        "tiktok": "https://i.postimg.cc/V6kGbFGw/20261118-210921.jpg",
        "insta": "https://i.postimg.cc/FKHF1M4k/20261118-212111.jpg",
        "wa": "https://i.postimg.cc/pTnHFxck/20261118-212035.jpg",
        "tg": "https://i.postimg.cc/hPnBfkLr/20261118-212014.jpg",
        "fb": "https://i.postimg.cc/qB3Jtc92/20261118-212051.jpg"
    }

    names = {
        "tiktok": "تيك توك", "insta": "انستجرام", "wa": "واتساب",
        "tg": "تليجرام", "fb": "فيسبوك"
    }

    bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔙 رجوع لقسم الرشق", callback_data="cat_rush"))

    bot.delete_message(call.message.chat.id, call.message.message_id)

    bot.send_photo(
        call.message.chat.id,
        rush_images.get(platform, rush_images["tiktok"]),
        caption=f"اخترت: رشق {names.get(platform, platform)}\n\nلإتمام الطلب، تواصل مع المالك مباشرة:\n👤 @Hanialakhali",
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data == "contact_owner")
def handle_contact_owner(call):
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "لإتمام الطلب، تواصل مع المالك مباشرة على تيليجرام:\n👤 @Hanialakhali")

@bot.callback_query_handler(func=lambda call: call.data == "trade")
def handle_trade(call):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🎮 ببجي (PUBG)", callback_data="trade_pubg"))
    markup.add(types.InlineKeyboardButton("⚽ بيس (PES)", callback_data="trade_pes"))
    markup.add(types.InlineKeyboardButton("🔙 رجوع للقائمة الرئيسية", callback_data="back_main"))

    bot.edit_message_text("اختر اللعبة اللي تبغى تتبادل مقابلها:", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "trade_pubg")
def handle_trade_pubg(call):
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "🎮 *تبادل ببجي (PUBG)*\n\nتقدر تبدل أي منتج من منتجاتنا مقابل حساب ببجي.\n\nللتفاهم، تواصل مع المالك مباشرة:\n👤 @Hanialakhali", parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data == "trade_pes")
def handle_trade_pes(call):
    bot.answer_callback_query(call.id)
    bot.send_message(call.message.chat.id, "⚽ *تبادل بيس (PES)*\n\nتقدر تبدل أي منتج من منتجاتنا مقابل حساب بيس.\n\nللتفاهم، تواصل مع المالك مباشرة:\n👤 @Hanialakhali", parse_mode="Markdown")

@bot.message_handler(commands=['stats'])
def show_stats(message):
    if str(message.from_user.id) == str(ADMIN_ID):
        bot.reply_to(message, "⏳ جاري الفحص الدقيق للمستخدمين (قد يأخذ دقيقة)...")
        users = get_all_users()
        active_count = 0

        for uid in users:
            try:
                bot.send_message(uid, ".", disable_notification=True)
                active_count += 1
            except Exception:
                pass

        bot.reply_to(message, f"📊 العدد الحقيقي للمستخدمين النشطين: {active_count}")
    else:
        bot.reply_to(message, "هذا الأمر خاص بصاحب المتجر فقط.")

@bot.message_handler(commands=['broadcast'])
def broadcast(message):
    if str(message.from_user.id) != str(ADMIN_ID):
        bot.reply_to(message, "هذا الأمر خاص بصاحب المتجر فقط.")
        return
    msg = bot.reply_to(message, "✍️ اكتب الرسالة اللي تبغى ترسلها لكل المستخدمين:")
    bot.register_next_step_handler(msg, send_broadcast)

def send_broadcast(message):
    text = message.text
    users = get_all_users()
    bot.reply_to(message, f"⏳ جاري إرسال الإشعار لـ {len(users)} مستخدم...")
    success = 0
    failed = 0
    for user_id in users:
        try:
            bot.send_message(user_id, f"📢 إشعار من المتجر:\n\n{text}")
            success += 1
            time.sleep(0.05)
        except Exception as e:
            failed += 1
            logging.warning(f"فشل الإرسال للمستخدم {user_id}: {e}")
    bot.reply_to(message, f"✅ تم إرسال الإشعار لـ {success} مستخدم.\n❌ فشل الإرسال لـ {failed} مستخدم.")

# ==========================================
# 7. التشغيل
# ==========================================
if __name__ == "__main__":
    init_db()
    keep_alive()
    logging.info("Bot starting...")
    bot.infinity_polling(timeout=30, long_polling_timeout=25)