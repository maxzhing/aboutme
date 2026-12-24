"""The backup price source: about 500 current S&P 500 companies since 2018 (akane-cooo/us-stock-data, MIT licence).
Its adjustments are sometimes wrong, so it always goes through the starter kit's cleaning rules."""
import csv
import io
import os
import tarfile

import numpy as np

from .. import cal, config, history
from .base import Down, NotYet, Row, Source, SourceError

URL = "https://github.com/akane-cooo/us-stock-data/releases/download/{0}/us_stock-{0}.tar.gz"
FUND = "https://raw.githubusercontent.com/Racuden28/30-quant-research-projects/HEAD/10-market-terminal/data/etf_daily_log_returns.csv"
VIX = "https://raw.githubusercontent.com/datasets/finance-vix/main/data/vix-daily.csv"


class USData(Source):
    name, label = "usdata", "Backup prices (us-stock-data)"
    used_for = "Which companies are in the S&P 500, their prices if Massive is down, and older history"

    def newest(self, day):
        """The newest file that exists, looking back a week."""
        d = cal.as_date(day)
        for _ in range(6):
            path = config.data_dir("cache", self.name) / f"us_stock-{d}.tar"
            if path.exists():
                return d, path
            try:
                raw = self.get(URL.format(d), raw=True)
            except Down:
                raise
            except SourceError:
                d = cal.prev_day(d)
                continue
            path.write_bytes(raw)
            for old in path.parent.glob("us_stock-*.tar"):
                if old != path:
                    old.unlink()
            return d, path
        raise NotYet("No new backup file in the last week")

    def members(self, day):
        """The companies in the newest file, which holds the S&P 500 as it was that week."""
        d, path = self.newest(day)
        with tarfile.open(path) as t:
            f = next((x for x in t if x.name.endswith("/instruments/all.txt") and "/._" not in x.name), None)
            rows = [x.split("\t") for x in t.extractfile(f).read().decode().splitlines() if x.strip()] if f else []
        names = sorted(r[0].upper() for r in rows if r[-1] >= str(cal.add_days(d, -5)))           # a stock whose prices stopped has left
        if not 480 <= len(names) <= 520:
            raise SourceError(f"The list of S&P 500 companies has {len(names)} names, so it isn't used")
        return str(d), names

    def cleaned(self, day):
        """The same rules as modes.clean(), run on the newest file."""
        d, path = self.newest(day)
        root = path.parent / f"us_stock-{d}"
        if not root.exists():
            with tarfile.open(path) as t:
                t.extractall(root, filter="data")
        done = root / "clean.npz"
        if not done.exists():
            modes = history.starter()
            (root / "funds.csv").write_bytes(self.get(FUND, raw=True))
            old_p = modes.p

            def p(*a):
                return str(done) if a == ("new.npz",) else os.path.join(root, *(a[1:] if a[0] == "new" else a))
            modes.p = p
            try:
                modes.clean()
            finally:
                modes.p = old_p
        with np.load(done) as z:
            return d, {k: z[k] for k in z.files}, root              # read each table once. The file object would unzip it again on every use

    def fetch(self, since, until=None):
        """Prices with every split and dividend already inside them, so they come with no separate actions."""
        _, z, _ = self.cleaned(until or cal.last_unlocked(cal.now()))
        days = z["days"]
        k = np.where(days >= str(since))[0]
        avg = (z["o"] + z["h"] + z["l"] + z["c"]) / 4
        for i, s in enumerate(z["names"]):
            s = str(s).upper()
            for t in k:
                c = z["c"][t, i]
                if np.isfinite(c):
                    yield Row("price", s, dict(o=float(z["o"][t, i]), h=float(z["h"][t, i]), l=float(z["l"][t, i]), c=float(c), v=float(z["dv"][t, i] / c),
                                               vw=float(avg[t, i]), src="backup"), str(days[t]), str(days[t]))

    def fund(self):
        """S&P 500 fund with dividends, as an index that starts at 100. The free file runs a few weeks late."""
        x, prev = 100.0, None
        for r in csv.DictReader(io.StringIO(self.get(FUND, raw=True).decode())):
            if r["SPY"]:
                prev, x = x, x * float(np.exp(float(r["SPY"])))
                yield Row("series", "SPY_TR", dict(value=x), r["date"], r["date"])

    def vix(self):
        for r in csv.DictReader(io.StringIO(self.get(VIX, raw=True).decode())):
            yield Row("series", "VIX", dict(value=float(r["CLOSE"])), r["DATE"], r["DATE"])
