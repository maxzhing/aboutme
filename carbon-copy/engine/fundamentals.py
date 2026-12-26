"""Company financials as they were known on each date. A number counts from the day it was filed, and a correction only from
the day the correction was filed."""
from collections import defaultdict
from datetime import date
from fractions import Fraction
from functools import lru_cache

import numpy as np

TAGS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "RevenuesNetOfInterestExpense", "SalesRevenueGoodsNet",
                "SalesRevenueServicesNet", "RegulatedAndUnregulatedOperatingRevenue", "RealEstateRevenueNet",
                "OperatingLeaseLeaseIncome", "OperatingLeasesIncomeStatementLeaseRevenue"],
    "bank_interest": ["InterestIncomeExpenseNet"],
    "bank_fees": ["NoninterestIncome"],
    "gross": ["GrossProfit"],
    "cost": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "income": ["NetIncomeLoss", "ProfitLoss"],
    "eps": ["EarningsPerShareDiluted", "EarningsPerShareBasicAndDiluted", "EarningsPerShareBasic"],
    "operating": ["OperatingIncomeLoss"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "buyback": ["PaymentsForRepurchaseOfCommonStock"],
    "assets": ["Assets"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "liquid": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "debt_long": ["LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"],
    "debt_now": ["DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings"],
    "shares": ["EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"],
    "shares_used": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
}
CONCEPT = {t: c for c, ts in TAGS.items() for t in ts}
PLACE = {t: i for ts in TAGS.values() for i, t in enumerate(ts)}
INSTANT = {"assets", "equity", "cash", "liquid", "debt_long", "debt_now", "shares"}
ADD = {"revenue"}                                 # when several tags describe the same quarter, the total is the largest
FEATURES = ["eps_surprise", "sales_growth", "sales_speedup", "gross_to_assets", "fcf_margin", "accruals", "margin_change",
            "debt_to_income", "return_on_equity", "runway_quarters", "earnings_ttm", "fcf_ttm", "sales_ttm", "debt", "cash",
            "buybacks_ttm", "shares", "shares_year_ago"]
NAN = float("nan")
RULES = 5                                         # goes up when something here is worked out in a new way, so that saved tables are made again
MOST_BOUGHT_BACK = .7                              # no company buys back more than 30% of itself in a year
LEAST_OWNED = .02                                  # with less of its own money than 2% of everything it has, profit per dollar of it says nothing
STOPPED = 100                                      # days. A number that isn't in the newest report, nor in the one before, isn't today's number any more
ONCE = 3                                           # a quarter's profit this many times as large as the biggest of the 8 before it is mostly a one-time gain (lab_once.py). None switches that off


def is_report(form):
    """Proxy statements (forms like DEF 14A) repeat five years of profit in a table about pay. It is often typed wrong, or a different number, so it never counts."""
    return "14A" not in (form or "") and "14C" not in (form or "")


@lru_cache(20000)
def _ord(s):
    return date.fromisoformat(s).toordinal()


def quarters(periods):
    """{(start, end): value} -> {end: value for that quarter}. The fourth quarter is the full year minus the first three."""
    q, by_start = {}, defaultdict(list)
    longer = {(e, v) for (s, e), v in periods.items() if e - s >= 150 and v}
    for (s, e), v in periods.items():
        if 75 <= e - s <= 105 and (e, v) not in longer:             # some companies file the number of the whole year as the one of its last quarter
            q[e] = v
        by_start[s].append((e, v))
    for s, line in by_start.items():
        line.sort()
        for (e1, v1), (e2, v2) in zip(line, line[1:]):
            if 75 <= e2 - e1 <= 105 and e2 not in q and e1 - s >= 75:
                q[e2] = v2 - v1
    for (s, e), v in periods.items():
        if 340 <= e - s <= 385 and e not in q:
            inside = [q[x] for x in q if s < x < e - 60]
            if len(inside) == 3:
                q[e] = v - sum(inside)
    return q


def averages(periods):
    """An average share count can't be added or taken away. The shortest period that ends on a day is the best one."""
    return {e: periods[s, e] for s, e in sorted(periods, key=lambda k: k[1] - k[0], reverse=True)}


def ttm(q, at=None):
    """The last four quarters added up, only if they really are four in a row."""
    ends = sorted(x for x in q if at is None or x <= at)[-4:]
    if len(ends) == 4 and 255 <= ends[-1] - ends[0] <= 295:
        return sum(q[x] for x in ends), ends[-1]
    return NAN, None


def one_time(income, e):
    """True if most of the profit of the quarter that ended on day e came from one event, like the sale of a building or money back from the tax office."""
    before = [abs(v) for x, v in income.items() if e - 750 <= x < e - 20]                 # the 8 quarters before
    return bool(ONCE) and len(before) >= 4 and income.get(e, 0) > ONCE * max(before) > 0


def real_split(ratio):
    """Price services list a spin-off as a split with an odd ratio, like 1.276: the price falls, but nobody gets more shares of the company itself. Real splits
    are simple, like 3 for 2 or 1 for 10. A small odd one is a dividend paid in shares, and that does add shares."""
    return ratio < 1.05 or abs(float(Fraction(ratio).limit_denominator(25)) - ratio) < 1e-4


def share_count(k, last):
    """Shares now and a year ago. The count on the cover is sometimes typed 1,000 times too big, or holds only one of several kinds of
    shares, so it has to agree with a second number: the average count, or profit divided by profit per share."""
    fresh = lambda d: max((e for e in d if e >= last - 200), default=None)
    cover, used = fresh(k["shares"]), fresh(k["shares_used"])
    both = [e for e in k["eps"] if e >= last - 200 and e in k["income"] and abs(k["eps"][e]) >= .1 and k["income"][e] / k["eps"][e] > 0]
    implied = k["income"][max(both)] / k["eps"][max(both)] if both else None
    a, b = k["shares"].get(cover), k["shares_used"].get(used)
    agree = lambda x, y: x is not None and y is not None and .7 < x / y < 1.43
    if agree(a, b) or agree(a, implied) or (a and b is None and implied is None):
        ways = (a, "shares", cover, 60), (b, "shares_used", used, 20)
    elif agree(b, implied) or (b and implied is None):
        ways = (b, "shares_used", used, 20), (a, "shares", cover, 60)
    else:
        return NAN, NAN
    for now, name, day, slack in ways:
        x = now / _near(k[name], day - 365, slack) if now else NAN
        if MOST_BOUGHT_BACK < x < 2:                             # else a typing mistake, a merger, or a company that counts another kind of its shares now
            return ways[0][0], ways[0][0] / x
    return ways[0][0], NAN


def _near(q, end, slack=20):
    best = min(q, key=lambda x: abs(x - end), default=None)
    return q[best] if best is not None and abs(best - end) <= slack else NAN


class Company:
    """All filed numbers of one company. `features(day)` only uses rows filed by that day."""

    def __init__(self, rows, splits=()):
        self.rows = sorted(rows, key=lambda r: r["filed"])
        self.filed = sorted({r["filed"] for r in self.rows})
        self.splits = [(str(d), float(r)) for d, r in splits]

    def _split(self, a, b):
        """New shares for each old one between two dates."""
        out = 1.0
        for d, r in self.splits:
            if a < d <= b:
                out *= r
        return out

    def known(self, day):
        """concept -> {(start, end) or end: (value, filed)}, the latest filing winning."""
        by_tag = defaultdict(dict)
        for r in self.rows:
            if r["filed"] > day:
                break
            c = CONCEPT.get(r["concept"])
            v = r["value"]
            if c is None or c in ("shares", "shares_used") and v <= 0:      # some companies file a share count of 0 by mistake
                continue
            if c == "eps":
                v = v / self._split(r["filed"], day)
            elif c in ("shares", "shares_used"):
                v = v * self._split(r["filed"] if c == "shares_used" else r["end"], day)
            e = _ord(r["end"])
            key = e if c in INSTANT else (_ord(r["start"]), e) if r.get("start") else None
            old = by_tag[c, r["concept"]].get(key)
            if c in ADD and old and not .4 < v / old < 2.5:         # a corrected number doesn't change this much. It's a typing mistake
                continue
            if key is not None:
                by_tag[c, r["concept"]][key] = v
        out = {}
        for c in TAGS:
            tags = [(t, by_tag[c, t]) for t in TAGS[c] if (c, t) in by_tag]
            if c in ADD:                                      # a company can call its sales one thing in a quarter and another in the year
                every = {}
                for _, d in tags:
                    for k, v in d.items():
                        every[k] = max(v, every.get(k, v))
                tags = [("", every)]
            merged = {}
            if c not in INSTANT:
                tags = [(t, (averages if c == "shares_used" else quarters)(d)) for t, d in tags]
            for t, d in tags:
                for k, v in d.items():
                    if k not in merged:
                        merged[k] = v
            out[c] = merged
        out["income_own"] = quarters(by_tag["income", "NetIncomeLoss"])                    # without the part that belongs to other owners of its subsidiaries
        out["equity_all"] = by_tag["equity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
        for e, v in out["bank_interest"].items():             # a bank's sales are the interest it keeps plus its fees
            if e in out["bank_fees"]:
                out["revenue"][e] = max(v + out["bank_fees"][e], out["revenue"].get(e, 0))
        return out

    def features(self, day):
        k = self.known(day)
        f = dict.fromkeys(FEATURES, NAN)
        rev, inc, cfo, cap, op = k["revenue"], k["income"], k["cfo"], k["capex"], k["operating"]
        last = max([max(d) for d in (rev, inc, k["assets"]) if d], default=None)
        if last is None:
            return f

        def year(q, at=last):
            """The last four quarters added up, unless the company no longer names this number in its reports."""
            usd, till = ttm(q, at)
            return (usd, till) if till and till >= at - STOPPED else (NAN, None)
        sales, end = year(rev)
        f["sales_ttm"] = sales
        f["earnings_ttm"], inc_end = year(inc)
        once = [x for x in inc if one_time(inc, x)]
        if inc_end and any(inc_end - 300 < x <= inc_end for x in once):       # then nobody knows what the company really earns in a year
            f["earnings_ttm"] = NAN
        cash_in, cfo_end = year(cfo)
        f["fcf_ttm"] = cash_in - (year(cap, cfo_end)[0] if cap else 0.0) if cfo_end else NAN
        f["buybacks_ttm"] = year(k["buyback"])[0]
        if not np.isfinite(f["buybacks_ttm"]) and cfo_end:
            f["buybacks_ttm"] = 0.0                                   # it files cash flows and names no buybacks
        assets, equity = _near(k["assets"], last), _near(k["equity"], last)
        gross = year(k["gross"])[0]
        if not np.isfinite(gross) and end:
            cost, ce = year(k["cost"])
            gross = sales - cost if ce == end else NAN
        cash = _near(k["cash"], last)
        liquid = _near(k["liquid"], last)
        f["cash"] = cash + (liquid if np.isfinite(liquid) else 0.0)
        long_, now = _near(k["debt_long"], last), _near(k["debt_now"], last)
        f["debt"] = NAN if not np.isfinite(long_) and not np.isfinite(now) else np.nansum([long_, now])
        if assets > 0:
            f["gross_to_assets"] = gross / assets
            if cfo_end and inc_end == cfo_end:
                f["accruals"] = (f["earnings_ttm"] - cash_in) / assets
        if inc_end and inc_end not in k["income_own"]:                 # only the profit of all owners together is known, so it goes with the money of all of them
            everyone = _near(k["equity_all"], last)
            equity = everyone if np.isfinite(everyone) else equity
        if equity > 0 and not equity < LEAST_OWNED * assets:
            f["return_on_equity"] = f["earnings_ttm"] / equity
        if sales > 0:
            f["fcf_margin"] = f["fcf_ttm"] / sales
        op_now, op_end = year(op)
        if op_end and sales > 0 and op_end == end:
            op_old, s_old = year(op, op_end - 350)[0], year(rev, end - 350)[0]
            if s_old > 0:
                f["margin_change"] = op_now / sales - op_old / s_old
        if op_end:
            net_debt = (0.0 if not np.isfinite(f["debt"]) else f["debt"]) - (0.0 if not np.isfinite(f["cash"]) else f["cash"])
            f["debt_to_income"] = float(np.clip(net_debt / op_now, -20, 20)) if op_now > 0 else 20.0
        ends = sorted(cfo)[-2:]
        if ends and ends[-1] >= last - STOPPED and np.isfinite(f["cash"]):
            burn = -np.mean([cfo[e] - cap.get(e, 0.0) for e in ends])
            f["runway_quarters"] = f["cash"] / burn if burn > 0 else 99.0
        # surprises: this quarter against the same one last year, divided by how much that usually moves
        eps = k["eps"]
        if eps:
            e = max(eps)
            diffs = [eps[x] - _near(eps, x - 365) for x in sorted(eps)[-9:]]
            old = np.array([d for d in diffs[:-1] if np.isfinite(d)])
            strange = any(abs(x - q) <= 20 for x in once for q in (e, e - 365))         # this quarter or the one it's compared with
            if np.isfinite(diffs[-1]) and len(old) >= 4 and e >= last - STOPPED and not strange:
                f["eps_surprise"] = float(np.clip(diffs[-1] / max(old.std(), .01), -8, 8))
        if rev and max(rev) >= last - STOPPED:
            e = sorted(rev)
            grow = [rev[x] / _near(rev, x - 365) - 1 if _near(rev, x - 365) > 0 else NAN for x in e[-2:]]
            f["sales_growth"] = float(np.clip(grow[-1], -1, 5))
            if len(grow) == 2 and e[-1] - e[-2] < 110:
                f["sales_speedup"] = float(np.clip(grow[-1] - grow[-2], -3, 3))
        f["shares"], f["shares_year_ago"] = share_count(k, last)
        return f

    def table(self):
        """One row of features for each day that something was filed."""
        return self.filed, np.array([[f[k] for k in FEATURES] for f in map(self.features, self.filed)], float).reshape(-1, len(FEATURES))
