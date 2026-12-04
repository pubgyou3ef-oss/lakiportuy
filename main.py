import os
import sys
import time
import random
import signal
import ipaddress
import subprocess

# ========================= تنظیمات =========================
TOKEN = "9261835429:AAFHbsp5eEY_sBx3I4LK9rbubRfrHM-5nXY"   # توکن رباتت رو اینجا بذار
SECONDARY_DNS = "1.1.1.1"
# ===========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PID_FILE = os.path.join(BASE_DIR, "bot.pid")
LOG_FILE = os.path.join(BASE_DIR, "bot.log")


def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def daemonize():
    """اگه از قبل پس‌زمینه نیست، خودش رو با nohup اجرا می‌کنه و خارج میشه."""
    if os.environ.get("BOT_CHILD") == "1":
        with open(PID_FILE, "w") as f:
            f.write(str(os.getpid()))
        return

    # نمونه قبلی رو ببند تا دوبار اجرا نشه
    if os.path.exists(PID_FILE):
        try:
            old = int(open(PID_FILE).read().strip())
            if pid_alive(old):
                os.kill(old, signal.SIGTERM)
                time.sleep(1)
        except Exception:
            pass

    env = os.environ.copy()
    env["BOT_CHILD"] = "1"
    log = open(LOG_FILE, "a")
    p = subprocess.Popen(
        ["nohup", sys.executable, os.path.abspath(__file__)],
        stdout=log,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        env=env,
        cwd=BASE_DIR,
        start_new_session=True,
    )
    print(f"✅ Bot started in background (PID {p.pid})")
    print(f"📄 Logs: tail -f {LOG_FILE}")
    print(f"🛑 Stop:  kill $(cat {PID_FILE})")
    sys.exit(0)


def ensure_deps():
    try:
        import telebot  # noqa: F401
    except ImportError:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", "pyTelegramBotAPI"]
        )


daemonize()
ensure_deps()

import telebot  # noqa: E402
from telebot import types  # noqa: E402

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")


def random_public_ipv4() -> str:
    while True:
        ip = ipaddress.IPv4Address(random.getrandbits(32))
        if ip.is_global and not ip.is_multicast and int(ip) >> 24 not in (0, 127):
            return str(ip)


def make_ticket() -> str:
    dns1 = random_public_ipv4()
    ticket_id = "".join(random.choices("0123456789ABCDEF", k=8))
    now = time.strftime("%Y-%m-%d  %H:%M:%S")
    return (
        "🎫 <b>━━━ DNS TICKET ━━━</b> 🎫\n\n"
        f"🆔 <b>Ticket:</b> <code>#{ticket_id}</code>\n"
        f"🕒 <b>Date:</b> {now}\n"
        "──────────────────\n"
        f"🌐 <b>Primary DNS</b>\n<code>{dns1}</code>\n\n"
        f"⚡ <b>Secondary DNS</b>\n<code>{SECONDARY_DNS}</code>\n"
        "──────────────────\n"
        "👆 روی آدرس‌ها بزن تا کپی بشن\n"
        "✨ <i>Enjoy your fresh DNS</i>"
    )


def keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🔄 تیکت جدید", callback_data="new"))
    return kb


@bot.message_handler(commands=["start"])
def on_start(message):
    bot.send_message(message.chat.id, make_ticket(), reply_markup=keyboard())


@bot.callback_query_handler(func=lambda c: c.data == "new")
def on_new(call):
    try:
        bot.edit_message_text(
            make_ticket(),
            call.message.chat.id,
            call.message.message_id,
            reply_markup=keyboard(),
        )
    except Exception as e:
        print("edit error:", e)
    bot.answer_callback_query(call.id, "✅ تیکت جدید ساخته شد")


if __name__ == "__main__":
    print("Bot is running...")
    bot.infinite_polling(skip_pending=True, timeout=30, long_polling_timeout=30)
