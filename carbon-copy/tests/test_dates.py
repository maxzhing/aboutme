"""Round 12: bets with a known date. The measuring must find an effect that was planted, and nothing where nothing was planted."""
import numpy as np

from engine import lab_dates as D

DAYS = np.array([d for d in np.arange("2010-01-01", "2016-01-01", dtype="datetime64[D]") if np.is_busday(d)])


def test_the_window_is_around_last_years_day():
    day = np.array(["2012-05-02"], "datetime64[D]") + np.timedelta64(D.YEAR, "D")
    on = D.near(DAYS, 2, np.array([1]), day, 10, 1)
    k = np.searchsorted(DAYS, day[0])
    assert str(DAYS[k]) == "2013-05-01"                                    # the same weekday a year later
    assert on[:, 1].sum() == 12 and on[k - 10, 1] and on[k + 1, 1] and not on[k - 11, 1] and not on[k + 2, 1] and not on[:, 0].any()
    pay = D.near(DAYS, 2, np.array([1]), day, 15, -1)
    assert pay[:, 1].sum() == 15 and pay[k - 1, 1] and not pay[k, 1]


def test_a_planted_lead_is_found_and_noise_is_not():
    g = np.random.default_rng(1)
    on = g.random((len(DAYS), 200)) < .2
    r = g.normal(0, .02, on.shape)
    x = D.lead(r, on, ~on)
    assert abs(x.mean() * 252) < .06
    y = D.lead(r + np.where(on, .001, 0), on, ~on)
    assert abs((y - x).mean() - .001) < 1e-9


def test_season_uses_only_earlier_years():
    g = np.random.default_rng(2)
    r = g.normal(0, .01, (len(DAYS), 100))
    march = DAYS.astype("datetime64[M]").astype(int) % 12 == 2
    r[march, :10] += .01                                                   # ten stocks are strong every March
    member = np.ones(r.shape, bool)
    on, known = D.season(None, DAYS, r, member)
    year = DAYS.astype("datetime64[Y]").astype(int) + 1970
    assert not known[year < 2015].any() and known[year == 2015].all()      # it needs 5 earlier years
    assert on[march & (year == 2015)][:, :10].all() and on[march & (year == 2015)].sum(1).max() == 20
    changed = r.copy()
    changed[year == 2015] = 0                                              # what happens this year can't change this year's list
    assert (D.season(None, DAYS, changed, member)[0] == on).all()
