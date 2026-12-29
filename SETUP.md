# Football analysis Telegram bot (Arabic + Algerian Darija)

Gives win/draw/loss probabilities, expected goals, likely scores and a risk level.
These are statistical estimates, **not guaranteed predictions**.

## Choose where to run it (as of December 2026)

| Option | Cost | Stays online? |
|---|---|---|
| **A. PythonAnywhere** (recommended) | Free | Yes, if you renew the web app monthly |
| **B. Replit** | Paid (or an old Starter account) | Only while running, unless you pay for hosting |

Replit closed its free Starter plan to new users in November 2026.

## Step 1: Create the Telegram bot
1. In Telegram, search **@BotFather** (blue check) and press Start.
2. Send `/newbot`.
3. Type a display name, then a username ending in `bot`.
4. BotFather sends a **token**. It is the password of your bot: never screenshot or share it.
   If it leaks, send `/revoke` to BotFather.

## Step 2: Get the free football data key
1. In Safari open https://www.football-data.org/client/register
2. Register with your email.
3. The API key arrives by email. Keep it private.

The bot also works without this key if you type the statistics yourself.

## Option A: PythonAnywhere (free)

### A1. Account
Open https://www.pythonanywhere.com, choose **Pricing & signup**, then the free **Beginner** account.
Your username becomes your address: `USERNAME.pythonanywhere.com`.

### A2. Upload the code
1. Download `footbot.zip` to the iPhone (it goes to the Files app). **Do not unzip it.**
2. On PythonAnywhere open the **Files** tab, press **Upload a file**, pick `footbot.zip`.
3. Open **Consoles**, start a **Bash** console and type:

       unzip footbot.zip
       cd footbot

This creates the folder `/home/USERNAME/footbot`. If typing is hard on the small screen,
use Safari's "Request Desktop Website" and turn the phone sideways.

### A3. Save your secrets
In the same console:

    python3 setup_env.py

Paste the Telegram token, press return, paste the football key, press return.
Nothing appears while pasting; that is intentional. The script also creates a random
webhook password so that only Telegram can talk to your bot.

### A4. Create the web app
1. Open the **Web** tab, press **Add a new web app**.
2. Accept the free domain, choose **Flask**, then the newest Python version offered.
3. Keep the suggested file path (it is a sample file that we will not use) and finish.
4. On the Web tab, tap the **WSGI configuration file** link.
5. Delete everything in it and paste this, replacing `USERNAME`:

       import sys
       sys.path.insert(0, "/home/USERNAME/footbot")
       from webhook_app import app as application

6. Save, go back to the Web tab, and press the green **Reload** button.
7. Open `https://USERNAME.pythonanywhere.com`. You should see **Bot is online.**

### A5. Connect Telegram
Back in the Bash console:

    cd ~/footbot
    python3 set_webhook.py

Type `USERNAME.pythonanywhere.com` (EU accounts: `USERNAME.eu.pythonanywhere.com`).
Then open your bot in Telegram and send `/start`.

### A6. Keep it alive
Once a month, open the **Web** tab and press the button that extends the web app.
Set a reminder on your iPhone. The free plan also has a small daily CPU limit,
which is enough for personal use.

## Option B: Replit
1. Sign in at https://replit.com in Safari and create a new **Python** project.
2. Upload every file from the zip (unzip it first in the Files app; enable hidden files
   or create `.replit` by hand with the contents below).

       modules = ["python-3.11"]
       run = "pip install -r requirements.txt && python main.py"

3. Open the **Secrets** tool (search "Secrets" in the tools menu) and add
   `TELEGRAM_TOKEN` and `FOOTBALL_API_KEY`. Never type them inside code files or the AI chat.
4. Press **Run**. When you see `Bot is running`, send `/start` to the bot.

The bot stops when the workspace sleeps. For 24/7 use you need Replit's paid
publishing (Reserved VM). Do not run Options A and B at the same time with the same token:
`main.py` removes the webhook. To return to A, run `set_webhook.py` again.

## How to use the bot

    /start   /help   /ar (Arabic)   /dz (Darija, default)
    Arsenal vs Chelsea
    ريال مدريد ضد برشلونة | داربي غياب1=2
    Liverpool vs Arsenal | محايد
    MCA vs USMA | 1.8 0.7 | 1.2 1.0 | n=14

The first team is the home team. In manual mode each pair is *goals scored per match*
and *goals conceded per match*; `n` is the number of matches used (default 8).
Manual example numbers are invented; use real ones.

**Covered automatically:** top leagues of England, Spain, Italy, Germany, France,
Netherlands, Portugal, Brazil, plus the English Championship.
**Not covered:** the Algerian league, national teams, other leagues. Use manual mode.
Write team names in full in English; common Arabic names of big clubs also work.

## How the analysis works
- A Poisson goal model uses each team's goals this season compared with its league.
- Small samples are pulled towards the average.
- Each listed absence lowers that team's attack by 6% (a rough assumption, maximum 4).
- Injuries, weather, transfers and motivation are otherwise **not** known to the bot.
- Between different leagues the league strength is not measured, so risk goes up.
- Risk: low = one outcome at 60%+ with 10+ matches; medium = 45%+ with 6+; otherwise high.
  A derby raises it one level. Manual input is never rated low.
- Free data can be delayed.

## Safety rules
- Never share the token, the API key or the `.env` file, and never upload `.env` to GitHub.
- Betting can cause real losses and addiction. This bot is for analysis only.

## Problems
| Symptom | Fix |
|---|---|
| Bot silent (PythonAnywhere) | Press **Reload**, run `set_webhook.py` again, read the **Error log** on the Web tab |
| "Something went wrong" on the website | Check `USERNAME` in the WSGI file |
| Data key message | Run `setup_env.py` again, then **Reload** |
| "Too many requests" | Wait one minute (free limit is 10 per minute) |
| Team not found | Use the full English name or manual mode |

## Files
`bot.py` message handling · `analysis.py` probability model · `football_data.py` data ·
`texts.py` Arabic/Darija replies · `telegram_api.py` Telegram · `config.py` secrets ·
`webhook_app.py` PythonAnywhere · `main.py` Replit · `setup_env.py`, `set_webhook.py` setup ·
`test_bot.py` offline tests (`python3 test_bot.py`)
