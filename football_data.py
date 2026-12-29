"""Football results from football-data.org (free tier), with caching and team matching."""
import re
import time
import unicodedata

import requests

import config

API = "https://api.football-data.org/v4"
# Domestic leagues included in the free tier.
LEAGUES = ["PL", "PD", "SA", "BL1", "FL1", "DED", "PPL", "ELC", "BSA"]
CACHE_SECONDS = 6 * 3600
_cache = {}

ALIASES = {
    "ريال مدريد": "real madrid", "الريال": "real madrid",
    "برشلونة": "barcelona", "البارصا": "barcelona", "البارسا": "barcelona", "barca": "barcelona",
    "اتلتيكو مدريد": "atletico madrid", "اتلتيكو": "atletico madrid",
    "مانشستر سيتي": "manchester city", "السيتي": "manchester city", "man city": "manchester city",
    "مانشستر يونايتد": "manchester united", "اليونايتد": "manchester united",
    "man united": "manchester united", "man utd": "manchester united",
    "ليفربول": "liverpool", "ارسنال": "arsenal", "تشيلسي": "chelsea",
    "توتنهام": "tottenham", "spurs": "tottenham",
    "بايرن ميونخ": "bayern", "بايرن": "bayern", "دورتموند": "dortmund",
    "يوفنتوس": "juventus", "اليوفي": "juventus", "ميلان": "ac milan", "milan": "ac milan",
    "انتر ميلان": "inter", "انتر": "inter", "inter milan": "inter", "نابولي": "napoli", "روما": "roma",
    "باريس سان جيرمان": "paris saint germain", "باريس": "paris saint germain",
    "psg": "paris saint germain", "مارسيليا": "marseille", "ليون": "olympique lyonnais",
    "lyon": "olympique lyonnais",
}


class DataError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code  # "no_key", "rate_limit" or "api_error"


def normalize(name):
    name = unicodedata.normalize("NFKD", name.lower())
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = name.translate(str.maketrans("أإآ", "ااا"))
    return " ".join(re.sub(r"[^\w\s]|_", " ", name).split())


def _fetch_league(code):
    cached = _cache.get(code)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]
    if not config.FOOTBALL_API_KEY:
        raise DataError("no_key")
    try:
        r = requests.get(
            "{}/competitions/{}/matches".format(API, code),
            headers={"X-Auth-Token": config.FOOTBALL_API_KEY},
            params={"status": "FINISHED"},
            timeout=15,
        )
        if r.status_code == 429:
            raise DataError("rate_limit")
        r.raise_for_status()
        matches = r.json()["matches"]
    except (requests.RequestException, ValueError, KeyError) as error:
        print("Football API error:", config.redact(error))
        raise DataError("api_error") from None
    _cache[code] = (time.time(), matches)
    return matches


def _match_score(query, team):
    """3 = exact name, 2 = all words of the query appear in the name, 0 = no match."""
    names = [normalize(team.get(k) or "") for k in ("name", "shortName", "tla")]
    # "FC Barcelona" counts as an exact match for "barcelona".
    core = [" ".join(w for w in n.split() if w not in ("fc", "cf", "afc")) for n in names]
    if query in names or query in core:
        return 3
    words = set(query.split())
    if any(words <= set(n.split()) for n in names[:2]):
        return 2
    return 0


def find_team(user_name):
    """Return (team, league_code, league_matches), or None if not found / ambiguous."""
    query = normalize(user_name)
    query = ALIASES.get(query, query)
    if len(query) < 3:
        return None
    partial = {}
    for code in LEAGUES:
        matches = _fetch_league(code)
        for m in matches:
            for team in (m["homeTeam"], m["awayTeam"]):
                score = _match_score(query, team)
                if score == 3:
                    return team, code, matches
                if score == 2:
                    partial[team["id"]] = (team, code, matches)
    # A partial name is accepted only when it points to exactly one team.
    return next(iter(partial.values())) if len(partial) == 1 else None
