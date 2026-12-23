"""The eleven analysts. Each file has signals(view, ok) and returns {name: (values, weight)} with bigger always meaning better.
A value of nan means that the data is missing. Files may also have `special` rules, explained in the file."""
from . import boom, candles, crowd, growth, news, owners, quality, ripple, stability, trend, value

ALL = {"trend": trend, "growth": growth, "quality": quality, "value": value, "owners": owners, "ripple": ripple,
       "stability": stability, "news": news, "boom": boom, "crowd": crowd, "candles": candles}
NAMES = {"trend": "Trend", "growth": "Growth and surprises", "quality": "Quality", "value": "Value", "owners": "Owners",
         "ripple": "Ripple", "stability": "Stability", "news": "News", "boom": "Boom radar", "crowd": "Crowd", "candles": "Candles"}
