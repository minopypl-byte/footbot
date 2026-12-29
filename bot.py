"""Parses messages and builds replies. Used by both main.py and webhook_app.py."""
import json
import os
import re

import analysis
import config
import football_data
import telegram_api
from texts import TEXTS

LANG_FILE = os.path.join(config.BASE_DIR, "languages.json")
DEFAULT_LANG = "dz"
SEPARATOR = re.compile(r"\s+(?:vs\.?|v|x|ضد|contre|-)\s+", re.IGNORECASE)
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")


def _load_languages():
    try:
        with open(LANG_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def get_lang(chat_id):
    return _load_languages().get(str(chat_id), DEFAULT_LANG)


def set_lang(chat_id, lang):
    data = _load_languages()
    data[str(chat_id)] = lang
    with open(LANG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)


def parse_request(text):
    """Return a dict describing the request, or None if the format is wrong."""
    text = text.translate(ARABIC_DIGITS)
    text = re.sub(r"^/analy[sz]e(@\w+)?", "", text.strip(), flags=re.IGNORECASE)
    parts = [p.strip() for p in re.split(r"[|\n]", text) if p.strip()]
    if not parts:
        return None
    teams = SEPARATOR.split(parts[0])
    if len(teams) != 2 or not all(t.strip() and len(t) <= 50 for t in teams):
        return None
    req = {"home": teams[0].strip(), "away": teams[1].strip(), "manual": [],
           "n": 8, "neutral": False, "derby": False, "home_absent": 0, "away_absent": 0}
    for part in parts[1:]:
        pair = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s+(\d+(?:[.,]\d+)?)", part)
        if pair:
            values = [float(v.replace(",", ".")) for v in pair.groups()]
            if max(values) > 10:
                return None
            req["manual"].append(values)
            continue
        for token in part.lower().split():
            option = re.fullmatch(r"(غياب1|غياب2|out1|out2|n)=(\d{1,2})", token)
            if option:
                key, value = option.group(1), int(option.group(2))
                if key == "n":
                    req["n"] = max(1, min(value, 50))
                else:
                    req["home_absent" if key.endswith("1") else "away_absent"] = value
            elif token in ("محايد", "neutral"):
                req["neutral"] = True
            elif token in ("داربي", "ديربي", "derby"):
                req["derby"] = True
            else:
                return None  # never silently ignore information the user typed
    if len(req["manual"]) not in (0, 2):
        return None
    return req


def build_report(lang, home_name, away_name, result, stats, notes):
    t = TEXTS[lang]
    pct = lambda p: "{:.0f}%".format(p * 100)
    lines = [
        "⚽ {} 🆚 {}".format(home_name, away_name), "",
        "🏠 {}: {}".format(t["win"].format(team=home_name), pct(result["home"])),
        "🤝 {}: {}".format(t["draw"], pct(result["draw"])),
        "✈️ {}: {}".format(t["win"].format(team=away_name), pct(result["away"])), "",
        "🎯 {}: {:.1f} - {:.1f}".format(t["xg"], result["home_xg"], result["away_xg"]),
        "📈 {}: {}".format(t["over"], pct(result["over25"])),
        "🔁 {}: {}".format(t["btts"], pct(result["btts"])),
        "🔢 {}:".format(t["scores"]),
    ]
    # Left-to-right mark keeps scores in home-away order inside Arabic text.
    lines += ["   \u200e{}-{}  ({})".format(h, a, pct(p)) for (h, a), p in result["scores"]]
    if stats[0].get("form"):
        lines += ["", "📋 {}:".format(t["form"]),
                  "{}: \u200e{}".format(home_name, stats[0]["form"]),
                  "{}: \u200e{}".format(away_name, stats[1]["form"])]
    lines += ["", t["sample"].format(h=stats[0]["n"], a=stats[1]["n"]),
              "{}: {}".format(t["risk"], t["levels"][result["risk"]])]
    lines += notes + ["", t["warning"]]
    return "\n".join(lines)


def analyse_request(req, lang):
    t = TEXTS[lang]
    options = {k: req[k] for k in ("neutral", "derby", "home_absent", "away_absent")}

    if req["manual"]:
        stats = [{"gf": gf, "ga": ga, "n": req["n"]} for gf, ga in req["manual"]]
        result = analysis.analyse(stats[0], stats[1], analysis.DEFAULT_HOME_GOALS,
                                  analysis.DEFAULT_AWAY_GOALS, **options)
        result["risk"] = max(result["risk"], 1)  # unverified input is never "low"
        return build_report(lang, req["home"], req["away"], result, stats, [t["manual"]])

    try:
        found = []
        for name in (req["home"], req["away"]):
            team = football_data.find_team(name)
            if team is None:
                return t["not_found"].format(name=name, home=req["home"], away=req["away"])
            found.append(team)
    except football_data.DataError as error:
        return t[error.code]

    (home, home_code, home_matches), (away, away_code, away_matches) = found
    if home["id"] == away["id"]:
        return t["same"]
    stats = [analysis.team_stats(home_matches, home["id"]),
             analysis.team_stats(away_matches, away["id"])]
    if not all(stats):
        return t["no_matches"]
    home_league = analysis.league_averages(home_matches)
    away_league = analysis.league_averages(away_matches)
    cross = home_code != away_code
    base = [(home_league[i] + away_league[i]) / 2 for i in (0, 1)]
    result = analysis.analyse(stats[0], stats[1], base[0], base[1],
                              home_league, away_league, **options)
    if cross:
        result["risk"] = min(result["risk"] + 1, 2)
    notes = [t["cross"]] if cross else []
    return build_report(lang, home.get("shortName") or home["name"],
                        away.get("shortName") or away["name"], result, stats, notes)


def reply_for(chat_id, text):
    words = text.split()
    command = words[0].split("@")[0].lower() if words else ""
    if command in ("/ar", "/dz"):
        set_lang(chat_id, command[1:])
        return TEXTS[command[1:]]["lang_set"]
    lang = get_lang(chat_id)
    if command in ("/start", "/help"):
        return TEXTS[lang][command[1:]]
    req = parse_request(text)
    if req is None:
        return TEXTS[lang]["format"]
    return analyse_request(req, lang)


def handle_update(update):
    message = update.get("message") or {}
    text = message.get("text")
    chat_id = message.get("chat", {}).get("id")
    if not text or chat_id is None:
        return
    try:
        reply = reply_for(chat_id, text[:500])
    except Exception as error:  # keep the bot alive whatever happens
        print("Error:", type(error).__name__, config.redact(error))
        reply = TEXTS[get_lang(chat_id)]["error"]
    try:
        telegram_api.send_message(chat_id, reply)
    except telegram_api.TelegramError as error:
        print("Send failed:", error)
