import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No test ever calls a real website. Each one brings its own answers."""
    import httpx

    def no(self, request):
        raise httpx.ConnectError("tests don't use the network")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", no)
    from engine.sources import Source
    client, _, clock = Source.__init__.__defaults__
    monkeypatch.setattr(Source.__init__, "__defaults__", (client, lambda seconds: None, clock))      # and none waits for one


@pytest.fixture
def cfg():
    from engine import config
    return config.load(ROOT / "config.toml")


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A clean place for data/ and out/, with no real keys in reach."""
    monkeypatch.setenv("CARBON_HOME", str(tmp_path))
    monkeypatch.setenv("CARBON_ENV_FILE", str(tmp_path / "none.env"))
    for k in ("MASSIVE_API_KEY", "FINNHUB_API_KEY", "FRED_API_KEY", "X_BEARER_TOKEN", "CARBON_PASSPHRASE"):
        monkeypatch.delenv(k, raising=False)
    return tmp_path


needs_history = pytest.mark.skipif(not (ROOT / "starter/timemachine/data/inputs.npz").exists(),
                                   reason="run `carbon setup` first to download the free price history")
