"""Creates the private .env file. Typed secrets stay invisible on screen."""
import getpass
import os
import secrets

import config

print("Paste each value, then press return. Nothing will appear while you paste.")
token = getpass.getpass("Telegram token: ").strip()
key = getpass.getpass("football-data.org API key: ").strip()
if ":" not in token:
    raise SystemExit("That does not look like a Telegram token. Run the script again.")

path = os.path.join(config.BASE_DIR, ".env")
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    f.write("TELEGRAM_TOKEN={}\nFOOTBALL_API_KEY={}\nWEBHOOK_SECRET={}\n".format(
        token, key, secrets.token_hex(32)))
os.chmod(path, 0o600)
print("Saved. Do not share the .env file.")
