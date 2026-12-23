"""Downloads FinBERT, the small language model that judges the tone of a story. It then runs on this computer only."""
import hashlib

import httpx

from . import config

BASE = "https://huggingface.co/Xenova/finbert/resolve/main/"
FILES = {"model.onnx": "onnx/model_quantized.onnx", "tokenizer.json": "tokenizer.json"}
TESTS = [("Profit jumped to a record and the company raised its forecast", 1), ("The company cut its forecast after sales fell sharply", -1), ("The company will hold its yearly meeting on Tuesday", 0)]


def folder():
    return config.home() / "data" / "models" / "finbert"


def ready():
    return all((folder() / f).exists() for f in FILES)


def download(say=print):
    """About 110 MB, once. Returns None, or why it didn't work."""
    if ready():
        return None
    d = config.data_dir("models", "finbert")
    for name, path in FILES.items():
        tmp = d / (name + ".part")
        try:
            with httpx.stream("GET", BASE + path, follow_redirects=True, timeout=60) as r:
                if r.status_code != 200:
                    return f"huggingface.co said HTTP {r.status_code}"
                n, h = 0, hashlib.sha256()
                with open(tmp, "wb") as f:
                    for part in r.iter_bytes(1 << 20):
                        f.write(part)
                        h.update(part)
                        n += len(part)
        except httpx.HTTPError as e:
            tmp.unlink(missing_ok=True)
            return f"huggingface.co didn't answer ({type(e).__name__})"
        tmp.rename(d / name)
        say(f"  {name}: {n / 1e6:.0f} MB, SHA-256 {h.hexdigest()[:16]}")
    return test()


def test():
    """Three easy sentences. If it gets one wrong, the file is broken and the word list is used."""
    from .text import Reader
    r = Reader()
    got = r.tone([t for t, _ in TESTS])
    bad = [t for (t, want), g in zip(TESTS, got) if (want == 0 and abs(g) > .4) or want * g < 0 or (want and abs(g) < .3)]
    return f"FinBERT misread: {bad[0]}" if r.session is None or bad else None
