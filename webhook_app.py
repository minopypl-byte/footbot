"""Flask app for webhook hosting (PythonAnywhere free web app)."""
import hmac

from flask import Flask, abort, request

import bot
import config

app = Flask(__name__)
_seen = []


@app.get("/")
def home():
    return "Bot is online."


@app.post("/webhook")
def webhook():
    header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not config.WEBHOOK_SECRET or not hmac.compare_digest(
            header.encode(), config.WEBHOOK_SECRET.encode()):
        abort(403)
    update = request.get_json(silent=True) or {}
    update_id = update.get("update_id")
    if update_id not in _seen:  # Telegram may resend a slow update
        _seen.append(update_id)
        del _seen[:-200]
        bot.handle_update(update)
    return "ok"
