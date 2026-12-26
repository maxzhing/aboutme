/* Money, dates, and what I hold. No drawing here, so the tests can check it on its own. */
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const usd = (x, d = 2) => (x < 0 ? "−" : "") + "$" + Math.abs(x).toLocaleString("en-US", {minimumFractionDigits: d, maximumFractionDigits: d});
const pct = (x, d = 0) => (x * 100).toFixed(d).replace("-", "−") + "%";
const signed = (x, d = 1) => (Math.abs(x) < .5 / 10 ** (d + 2) ? "" : x > 0 ? "+" : "−") + Math.abs(x * 100).toFixed(d) + "%";
const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const WEEK = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const utc = d => new Date(d.slice(0, 10) + "T12:00:00Z");
const iso = t => t.toISOString().slice(0, 10);
const plus = (d, n) => { const t = utc(d); t.setUTCDate(t.getUTCDate() + n); return iso(t); };
const months = (d, n) => { const t = utc(d), day = t.getUTCDate(); t.setUTCDate(1); t.setUTCMonth(t.getUTCMonth() + n);
  t.setUTCDate(Math.min(day, new Date(Date.UTC(t.getUTCFullYear(), t.getUTCMonth() + 1, 0)).getUTCDate())); return iso(t); };
const weekday = d => utc(d).getUTCDay();
const nice = (d, year) => { const t = utc(d); return `${MONTHS[t.getUTCMonth()]} ${t.getUTCDate()}${year ? ", " + t.getUTCFullYear() : ""}`; };

function Desk(D, saved, clock) {
  /* D: the data in this file. saved: what I marked, kept on this device. clock(): the time now. */
  const closed = new Set(D.closed), half = new Set(D.half);
  const S = Object.assign({v: 1, mode: null, pad: null, budget: 100, budgets: [], park: "fund", look: "auto", marks: {}, rounds: [], pins: [], backup: null, first: null, hush: {}}, saved || {});
  const eastern = () => { const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23"})
    .formatToParts(clock()).map(x => [x.type, x.value])); return {day: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}`}; };
  const open = d => { const w = weekday(d); return w > 0 && w < 6 && !closed.has(d); };
  const next = d => { do d = plus(d, 1); while (!open(d)); return d; };
  const ahead = (d, n) => { while (n-- > 0) d = next(d); return d; };
  const shut = d => half.has(d) ? "13:00" : "16:00";
  const past = d => { const n = eastern(); return n.day > d || (n.day === d && n.time >= shut(d)); };
  const mode = m => D.modes[m];
  const other = m => m === "long" ? "short" : "long";

  /* How old the prices are, in trading days that are already over and unlocked. */
  function age() {
    let d = D.status.data_day, n = 0;
    if (!d) return 0;
    const today = eastern().day;
    while ((d = next(d)) < today) n++;
    return n;
  }
  const stale = () => age() > D.limits.stale;

  /* ---- prices, splits ---- */
  const P = D.prices, at = new Map(P.days.map((d, i) => [d, i]));
  function close(sym, i) {
    const p = P.c[sym];
    if (!p) return null;
    for (let k = Math.min(i - p[0], p[1].length - 1); k >= 0; k--) if (p[1][k] != null) return p[1][k];
    return null;
  }
  const last = sym => close(sym, P.days.length - 1);
  const lastDay = () => P.days[P.days.length - 1];
  const splits = (sym, after) => P.acts.reduce((x, [s, d, k, v]) => s === sym && (k === "split" || k === "adjust") && d > after ? x * v : x, 1);

  /* ---- what I hold, worked out from my marks each time, so that undoing one is always safe ---- */
  function bought() { return Object.values(S.marks).filter(m => m.status === "copied").sort((a, b) => a.at < b.at ? -1 : a.at > b.at ? 1 : a.side === "sell" ? -1 : 1); }
  function holdings(m, until) {
    const h = {};
    for (const k of bought()) {
      if (k.mode !== m || (until && k.day > until)) continue;
      let p = h[k.sym];
      if (k.side === "buy") {
        if (!p) p = h[k.sym] = {sym: k.sym, name: k.name, n: 0, cost: 0, day: k.day, decided: k.decided, round: k.round || null};
        p.n = p.n * splits(k.sym, p.seen || k.day) / splits(k.sym, k.day) + k.usd / k.price; p.cost += k.usd; p.seen = k.day;
      } else if (p) {
        const have = p.n * splits(k.sym, p.seen) / splits(k.sym, k.day);
        p.n = have * (1 - k.part); p.cost *= 1 - k.part; p.seen = k.day;
        if (p.n < 1e-9) delete h[k.sym];
      }
    }
    for (const p of Object.values(h)) { p.n *= splits(p.sym, p.seen); p.price = last(p.sym); p.worth = p.n * (p.price ?? p.cost / p.n); }
    return h;
  }
  const inUse = m => Object.values(holdings(m)).reduce((x, p) => x + p.cost, 0);
  const room = m => Math.max(0, S.budget - inUse(other(m)));             /* my money for this account: what isn't in the other one */

  /* ---- rounds ---- */
  const round = () => S.rounds.find(r => !r.closed) || null;
  const roundEnd = r => r.end ? r.end : null;
  /* The last Saturday before the end date. From then on the round only sells. */
  function winding(r) {
    if (r.stopped) return true;
    if (!r.end) return false;
    let d = plus(r.end, -1);
    while (weekday(d) !== 6) d = plus(d, -1);
    return eastern().day >= (d < r.start ? r.end : d);
  }
  /* The AI's 5 stocks right now: what it holds, less open sells, plus open buys. */
  function current() {
    const m = mode("short"), now = new Map(m.holdings.map(h => [h.sym, {sym: h.sym, name: h.name, why: h.why, worry: []}]));
    for (const t of m.tickets) if (t.ai.status === "open") {
      if (t.side === "sell" && t.part >= 1) now.delete(t.sym);
      if (t.side === "buy") now.set(t.sym, {sym: t.sym, name: t.name, why: t.why, worry: t.worry, facts: t.facts, odds: t.odds});
    }
    return [...now.values()];
  }
  function startRound(n) {
    const e = eastern(), r = {id: "r" + clock().getTime().toString(36), start: e.day, months: n, end: n ? months(e.day, n) : null, decided: D.status.data_day, budget: S.budget, base: S.budget - inUse("long")};
    S.rounds.push(r);
    return r;
  }

  /* ---- tickets ---- */
  /* nobody should buy what the AI sells in an emergency on the same day */
  const barred = t => /emergency/.test(t.ai?.status || "") || mode(t.mode).tickets.some(s => s.side === "sell" && s.reason === "emergency" && s.sym === t.sym && s.day >= t.day && s.fill >= t.fill);
  function openTickets() {
    const out = [], free0 = S.budget - inUse("long") - inUse("short");
    let freed = 0;
    const r = round();
    for (const m of ["long", "short"]) {
      const h = holdings(m), ai = mode(m);
      for (const p of Object.values(h)) {
        const sells = ai.tickets.filter(t => t.side === "sell" && t.sym === p.sym && !S.marks[t.id] && t.day > p.decided);
        let t = null;
        if (m === "short" && r && winding(r) && p.round === r.id)
          t = {id: `end|${r.id}|${p.sym}`, side: "sell", part: 1, reason: "round", why: [r.stopped ? "You ended this round" : "Your round is ending"], worry: [], who: ["round"]};
        else if (sells.length) {
          const newest = sells[sells.length - 1];
          t = {...newest, part: 1 - sells.reduce((x, s) => x * (1 - s.part), 1), with: sells.map(s => s.id)};
        } else if (!ai.holdings.some(x => x.sym === p.sym) && !ai.tickets.some(t => t.sym === p.sym && t.side === "buy" && t.ai.status === "open") && ai.opened && lastDay() > p.day)
          t = {id: `gone|${m}|${p.sym}|${p.day}`, side: "sell", part: 1, reason: "alone", why: [P.acts.some(a => a[0] === p.sym && a[2] === "gone") ? "It stopped trading" : "The AI doesn't hold this one, so it isn't watching it for you"], worry: [], who: ["round"]};
        if (!t) continue;
        t = {...t, mode: m, sym: p.sym, name: p.name, round: p.round, mine: p.worth * t.part, ref: p.price ?? t.ref, have: p};
        freed += t.mine;
        out.push(t);
      }
    }
    const m = S.mode;
    if (!m || stale() || D.status.state === "alarm") return out;
    const base = room(m);
    let left = Math.max(0, free0 + freed), buys = [];
    const h = holdings(m);
    if (m === "long" || (r && !winding(r))) {
      buys = mode(m).tickets.filter(t => t.side === "buy" && !S.marks[t.id] && !past(t.fill) && !barred(t) && (m === "long" || t.day > r.decided));
      if (m === "short") {
        const until = ahead(r.start, 5), now = current();
        if (!past(until)) for (const c of now) {
          const id = `start|${r.id}|${c.sym}`;
          if (S.marks[id] || h[c.sym] || buys.some(b => b.sym === c.sym)) continue;
          const idea = (D.ideas?.rows || []).find(x => x.s === c.sym), ref = last(c.sym);
          buys.push({id, mode: "short", side: "buy", sym: c.sym, name: c.name, w: 1 / D.limits.slots, ref, skip: ref ? Math.round(ref * (1 + (idea?.m ?? .02)) * 100) / 100 : null, fill: until, who: ["short"], why: c.why, worry: c.worry || [],
            odds: c.odds || (idea && [idea.o[1][0], 1 - idea.o[1][0] - idea.o[1][1], idea.o[1][1]]), facts: c.facts || idea?.f || [], round: r.id, starter: true});
        }
      }
    }
    for (const t of buys) {
      const want = t.w * base;
      t.mine = Math.min(want, left);
      left -= t.mine;
      out.push({...t, short_of: t.mine < want - .005, round: m === "short" ? r.id : null, decided: t.day || D.status.data_day});
    }
    return out;
  }

  function mark(t, status, price) {
    const e = eastern(), base = {id: t.id, mode: t.mode, sym: t.sym, name: t.name, side: t.side, status, at: clock().toISOString(), day: e.day, decided: t.decided || t.day || D.status.data_day, round: t.round || null};
    if (status === "copied") {
      base.price = price;
      base.usd = t.side === "sell" ? t.have.n * t.part * price : t.mine;
      if (t.side === "sell") { base.part = t.part; base.cost = t.have.cost * t.part; }
      if (!S.first) S.first = e.day;
    }
    S.marks[t.id] = base;
    for (const id of t.with || []) if (id !== t.id) S.marks[id] = {...base, id, status: "folded", into: t.id};
    return base;
  }
  function undo(id) {
    delete S.marks[id];
    for (const k of Object.keys(S.marks)) if (S.marks[k].into === id) delete S.marks[k];
  }

  /* Old tickets: copied, skipped, expired, or nothing to do. Newest first. */
  function pastTickets(m) {
    const shown = new Set(openTickets().map(t => t.id)), out = [], seen = new Set();
    for (const t of [...mode(m).tickets].reverse()) {
      const k = S.marks[t.id];
      if (k?.status === "folded" || shown.has(t.id)) { seen.add(t.id); continue; }
      if (!k && t.side === "buy" && !past(t.fill) && stale()) continue;
      out.push({t, k, status: k ? k.status : t.side === "sell" ? "none" : past(t.fill) ? "expired" : "idle", at: k ? k.day : t.fill});
      seen.add(t.id);
    }
    for (const k of Object.values(S.marks)) if (!seen.has(k.id) && k.mode === m && k.status !== "folded" && !mode(m).tickets.some(t => t.id === k.id)) out.push({t: k, k, status: k.status, at: k.day});
    return out.sort((a, b) => a.at < b.at ? 1 : a.at > b.at ? -1 : 0);
  }

  /* ---- my own score: starts at 100 on the day of my first copy ---- */
  function myLine(m) {
    const list = bought().filter(k => k.mode === m);
    if (!list.length || !P.days.length) return null;
    const from = list[0].day, days = P.days.filter(d => d >= from), budgets = (S.budgets.length ? S.budgets : [{day: from, usd: S.budget}]);
    const budgetAt = d => { let x = budgets[0].usd; for (const b of budgets) if (b.day <= d) x = b.usd; return x; };
    let cash = budgetAt(from), index = 100, prev = cash, held = {}, b = cash, k = 0;
    const out = [];
    let before = null;
    for (const d of days) {
      const i = at.get(d);
      if (S.park === "fund" && before != null) { const a = close("SPY", before), z = close("SPY", i); if (a && z) { const div = P.acts.reduce((x, q) => q[0] === "SPY" && q[1] === d && q[2] === "dividend" ? x + q[3] : x, 0); if (cash > 0) cash *= (z * splitOn("SPY", d) + div) / a; } }
      for (const [s, day, kind, v] of P.acts) if (day === d && held[s]) { if (kind === "split" || kind === "adjust") held[s] *= v; else if (kind === "dividend") cash += held[s] * v; }
      const flow = budgetAt(d) - b; b += flow; cash += flow;
      for (; k < list.length && list[k].day <= d; k++) {
        const q = list[k];
        if (q.side === "buy") { held[q.sym] = (held[q.sym] || 0) + q.usd / q.price; cash -= q.usd; }
        else { const n = (held[q.sym] || 0) * q.part; held[q.sym] -= n; cash += n * q.price; }
      }
      const value = cash + Object.entries(held).reduce((x, [s, n]) => x + (n > 1e-12 ? n * (close(s, i) ?? 0) : 0), 0);
      index *= value / (prev + flow || 1); prev = value; before = i;
      out.push(Math.round(index * 100) / 100);
    }
    return days.length ? {days, line: out, value: prev} : null;
  }
  const splitOn = (s, d) => P.acts.reduce((x, q) => q[0] === s && q[1] === d && (q[2] === "split" || q[2] === "adjust") ? x * q[3] : x, 1);

  /* ---- how a round went: me, the AI and the fund ---- */
  function roundResult(r) {
    const mine = bought().filter(k => k.round === r.id), h = holdings("short");
    const spent = mine.filter(k => k.side === "buy").reduce((x, k) => x + k.usd, 0), got = mine.filter(k => k.side === "sell").reduce((x, k) => x + k.usd, 0);
    const left = Object.values(h).filter(p => p.round === r.id).reduce((x, p) => x + p.worth, 0), m = mode("short"), base = r.base || r.budget;
    const until = r.closed || (r.end && r.end < lastDay() ? r.end : lastDay());
    const on = (line, d) => { let x = null; m.days_line.forEach((q, i) => { if (q <= d) x = line[i]; }); return x ?? line[0]; };
    return {me: (got + left - spent) / base, dollars: got + left - spent, ai: on(m.ai, until) / on(m.ai, r.start) - 1, fund: on(m.fund, until) / on(m.fund, r.start) - 1, done: winding(r) && !Object.values(h).some(p => p.round === r.id), copied: mine.filter(k => k.side === "buy").length};
  }

  function setBudget(x) {
    const d = eastern().day;
    if (!S.budgets.length) S.budgets.push({day: S.first && S.first < d ? S.first : d, usd: S.budget});
    S.budgets = S.budgets.filter(b => b.day !== d || S.budgets.length === 1 && b.usd === S.budget && Object.keys(S.marks).length);
    S.budgets.push({day: d, usd: x});
    S.budget = x;
  }
  function deadline(d) {
    const n = eastern().day, h = half.has(d) ? "1 PM" : "4 PM", far = (utc(d) - utc(n)) / 864e5;
    const zone = Intl.DateTimeFormat().resolvedOptions().timeZone, east = clock().getTimezoneOffset() === offsetEast(clock());
    return `${far === 0 ? "today" : far < 7 ? WEEK[weekday(d)] : nice(d)} ${h}${east || !zone ? "" : " Eastern"}`;
  }
  function offsetEast(t) { const e = new Date(t.toLocaleString("en-US", {timeZone: "America/New_York"})), u = new Date(t.toLocaleString("en-US", {timeZone: "UTC"})); return (u - e) / 60000; }

  return {D, S, eastern, open, next, past, age, stale, close, last, lastDay, holdings, inUse, room, round, roundEnd, winding, current, startRound, barred, openTickets, pastTickets, mark, undo, myLine, roundResult, setBudget, deadline, mode, other};
}
if (typeof module !== "undefined") module.exports = {Desk, usd, pct, signed, plus, months, weekday, nice};
