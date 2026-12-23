"""The skeptic argues against every buy. Plain rules, each printed on the ticket when it fires."""
import numpy as np

from . import cal


def trouble(v, cfg):
    """The only checks that apply to the Rider and to short term: {stock number: reason}."""
    out = {}
    if v.book is None:
        return out
    for i, s in enumerate(v.syms):
        why = "A buyout is already signed" if v.book.buyout(s) else v.book.trouble(s, cfg["skeptic"]["trouble_days"])
        if why:
            out[i] = why
    return out


def review(v, scores, i, cfg, chatter=None):
    """Checks for one stock. Returns (allowed, size factor, notes)."""
    k, s, b = cfg["skeptic"], v.syms[i], v.book
    notes, block, halves = [], False, 0

    def hit(kind, rule, text):
        nonlocal block, halves
        notes.append(dict(rule=rule, does=kind, text=text))
        block |= kind == "block"
        halves += kind == "half"
    if scores.data_score[i] < k["data_score"]:
        hit("block", "data", f"Only {scores.data_score[i]:.0%} of the votes had data")
    if v.raw_known and not v.raw[-1][i] >= cfg["universe"]["min_price"]:
        hit("block", "price", "The price is under $5.50")
    ten = v.move(10)[i]
    reported = False
    if b is not None:
        if b.buyout(s):
            hit("block", "buyout", "A buyout is already signed")
        why = b.trouble(s, k["trouble_days"])
        if why:
            hit("block", "trouble", why)
        if b.offering(s, k["offering_days"]):
            hit("block", "offering", "It offered new shares in the last 30 days")
        last = b.report_day([s])[0]
        reported = last is not None and last >= str(v.days[max(0, v.t - 10)])
        nxt = b.next_report(s)
        if nxt and cal.days_between(v.day, nxt) <= k["earnings_days"]:
            hit("half", "earnings", f"Reports earnings in {cal.days_between(v.day, nxt)} trading days")
        if b.officer_sellers(s, 30) >= k["officers_selling"]:
            hit("half", "officers", f"{b.officer_sellers(s, 30)} officers sold shares in the last 30 days")
        si = b.short_interest([s])[0] if b.has("shorts") else np.nan
        if si > k["short_interest"]:
            hit("half", "short", f"{si:.0%} of its shares are sold short")
    if ten > k["jump"] and not reported:
        hit("block", "jump", f"Up {ten:.0%} in 10 trading days with no earnings report")
    ch = np.nan if chatter is None else chatter[i]
    if ch > k["chatter_block"]:
        hit("block", "chatter", "Far more posts about it than normal")
    elif ch > k["chatter_half"]:
        hit("half", "chatter", "Many more posts about it than normal")
    return not block, max(.25, .5 ** halves), notes
