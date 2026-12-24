"""The unseen data and the list of S&P 500 members are built from what was known on each day."""
import csv

import numpy as np

from engine import demo, lab, lab_fresh as F, lab_wide as W


def test_the_member_list_is_strict():
    rows = list(csv.DictReader(open(F.MEMBERS)))
    on = lambda day: {r["symbol"] for r in rows if r["from"] <= day <= r["gone"]}
    assert all(r["from"] <= r["gone"] for r in rows)
    assert 480 <= len(on("2005-06-01")) <= 520 and 500 <= len(on("2024-02-27")) <= 545      # a few too many, because the ones that left stay until the next dated list
    assert "tsla" not in on("2020-12-18") and "tsla" in on("2020-12-21")                       # it joined that day, after its huge climb
    assert "smci" not in on("2024-03-15") and "smci" in on("2024-03-19")
    assert "aal" in on("2024-06-01") and "aal" not in on("2026-03-01")                         # thrown out, and still counted for its bad months before that


def test_members_by_day():
    days = np.array(["2020-12-17", "2020-12-21", "2024-06-03", "2026-03-02"])
    q = F.member_days(["TSLA", "AAL", "NOSUCH"], days)
    assert q[:, 0].tolist() == [False, True, True, True] and q[:, 1].tolist() == [True, True, True, False] and not q[:, 2].any()


def test_the_fund_before_its_first_price():
    T, N = 100, 60
    rng = np.random.default_rng(0)
    c = 10 * np.cumprod(1 + rng.normal(0, .01, (T, N)), 0)
    c[:50, 55:] = np.nan
    usd = np.where(np.isfinite(c), 1e6, 0)
    known = np.full(T, np.nan)
    known[60:] = .001
    x = F.index(c, usd, known)
    assert np.isfinite(x).all() and np.allclose(x[60:] / x[59:-1] - 1, .001)
    c2 = c.copy()
    c2[40:] = c2[40:, ::-1]                                          # other later prices change no earlier day
    assert np.allclose(F.index(c2, usd, known)[:40], x[:40])


def test_the_two_rules_on_two_lists():
    m = demo.small_market(n=90, years=3.4)
    a, b = str(m.days[300]), str(m.days[700])
    x = F.look(m, W.places(m) <= 60, a, b)
    assert set(x) == {"the Rider", "short term", "the fund", "random picker"} and all(len(v["money"]) == 4 for v in x.values())
    assert x["random picker"]["fair"] == [1, 1, 1, 1] and all(0 <= f < 1 for v in x.values() for f in v["fall"])
    p = lab.prepare(m, 0, a, b)
    assert x["the Rider"]["money"][0] == round(20000 * float(np.prod(1 + lab.run(p, [lab.TODAY])[0])))
    assert abs(F.fall(np.array([.1, -.5, .2, -.1])) - .5) < 1e-9 and F.fall(np.array([.1, .2])) == 0


def test_the_calmer_half():
    from engine import lab_calm
    m = demo.small_market(n=90, years=3.4)
    member = W.places(m) <= 60
    q = lab_calm.calm(m, member)
    days = np.where(q.any(1))[0]
    assert len(days) > 30 and not (q & ~member).any()
    t = int(days[len(days) // 2])
    ok = member[t] & m.live[t] & m.live[t - 252]
    wild = np.array([np.std(m.f[t - 251:t + 1, i] / m.f[t - 252:t, i] - 1) for i in range(len(m.syms))])
    assert abs(q[t].sum() - ok.sum() / 2) <= 1 and wild[q[t]].max() <= wild[ok & ~q[t]].min()
    f = m.f.copy()
    m.f = f.copy()
    m.f[t + 1:] *= 1 + np.random.default_rng(0).random(m.f[t + 1:].shape)          # later prices change nothing
    assert (lab_calm.calm(m, member)[t] == q[t]).all()
