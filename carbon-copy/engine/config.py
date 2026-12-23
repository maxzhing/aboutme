"""Reads config.toml and .env. Settings are read once and never written by the program."""
import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def home() -> Path:
    """Where data/ and out/ live. Tests and the demo point this somewhere else."""
    return Path(os.environ.get("CARBON_HOME") or ROOT)


def data_dir(*parts) -> Path:
    p = home().joinpath("data", *parts)
    (p if not p.suffix else p.parent).mkdir(parents=True, exist_ok=True)
    return p


def out_dir(*parts) -> Path:
    p = home().joinpath("out", *parts)
    (p if not p.suffix else p.parent).mkdir(parents=True, exist_ok=True)
    return p


def load(path=None) -> dict:
    with open(path or os.environ.get("CARBON_CONFIG") or ROOT / "config.toml", "rb") as f:
        return tomllib.load(f)


def secret(name: str) -> str | None:
    """One key from the environment or .env. The value is returned to the caller only and never logged."""
    if os.environ.get(name, "").strip():
        return os.environ[name].strip().strip("'\"") or None              # a pasted key often brings a line break along
    f = Path(os.environ.get("CARBON_ENV_FILE") or ROOT / ".env")
    if f.exists():
        for line in f.read_text().splitlines():
            k, eq, v = line.partition("=")
            if eq and k.strip() == name:
                return v.strip().strip("'\"") or None
    return None


def kit() -> dict:
    """The starter kit's own brain, from before the final training. Exams use this one."""
    import json
    return json.loads((ROOT / "starter" / "starter_brain.json").read_text())


def brain() -> dict:
    """The trained starting point: one made here by `carbon train`, or the one that came with this program, or the starter kit's."""
    import json
    for f in (home() / "data" / "models" / "starter_brain.json", ROOT / "engine" / "starter_brain.json", ROOT / "starter" / "starter_brain.json"):
        if f.exists():
            return json.loads(f.read_text())
    raise FileNotFoundError("starter/starter_brain.json is missing. Put the starter folder back.")
