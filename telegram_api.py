"""Minimal Telegram Bot API client. Errors never include the token."""
import requests

import config


class TelegramError(Exception):
    pass


def call(method, http_timeout=20, **params):
    url = "https://api.telegram.org/bot{}/{}".format(config.TELEGRAM_TOKEN, method)
    try:
        response = requests.post(url, json=params, timeout=http_timeout)
        data = response.json()
    except (requests.RequestException, ValueError) as error:
        # "from None" hides the original error, whose URL contains the token.
        raise TelegramError(config.redact(error)) from None
    if not data.get("ok"):
        raise TelegramError(config.redact(data.get("description", "unknown error")))
    return data["result"]


def send_message(chat_id, text):
    call("sendMessage", chat_id=chat_id, text=text[:4000])
