"""Reads secrets from environment variables (Replit Secrets) or a private .env file."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_env_file():
    path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


_load_env_file()

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY", "").strip()
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "").strip()


def redact(text):
    """Remove secrets from any text before it is printed."""
    text = str(text)
    for secret in (TELEGRAM_TOKEN, FOOTBALL_API_KEY, WEBHOOK_SECRET):
        if secret:
            text = text.replace(secret, "***")
    return text


def require_token():
    if not TELEGRAM_TOKEN:
        raise SystemExit("TELEGRAM_TOKEN is missing. See README.md.")
