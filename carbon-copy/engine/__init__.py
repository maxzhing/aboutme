"""StockPrediction: a stock AI that trades practice money."""
VERSION = "1.1.0"

import warnings as _w

# Stocks with no data at all give "empty" averages. That is expected here, and the result is marked as missing.
for _t in ("Mean of empty slice", "All-NaN slice encountered", "Degrees of freedom <= 0", "All-NaN axis encountered"):
    _w.filterwarnings("ignore", message=_t, category=RuntimeWarning)
