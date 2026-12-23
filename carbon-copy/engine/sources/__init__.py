"""One small adapter per data source."""
from .base import Down, NotYet, Row, Source, SourceError, save  # noqa: F401
from .free import FINRA, FRED, GDELT, ArXiv, Bluesky, Finnhub, HackerNews, Stocktwits, USAspending, Wikipedia, X
from .massive import Massive
from .sec import SEC
from .usdata import USData

EVERY = [Massive, USData, SEC, Finnhub, GDELT, FINRA, FRED, Bluesky, Stocktwits, X, Wikipedia, HackerNews, ArXiv, USAspending]
