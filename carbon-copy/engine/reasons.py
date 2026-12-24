"""Plain-word reasons on tickets. Every sentence is a template filled with the real number behind the score."""
import numpy as np

from . import analysts


def pct(x, sign=False):
    return f"{x:+.0%}".replace("-", "−") if sign else f"{abs(x):.0%}"


ORD = ["", "", "2nd ", "3rd ", "4th ", "5th "]
UP = {("trend", "year"): lambda x: f"Up {pct(x)} in the year to last month" if x > 0 else f"Held up better than most over a year ({pct(x, True)})",
      ("trend", "half"): lambda x: f"Up {pct(x)} in the half year to last month" if x > 0 else f"Held up better than most over half a year ({pct(x, True)})",
      ("trend", "own"): lambda x: "Rising by its own strength and not just with the market",
      ("trend", "high"): lambda x: "At its highest price in a year" if x > .995 else f"Only {pct(1 - x)} below its highest price in a year",
      ("trend", "smooth"): lambda x: "It has climbed steadily for 6 months",
      ("trend", "week"): lambda x: f"Down {pct(x)} this week, which often bounces a little" if x > 0 else None,
      ("growth", "surprise"): lambda x: "Profit beat last year by more than usual",
      ("growth", "sales"): lambda x: f"Sales grew {pct(x)} in a year" if x > 0 else None,
      ("growth", "speeding"): lambda x: "Sales are speeding up" if x > 0 else None,
      ("growth", "reaction"): lambda x: f"Buyers liked its last report: {pct(x, True)} against the market" if x > 0 else None,
      ("growth", "guidance"): lambda x: "It raised its own forecast" if x > 0 else None,
      ("quality", "profit"): lambda x: "It earns a lot for the size of what it owns",
      ("quality", "cash"): lambda x: f"It keeps {pct(x)} of its sales as spare cash" if x > 0 else None,
      ("quality", "accruals"): lambda x: "Its profit is backed by real cash",
      ("quality", "margin"): lambda x: "Its profit margin grew over the year" if x > 0 else None,
      ("quality", "return"): lambda x: f"It earned {pct(x)} on its owners' money in a year, more than most banks, insurers and landlords" if x > 0 else None,
      ("quality", "debt"): lambda x: "It owes little compared with what it earns",
      ("value", "earnings"): lambda x: f"Cheap for its profit: {x:.1%} a year of its price" if x > .03 else None,
      ("value", "cash"): lambda x: f"Cheap for its spare cash: {x:.1%} a year of its price" if x > .03 else None,
      ("value", "sales"): lambda x: "Cheap for how much it sells",
      ("value", "history"): lambda x: "Cheaper than it usually is",
      ("owners", "insiders"): lambda x: f"{int(x)} insider{'s' if x > 1 else ''} bought shares in 90 days" if x >= 1 else None,
      ("owners", "buybacks"): lambda x: f"It bought back {x:.1%} of itself in a year" if x > .002 else None,
      ("owners", "shares"): lambda x: f"Its share count shrank {x:.1%} in a year" if x > .002 else None,
      ("owners", "short"): lambda x: "Few people bet against it",
      ("owners", "activist"): lambda x: "An investor who pushes for changes bought in" if x > 0 else None,
      ("owners", "congress"): lambda x: f"{int(x)} member{'s' if x > 1 else ''} of Congress reported buying it in 90 days" if x >= 1 else None,
      ("owners", "investors"): lambda x: f"{int(x)} famous investor{'s have' if x > 1 else ' has'} it among their 10 biggest stocks" if x >= 1 else None,
      ("ripple", "customers"): lambda x: f"Its big customers rose {pct(x)} last month" if x > 0 else None,
      ("ripple", "leaders"): lambda x: "Its industry's leaders just rose more than it did" if x > 0 else None,
      ("ripple", "competitors"): lambda x: "Competitors' reports went down well" if x > 0 else None,
      ("news", "impulse"): lambda x: "Recent news about it is good" if x > .02 else None,
      ("boom", "theme"): lambda x: "It is part of a theme that is still building" if x > 0 else None,
      ("crowd", "mood"): lambda x: "People who post about it are getting more positive" if x > 0 else None,
      ("stability", "swings"): lambda x: "Its price moves calmly",
      ("candles", "patterns"): lambda x: "Buyers pushed it up on heavy trading this week" if x > 0 else None}
DOWN = {("trend", "year"): lambda x: f"Down {pct(x)} in the year to last month" if x < 0 else "It rose less than most in a year",
        ("trend", "high"): lambda x: f"{pct(1 - x)} below its highest price in a year",
        ("trend", "week"): lambda x: f"Already up {pct(x)} this week" if x < -.02 else None,
        ("growth", "surprise"): lambda x: "Profit was weaker than last year", ("growth", "sales"): lambda x: f"Sales shrank {pct(x)} in a year" if x < 0 else "Sales are growing slowly",
        ("growth", "speeding"): lambda x: "Sales growth is slowing" if x < 0 else None, ("growth", "reaction"): lambda x: f"Its last report went down badly: {pct(x, True)} against the market" if x < 0 else None,
        ("growth", "guidance"): lambda x: "It cut its own forecast" if x < 0 else None,
        ("quality", "cash"): lambda x: "It spends more cash than it brings in" if x < 0 else None, ("quality", "accruals"): lambda x: "Its profit isn't fully backed by cash",
        ("quality", "margin"): lambda x: "Its profit margin shrank over the year" if x < 0 else None, ("quality", "debt"): lambda x: "It owes a lot compared with what it earns",
        ("quality", "return"): lambda x: f"It earned {pct(x)} on its owners' money in a year, less than most banks, insurers and landlords" if x > 0 else "It lost money in the last year",
        ("value", "earnings"): lambda x: "It loses money" if x < 0 else "Expensive for its profit", ("value", "sales"): lambda x: "Expensive for how much it sells",
        ("value", "history"): lambda x: "More expensive than it usually is",
        ("owners", "shares"): lambda x: f"It issued {pct(x)} more shares in a year" if x < -.01 else None, ("owners", "short"): lambda x: f"{pct(x)} of its shares are sold short" if x < -.05 else None,
        ("stability", "swings"): lambda x: "Its price swings a lot", ("stability", "jump"): lambda x: f"It jumped {pct(x)} in one day last month" if x < -.08 else None,
        ("news", "impulse"): lambda x: "Recent news about it is bad" if x < -.02 else None, ("boom", "theme"): lambda x: "It is part of a crowded or fading theme" if x < 0 else None,
        ("crowd", "chatter"): lambda x: "Far more posts about it than normal" if x < 0 else None}


def of_stock(s, i, votes, good=3, bad=2):
    """The strongest reasons for and against stock i, from the signals that moved its score the most."""
    plus, minus = [], []
    for a, mod in analysts.ALL.items():
        z = s.z.get(a, {})
        n = max(1, sum(np.isfinite(x[i]) for x in z.values()))
        for k, x in z.items():
            if not np.isfinite(x[i]):
                continue
            pull = votes.get(a, 0) * x[i] / n
            raw = float(s.raw[a][k][i]) if k in s.raw.get(a, {}) else float("nan")
            if a == "quality" and k == "profit" and "return" in s.raw.get(a, {}) and np.isfinite(s.raw[a]["return"][i]):
                k, raw, pull = "return", float(s.raw[a]["return"][i]), pull * n
            table = UP if x[i] > .3 else DOWN if x[i] < -.5 else {}
            f = table.get((a, k))
            text = f(raw) if f and np.isfinite(raw) else None
            if text:
                (plus if x[i] > 0 else minus).append((abs(pull), a, text))
    def top(rows, n):
        out, seen = [], {}
        for _, a, t in sorted(rows, key=lambda r: -r[0]):
            if seen.get(a, 0) < 2 and len(out) < n:                   # at most two from the same analyst
                out.append(t)
                seen[a] = seen.get(a, 0) + 1
        return out
    return top(plus, good), top(minus, bad)


def of_ride(p):
    """Why the Rider or short term holds a stock."""
    big = p.get("sp500")                                       # short term only looks at S&P 500 companies
    if p["why"] == "industry":
        return [f"{p['industry']} is the {ORD[p['place']]}hottest industry{' of the S&P 500' if big else ''}: {pct(p['heat'], True)} in 12 months", "It is the industry's most traded company"]
    return [f"Among the strongest 10% of {'S&P 500 companies' if big else 'stocks'}: {pct(p['strength'], True)} in the year to last month", "One of the most traded of those"]


def ride_worry(p):
    out = []
    if p["year"] > 1:
        out.append(f"It is already up {pct(p['year'])} in a year. Winners like this can fall fast")
    return out
