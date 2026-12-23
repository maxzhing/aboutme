import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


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
