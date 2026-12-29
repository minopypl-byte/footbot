"""Poisson goal model. It produces estimates, never certainties."""
import math

PRIOR_MATCHES = 5  # pulls small samples towards the average
DEFAULT_HOME_GOALS = 1.45
DEFAULT_AWAY_GOALS = 1.15
MAX_GOALS = 10


def league_averages(matches):
    goals = [(m["score"]["fullTime"]["home"], m["score"]["fullTime"]["away"]) for m in matches]
    goals = [g for g in goals if None not in g]
    if len(goals) < 20:
        return DEFAULT_HOME_GOALS, DEFAULT_AWAY_GOALS
    return (sum(h for h, _ in goals) / len(goals), sum(a for _, a in goals) / len(goals))


def team_stats(matches, team_id):
    """Average goals for and against, matches played and last five results."""
    rows = []
    for m in sorted(matches, key=lambda x: x.get("utcDate", "")):
        h, a = m["score"]["fullTime"]["home"], m["score"]["fullTime"]["away"]
        if h is None or a is None:
            continue
        if m["homeTeam"]["id"] == team_id:
            rows.append((h, a))
        elif m["awayTeam"]["id"] == team_id:
            rows.append((a, h))
    n = len(rows)
    if n == 0:
        return None
    form = "".join("✅" if f > a else "➖" if f == a else "❌" for f, a in rows[-5:])
    return {"gf": sum(r[0] for r in rows) / n, "ga": sum(r[1] for r in rows) / n,
            "n": n, "form": form}


def strength(stats, league_avg):
    """Attack and defence strength relative to the league (1.0 = average)."""
    n = stats["n"]

    def ratio(value):
        return (value / league_avg * n + PRIOR_MATCHES) / (n + PRIOR_MATCHES)

    return ratio(stats["gf"]), ratio(stats["ga"])


def _poisson(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k)


def probabilities(home_xg, away_xg):
    grid = {(h, a): _poisson(h, home_xg) * _poisson(a, away_xg)
            for h in range(MAX_GOALS + 1) for a in range(MAX_GOALS + 1)}
    total = sum(grid.values())
    grid = {k: v / total for k, v in grid.items()}

    def chance(condition):
        return sum(p for (h, a), p in grid.items() if condition(h, a))

    return {
        "home": chance(lambda h, a: h > a),
        "draw": chance(lambda h, a: h == a),
        "away": chance(lambda h, a: h < a),
        "over25": chance(lambda h, a: h + a > 2),
        "btts": chance(lambda h, a: h > 0 and a > 0),
        "scores": sorted(grid.items(), key=lambda x: -x[1])[:3],
    }


def analyse(home, away, home_avg, away_avg, home_league=None, away_league=None,
            neutral=False, derby=False, home_absent=0, away_absent=0):
    """home/away are stats dicts. League arguments are (home_goals, away_goals) averages."""
    home_league = home_league or (home_avg, away_avg)
    away_league = away_league or (home_avg, away_avg)
    h_att, h_def = strength(home, sum(home_league) / 2)
    a_att, a_def = strength(away, sum(away_league) / 2)
    if neutral:
        home_avg = away_avg = (home_avg + away_avg) / 2
    home_xg = home_avg * h_att * a_def
    away_xg = away_avg * a_att * h_def
    # Rough assumption: each missing key player lowers that team's attack by 6%.
    home_xg *= 1 - 0.06 * min(home_absent, 4)
    away_xg *= 1 - 0.06 * min(away_absent, 4)
    home_xg = min(max(home_xg, 0.15), 4.5)
    away_xg = min(max(away_xg, 0.15), 4.5)
    result = probabilities(home_xg, away_xg)
    result.update(home_xg=home_xg, away_xg=away_xg)
    result["risk"] = risk_level(result, min(home["n"], away["n"]), derby)
    return result


def risk_level(result, sample, extra_uncertainty=False):
    """0 = low, 1 = medium, 2 = high."""
    top = max(result["home"], result["draw"], result["away"])
    if top >= 0.60 and sample >= 10:
        level = 0
    elif top >= 0.45 and sample >= 6:
        level = 1
    else:
        level = 2
    return min(level + int(extra_uncertainty), 2)
