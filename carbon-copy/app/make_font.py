"""Cuts Archivo down to the characters the app uses, and keeps its weight and width axes. Run it only when new characters are needed:
uv run python app/make_font.py path/to/Archivo.ttf              (from the google/fonts project, SIL Open Font License)
uv run python app/make_font.py path/to/NothingYouCouldDo.woff2 pen   (the handwriting on your copies. By Kimberly Geswein, SIL Open Font License)"""
import sys
from pathlib import Path

from fontTools import subset

PEN = "$0123456789.,: ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'%"
CHARS = "".join(map(chr, range(32, 127))) + "\u00a0\u2002−–—‘’“”…×÷éèáíóúñüöä"
o = subset.Options()
o.flavor, o.layout_features, o.hinting, o.name_IDs = "woff2", ["kern", "liga", "tnum", "lnum"], False, [0, 13, 14]
f = subset.load_font(sys.argv[1], o)
s = subset.Subsetter(o)
s.populate(text=PEN if "pen" in sys.argv else CHARS)
s.subset(f)
out = Path(__file__).with_name("pen.woff2" if "pen" in sys.argv else "archivo.woff2")
subset.save_font(f, str(out), o)
print(out, out.stat().st_size)
