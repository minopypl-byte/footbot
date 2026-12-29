"""Run with polling (Replit or any computer): python main.py"""
import time

import bot
import config
import telegram_api


def main():
    config.require_token()
    telegram_api.call("deleteWebhook")  # polling and webhook cannot both be active
    print("Bot is running. Press Stop to end it.")
    offset = 0
    while True:
        try:
            updates = telegram_api.call("getUpdates", http_timeout=40, offset=offset, timeout=30)
        except telegram_api.TelegramError as error:
            print("Connection problem:", error)
            time.sleep(5)
            continue
        for update in updates:
            offset = update["update_id"] + 1
            bot.handle_update(update)


if __name__ == "__main__":
    main()
