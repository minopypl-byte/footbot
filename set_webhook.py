"""Tells Telegram where to send messages (PythonAnywhere only)."""
import config
import telegram_api

config.require_token()
if not config.WEBHOOK_SECRET:
    raise SystemExit("Run setup_env.py first.")
domain = input("Your web app domain (example: yourname.pythonanywhere.com): ").strip()
domain = domain.replace("https://", "").strip("/")
telegram_api.call("setWebhook", url="https://{}/webhook".format(domain),
                  secret_token=config.WEBHOOK_SECRET, allowed_updates=["message"])
info = telegram_api.call("getWebhookInfo")
print("Webhook set to:", info.get("url"))
print("Last error:", info.get("last_error_message", "none"))
