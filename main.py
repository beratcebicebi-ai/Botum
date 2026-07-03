import telebot
from telebot import types
import json
import random
import time
import threading
import os
from datetime import datetime
from flask import Flask

# ============================================================
# 🌐 RENDER CANLI TUTMA (KEEP-ALIVE) SİSTEMİ
# ============================================================
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running!"

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)

# ============================================================
# ⚙️ GENEL YAPILANDIRMA (CONFIG)
# ============================================================

BOT_TOKEN = "8112935528:AAFm0vq209-ahpdi7x_SNSBl7Z7q8HAao9E"
ADMIN_IDS = [8796806828]
STATUS_CHANNELS = [] 

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")
DB_FILE = "sms_panel_v7.json"

FORCE_CHANNELS = [
    {"link": "https://t.me/HzSyrox", "id": -1003971853938}
]
xox_games = {}
user_msg_times = {}
BAD_WORDS = ["amkOgluqokqna", "ae", "oçvip", "orospunine", "piç99119", "sikerimjswkwk", "siktirsjwkwk", "yarrakanajaj", "yavşakjaqjqk", "pezevenkajajqj", "götoşajqkqk", "amkuzajakak", "kuzwjakak"]

# ============================================================
# 💾 GELİŞMİŞ VERİ TABANI MOTORU
# ============================================================

def load_database():
    default_products = {
      #  "netflix": {"name": "🎬 Netflix VIP", "price": 15},
       # "exxen": {"name": "🏟️ Exxen Spor", "price": 15},
       # "youtube": {"name": "▶️ YouTube Premium", "price": 30},
       # "pubg": {"name": "🎯 PUBG VIP Hile", "price": 15},
      #  "carparking": {"name": "🏎️ Car Parking 20K", "price": 10},
     #   "hesapkapatma": {"name": "⚡ Hesap Kapatıcı Tool", "price": 10},
     #   "kaspersky": {"name": "🛡️ Kaspersky VIP", "price": 20},
    #    "cpviptool": {"name": "🏎️ CP Özel VIP Tool", "price": 15},
        #"pubgconfig": {"name": "⚙️ PUBG Config", "price": 8} 
        
    }
    if not os.path.exists(DB_FILE):
        default = {
            "users": {}, "groups": {},
            "stats": {"total_spent": 0, "total_orders": 0, "start_date": str(datetime.now())},
            "logs": [], "gift_codes": {}, "bot_status": "active",
            "products": default_products
        }
        with open(DB_FILE, "w", encoding="utf-8") as f: json.dump(default, f, indent=4)
        return default
    with open(DB_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if "gift_codes" not in data: data["gift_codes"] = {} 
        if "bot_status" not in data: data["bot_status"] = "active"
        if "groups" not in data: data["groups"] = {}
        if "products" not in data: data["products"] = default_products
        for gid, gdata in list(data["groups"].items()):
            if isinstance(gdata, str): data["groups"][gid] = {"title": gdata, "lang": "tr", "warnings": {}}
        return data

def save_database(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

db = load_database()

def check_user_exists(uid, ref_id=None):
    uid = str(uid)
    if uid in db["users"]:
        if "language" not in db["users"][uid]: db["users"][uid]["language"] = None
        if "is_banned" not in db["users"][uid]: db["users"][uid]["is_banned"] = False
        if "order_history" not in db["users"][uid]: db["users"][uid]["order_history"] = []
        return

    if uid not in db["users"]:
        db["users"][uid] = {
            "balance": 0, "is_premium": False, "is_banned": False,
            "refs": 0, "orders_count": 0, "order_history": [],
            "last_bonus_time": 0, "reg_date": str(datetime.now()), "language": None
        }
        if ref_id and str(ref_id) in db["users"] and str(ref_id) != uid:
            db["users"][str(ref_id)]["balance"] += 1
            db["users"][str(ref_id)]["refs"] += 1
            try: bot.send_message(ref_id, "🥂 <b>Tebrikler!</b> Davet linkinizle yeni bir üye katıldı, +1 Puan kazandınız!")
            except: pass
        save_database(db)

def is_user_subscribed(uid):
    for channel in FORCE_CHANNELS:
        try:
            status = bot.get_chat_member(channel["id"], uid).status
            if status in ['left', 'kicked']: return False
        except Exception as e:
            print(f"Kanal Kontrol Hatası ({channel['link']}): {e}")
            # Eğer bot kanalda yönetici değilse veya ID yanlışsa buraya düşer.
            # Kullanıcıyı mağdur etmemek için geçici olarak True dönebiliriz 
            # ama sen kontrol olsun istediğin için burayı yönetici uyarısı olarak kalsın.
            return False 
    return True

def notify_admins(text):
    for admin in ADMIN_IDS:
        try: bot.send_message(admin, text)
        except: pass

def notify_admins_with_markup(text, markup):
    for admin in ADMIN_IDS:
        try: bot.send_message(admin, text, reply_markup=markup)
        except: pass

def notify_everyone(status_msg):
    for ch_id in STATUS_CHANNELS:
        try: 
            bot.send_message(ch_id, status_msg)
            time.sleep(0.5) 
        except: pass
    for user_id in db.get("users", {}):
        try: 
            bot.send_message(int(user_id), status_msg)
            time.sleep(0.1) 
        except: pass

# ============================================================
# 🎬 HAREKETLİ ANİMASYON FONKSİYONLARI (PREMIUM GÖRÜNÜM)
# ============================================================
def animated_loading(chat_id, final_text, markup=None):
    msg = bot.send_message(chat_id, "⏳ <i>Sistem başlatılıyor...</i>")
    frames = [
        "⏳ <b>Güvenli bağlantı kuruluyor...</b>\n[▰▱▱▱▱▱▱▱▱▱] 10%",
        "📡 <b>Şifreli tünel açılıyor...</b>\n[▰▰▰▰▱▱▱▱▱▱] 40%",
        "🛡️ <b>VIP Sunucuya bağlanılıyor...</b>\n[▰▰▰▰▰▰▰▱▱▱] 70%",
        "🚀 <b>İşlem tamamlanıyor...</b>\n[▰▰▰▰▰▰▰▰▰▰] 100%"
    ]
    for frame in frames:
        time.sleep(0.7) 
        try: bot.edit_message_text(frame, chat_id, msg.message_id)
        except: pass
            
    time.sleep(0.5)
    try: bot.edit_message_text(final_text, chat_id, msg.message_id, reply_markup=markup)
    except: pass

def animated_premium_upgrade(chat_id, final_text):
    msg = bot.send_message(chat_id, "🔐 <i>Premium protokolü başlatılıyor...</i>")
    frames = [
        "⚡ <b>VIP Yetkiler tanımlanıyor...</b>\n[▰▰▰▱▱▱▱▱▱▱]",
        "💎 <b>Premium rozeti parlatılıyor...</b>\n[▰▰▰▰▰▰▱▱▱▱]",
        "🚀 <b>Sistem VIP moda geçiriliyor...</b>\n[▰▰▰▰▰▰▰▰▰▱]",
        "✨ <b>İşlem Başarılı!</b>\n[▰▰▰▰▰▰▰▰▰▰]"
    ]
    for frame in frames:
        time.sleep(0.7) 
        try: bot.edit_message_text(frame, chat_id, msg.message_id)
        except: pass
            
    time.sleep(0.5)
    try: bot.edit_message_text(final_text, chat_id, msg.message_id)
    except: pass

def show_premium_profile(chat_id, msg_id, final_text, markup):
    try:
        bot.edit_message_text("💎 <i>VIP Sistemine Bağlanılıyor...</i>", chat_id, msg_id)
        time.sleep(0.5)
        bot.edit_message_text("✨ <i>Premium Ayrıcalıkları Kontrol Ediliyor...</i>", chat_id, msg_id)
        time.sleep(0.5)
        bot.edit_message_text(final_text, chat_id, msg_id, reply_markup=markup)
    except: pass

# ============================================================
# ⌨️ KLAVYE VE MENÜ SİSTEMLERİ (LÜKS TASARIM)
# ============================================================
def get_main_keyboard(uid):
    lang = db["users"][str(uid)].get("language")
    if not lang: lang = "tr"
    
    current_hour = datetime.now().hour
    if 6 <= current_hour < 19:
        greet_tr, greet_en, greet_de, greet_ar = "☀️ Günaydın", "☀️ Good morning", "☀️ Guten Morgen", "☀️ صباح الخير"
    else:
        greet_tr, greet_en, greet_de, greet_ar = "🌙 İyi geceler", "🌙 Good night", "🌙 Gute Nacht", "🌙 تصبحون على خير"
    
    all_texts = {
        "tr": {
            "profile": "⚜️ Profilim", "bonus": "🌟 Günlük Bonus", "referral": "🤝 Davet Et Kazan",
            "leaderboard": "🏆 Lider Top 10", "premium": "👑 Premium Ayrıcalığı", "otp_group": "💬 Gurup", "otp_group": "💬 Admin",
            "redeem": "🎫 Promosyon Kodu", "lang": "🌍 Dil Değiştir", "support": "🛎️ 7/24 Destek",
            "shopping": "🛒 VIP Mağaza", "orders": "🧾 Sipariş Geçmişi", "transfer": "💸 Puan Transferi",
            "admin_panel": "⚙️ YÖNETİM MERKEZİ",
            "welcome": f"{greet_tr}!\n✨ <b>Dijital Alışveriş Merkezine Hoşgeldiniz!</b>\nLütfen yapmak istediğiniz işlemi seçiniz:",
            "refund_btn": "💳 Bakiye İadesi", "balance_btn": "💎 Bakiye: {} Puan"
        },
        "en": {
            "profile": "⚜️ My Profile", "bonus": "🌟 Daily Bonus", "referral": "🤝 Invite & Earn",
            "leaderboard": "🏆 Top 10 Leaders", "premium": "👑 Premium Status", "otp_group": "💬 Admin V1",
            "redeem": "🎫 Promo Code", "lang": "🌍 Language", "support": "🛎️ 24/7 Support",
            "shopping": "🛍️ VIP Store", "orders": "🧾 Order History", "transfer": "🔄 Point Transfer",
            "admin_panel": "⚙️ ADMIN CENTER",
            "welcome": f"{greet_en}!\n✨ <b>Welcome to Digital Hub!</b>\nPlease select an operation:",
            "refund_btn": "💳 Refund Request", "balance_btn": "💎 Balance: {} Pts"
        }
    }
    
    texts = all_texts.get(lang, all_texts["tr"])
    user_balance = db["users"][str(uid)]["balance"]

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(texts["profile"], callback_data="nav_profile"),
        types.InlineKeyboardButton(texts["bonus"], callback_data="nav_bonus")
    )
    markup.add(
        types.InlineKeyboardButton(texts["shopping"], callback_data="nav_shopping"),
        types.InlineKeyboardButton(texts["premium"], callback_data="nav_premium_buy")
    )
    markup.add(
        types.InlineKeyboardButton(texts["orders"], callback_data="nav_orders"),
        types.InlineKeyboardButton(texts["transfer"], callback_data="nav_transfer")
    )
    markup.add(
        types.InlineKeyboardButton(texts["referral"], callback_data="nav_referral"),
        types.InlineKeyboardButton(texts["leaderboard"], callback_data="nav_leaderboard")
    )
    markup.add(
        types.InlineKeyboardButton(texts["otp_group"], url="@belirisizim"),
        types.InlineKeyboardButton(texts["otp_group"], url="@belirisizim"),
        types.InlineKeyboardButton(texts["redeem"], callback_data="nav_redeem")
    )
    markup.add(
        types.InlineKeyboardButton(texts["lang"], callback_data="nav_lang"),
        types.InlineKeyboardButton(texts["support"], callback_data="nav_support")
    )
    
    if int(uid) in ADMIN_IDS:
        markup.add(types.InlineKeyboardButton(texts["admin_panel"], callback_data="adm_dashboard"))
        
    markup.add(types.InlineKeyboardButton(texts["refund_btn"], callback_data="nav_refund"))
    markup.add(types.InlineKeyboardButton(texts["balance_btn"].format(user_balance), callback_data="nav_profile"))
    
    return markup, texts

def get_admin_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("📊 Analiz Raporu", callback_data="adm_stats"), types.InlineKeyboardButton("📢 Global Duyuru", callback_data="adm_broadcast"))
    markup.add(types.InlineKeyboardButton("💎 Puan Tanımla", callback_data="adm_add_balance"), types.InlineKeyboardButton("🗑️ Puan Sil", callback_data="adm_sub_balance"))
    markup.add(types.InlineKeyboardButton("🎫 Promosyon Üret", callback_data="adm_create_gift"), types.InlineKeyboardButton("✉️ Direkt Mesaj", callback_data="adm_send_msg"))
    markup.add(types.InlineKeyboardButton("👑 VIP Yap", callback_data="adm_give_prem"), types.InlineKeyboardButton("❌ VIP İptal", callback_data="adm_take_prem"))
    markup.add(types.InlineKeyboardButton("🛒 Ürün Ekle", callback_data="adm_add_product"), types.InlineKeyboardButton("🗑️ Ürün Sil", callback_data="adm_del_product"))
    markup.add(types.InlineKeyboardButton("🚫 Kullanıcı Banla", callback_data="adm_ban_user"), types.InlineKeyboardButton("🔓 Ban Kaldır", callback_data="adm_unban_user"))
    markup.add(types.InlineKeyboardButton("🔍 Profil İncele", callback_data="adm_user_info"), types.InlineKeyboardButton("📂 DB Yedekle", callback_data="adm_get_db"))
    markup.add(types.InlineKeyboardButton("📜 Son Loglar", callback_data="adm_view_logs"), types.InlineKeyboardButton("⚙️ Sistem Durumu", callback_data="adm_bot_status"))
    markup.add(types.InlineKeyboardButton("🎁 Çekiliş Başlat", callback_data="adm_giveaway"), types.InlineKeyboardButton("📢 Gruplara Gönder", callback_data="adm_group_msg"))
    markup.add(types.InlineKeyboardButton("💥 DB Sıfırla", callback_data="adm_reset_db"), types.InlineKeyboardButton("🔙 Çıkış", callback_data="nav_main"))
    return markup

def get_language_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(types.InlineKeyboardButton("🇹🇷 Türkçe", callback_data="lang_tr"), types.InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"))
    markup.add(types.InlineKeyboardButton("🇩🇪 Deutsch", callback_data="lang_de"), types.InlineKeyboardButton("🇸🇦 العربية", callback_data="lang_ar"))
    return markup

def get_captcha_keyboard(user_id):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🛡️ İnsanım, Doğrula!", callback_data=f"captcha_{user_id}"))
    return markup

# ============================================================
# 🕹️ XOX SİSTEMİ ÇİZİM MOTORU
# ============================================================
def draw_xox_board(chat_id):
    game = xox_games[chat_id]
    markup = types.InlineKeyboardMarkup(row_width=3)
    buttons = [types.InlineKeyboardButton(text=cell, callback_data=f"xox_{i}") for i, cell in enumerate(game["board"])]
    markup.add(*buttons)
    return markup

def check_xox_winner(board):
    win_cond = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
    for a, b, c in win_cond:
        if board[a] == board[b] == board[c] and board[a] != "⬜": return board[a]
    if "⬜" not in board: return "BERABERE"
    return None

# ============================================================
# 🕹️ CALLBACK HANDLER (ANA MOTOR & XOX & CAPTCHA)
# ============================================================

@bot.callback_query_handler(func=lambda call: True)
def process_callbacks(call):
    uid = str(call.from_user.id)
    chat_id = call.message.chat.id
    
    # --- CAPTCHA KONTROLÜ ---
    if call.data.startswith("captcha_"):
        target_id = call.data.split("_")[1]
        if uid == target_id:
            try:
                bot.restrict_chat_member(chat_id, int(uid), can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True)
                bot.delete_message(chat_id, call.message.message_id)
                bot.answer_callback_query(call.id, "✨ Doğrulama başarılı! Hoş geldin.", show_alert=True)
            except: bot.answer_callback_query(call.id, "⚠️ Botun yönetici yetkisi yok!", show_alert=True)
        else: bot.answer_callback_query(call.id, "⚠️ Bu buton sana ait değil!", show_alert=True)
        return

    # --- XOX OYUNU CALLBACK KONTROLÜ ---
    if call.data.startswith("xox_"):
        if chat_id not in xox_games:
            bot.answer_callback_query(call.id, "⚠️ Oyun süresi doldu.", show_alert=True)
            return
            
        game = xox_games[chat_id]
        if game["p2"] is None and uid != game["p1"]:
            game["p2"] = uid
            bot.answer_callback_query(call.id, "⚔️ Oyuna katıldın!")
            
        if uid not in [game["p1"], game["p2"]]:
            bot.answer_callback_query(call.id, "⚠️ Sen bu oyunda değilsin!", show_alert=True)
            return
            
        current_player_id = game["p1"] if game["turn"] == "❌" else game["p2"]
        if uid != current_player_id:
            bot.answer_callback_query(call.id, "⏳ Sıranı bekle!", show_alert=True)
            return
            
        cell_index = int(call.data.split("_")[1])
        if game["board"][cell_index] != "⬜":
            bot.answer_callback_query(call.id, "⚠️ Bu kare dolu!", show_alert=True)
            return
            
        game["board"][cell_index] = game["turn"]
        winner = check_xox_winner(game["board"])
        
        if winner:
            if winner == "BERABERE": bot.edit_message_text("🤝 <b>Oyun Berabere Bitti! İki taraf da çok iyiydi.</b>", chat_id, call.message.message_id, reply_markup=draw_xox_board(chat_id))
            else: bot.edit_message_text(f"🏆 <b>Muhteşem Zafer! Kazanan:</b> {winner}", chat_id, call.message.message_id, reply_markup=draw_xox_board(chat_id))
            del xox_games[chat_id]
        else:
            game["turn"] = "⭕" if game["turn"] == "❌" else "❌"
            next_turn = "❌ (Oyuncu 1)" if game["turn"] == "❌" else "⭕ (Oyuncu 2)"
            bot.edit_message_text(f"⚔️ <b>Büyük Kapışma Devam Ediyor</b>\nSıra: {next_turn}", chat_id, call.message.message_id, reply_markup=draw_xox_board(chat_id))
        bot.answer_callback_query(call.id)
        return

    # --- NORMAL MENÜ İŞLEMLERİ (Sadece Özel Mesajlarda) ---
    if call.message.chat.type != 'private': return
    bot.answer_callback_query(call.id)
    check_user_exists(uid)

    if db.get("bot_status", "active") != "active" and int(uid) not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "🛠️ Sistem Bakımda/Kapalı!", show_alert=True)
        return

    if db["users"][uid].get("is_banned") and int(uid) not in ADMIN_IDS: return

    if call.data == "nav_main":
        if not is_user_subscribed(int(uid)):
            kb = types.InlineKeyboardMarkup()
            for i, ch in enumerate(FORCE_CHANNELS, 1): kb.add(types.InlineKeyboardButton(f"✅ Kanal {i}", url=ch["link"]))
            kb.add(types.InlineKeyboardButton("🔄 Kontrol Et", callback_data="nav_main"))
            bot.answer_callback_query(call.id, "⚠️ Hala kanallara abone değilsiniz!", show_alert=True)
            return

        kb, txts = get_main_keyboard(uid)
        bot.edit_message_text(txts['welcome'], call.message.chat.id, call.message.message_id, reply_markup=kb)

    elif call.data == "nav_profile":
        u = db["users"][uid]
        txt = (f"⚜️ <b>VIP Profil Özeti</b>\n\n"
               f"🆔 <b>Kullanıcı ID:</b> <code>{uid}</code>\n"
               f"💎 <b>Cüzdan Bakiyesi:</b> {u['balance']} Puan\n"
               f"👑 <b>VIP Statüsü:</b> {'✅ Aktif' if u['is_premium'] else '❌ Pasif'}\n"
               f"🤝 <b>Davet Edilen:</b> {u['refs']} Kişi\n"
               f"🛍️ <b>Toplam Sipariş:</b> {u['orders_count']}\n"
               f"📅 <b>Kayıt Tarihi:</b> {u['reg_date'][:16]}")
        
        markup = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Ana Merkeze Dön", callback_data="nav_main"))
        
        if u.get("is_premium"):
            threading.Thread(target=show_premium_profile, args=(call.message.chat.id, call.message.message_id, txt, markup)).start()
        else:
            bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif call.data == "nav_orders":
        history = db["users"][uid].get("order_history", [])
        if not history: txt = "🧾 <b>Sipariş Geçmişiniz</b>\n\nSistem kayıtlarında herhangi bir işleminiz bulunmuyor."
        else: txt = "🧾 <b>Sipariş Geçmişiniz (Son 15)</b>\n\n" + "\n".join(history)
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("🔙 Ana Merkeze Dön", callback_data="nav_main"))
        bot.edit_message_text(txt, call.message.chat.id, call.message.message_id, reply_markup=kb)

    elif call.data == "nav_transfer":
        msg = bot.send_message(call.message.chat.id, "🔄 <b>Puan Transfer Merkezi</b>\n\nLütfen puan göndermek istediğiniz kişinin <b>ID numarasını</b> yazın:")
        bot.register_next_step_handler(msg, transfer_id_step, uid)

    # --- ALIŞVERİŞ (MAĞAZA) BÖLÜMÜ ---
    elif call.data == "nav_shopping":
        m = types.
        
