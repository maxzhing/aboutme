"""The lab, thirty-eighth round: the analysts' brake for the Rider and short term too? `python -m engine.lab_stop`

THE PLAN, written down and committed before any result (December 26, 2026).

Why. Round thirty-six showed that the analysts' brake helps on years that it had never seen: when their half is 20% behind the fund, it sells everything and waits in the fund for at least 6 months. The Rider and short term only
have a loose one, at 40% and 50% behind, and no way back: the money stays in the fund until the owner takes the brake off. So, should they get the brake of the analysts?

THE BRAKE. The analysts' numbers, nothing is searched. If a rule is 20% behind the fund from its best point at the end of a month, its money moves into the fund, and it comes back after 6 months. Then it counts from a new best
point. Each way costs 0.10% for the sale and 0.10% for the purchase. It looks once a month and not every day, because the old groups of stocks only come by the month. The analysts also have to earn back their trust first. These
two rules have no trust, so only the time counts.

THE TWO RULES stay as they are. Every month the Rider owns 5 companies from the hottest industries and 5 of the strongest tenth, and short term 3 and 2. Both wait in the fund when the S&P 500 is lower than 24 months before.

TWO EXAMS. Nothing here is fresh: all these years were used before to look at the two rules. Only the question about the brake is new, and no result of it was looked at.
  A. Groups of US stocks with the failed companies in them (Kenneth French), July 1927 to September 2026: whole industries in place of one company from each, and the whole strongest tenth.
  B. The exact rules on real companies, on 4 start days in the month, each on the list that it uses in the app: the US in five periods from 1996 to 2026, and Hong Kong from 2004 to 2026. Most failed companies are missing there.

IT PASSES FOR A RULE IF ALL OF THIS HOLDS, always with the brake against no brake at all (in B the middle of the 4 start days)
  1. A: at least 0.3% a year more,
  2. A: not less in at least 2 of the 3 parts (until 1962, 1963 to 2002, since 2003),
  3. B: at least 0.3% a year more over all six sets in a row, and not less since 2013,
  4. in both the furthest behind the fund is at least 5 points less far. That's what a brake is for,
  5. in both the deepest fall is at most 3 points deeper.
2 tries, one for each rule. How often the brake went off, and how the rule did in the 6 months after that, is written down too.

WHAT HAPPENS THEN. If it passes for a rule, the owner hears in plain words what the brake would change, and decides, because the brakes are the owner's rules. If it fails, both brakes stay as they are, and this isn't tried again
on these numbers.

THE RESULT (December 26, 2026, past-data test, 2 tries). It FAILED for both rules. Without the brake, with it, and the fund:
                                             the Rider                    short term
  A. groups of stocks, 99 years, a year      15.6%, 15.6%, 10.3%          15.9%, 16.0%, 10.3%
     furthest behind the fund                28%, 28%                     32%, 32%
     how often it went off                   3 times                      5 times
  B. real companies, all six sets, a year     9.4%,  9.1%,  8.2%          11.6%, 12.0%,  8.2%
     furthest behind the fund                66%, 62%                     58%, 58%
     how often it went off, 4 start days     69 times                     60 times
     ahead of the fund in the next 6 months  29 of 69                     21 of 57
In A it hardly ever went off (1937, 1984 and 2008, for short term also 2018 and 2025), and in the 6 months after that the rule did about as well as the fund. So it changed nothing. In B it helped in some years and cost in others: the
Rider made 0.8% a year less with it from 2013 to 2020 and 3.8% more since 2021. The middle of the differences, start day by start day, was +0.4% and +1.1% a year, so condition 3 held. But the worst stretch against the fund stayed almost
as bad, and that's what a brake is for (conditions 1 and 4). The Rider keeps its brake at 40% and short term keeps its one at 50%.
Don't read a promise in these numbers. A has whole groups of stocks, which nobody can buy with a few orders. There both rules were a little behind the fund from 2010 to 2019 (13.3% and 12.9% a year, the fund 13.6%) and ahead of it since
2020 (19.3% and 22.2%, the fund 15.0%), and neither lead is clear enough to rule out luck (t 0.7 and 1.0). In B most of the companies that failed are missing, so every rule looks better there than it was."""
import json

import numpy as np

from . import config, history, lab, lab_calm as C, lab_fresh as F, lab_wide as W
from .history import member_days
from .lab_kinds import a_year, fall

FAR, WAIT, SIDE = .20, 6, lab.SIDE
PARTS = {"until 1962": (192707, 196212), "1963 to 2002": (196301, 200212), "since 2003": (200301, 999912)}
RULES = ("the Rider", "short term")
LATER = 2                                                       # the last sets of exam B that begin in 2013 or later
MORE, PARTS_OK, NEARER, DEEPER = .003, 2, .05, .03              # the pass rule


def stop(r, fund, far=FAR, wait=WAIT, side=SIDE):
    """Monthly results with the brake, and the months at whose end it went off. A month's result is only known at its end, so the money moves in the next one."""
    out, hit, lead, best, left, trade = np.zeros(len(r)), [], 1.0, 1.0, 0, 0.0
    for t in range(len(r)):
        out[t] = (1 + (fund[t] if left else r[t])) * (1 - trade) - 1
        trade = 0.0
        if left:
            left -= 1
            if not left:
                lead = best = 1.0
                trade = 2 * side
            continue
        lead *= (1 + r[t]) / (1 + fund[t])
        best = max(best, lead)
        if lead < (1 - far) * best:
            hit.append(t)
            left, trade = wait, 2 * side
    return out, hit


def behind(r, fund):
    x = np.cumprod(np.r_[1, (1 + r) / (1 + fund)])
    return float((1 - x / np.maximum.accumulate(x)).max())


def after(r, fund, hit, wait=WAIT):
    """How the rule did against the fund in the months in which the brake kept it out"""
    return [float(np.prod((1 + r[t + 1:t + 1 + wait]) / (1 + fund[t + 1:t + 1 + wait])) - 1) for t in hit if t + 1 < len(r)]


def groups():
    """Exam A: months, the two rules on whole groups of stocks, the market"""
    history.starter()
    import rider as g
    d, mk, _, menu = g.groups(quiet=True)
    rules = {"the Rider": menu["half", 5, 12], "short term": .6 * menu["hot", 3, 12] + .4 * menu["winners",]}
    ok = np.isfinite(mk) & np.all([np.isfinite(x) for x in rules.values()], 0)
    return d[ok], {k: x[ok] for k, x in rules.items()}, mk[ok]


def stocks():
    """Exam B: set -> rule -> 4 start days of (monthly results, the fund)"""
    recipes, out = {"the Rider": lab.TODAY, "short term": W.SHORT}, {}
    mk = {k: F.market(k) for k in ("US", "HK")} | {k: W.market(k) for k in ("old", "new")}
    place = {k: W.places(m) for k, m in mk.items()}
    for n, k, a, b, size in (C.NEW[0], *F.PERIODS, C.NEW[1]):
        members = member_days(mk[k].syms, mk[k].days, k == "old") & mk[k].live if (n, k, a, b, size) in F.PERIODS else None
        for rule in RULES:
            mk[k].member = members if rule == "short term" and members is not None else place[k] <= size
            days = [lab.prepare(mk[k], late, a, b) for late in lab.LATE]
            out.setdefault(n, {})[rule] = [(lab.run(p, [recipes[rule]])[0], p["fund"]) for p in days]
    return out


def pair(r, fund):
    x, hit = stop(r, fund)
    return dict(without=a_year(r), brake=a_year(x), fund=a_year(fund), more=a_year(x) - a_year(r), fall=(fall(r), fall(x)), behind=(behind(r, fund), behind(x, fund)), hit=len(hit), after=after(r, fund, hit))


def middle(rows):
    mid = lambda f: float(np.median([f(x) for x in rows]))
    return dict(**{k: mid(lambda x: x[k]) for k in ("without", "brake", "fund", "more")}, **{k: tuple(mid(lambda x: x[k][i]) for i in (0, 1)) for k in ("fall", "behind")},
                **{f"{k} less": mid(lambda x: x[k][0] - x[k][1]) for k in ("fall", "behind")}, hit=sum(x["hit"] for x in rows), after=[y for x in rows for y in x["after"]])


def braked(sets, rule, i, names):
    """Start day i over several sets in a row. The brake begins anew in each set."""
    parts = [(sets[n][rule][i][0], sets[n][rule][i][1]) for n in names]
    r, f = (np.concatenate([p[j] for p in parts]) for j in (0, 1))
    x = np.concatenate([stop(*p)[0] for p in parts])
    return dict(without=a_year(r), brake=a_year(x), fund=a_year(f), more=a_year(x) - a_year(r), fall=(fall(r), fall(x)), behind=(behind(r, f), behind(x, f)), hit=sum(len(stop(*p)[1]) for p in parts),
                after=[y for p in parts for y in after(*p, stop(*p)[1])])


def judge(a, parts, b, later):
    return {"1. A: at least 0.3% a year more": a["more"] >= MORE,
            "2. A: not less in at least 2 of 3 parts": sum(x["more"] >= 0 for x in parts.values()) >= PARTS_OK,
            "3. B: at least 0.3% a year more over all six sets, and not less since 2013": b["more"] >= MORE and later["more"] >= 0,
            "4. both: at least 5 points less far behind the fund": all(x["behind less"] >= NEARER for x in (a, b)),
            "5. both: the deepest fall at most 3 points deeper": all(-x["fall less"] <= DEEPER for x in (a, b))}


def main():
    pct = lambda x: f"{100 * x:5.1f}%"
    line = lambda n, x: print(f"  {n:<30} without {pct(x['without'])}   with the brake {pct(x['brake'])}   the fund {pct(x['fund'])}   deepest fall {pct(x['fall'][0])} and {pct(x['fall'][1])}   behind the fund {pct(x['behind'][0])} and "
                              f"{pct(x['behind'][1])}   went off {x['hit']} times, in the 6 months after it the rule was ahead of the fund in {sum(y > 0 for y in x['after'])}, {np.mean(x['after']) if x['after'] else 0:+.1%} on average", flush=True)
    d, rules, mk = groups()
    sets, out = stocks(), {}
    print(f"PAST-DATA TEST. A year, without and with the brake. A: {d[0]} to {d[-1]}. B: {', '.join(sets)}")
    names = list(sets)
    for rule in RULES:
        print(f"\n{rule}")
        a = middle([pair(rules[rule], mk)])
        parts = {n: middle([pair(rules[rule][o], mk[o])]) for n, o in ((n, (d >= x) & (d <= y)) for n, (x, y) in PARTS.items())}
        line("A. all 99 years", a)
        for n, x in parts.items():
            line(f"   {n}", x)
        for n in names:
            line(f"B. {n}", middle([braked(sets, rule, i, [n]) for i in range(len(lab.LATE))]))
        b, later = (middle([braked(sets, rule, i, q) for i in range(len(lab.LATE))]) for q in (names, [n for n, _, first, *_ in F.PERIODS[-LATER:]]))
        line("B. all six in a row", b), line("B. since 2013", later)
        ok = judge(a, parts, b, later)
        for k, v in ok.items():
            print(f"  {'yes' if v else 'NO ':<4}{k}")
        print("  PASSED" if all(ok.values()) else "  FAILED")
        out[rule] = dict(A=a, parts=parts, B=b, later=later, rule=ok)
    (config.data_dir("lab") / "stop.json").write_text(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
