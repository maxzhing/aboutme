"""The Ideas screen: every scored stock with its ratio, votes, reasons, the skeptic's notes and when each fact was public."""
import numpy as np

from . import picks, reasons, skeptic
from .sizing import how_sure

TOP = 30


def build(e, m, v, sc):
    """Compact rows, best score first. Everything here was already worked out for the decision."""
    votes, trust = e.votes(), {h: x["trust"] for h, x in e.trust().items()}
    main = e.cfg["decisions"]["main_horizon"]
    ratio = picks.ratios(sc.score, trust, e.brain["normal_odds"], e.cfg)
    names = list(sc.by)
    order = [int(i) for i in np.argsort(-np.nan_to_num(sc.score, nan=-99)) if np.isfinite(sc.score[i])]
    chatter = v.book.crowd(v.syms)[1] if v.book is not None and v.book.has("crowd") else None
    move = v.daily_move(e.cfg["account"]["skip_move_cap"])
    held = set(e.held())
    rows = []
    for place, i in enumerate(order):
        s = v.syms[i]
        plus, minus = reasons.of_stock(sc, i, votes)
        r = dict(s=s, n=v.names[i], k=v.sectors[v.sector[i]] if v.sector[i] >= 0 else "", p=round(float(m.px_close[len(m.days) - 1, m.px_syms.index(s)]), 2),
                 z=round(float(sc.score[i]), 2), d=round(float(sc.data_score[i]), 2), w=round(float(sc.vol[i]), 2), m=round(float(move[i]), 4),
                 a=[round(float(sc.by[a][i]), 1) if np.isfinite(sc.by[a][i]) else None for a in names],
                 o=[[round(float(ratio[h][0][i]), 3), round(float(ratio[h][2][i]), 3)] for h in sorted(ratio)], y=plus, c=minus)
        if place < TOP or s in held or sc.score[i] >= e.cfg["decisions"]["enter_score"]:
            ok, factor, notes = skeptic.review(v, sc, i, e.cfg, chatter)
            r["q"] = dict(ok=bool(ok), f=factor, t=[[x["does"], x["text"]] for x in notes])
            r["u"] = how_sure(trust[main] * factor, sc.score[i], sc.vol[i], e.cfg) if ok else 0
        if v.book is not None:
            r["f"] = [[t, d] for t, d in v.book.what_is_known(s)[:8 if place < TOP or s in held else 3]]
        rows.append(r)
    return dict(day=str(m.days[-1]), analysts=names, horizons=sorted(ratio), rows=rows)
