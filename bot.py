#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
✨ ربات ارتعاش اسم (Arzyabi ESM)
محاسبه رایگان ارتعاش اسم با حساب ابجد کبیر و طبایع حروف،
و تحلیل جامع ۱۸ بخشی پس از پرداخت (تأیید خودکار).

متغیرهای محیطی:
  BOT_TOKEN   (الزامی)
  OWNER_ID    (اختیاری) - رسیدها برای این شناسه فرستاده می‌شود
  EXIT_AFTER_MINUTES (اختیاری)
  DATA_DIR    (اختیاری)
"""

import json
import os
import re
import time

import requests

from content import (ABJAD, ELEMENT_LETTERS, ELEMENT_ORDER, ELEMENT_FA, ELEMENT_ADJ, NUM_FA,
                     ELEMENT_FREE, NUMBER_FREE, ANGELS, FREE_DISCLAIMER,
                     NUMBER_PAID, ELEMENT_PAID, PAID_DISCLAIMER)

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("❌ BOT_TOKEN تعریف نشده است")
OWNER_ID = os.environ.get("OWNER_ID", "").strip()
try:
    EXIT_AFTER_MINUTES = float(os.environ.get("EXIT_AFTER_MINUTES", "0") or 0)
except ValueError:
    EXIT_AFTER_MINUTES = 0.0

PRICE_TEXT = "۱۹۰ هزار تومان"
CARD_NUMBER = "6037-9981-1278-9796"
CARD_OWNER = "علیرضا صوت داودی"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
os.makedirs(DATA_DIR, exist_ok=True)
USERS_FILE = os.path.join(DATA_DIR, "users.json")
STATS_FILE = os.path.join(DATA_DIR, "stats.json")
API = "https://api.telegram.org/bot" + TOKEN


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


users = load_json(USERS_FILE, {})
stats = load_json(STATS_FILE, {"free": 0, "paid": 0})


def tg(method, params=None):
    for attempt in range(3):
        try:
            r = requests.post(API + "/" + method, json=params or {}, timeout=90)
            data = r.json()
            if data.get("ok"):
                return data.get("result")
            print("TG error", method, data)
            if data.get("error_code") == 429:
                time.sleep(data.get("parameters", {}).get("retry_after", 3))
                continue
            return None
        except Exception as e:
            print("TG exception", method, e)
            time.sleep(2)
    return None


def send(chat_id, text, markup=None):
    p = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if markup:
        p["reply_markup"] = markup
    return tg("sendMessage", p)


def send_long(chat_id, parts, markup=None):
    """ارسال متن بلند در چند پیام (حداکثر ۴۰۰۰ نویسه)."""
    buf = ""
    chunks = []
    for part in parts:
        if len(buf) + len(part) + 2 > 3900 and buf:
            chunks.append(buf)
            buf = ""
        buf = (buf + "\n\n" + part) if buf else part
    if buf:
        chunks.append(buf)
    for i, c in enumerate(chunks):
        send(chat_id, c, markup if i == len(chunks) - 1 else None)
        time.sleep(0.4)


# ---------------------------------------------------------------- محاسبه
def normalize(name):
    name = name.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    name = re.sub(r"[\u064B-\u065F\u0670\u0640\u200c\u200d]", "", name)  # اعراب، کشیده، نیم‌فاصله
    return name.strip()


def letters_of(name):
    return [ch for ch in normalize(name) if ch in ABJAD]


def reduce_digit(n):
    while n > 9:
        n = sum(int(d) for d in str(n))
    return n


def fa_digits(n):
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def analyze(name):
    ls = letters_of(name)
    total = sum(ABJAD[c] for c in ls)
    number = reduce_digit(total) if total else 9
    counts = {e: sum(1 for c in ls if c in ELEMENT_LETTERS[e]) for e in ELEMENT_ORDER}
    best = max(counts.values())
    element = next(e for e in ELEMENT_ORDER if counts[e] == best)
    return {"name": normalize(name), "total": total, "number": number, "element": element, "counts": counts}


def free_report(a):
    n, e = a["number"], a["element"]
    el_line, el_simple = ELEMENT_FREE[e]
    num_line, num_simple = NUMBER_FREE[n]
    angel, angel_text = ANGELS[e]
    return "\n\n".join([
        f"✨ ارتعاش اسم {a['name']} ✨",
        "🔥 تحلیل عناصر حروف",
        f"در اسم تو، عنصر {ELEMENT_FA[e]} قوی‌ترین حضور رو داره و طبع غالب تو رو شکل می‌ده. {el_line}",
        f"به زبان ساده: {el_simple}",
        "🌊 فرکانس روحی",
        f"ارتعاش اسم تو عدد {NUM_FA[n]} است (مجموع ابجد: {fa_digits(a['total'])}). {num_line}",
        f"به زبان ساده: {num_simple}",
        "👼 فرشته نگهبان",
        f"فرشته متناظر با اسم تو {angel}ه.",
        f"به زبان ساده: {angel_text} و البته که نگهبان واقعی همه ما، لطف خداست.",
        FREE_DISCLAIMER,
    ])


def paid_report(a):
    n, e = a["number"], a["element"]
    P, E = NUMBER_PAID[n], ELEMENT_PAID[e]
    nf, adj = NUM_FA[n], ELEMENT_ADJ[e]
    el_line, el_simple = ELEMENT_FREE[e]
    num_line, num_simple = NUMBER_FREE[n]
    angel, angel_text = ANGELS[e]
    parts = [
        f"🌟 تحلیل جامع ارتعاش اسم «{a['name']}»\nسفر از خاک به کمال — ۱۸ بخش تخصصی\n╶╶╶╶╶╶╶╶╶╶╶╶╶╶╶",
        "🪞 سطح بنیادین: شناخت خویش\nهر سفری با شناخت خود آغاز می‌شود.",
        f"🔥 ۱. طبع و عنصر غالب\nدر اسم تو، عنصر {ELEMENT_FA[e]} غالب است. {el_line} {el_simple}",
        f"🌊 ۲. فرکانس روحی\nمجموع ابجد اسم تو {fa_digits(a['total'])} و ارتعاش آن عدد {nf} است. {num_line} {num_simple}",
        f"👼 ۳. فرشته نگهبان\nفرشته متناظر با اسم تو {angel} است. {angel_text}",
        "🛠️ سطح اول: چالش‌ها و راهکارهای عملی\nپس از شناخت خویش، باید موانع را شناخت و ابزار غلبه بر آن‌ها را به دست آورد.",
        f"🎯 ۴. کشف علت مشکلات\n🎯 {P['challenge']}",
        "📅 ۵. روزهای مناسب و زمان‌شناسی\nیادآوری: در فقه شیعه، تطیر (فال بد زدن) نهی شده و روایات نحوست ایام غالباً ضعیف‌السندند؛ آنچه می‌آید «احتیاط و تدبیر» است نه باور به شومی ذاتی روزها.\n\n"
        f"📅 برای ارتعاش {nf}، {P['good']} روزهای مناسب‌تری برای {P['days_note']} هستند. {P['caution']} را روز احتیاط بدان و از تصمیم‌های عجولانه و بحث‌های تنش‌زا در آن پرهیز کن. این تقسیم‌بندی جنبه راهنمایی دارد؛ با نیت خیر و اخلاق نیکو، هر روزی می‌تواند روز خوبی باشد.",
        f"🏃 ۶. برنامه ورزشی متناسب با طبع\n🏃 {E['sport']} یادت باشد بدن سالم، خانه روح آرام است.",
        "🎯 ۷. برنامه عملی ۹۰ روزه\nاصلِ مرحله‌ای بودن سلوک، ریشه در سنت دارد (مثل منازل‌السائرین خواجه عبدالله انصاری)؛ قالب ۹۰ روزه، چارچوبی امروزی برای همان مسیر است.\n\n"
        f"🎯 برنامه ۹۰ روزه تو: {P['plan90']}",
        "🌏 سطح دوم: تعامل با جهان و زندگی\nپس از اصلاح درون، نوبت تنظیم روابط بیرونی و مدیریت منابع می‌رسد.",
        f"💰 ۸. وضعیت مالی و راه بهبود\n💰 {P['money']} انفاق کوچک ولی مستمر، برکت را به زندگی‌ات دعوت می‌کند.",
        f"🌱 ۹. روابط انسانی و هماهنگی با دیگران\n🌱 {E['relation']}",
        f"💫 ۱۰. تأثیر نام بر روابط خانوادگی\n💫 {P['family']}",
        f"💡 ۱۱. توانایی‌های خلاقانه\n💡 {P['talent']}",
        f"🌍 ۱۲. ارتباط با طبیعت\n🌍 {E['nature']}",
        "🕊️ سطح سوم: سلامت و تعادل درونی\nسلامت روان و ذهن، پلی برای سفر معنوی است.",
        f"🌟 ۱۳. تأثیر نام بر سلامت روانی\n🌟 {P['mental']}",
        f"🧘 ۱۴. آرامش درونی و مدیتیشن\n🕊️ {E['meditation']} روزی ده دقیقه کافی است؛ ثبات، مهم‌تر از مدت است.",
        "🕊️ ۱۵. راهکارهای درمانی روحانی\nاین بخش مستندترین بخش گزارش است. پیامبر (ص) فرمود: «هر که غمش زیاد شد، زیاد استغفار کند» و امام صادق (ع) «لا حول و لا قوه الا بالله» را برای رفع گرفتاری سفارش کرد.\n\n"
        f"🕊️ {P['remedy_text']} یادت باشد: دلِ شکسته، اگر به خدا سپرده شود، از نو ساخته می‌شود. این‌ها جنبه راهنمایی دارد؛ اگر غمت سنگین و طولانی است، کمک تخصصی بگیر.",
        "🌌 سطح چهارم: کمال و اتصال به حق\nبالاترین سطح؛ هدف نهایی خلقت انسان: بندگی و قرب.",
        f"📿 ۱۶. اذکار و ادعیه\n📿 از میان اذکار مستند و مشهور اسلامی، ذکر «{P['zikr']}» با حال و طبع تو هماهنگ است؛ یعنی {P['zikr_mean']}. روزی ۱۰۰ مرتبه بگو. اثر معنوی‌اش {P['zikr_effect']} است.",
        f"✨ ۱۷. ویژگی‌های معنوی و اخلاقی\n✨ مهم‌ترین صفتی که باید در خودت پرورش دهی {P['virtue']} است. {P['virtue_text']}",
        f"🎯 ۱۸. هدف زندگی و مأموریت الهی\n🎯 رسالت تو {P['mission']} است. {P['mission_text']} این مأموریت را جدی بگیر.",
        f"🕌 ۱۹. راهنمایی اعمال خیر\n🕌 {E['charity']} هر هفته چند ساعت از وقتت را وقف کسانی کن که به آن نیاز دارند.",
        "🔮 ۲۰. مسیر آینده\nعلم غیب فقط نزد خداست؛ آنچه می‌آید پیش‌بینی بر اساس الگوهای فعلی است، نه خبر قطعی. آینده را اراده تو و توکلت می‌سازد.\n\n"
        f"🔮 مسیر پیشِ روی تو، {P['future']} است؛ {P['future_text']} اما این فقط یک احتمال بر اساس الگوی امروز توست؛ آینده را خدا می‌نویسد و قلمِ اراده هم در دست توست.",
        f"💎 ۲۱. پیام نهایی\n💎 {P['quote']}",
        PAID_DISCLAIMER,
    ]
    return parts


# ---------------------------------------------------------------- منطق ربات
WELCOME = ("سلام 🌸\nبه ربات ارتعاش اسم خوش اومدی ✨\n\n"
           "اسم کوچیکت رو به فارسی بفرست تا ارتعاش اسمت رو به‌صورت رایگان، بر اساس حساب ابجد و طبایع حروف، برات محاسبه کنم.")

BUY_MARKUP = {"inline_keyboard": [[{"text": f"🌟 تحلیل جامع ۱۸ بخشی ({PRICE_TEXT})", "callback_data": "buy"}]]}
MENU_MARKUP = {"keyboard": [[{"text": "✨ ارتعاش اسم"}]], "resize_keyboard": True, "is_persistent": True}
MENU_WORDS = ("ارتعاش", "محاسبه", "تحلیل", "شروع", "منو", "راهنما", "اسم من", "خرید", "پرداخت")
ASK_NAME = "اسم کوچیکت رو به فارسی بنویس و بفرست ✨ (مثلاً: محبوبه)"
AGAIN_MARKUP = {"inline_keyboard": [[{"text": "🔄 محاسبه یک اسم دیگر", "callback_data": "again"}]]}


def payment_text(name):
    return (f"🌟 تحلیل جامع ۱۸ بخشی اسم «{name}»\n\n"
            "این تحلیل شامل چالش‌ها و راهکارها، روزهای مناسب، برنامه ورزشی، برنامه ۹۰ روزه، وضعیت مالی، روابط، خانواده، "
            "استعدادها، سلامت روان، مدیتیشن، اذکار، مأموریت زندگی و مسیر آینده است.\n\n"
            f"💳 مبلغ: {PRICE_TEXT}\n"
                        "شماره کارت:\n"
            f"\u200e\u2066{CARD_NUMBER}\u2069\n"
            f"به نام: {CARD_OWNER}\n\n"
            "پس از واریز، عکس رسید یا متن فیش پرداخت رو همین‌جا بفرست تا تحلیل کامل برات ارسال بشه 🙏")


def u(uid):
    return users.setdefault(str(uid), {"stage": "idle", "name": ""})


def handle_name(chat_id, uid, text):
    a = analyze(text)
    if not letters_of(text) or len(text) > 40:
        send(chat_id, "لطفاً فقط اسم کوچیکت رو با حروف فارسی بفرست 🌸 (مثلاً: محبوبه)")
        return
    st = u(uid)
    st["name"] = a["name"]
    st["stage"] = "idle"
    save_json(USERS_FILE, users)
    stats["free"] = stats.get("free", 0) + 1
    save_json(STATS_FILE, stats)
    send(chat_id, free_report(a), BUY_MARKUP)


def deliver_paid(chat_id, uid, msg):
    st = u(uid)
    name = st.get("name") or ""
    send(chat_id, "✅ پرداخت شما تأیید شد. سپاس از اعتمادتون 🙏\nتحلیل جامع در حال ارسال است...")
    send_long(chat_id, paid_report(analyze(name)), AGAIN_MARKUP)
    st["stage"] = "idle"
    save_json(USERS_FILE, users)
    stats["paid"] = stats.get("paid", 0) + 1
    save_json(STATS_FILE, stats)
    if OWNER_ID:
        try:
            frm = msg.get("from", {})
            who = (frm.get("first_name", "") + " @" + (frm.get("username") or "-")).strip()
            send(OWNER_ID, f"💰 رسید جدید از {who} (id {uid}) برای اسم «{name}»")
            tg("forwardMessage", {"chat_id": OWNER_ID, "from_chat_id": chat_id, "message_id": msg["message_id"]})
        except Exception as e:
            print("owner notify failed", e)


def handle_message(msg):
    chat = msg.get("chat", {})
    if chat.get("type") != "private":
        return
    chat_id = chat["id"]
    uid = msg.get("from", {}).get("id", chat_id)
    text = (msg.get("text") or "").strip()
    st = u(uid)

    if text.startswith("/start") or text in ("/new", "شروع"):
        st["stage"] = "idle"
        save_json(USERS_FILE, users)
        send(chat_id, WELCOME, MENU_MARKUP)
        return
    if text == "/stats" and OWNER_ID and str(uid) == OWNER_ID:
        send(chat_id, f"📊 رایگان: {stats.get('free', 0)}\n💰 پولی: {stats.get('paid', 0)}\n👥 کاربران: {len(users)}")
        return

    if st.get("stage") == "awaiting_receipt" and text == "✨ ارتعاش اسم":
        st["stage"] = "idle"
        save_json(USERS_FILE, users)
    if st.get("stage") == "awaiting_receipt":
        # تأیید آسان: هر عکس، فایل یا متنی به عنوان رسید پذیرفته می‌شود
        deliver_paid(chat_id, uid, msg)
        return

    if text and (any(w in text for w in MENU_WORDS) or len(text.split()) > 3 or text.startswith("/")):
        # دکمه‌های منو یا متن غیر اسم: اسم را بپرس
        send(chat_id, ASK_NAME, MENU_MARKUP)
        return
    if text:
        handle_name(chat_id, uid, text)
    else:
        send(chat_id, "اسم کوچیکت رو به فارسی بنویس تا ارتعاشش رو حساب کنم ✨")


def handle_callback(cb):
    tg("answerCallbackQuery", {"callback_query_id": cb["id"]})
    msg = cb.get("message") or {}
    chat_id = msg.get("chat", {}).get("id")
    uid = cb.get("from", {}).get("id")
    if not chat_id:
        return
    st = u(uid)
    if cb.get("data") == "buy":
        if not st.get("name"):
            send(chat_id, "اول اسمت رو بفرست تا محاسبه رایگان انجام بشه 🌸")
            return
        st["stage"] = "awaiting_receipt"
        save_json(USERS_FILE, users)
        send(chat_id, payment_text(st["name"]))
    elif cb.get("data") == "again":
        st["stage"] = "idle"
        save_json(USERS_FILE, users)
        send(chat_id, "اسم بعدی رو بفرست ✨")


def main():
    me = tg("getMe")
    print("bot:", me)
    tg("deleteWebhook", {"drop_pending_updates": False})
    tg("setMyCommands", {"commands": [{"command": "start", "description": "شروع و محاسبه ارتعاش اسم"}]})
    start = time.time()
    offset = None
    while True:
        params = {"timeout": 50, "allowed_updates": ["message", "callback_query"]}
        if offset:
            params["offset"] = offset
        updates = tg("getUpdates", params) or []
        for up in updates:
            offset = up["update_id"] + 1
            try:
                if "message" in up:
                    handle_message(up["message"])
                elif "callback_query" in up:
                    handle_callback(up["callback_query"])
            except Exception as e:
                print("handler error", e)
        if EXIT_AFTER_MINUTES and (time.time() - start) > EXIT_AFTER_MINUTES * 60:
            if offset:
                tg("getUpdates", {"offset": offset, "timeout": 0})
            print("exit after time limit")
            break


if __name__ == "__main__":
    main()
