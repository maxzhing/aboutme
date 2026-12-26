"""The unseen data is built from what was known on each day."""
import numpy as np

from engine import demo, lab, lab_fresh as F, lab_wide as W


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
