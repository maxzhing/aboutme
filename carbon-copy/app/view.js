/* Draws every screen from the data in this file and the marks on this device. */
function App(D, storeKey, clock, online, fresh) {
  const box = {get() { try { return JSON.parse(localStorage.getItem(storeKey)); } catch { return null; } },
    set(v) { try { localStorage.setItem(storeKey, JSON.stringify(v)); box.ok = true; } catch { box.ok = false; } }, ok: true};
  let desk = Desk(D, box.get(), clock);
  const iphone = /iP(hone|ad|od)/.test(navigator.userAgent);
  const S = () => desk.S, save = () => box.set(desk.S);
  const app = document.getElementById("app");
  const ui = {tab: "tickets", ask: null, slide: null, go: "go go-deal", was: null, fresh: new Set(), odds: "1 year", fee: "0", query: "", since: "auto", hour: {day: null, all: false}, more: 12, busy: null, say: ""};
  const NAME = {long: "Long term", short: "Short term", offers: "Special offers"}, WHO = {rider: "the Rider", analysts: "the analysts", short: "short term", round: "StockPrediction"};
  const TABS = [["tickets", "Tickets", `<path d="M7 3.5h13v12H7z" fill="none"/><path d="M4 7v13h13" fill="none"/><path d="M10 7.5h7M10 11h4"/>`], ["board", "Scoreboard", `<path d="M2.5 4.5h19v15h-19z" fill="none"/><path d="M5 15l4-5 3.5 3 5-6" fill="none"/><circle cx="17.5" cy="7" r="1.6" fill="currentColor"/>`],
    ["ideas", "Ideas", `<path d="M4 3.5h16v17H4zM8.5 3.5v17M11 8h6M11 12h6M11 16h4" fill="none"/>`], ["booms", "Booms", `<path d="M2 19.5C8 19.5 8 5 13 5s4 9 9 10" fill="none"/><circle cx="13" cy="5" r="2" fill="currentColor"/>`],
    ["ipos", "IPOs", `<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5M4 16.5h16M10 20h4M12 5.5v-2" fill="none"/>`],
    ["report", "Report", `<path d="M5 3.5h14v17H5zM5 8h14M14.5 8v12.5" fill="none"/><path d="M7.5 12h4M7.5 16h4"/>`]];
  const still = matchMedia("(prefers-reduced-motion: reduce)"), move = (e, frames, o) => still.matches || !e?.animate ? null : e.animate(frames, o);
  const cap = x => x[0].toUpperCase() + x.slice(1), hundred = x => Math.round(x * 100 + 1e-6);
  const icon = p => `<svg width="24" height="24" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.7" aria-hidden="true">${p}</svg>`;
  const MARK = `<svg width="25" height="25" viewBox="0 0 25 25" aria-hidden="true"><path d="M8.5 8.5h15v15h-15z" fill="var(--pink)"/><path d="M5 5h15v15H5z" fill="var(--yellow)" stroke="var(--ink)"/><path d="M1.5 1.5h15v15h-15z" fill="var(--white)" stroke="var(--ink)"/><path d="M1.5 1.5h15v4h-15z" fill="var(--ink)"/></svg>`;
  const tone = x => x > 0 ? "up" : x < 0 ? "down" : "";
  const dir = (x, d = 1) => `<span class="${tone(x)}">${signed(x, d)}</span>`;
  const list = (x, c = "bullets") => `<ul class="${c}">${x.map(y => `<li>${esc(y)}</li>`).join("")}</ul>`;
  const when = t => t ? (t.length > 10 ? `${nice(t, 1)}, ${clockText(t.slice(11, 16))}` : nice(t, 1)) : "";
  const clockText = h => { const [a, b] = h.split(":").map(Number); return `${a % 12 || 12}${b ? ":" + String(b).padStart(2, "0") : ""} ${a < 12 ? "AM" : "PM"}`; };

  /* one broken part says so in its own place, and the rest of the page goes on. carbon page check never lets such a page online */
  const broke = (what, e) => { document.body.dataset.broke = `${what}: ${e?.message || e}`; return `<section class="panel"><p>${what} couldn't be shown because of a mistake in the app. Everything else still works. <span class="small quiet">(${esc(String(e?.message || e).slice(0, 90))})</span></p></section>`; };
  const part = (make, what) => { try { return make(); } catch (e) { return broke(what, e); } };
  /* ---- frame ---- */
  function draw() {
    document.documentElement.dataset.theme = S().look === "auto" ? "" : S().look;
    if (!S().look || S().look === "auto") delete document.documentElement.dataset.theme;
    const top = scrollY, main = ui.tab === "tickets" && ui.was;
    app.className = ui.go;
    if (!hasData()) app.innerHTML = frame(noData(), false);
    else if (!S().mode) app.innerHTML = frame(free() ? `<div class="row" style="margin:0 0 10px"><button class="btn" data-go="tickets">Back to the first page</button></div>${part(ipos, "This screen")}` : choose(), false);
    else app.innerHTML = frame(part({tickets: shown() === "offers" ? offers : tickets, board, ideas, booms, ipos, report, settings}[ui.tab], "This screen"), true);
    try { charts(); } catch (e) { broke("The charts", e); }
    scrollTo(0, top);
    if (main) {                                            /* the form shrinks to its stub, or grows back, in place of a jump */
      const e = document.querySelector(`[data-stack="${CSS.escape(main.id)}"]`), now = e?.offsetHeight;
      const up = e ? e.getBoundingClientRect().top - 14 : 0;
      if (up < 0) {                                        /* the button was at the bottom of a long form, so follow the paper up to where it slides out */
        scrollTo(0, top + up);
        move(document.getElementById("main"), [{transform: `translateY(${up}px)`}, {transform: "none"}], {duration: 380, easing: "cubic-bezier(.3,.7,.2,1)"});
      }
      if (now) move(e, [{height: main.h + "px", overflow: "clip"}, {height: now + "px", overflow: "clip"}], {duration: 380, easing: "cubic-bezier(.3,.7,.2,1)"});
    }
    ui.slide = ui.was = null; ui.go = "";
  }
  const before = id => { const e = document.querySelector(`[data-stack="${CSS.escape(id)}"]`); if (e) ui.was = {id, h: e.offsetHeight}; };
  const free = () => !S().mode && ui.tab === "ipos";                                  /* the same for all accounts, so it opens before one is chosen */
  const hasData = () => D.modes.long.opened || D.ideas || D.modes.long.tickets.length || D.modes.short.tickets.length;
  function frame(body, full) {
    const plainly = full && ui.tab === "tickets", two = plainly && shown() !== "offers", first = hasData() && (plainly || !S().mode && !free());
    const pads = `<div class="wrap"><div class="pads" role="group" aria-label="Which one to show">${ALL.map(k => `<button class="pad" data-mode="${k}" aria-pressed="${shown() === k}"><b>${NAME[k]}</b><span>${WHAT[k]}</span>${soFar(k)}</button>`).join("")}</div></div>`;
    return `${D.demo ? `<p class="demo" role="note">Demo. Everything here is made up.</p>` : ""}
<header class="top wrap"><div class="bar"><span class="mark">${MARK}StockPrediction</span>
${full ? `<nav class="tabs" aria-label="Screens">${TABS.map(([k, n, p]) => `<button data-go="${k}" ${ui.tab === k ? 'aria-current="page"' : ""}>${icon(p)}${n}</button>`).join("")}</nav>
<button class="icon" data-go="settings" aria-label="Settings" ${ui.tab === "settings" ? 'aria-current="page"' : ""}>${icon(`<path d="M3 7h18M3 17h18"/><path d="M14 3.5h3.5v7H14zM6.5 13.5H10v7H6.5z" fill="currentColor"/>`)}</button>` : ""}</div></header>
${full || first ? pads : ""}${first ? `<div class="wrap" id="plain">${ui.newer ? `<div class="firstnote">${newer}</div>` : ""}${part(plain, "The first page")}</div>` : ""}
<main class="wrap ${two ? "two" : ""}" id="main">${full ? `<div>${part(notices, "The messages")}${body}</div>${two ? `<aside class="side" aria-label="Scoreboard">${part(() => boardBody(true), "The scoreboard")}</aside>` : ""}` : body}</main><div class="vh" role="status" aria-live="polite" id="say">${esc(ui.say)}</div>`;
  }

  /* ---- what the first page is made of ---- */
  const KINDS = ["short", "long"], ALL = [...KINDS, "offers"], WHAT = {short: "5 stocks, for months", long: "More stocks, for years", offers: "Companies that pay extra"}, COLOR = {short: "alt", long: "ai", offers: "offer"}, and = x => x.length < 2 ? x.join("") : `${x.slice(0, -1).join(", ")} and ${x[x.length - 1]}`;
  const FEW = {2: "half", 3: "a third", 4: "a quarter", 5: "a fifth", 10: "a tenth", 20: "a twentieth"};
  const onDay = d => { const n = desk.eastern().day; return d === n ? "today" : d === plus(n, 1) ? `tomorrow, ${WEEK[weekday(d)]}` : `on ${WEEK[weekday(d)]}, ${nice(d, d.slice(0, 4) !== n.slice(0, 4))}`; };
  /* lists are made on Saturday mornings: short term's on the first one of a month, long term's every week */
  function nextList(k) {
    const today = desk.eastern().day, is = d => weekday(d) === 6 && (k === "long" || +d.slice(8, 10) <= 7), done = D.decided[k === "short" ? "month" : "week"];
    let d = today;
    while (!is(d)) d = plus(d, -1);
    const late = !(done >= d) && d < today;
    if (done >= d) do d = plus(d, 1); while (!is(d));
    return {day: d, late, buy: desk.next(d)};
  }
  /* every stock it owns this minute: the money it put in, what that made since, and what it is worth. While the market is open the newest visit knows best */
  const live = k => { const x = D.today?.modes[k]?.stocks || []; return x.length && x.every(h => !h.held || h.put != null) ? x.filter(h => h.held) : null; };
  const pricesOf = k => { const now = live(k), d = now ? D.today.day : D.status.data_day; return `${WEEK[weekday(d)]}, ${nice(d)}, ${now && !D.today.closed ? `${oclock(D.today.at)} in New York` : "when the market closed"}`; };
  function owns(k) {
    const by = new Map(), now = live(k);
    for (const h of now || D.modes[k].holdings) { const x = by.get(h.sym) || {sym: h.sym, name: h.name, put: 0, made: 0, fund: 0, worth: 0}; x.put += h.put; x.made += h.made; x.fund += h.fund_made ?? NaN; x.worth += now ? h.worth ?? h.put + h.made : h.usd; by.set(h.sym, x); }
    return [...by.values()].sort((a, b) => b.made / b.put - a.made / a.put);
  }
  /* the value of all three accounts since they began, in dollars: every official close, and for the two big ones also the looks at the market in between on the newest days. x counts trading days */
  function journey() {
    const base = D.limits.start, own = D.offers?.own, lines = {}, days = [...new Set([...KINDS.flatMap(k => [...D.modes[k].days_line, ...D.hours[k].map(h => h.day)]), ...(own?.marks || []).map(m => m[0])])].sort(), at = new Map(days.map((d, i) => [d, i]));
    for (const k of KINDS) {
      const m = D.modes[k], real = new Map(m.days_line.map((d, i) => [d, i])), looks = new Map(D.hours[k].map(h => [h.day, h])), mine = days.filter(d => real.has(d) || looks.has(d)), end = m.days_line.length - 1, pts = [];
      if (mine.length) pts.push({x: at.get(mine[0]), v: base, f: base, name: `${nice(mine[0])}, the start`});
      for (const d of mine) {
        const i = real.get(d), h = looks.get(d), q = at.get(d);
        if (h && (i == null || !h.rough && days.length - q <= 10)) for (const p of h.pts) if (!p.end || i == null) pts.push({x: q + p.m / h.length, v: p.v, f: p.b, name: `${nice(d)}, ${p.end ? "the close" : oclock(p.at)}`, day: d, end: p.end});
        if (i != null) pts.push({x: q + 1, v: i === end ? m.value : base * m.ai[i] / 100, f: i === end ? m.bench : base * m.fund[i] / 100, name: `${nice(d)}, the close`, day: d, end: true});
      }
      lines[k] = pts;
    }
    lines.offers = own?.marks.length ? [{x: at.get(own.marks[0][0]), v: own.start, f: own.start, name: `${nice(own.marks[0][0])}, the start`}, ...own.marks.map(([d, v, f]) => ({x: at.get(d) + 1, v, f, name: `${nice(d)}, the close`, day: d, end: true}))] : [];
    return {days, lines, fund: lines.long.length && lines.long[0].x <= (lines.short[0]?.x ?? 1e9) ? "long" : "short"};
  }
  /* the trades of one account that come next. None if the page is too old or the AI stopped itself */
  const closed = () => desk.stale() || D.status.state === "alarm";
  const alive = t => !desk.barred(t) && (!desk.past(t.fill) || ["open", "filled"].includes(t.ai?.status));
  function trades(k) {
    const open = closed() ? [] : D.modes[k].tickets.filter(t => !desk.past(t.fill) && (t.side === "sell" || alive(t))), fill = open.map(t => t.fill).sort()[0], due = open.filter(t => t.fill === fill);
    return {fill, buys: due.filter(t => t.side === "buy"), sells: due.filter(t => t.side === "sell")};
  }
  const slice = t => { const n = Math.round(1 / t.w); return Math.abs(1 / t.w - n) < .02 && FEW[n] || pct(t.w); };      /* what part of the money goes into it, like "a fifth" */

  /* ---- the first page, in the order that the owner asked for: what to buy, how the AI is doing, what each of its stocks is worth ---- */
  const shown = () => S().pad === "offers" ? "offers" : S().mode || "short";            /* before one is chosen, the one with the fewest stocks */
  const began = k => k === "offers" ? D.offers?.own?.start : D.limits.start;             /* the practice money that it began with */
  /* the newest value of an account and of the same money in the fund, since when, and for how many days. null before its first day */
  function standing(k, j) {
    const l = j.lines[k], p = z(l), n = new Set(l.slice(1).map(q => q.day)).size;
    return n ? {...p, n, from: l[1].day, start: began(k), lead: (p.v - p.f) / began(k)} : null;
  }
  const begins = () => { const own = D.offers?.own; return own && !own.marks.length ? `Starts ${onDay(own.opens).replace(/^on /, "")}` : ""; };
  /* in the choice on top: how far each one is ahead of the fund with its practice money */
  function soFar(k) {
    try {
      const s = standing(k, journey()), far = s && Math.abs(s.lead);
      return s ? `<span class="so">${far < .0005 ? "Level with the fund" : `${pct(far, 1)} ${s.lead > 0 ? "ahead" : "behind"}`}</span>` : k === "offers" && begins() ? `<span class="so">${begins().split(",")[0]}</span>` : "";
    } catch { return ""; }                                                              /* the choice has to work even when a number is missing */
  }
  /* "Cisco Systems, Inc. Common Stock (DE)" is Cisco Systems */
  function brief(name) {
    let a, b = String(name || "").replace(/^the\s+/i, "").replace(/[\s,]+american depositary.*$/i, "");
    do { a = b; b = a.replace(/\s*\([^()]*\)$|[\s,]+(common stock|ordinary shares?|class [a-z]|inc|incorporated|corp|corporation|company|co|ltd|limited|plc|n\.?v|s\.?a|&|and)\.?$/i, ""); } while (b !== a);
    return b || name;
  }
  /* what an account wants to own: the official list, changed by every trade that isn't in it yet. In short term every stock gets the same part, like in a round. What is left goes into the fund */
  function wanted(k) {
    const m = D.modes[k], day = D.status.data_day || "", by = new Map(), at = x => by.get(x.sym) || by.set(x.sym, {sym: x.sym, name: x.name, w: 0, had: 0, add: 0, less: 0, t: null}).get(x.sym);
    for (const h of m.holdings) { const x = at(h); x.w = x.had += h.w; }
    for (const t of m.tickets) {
      if (t.side === "sell" && by.has(t.sym) && (t.fill > day || t.ai?.status === "open")) { const x = at(t); x.w *= 1 - t.part; x.less = 1 - (1 - x.less) * (1 - t.part); x.t = t; }
      if (t.side === "buy" && t.fill > day && alive(t)) { const x = at(t); x.w += t.w; x.add += t.w; x.t = t; }
    }
    const list = [...by.values()].filter(x => x.w > .0005), gone = [...by.values()].filter(x => x.had && !list.includes(x)), old = m.holdings.length > 0, rank = x => !old || !x.add && !x.less ? 3 : x.less ? 2 : x.had ? 1 : 0, sum = () => list.reduce((a, x) => a + x.w, 0);
    if (k === "short") for (const x of list) x.w = 1 / D.limits.slots;
    const all = sum(); if (all > 1) for (const x of list) x.w /= all;
    const rest = Math.max(0, 1 - sum()), cash = Math.min(rest, m.cash_part || 0);
    return {list: list.sort((a, b) => rank(a) - rank(b) || b.w - a.w), gone, old, fund: rest - cash, cash};
  }
  /* parts of the money in whole dollars, or in cents if it's little money, so that they add up to all of it */
  function amounts(parts, money) {
    const one = money >= 100 ? 1 : .01, all = Math.floor(money / one + 1e-6), raw = parts.map(p => p * all), out = raw.map(x => Math.floor(x + 1e-9)), next = raw.map((x, i) => i).sort((a, b) => raw[b] - out[b] - raw[a] + out[a]);
    const left = Math.round(raw.reduce((a, b) => a + b, 0)) - out.reduce((a, b) => a + b, 0);
    for (let i = 0; i < left; i++) out[next[i]]++;
    return out.map(x => usd(x * one, one < 1 ? 2 : 0));
  }
  const halt = () => `<p class="do">Don't buy anything right now</p><p>${D.status.state === "alarm" ? "The AI stopped itself, because something looked wrong." : "The prices on this page are too old."} This changes by itself once it works again.</p>`;
  /* what a special offer wants from the owner today, in one line each. The steps stand on their own screen */
  const calls = () => [...(D.offers?.swaps || []).map(o => [swapStep(o), swapSay, o]), ...(D.offers?.cash || []).map(o => [cashStep(o), cashSay, o])].filter(([step]) => ["buy", "dear", "sell", "turn", "off", "tell"].includes(step)).map(([, say, o]) => say(o)[0]);
  function toBuy(k) {
    const {day, time} = desk.eastern(), m = D.modes[k], head = "<h2>What to buy</h2>", next = nextList(k), {fill, buys} = trades(k), money = (x, d = 2) => usd(x, x % 1 > .004 && x % 1 < .996 ? d : 0);
    if (closed()) return head + halt();
    const on = fill || (desk.open(day) && !desk.past(day) ? day : desk.next(day)), shut = D.half.includes(on) ? "1 PM" : "4 PM", soon = !fill && !next.late && next.day < on;
    const {list, gone, old, fund, cash} = wanted(k), room = desk.room(k), mine = room < 1 ? S().budget : room, sums = amounts([...list.map(x => x.w), fund, cash], mine), have = desk.holdings(k), other = NAME[desk.other(k)].toLowerCase();
    const mark = t => t && {copied: "You bought it.", skipped: "You skipped it."}[S().marks[t.id]?.status], did = t => t?.ai?.at && t.ai.price ? `The AI paid ${usd(t.ai.price)}.` : t?.ai?.status === "above the skip price" ? "It was too expensive for the AI." : "";
    const item = (sym, name, right, small, tag, i) => `<li style="--i:${i}"><button class="idea" data-stock="${esc(sym)}"><span><b>${esc(sym)}</b> ${esc(brief(name))}${tag ? ` <i class="tag">${tag}</i>` : ""}</span><span class="num"><b>${right}</b></span>${small ? `<span class="small quiet">${small}</span>` : ""}</button></li>`;
    const kind = x => !old ? "" : x.less ? "Less" : !x.add ? "" : x.had ? "More" : "New", kinds = new Set(list.map(kind));
    const rows = list.map((x, i) => item(x.sym, x.name, sums[i], [mark(x.t), {More: `If you have it already, add ${money(x.add * mine)}.`, Less: `If you have it already, sell ${pct(x.less)} of it.`}[kind(x)], x.t?.skip && `Don't pay more than ${usd(x.t.skip)} a share.`, x.add && did(x.t)].filter(Boolean).join(" "), have[x.sym] && kind(x) !== "Less" ? "You have it" : kind(x), i));
    const rest = (sym, name, i) => rows.push(`<li style="--i:${rows.length}"><div class="idea"><span><b>${sym}</b> ${name}</span><span class="num"><b>${sums[i]}</b></span></div></li>`);
    if (fund > .004) rest("SPY", "S&amp;P 500 fund", list.length);
    if (cash > .004) rest("Cash", "Keep it for later", list.length + 1);
    const whose = room < 1 ? `Your ${money(S().budget)} is all in ${other}, so this is for the same money once more.` : Math.abs(room - S().budget) < .005 ? `The dollars are for your ${money(room)}.` : `The dollars are for the ${usd(room)} of your money that isn't in ${other}.`;
    const only = ["New", "More", "Less"].some(x => kinds.has(x)) ? "you only need the ones with a mark" : !gone.length ? "" : list.length ? "there's no new stock to buy" : "sell all of it, and buy SPY with the money";
    const news = next.late ? "<b>The new list is late.</b> Look here again tomorrow morning." : soon ? `<b>A new list comes ${onDay(next.day)}${next.day === day ? ", by 8 AM in New York" : ""}.</b> Look here again before you buy.` : `<b>The next list comes ${onDay(next.day)}.</b>`;
    const start = k === "short" && !m.list?.wait && !buys.length && !desk.round() && desk.current().length;
    return `${head}<p class="do">${cap(onDay(on))}</p><p>Any time ${on === day && time >= "09:30" ? "until" : "from 9:30 AM to"} ${shut} in New York. ${whose}</p>${next.late || soon ? `<p>${news}</p>` : ""}${only ? `<p>Do you have the last list already? Then ${only}.</p>` : ""}
${m.list?.wait && !list.length ? "<p>The S&amp;P 500 fund is lower than two years ago. After a fall like that the AI's rule has lost badly, so its money waits in the fund.</p>" : ""}<ul class="lines">${rows.join("")}</ul>
${gone.length ? `<h3>What to sell</h3><p>Only if you own ${gone.length > 1 ? "one of them" : "it"}.</p><ul class="lines">${gone.map((x, i) => item(x.sym, x.name, "All of it", [mark(x.t), x.t.why[0] && `${esc(x.t.why[0])}.`].filter(Boolean).join(" "), "", i)).join("")}</ul>` : ""}
${calls().length ? `<h3>Special offers</h3><ul class="lines">${calls().map(t => `<li><button class="idea" data-go="offers"><span>${t}</span></button></li>`).join("")}</ul>` : ""}
<p>Buy each one only once. If you bought one from an older list and it isn't here anymore, sell it.${next.late || soon ? "" : ` ${news}`}</p>${list.some(x => x.w * mine < 1) ? `<p class="small quiet">Some of these are under $1, and most brokers want at least $1 for each buy.${k === "long" ? " Short term needs only 5 stocks." : ""}</p>` : ""}
<details><summary>How do I buy them?</summary><ol class="count"><li>Open your broker's app and search for the letters, for example ${list.length ? esc(list[0].sym) : "SPY"}.</li><li>Choose to buy for dollars, and type the amount that stands here. If a whole share costs more, you get a part of one.</li><li>Do that once for each line.</li><li>Look here again when the next list comes.</li></ol>${start ? `<p>The app can also keep track of what you bought.</p><div class="row"><button class="btn" data-act="begin">Start a round</button></div>` : ""}</details>`;
  }
  /* why an account is ahead or behind at a point: the fewest stocks that explain at least half of it, and none if the stocks it owns now don't */
  function causes(k, p) {
    const g = p.v - p.f, side = Math.sign(g), top = [];
    let rest = Math.abs(g) / 2;
    for (const x of owns(k).map(x => ({...x, d: x.made - x.fund})).filter(x => x.d * side > .005).sort((a, b) => side * (b.d - a.d)).slice(0, 3)) if (rest > 0) { top.push(x); rest -= x.d * side; }
    return Math.abs(g) < .5 || rest > 0 ? [] : top;
  }
  /* why nothing moves: the stock market is closed at night, on weekends and on holidays */
  function shutNow() {
    const {day, time} = desk.eastern(), next = !desk.open(day) || desk.past(day) ? desk.next(day) : time < "09:30" ? day : null;
    return next ? `The stock market is closed until ${next === day ? "9:30 AM in New York" : onDay(next).replace(/^on /, "")}, so nothing moves before then.` : "";
  }
  /* the value of the chosen version, next to the same money in the fund */
  function doing(k, j) {
    const s = standing(k, j), start = usd(began(k), 0), head = "<h2>How the AI is doing</h2>";
    if (!s) return `${head}<p>It starts with ${start} of practice money. The graph starts with the first buys.</p>`;
    const g = s.v - s.f, why = k === "offers" ? [] : causes(k, s), more = [s.n < 252 && `It has run for ${plural(s.n, "trading day")}, and less than a year is mostly luck.`, shutNow()].filter(Boolean).join(" ");
    const c = Math.round(Math.abs(s.lead) * 1e4), size = c < 1 ? "less than a cent" : c < 100 ? plural(c, "cent") : usd(c / 100);              /* of every $100, because $134 of $20,000 sounds like more than it is */
    const total = (name, c, v) => `<div><dt>${KEY(c)}${name}</dt><dd class="${tone(Math.round((v - s.start) * 100))}">${cents(v - s.start)}<small>Total return ${signed(v / s.start - 1)}</small><small>${start} is now ${usd(v)}</small></dd></div>`;
    return `${head}<dl class="totals">${total("The AI", COLOR[k], s.v)}${total("The S&amp;P 500 fund", "fund", s.f)}</dl><div class="chart" data-chart="mine"></div>
<p>It's ${Math.abs(g) < .5 ? "level with" : `<b>${usd(Math.abs(g))} ${g > 0 ? "ahead of" : "behind"}</b>`} the S&amp;P 500 fund since ${nice(s.from, 1)}${why.length ? `, mostly because of ${and(why.map(x => esc(brief(x.name))))}` : ""}.${Math.abs(g) < .5 ? "" : ` For every $100 that's ${size}.`}</p>${more ? `<p>${more}</p>` : ""}`;
  }
  /* every stock that the AI bought: the money it put in, and what that is worth now. All lines together are the value in the graph. A cent or two can be left over from rounding, and that's no money in the fund */
  function valued(k, j) {
    const m = D.modes[k], own = owns(k), all = live(k) ? z(j.lines[k])?.v : m.value;
    return all == null ? "" : `${worths(own, all, m.cash_part > .004)}<p class="small quiet">The AI's practice money, with the prices from ${pricesOf(k)}.</p>`;
  }
  function worths(own, all, cash) {
    const cent = x => Math.round(x * 100) / 100, rest = cent(all - own.reduce((a, x) => a + cent(x.worth), 0));
    return `<h2>What each stock is worth</h2><table><thead><tr><th scope="col">Stock</th><th scope="col">It paid</th><th scope="col">Worth now</th></tr></thead><tbody>${own.map(x => `<tr><th scope="row"><b>${esc(x.sym)}</b> <span class="small">${esc(brief(x.name))}</span></th><td>${usd(x.put)}</td><td><b>${usd(cent(x.worth))}</b><small class="${tone(Math.round(x.made * 100))}">${cents(x.made)}, ${signed(x.made / x.put)}</small>${x.note ? `<small>${x.note}</small>` : ""}</td></tr>`).join("")}
${Math.abs(rest) >= .05 ? `<tr><th scope="row"><b>SPY</b> <span class="small">S&amp;P 500 fund${cash ? " and cash" : ""}</span></th><td></td><td><b>${usd(rest)}</b></td></tr>` : ""}<tr class="sum"><th scope="row"><b>All together</b></th><td></td><td><b>${usd(all)}</b></td></tr></tbody></table>`;
  }
  /* for the email that GitHub can send to the owner (engine/letter.py): what there is to do, in the words of the first page. Each thing has a key, so that it's only sent once. The key changes when the day does, or when a sale is added during the day */
  function letters() {
    const out = [], box = document.createElement("div"), bare = t => { box.innerHTML = t; return box.textContent.replace(/\s+/g, " ").trim(); }, add = (rank, key, [title, text], lines = []) => out.push({rank, key, title: bare(title), text: bare(text), lines: lines.map(bare)});
    if (D.demo) return out;                                             /* never about made-up trades */
    if (D.status.state === "alarm") add(0, `alarm-${(D.status.at || "").slice(0, 10)}`, ["Don't buy anything right now", "The AI stopped itself, because something looked wrong. This changes by itself once it works again."]);
    if (D.status.state === "alarm" || !D.status.data_day || desk.stale()) return out;       /* and nobody should act on old prices */
    for (const k of KINDS) {
      const {fill, buys, sells} = trades(k), name = t => `${esc(t.sym)} (${esc(t.name)})`, count = [buys.length && `buy ${buys.length}`, sells.length && `sell ${sells.length}`].filter(Boolean);
      if (fill) add(2, `${k}-${fill}${sells.map(t => `-${t.sym}`).sort().join("")}`, [`${NAME[k]}: ${and(count)} on ${theDay(fill)}`, `Any time from 9:30 AM to ${D.half.includes(fill) ? "1 PM" : "4 PM"} in New York.${buys.length ? " The app turns the parts into dollars for you." : ""}`],
        [...buys.map(t => `Buy ${name(t)} with ${slice(t)} of your money${t.skip ? `, for at most ${usd(t.skip)} a share` : ""}`), ...sells.map(t => `Sell ${t.part < .9995 ? `${pct(t.part)} of ` : ""}${name(t)}, if you own it`)]);
    }
    /* the steps of an offer that aren't here need nothing from the owner */
    const x = D.offers, RANK = {buy: 0, sell: 0, turn: 0, off: 0, dear: 1, tell: 1, leave: 3, wait: 4}, day = {wait: o => `-${o.buy}`, tell: o => `-${o.last}`};
    for (const [list, stepOf, sayOf] of x ? [[x.swaps, swapStep, swapSay], [x.cash, cashStep, cashSay]] : []) for (const o of list) {
      const step = stepOf(o);
      if (step in RANK) { const [head, text] = sayOf(o, true); add(RANK[step], `${o.id}-${step}${day[step]?.(o) || ""}`, [head, text + (step === "wait" && list === x.cash ? " Ask your broker the 3 questions in the app before that." : "")]); }
    }
    const i = D.ipos, r = i?.soon[0];
    for (const o of (i?.open || []).filter(o => o.days <= i.new)) add(3, `open-${o.sym}`, openSay(o));
    if (r?.stage === "dated") add(3, `opens-${r.name}-${r.date.day}`, [dateSay(r)[0], `${dateSay(r)[1]} ${calmly()}`]);
    return out.sort((a, b) => a.rank - b.rank);
  }
  function plain() {
    const k = shown(), j = journey(), offer = k === "offers", more = offer ? "" : part(special, "The special offers") + part(coming, "Companies that are about to open");
    return `<section class="panel first"><div>${part(offer ? offerBuy : () => toBuy(k), "What to buy")}</div><div>${part(() => offer && !D.offers?.own?.marks.length ? offerSoon() : doing(k, j), "How the AI is doing")}</div><div>${part(() => offer ? offerWorth() : valued(k, j), "What each stock is worth")}</div>
<p class="small quiet">The AI plays with practice money, and this isn't financial advice. Nobody can promise a profit. Only use money that you can afford to lose.</p></section>
<section class="panel">${part(() => compare(j), "All three compared")}</section>
${more ? `<section class="panel"><div class="ways">${more}</div></section>` : ""}${offer ? "" : `<section class="panel">${part(howGood, "How good it is")}</section>`}`;
  }
  /* the three parts for the special offers. All the steps stand further down on the same page */
  /* what a special offer is. The same sentences stand on the first page and where one is chosen */
  const meaning = () => { const [made, all] = D.exams.offers.made; return `Sometimes a company buys back its own shares, and pays a little more than they cost. You buy a few, tell your broker to hand them to the company, and keep the difference. Owners of fewer than 100 shares go first. It can go wrong: ${all - made} of ${all} old offers lost money (past-data test, without a broker's fee).`; };
  function offerBuy() {
    const x = D.offers, head = `<h2>What to buy</h2><p>${meaning()}</p>`, today = desk.eastern().day, money = S().budget, mine = usd(money, money % 1 ? 2 : 0);
    if (closed()) return head + halt();
    if (!x?.day) return `${head}<p class="do">Nothing yet</p><p>The first look is still to come. This fills in after the next morning run.</p>`;
    const all = [...x.swaps.map(o => [swapStep(o), swapSay, o]), ...x.cash.map(o => [cashStep(o), cashSay, o])], now = all.filter(r => ["buy", "dear"].includes(r[0])).map(r => r[2]), next = all.filter(r => r[0] === "wait").map(r => r[2]).sort((a, b) => a.buy < b.buy ? -1 : 1), list = [...now, ...next];
    const own = all.filter(r => ["tell", "turn", "sell", "off"].includes(r[0])).map(([, say, o]) => `<li><p>${say(o)[0]}</p></li>`), gains = list.map(gain).filter(Boolean), most = Math.max(0, ...gains.map(g => g.bring));
    const row = (o, i) => { const g = gain(o), if_ = o.most ? `The company pays ${pays(o)} for each share.${o.price ? ` One costs ${usd(o.price)} now.` : ""} Don't pay more than ${usd(o.most)}.` : `The company swaps them for shares of ${esc(o.partner || "another company")}.${o.worth ? ` For every $100 you'd get about ${usd(100 * o.worth[0], 0)} now.` : ""} Only buy if it's still at least ${usd(100 + 100 * D.offers.least, 0)}.`;
      return `<li style="--i:${i}"><div class="idea"><span><b>${esc(o.sym)}</b> ${brief(o.name).toUpperCase() === o.sym ? "" : esc(brief(o.name))}</span><span class="num"><b>${o.buy === today ? "Today" : nice(o.buy, o.buy.slice(0, 4) !== today.slice(0, 4) && o.buy > plus(today, 200))}</b></span><span class="small quiet">${if_}${!g ? "" : !g.n ? ` One costs more than your ${mine}.` : ` ${g.n < 99 ? `Your ${mine} ${g.n === 1 ? "buys one, and it" : `buys ${g.n}, and they`}` : "99 shares"} should bring about ${g.n < 99 ? g.mine : g.all} more than ${g.n === 1 ? "it costs" : "they cost"}.`}</span></div></li>`; };
    const shut = D.half.includes(today) ? "1 PM" : "4 PM", fee = Object.keys(D.exams.offers.fees).map(Number).find(f => f > 30) || 38;
    return `${head}${now.length ? `<p class="do">Today</p><p>Before the market closes at ${shut} in New York.</p>` : next.length ? `<p class="do">Nothing today</p><p>The next day to buy is <b>${onDay(next[0].buy).replace(/^on /, "")}</b>.</p>` : `<p class="do">Nothing right now</p><p>No offer is open that's worth it. There are only a few a year, and the program looks for new ones every morning. Until then the money can wait in an S&amp;P 500 fund.</p>`}
${list.length ? `<ul class="lines">${list.map(row).join("")}</ul><p>Never buy more than 99 shares of one company.</p><p><b>Ask your broker first what this costs.</b> Some take nothing, others ${usd(fee, 0)} for each offer.${most && most < fee ? ` That's more than your ${mine} should bring, so with such a fee leave it.` : ""}</p>` : ""}
${own.length ? `<h3>Do you own one already?</h3><ul class="lines">${own.join("")}</ul>` : ""}<div class="row" style="margin-top:10px"><button class="btn" data-act="steps">See all the steps</button></div>`;
  }
  const partOf = a => FEW[Math.round(1 / a.part)] || pct(a.part);                      /* how much of it may go into one offer */
  function offerSoon() {
    const a = D.offers?.own;
    return `<h2>How the AI is doing</h2>${a ? `<p class="do">${begins()}</p><p>It gets <b>${usd(a.start, 0)}</b> of practice money and does nothing but special offers. At most ${partOf(a)} of it goes into one offer, and the rest waits in the S&amp;P 500 fund. The graph starts after its first day.</p>` : `<p>There's no practice account for this yet.</p>`}`;
  }
  function offerWorth() {
    const a = D.offers?.own, m = a?.marks.length ? z(a.marks) : null;
    if (!a) return `<h2>What each stock is worth</h2><p>Nothing yet.</p>`;
    if (!m) return `<h2>What each stock is worth</h2><p>It owns nothing yet. On its first day all of the money goes into the S&amp;P 500 fund, and waits there for the first offer.</p>`;
    const own = a.holds.map(h => ({sym: h.sym, name: h.name, put: h.usd, made: h.now - h.usd, worth: h.now, note: h.over ? h.kind === "swap" ? "The new shares are on the way" : "The money is on the way" : ""}));
    return `${worths(own, m[1])}<p class="small quiet">The AI's practice money, with the prices from ${WEEK[weekday(m[0])]}, ${nice(m[0])}, when the market closed. No broker's fee is taken off.</p>`;
  }
  /* all three next to each other and next to everything else: first what really happened with practice money, then the tests on old prices, on the same years for all */
  const grid = (head, rows, cls = "") => `<table${cls ? ` class="${cls}" style="--n:${head.length - 1}"` : ""}><thead><tr>${head.map((h, i) => `<th scope="col">${i ? h : `<span class="vh">${h}</span>`}</th>`).join("")}</tr></thead><tbody>${rows.map(([a, ...b]) => `<tr><th scope="row">${a}</th>${b.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  function compare(j) {
    const now = Object.fromEntries(ALL.map(k => [k, standing(k, j)])), on = ALL.filter(k => now[k]), big = on.filter(k => k !== "offers"), start = Math.min(...on.map(k => j.lines[k][0].x)), late = on.filter(k => j.lines[k][0].x > start), newest = on.map(k => now[k]).sort((a, c) => c.x - a.x)[0], longest = Math.max(0, ...on.map(k => now[k].n));
    const cause = k => { const top = k === "offers" ? [] : causes(k, now[k]); return top.length ? `, mostly because of ${and(top.map(x => `${esc(x.sym)} <span class="num">(${cents(x.d)})</span>`))}` : ""; };
    const race = k => { const g = now[k].v - now[k].f, are = k === "offers" ? "are" : "is"; return Math.abs(g) < .5 ? `${NAME[k]} ${are} level with the S&amp;P 500 fund` : `${NAME[k]} ${are} <b>${usd(Math.abs(g))} ${g > 0 ? "ahead of" : "behind"}</b> the S&amp;P 500 fund${cause(k)}`; };
    const so = ALL.map(k => { const s = now[k], name = `${KEY(COLOR[k])} <b>${NAME[k]}</b><small>${s ? `Since ${nice(s.from, 1)}` : k === "offers" ? begins() || "Not started" : "Not started"}</small>`; return s ? [name, dir(s.v / s.start - 1), dir(s.f / s.start - 1), `<b>${dir(s.lead)}</b>`] : [name, "–", "–", "–"]; });
    return `<h3 class="how">All three compared</h3><p class="do two">So far, with practice money</p>${newest ? `<p class="small quiet">Each one next to the same money in the S&amp;P 500 fund on the same days. These numbers are from ${WEEK[weekday(newest.day)]}, ${nice(newest.day)}, ${newest.end ? "when the market closed" : `${newest.name.split(", ")[1]} in New York`}.</p>` : ""}
${grid(["Which one", "It made", "The fund", "Lead"], so, "race")}${on.length ? `<p class="small quiet" style="margin-top:14px">The graph shows what $100 became in each of them.${late.length ? ` ${and(late.map(k => NAME[k]))} began later, so ${late.length > 1 || late[0] === "offers" ? "their line starts" : "its line starts"} on the line of the fund.` : ""}</p><div class="chart" data-chart="whole"></div>
<p>${on.map(race).join(". ")}.${longest < 252 ? ` The longest of them has run for ${plural(longest, "day")}, and one day can turn that around. Less than a year is mostly luck.` : ""}</p>${big.some(cause) ? `<p class="small quiet">The numbers behind the stocks say how much more or less each one made than the fund did with the same money.</p>` : ""}
<details><summary>More numbers</summary>${details(on, now, j)}</details>` : ""}${tests()}`;
  }
  function details(on, now, j) {
    const held = Object.fromEntries(on.map(k => [k, k === "offers" ? D.offers.own.holds.map(h => ({sym: h.sym, put: h.usd, made: h.now - h.usd})).sort((a, b) => b.made / b.put - a.made / a.put) : owns(k)])), fell = k => drop(j.lines[k].map(p => p.v)), stock = x => x ? `${esc(x.sym)} ${dir(x.made / x.put)}` : "None";
    const won = k => j.lines[k].filter((p, i, a) => p.end && a[i + 1]?.day !== p.day).reduce((x, p) => x + (p.v > p.f), 0), row = (name, f) => [name, ...on.map(f)];
    return grid(["What", ...on.map(k => NAME[k])], [row("Money at the start", k => usd(now[k].start, 0)), row("Money now", k => usd(now[k].v)), row("Total return", k => dir(now[k].v / now[k].start - 1, 2)), row("The S&amp;P 500 fund's total return", k => dir(now[k].f / now[k].start - 1, 2)),
      row("Biggest fall on the way", k => fell(k) < .00005 ? "None" : fell(k) < .0005 ? "Under 0.1%" : `−${pct(fell(k), 1)}`), row("Days that ended ahead of the fund", k => `${won(k)} of ${new Set(j.lines[k].filter(p => p.end).map(p => p.day)).size}`), row("Stocks it owns", k => held[k].length), row("Best one so far", k => stock(held[k][0])), row("Worst one so far", k => stock(held[k].length > 1 ? z(held[k]) : null))], "nums");
  }
  /* engine/lab_three.py. Bold is more than the fund */
  function tests() {
    const x = D.exams.three, h = D.exams.how_good, o = D.exams.offers, y = x.a_year, fee = usd(x.fee, 0), LINES = [["short", "Short term"], ["long", "Long term"], ["offers", "Special offers, no fee"], ["offers_fee", `Special offers, ${fee} fee`], ["fund", "S&amp;P 500 fund"], ["random", "Random stocks"]];
    const more = (v, f, d = 1) => v > f + 1e-9 ? `<b>${pct(v, d)}</b>` : pct(v, d), lead = (k, i) => 100 * (y[k][i] - y.fund[i]), last = z(x.rows), points = v => `${Math.abs(v).toFixed(1)} points`;
    const col = {short: 1, long: 2, offers: 3, offers_fee: 4, fund: 5, random: 6}, late = lead("offers", 2), left = lead("offers_fee", 2);
    return `<p class="do two">In tests on old prices</p><p class="small quiet">Past-data tests, not real results. This is what each one made a year, on the same years for all, from January 2010 to November 2026. Bold is more than the fund. ${D.exams.tried_before.toLocaleString("en-US")} recipes were tried in all, and the best of many tries is partly luck.</p>
${grid(["Which one", "Since 2010", "Last 10 years", "Since 2023"], LINES.map(([k, n]) => [`${n}<small>${k === "fund" ? "" : `Ahead in ${x.ahead[k]} of ${x.of} years. `}Worst year ${signed(x.worst[k][0], 0)}</small>`, ...y[k].map((v, i) => k === "fund" ? pct(v, 1) : more(v, y.fund[i]))]), "nums")}
<p>How often a pick did better than the fund. A coin flip gets about half.</p><dl class="three">${[["Short term", h.short.years, h.short.right], ["Long term", h.long.years, h.long.right], ["Special offers", "2001 to 2026", o.both[1] / o.both[0]]].map(([n, y, v]) => `<div><dt>${n}<br>${y}</dt><dd>${pct(v)}</dd></div>`).join("")}</dl>
<p class="do two">What's behind these numbers</p><ul class="bullets"><li><b>Short term isn't proven.</b> Companies that failed later are partly missing from these prices. In a fairer test that has all of them, it made ${pct(x.fair.short, 1)} a year since 2010 and the fund ${pct(x.fair.fund, 1)}, both without dividends, and it was ahead in only ${x.fair.ahead} of ${x.fair.of} years. That test also buys a little differently. But a lead that goes away with small changes can be luck.</li>
<li><b>Long term ${Math.abs(lead("long", 0)) < 1.5 ? "is about even with the fund" : `is ${points(lead("long", 0))} a year ${lead("long", 0) > 0 ? "ahead" : "behind"}`}.</b> ${lead("long", 0) >= 0 ? `It was ${points(lead("long", 0))} a year ahead since 2010, and ${points(lead("long", 2))} ${lead("long", 2) > 0 ? "ahead" : "behind"} since 2023.` : ""} Luck is a big part of it: the same rules made between ${pct(x.days[0], 1)} and ${pct(x.days[1], 1)} a year since ${x.since}, just by deciding on another day of the week. It picks from about 1,750 companies here, like the real one. Only before ${x.since} it had just the S&amp;P 500, because there are no numbers for the smaller ones. Failed companies are partly missing here too.</li>
<li><b>Special offers did best.</b> They're the only ones that passed tests on cases that nobody had looked at before. In all, ${o.both[1]} of ${o.both[0]} old offers did better than the fund.</li>
<li><b>But they have limits.</b> Their numbers start every year with only ${usd(x.start, 0)}. At most 99 shares fit into an offer, so big money can't do the same, and with very little money a broker's fee of ${fee} eats everything. They also got weaker: since 2023 they were ${points(late)} a year ${late > 0 ? "ahead" : "behind"}, and with ${fee} each time ${Math.abs(left) < .5 ? "about level" : `${points(left)} ${left > 0 ? "ahead" : "behind"}`}. In ${last[0]} they're ${last[3] < last[5] ? "behind" : "ahead"} so far: ${signed(last[3])}, the fund ${signed(last[5])}.</li>
<li><b>Nobody knows which one wins from now on.</b> Only the practice money above can show that, and it needs years.</li></ul>
<details><summary>Every single year</summary>${grid(["Year", "Short term", "Long term", "Special offers", "Fund"], [...x.rows].reverse().map(r => [String(r[0]), ...["short", "long", "offers"].map(k => r[col[k]] > r[5] + 1e-9 ? `<b>${signed(r[col[k]])}</b>` : signed(r[col[k]])), signed(r[5])]), "tight")}<p class="small quiet">Past-data test. The offers are without a broker's fee here. 2020 ends on November 10 and 2026 on November 20, because the old prices end there.</p></details>`;
  }
  /* how often the two big ones were right for real. The tests on old prices stand in the comparison above */
  function howGood() {
    const r = D.report, g = r.guesses, x = D.exams.how_good, TIME = {21: "1 month", 63: "3 months", 252: "a year"}, today = desk.eastern().day;
    const say = !D.modes.long.opened && !D.modes.short.opened ? "Nobody can know yet" : r.days < 252 ? "Too early to tell" : r.chance >= .95 ? "It looks like real skill" : r.chance <= .5 ? "It doesn't look like skill" : "It isn't clear yet";
    const mine = KINDS.map(k => [k, owns(k)]).filter(([, o]) => o.length && o.every(s => Number.isFinite(s.fund))), sold = KINDS.map(k => D.modes[k].sold).reduce((a, b) => ({n: a.n + b.n, won: a.won + b.won}));
    const done = g.checks.filter(c => c.days), next = g.checks.filter(c => !c.days && c.due && c.h <= r.horizon), cell = (a, b) => `<div><dt>${a}</dt><dd>${b}</dd></div>`;
    const due = c => c.due > today ? `on ${nice(c.due, c.due.slice(0, 4) !== today.slice(0, 4))}` : "with the next run";
    return `<h3 class="how">How good is it?</h3><p class="do">${say}</p>
${mine.length || sold.n ? `<p>Stocks that did better than the S&amp;P 500 fund after it bought them. A coin flip gets about half.</p><dl class="three">${mine.map(([k, o]) => cell(`${NAME[k]}, now`, `${o.filter(s => s.made > s.fund).length} of ${o.length}`)).join("")}${sold.n ? cell("Already sold", `${sold.won} of ${sold.n}`) : ""}</dl>` : ""}
${done.length ? `<p>Its ${g.top} best ideas of each day, checked later: how many were ahead of the fund?</p>${grid(["After", "Its ideas", "All stocks", "Days checked"], done.map(c => [`After ${TIME[c.h]}`, `<b>${pct(c.right)}</b>`, pct(c.all), c.days]))}` : ""}
${next.length ? `<p>${done.length ? `The first ones to be checked after ${TIME[next[0].h]} come ${due(next[0])}.` : `It writes down its guesses every morning, since ${nice(g.first)}. They get checked after ${next.map(c => `${TIME[c.h]}, the first ones ${due(c)}`).join(", and after ")}.`}</p>` : ""}
<details><summary>Why short term's lead in tests isn't proven</summary><p class="small quiet">Past-data tests, not real results.</p><p>Companies that failed later are partly missing from old prices. So short term was tested again with all ${x.fair.companies.toLocaleString("en-US")} companies that were in the S&amp;P 500 from ${x.fair.years}. This is what came out per year, without dividends:</p>
<dl class="three fair">${cell("Short term", pct(x.fair.short, 1))}${cell("The fund", pct(x.fair.fund, 1))}</dl>
<p class="small">It was ahead of the fund in ${x.fair.short_ahead} of ${x.fair.of} years. That's a coin flip. Two details are different from the real AI here: it checks its stocks every 3 to 6 months and not every month, and it buys the most valuable companies and not the most traded ones. But a lead that goes away with two small changes can be luck.</p>
<p class="small">Buying just the 5 or 20 companies that grew the most made ${pct(x.fair.five, 1)} and ${pct(x.fair.twenty, 1)}. They were ahead in ${x.fair.five_ahead} and ${x.fair.twenty_ahead} of ${x.fair.of} years, so that isn't proven either.</p></details>
<details><summary>What the numbers of the tests can't tell</summary><p class="small quiet">Companies that failed are missing from old prices, so all of it looks better than it was, the random stocks too. For long term only the half that buys strong stocks in hot industries is counted in how often a pick was right. The other half, the analysts who vote, put stocks in a slightly better order than a coin flip, but their 20 best ideas did no better than the fund. With 40 small stocks instead of 8, where one lucky pick counts less, their half made ${pct(x.long.forty[0], 1)} a year since April 2012, and the fund ${pct(x.long.forty[1], 1)}. They also look at what famous investors own and what members of Congress buy. In a test with S&amp;P 500 companies long term made ${pct(x.long.made, 1)} a year with these two clues and ${pct(x.long.without, 1)} without them. And in Hong Kong, a market that no test had touched, both ended behind the index fund.</p></details>`;
  }
  /* famous companies that aren't on the stock market yet: the one that is closest, and one that has just opened */
  const openSay = o => [`${esc(o.name)} is open now`, `It trades as ${esc(o.sym)} since ${nice(o.opened)}. Its first day ended at ${usd(o.close)}, and now it's at ${usd(o.last)}. ${calmly()}`];
  const dateSay = r => [`${esc(r.name)} opens ${onDay(r.date.day)}`, `${howToBuy} The day can still move.`];
  function coming() {
    const x = D.ipos, r = x?.soon[0], fresh = (x?.open || []).filter(o => o.days <= x.new);
    if (!r && !fresh.length) return "";
    const opened = fresh.map(o => { const [head, text] = openSay(o); return `<p class="do">${head}</p><p>${text}</p>`; }).join("");
    const next = !r ? "" : r.stage === "dated" ? `<p class="do">${dateSay(r)[0]}</p><p>${dateSay(r)[1]}</p><p>${calmly()}</p>`
      : r.stage === "papers" ? `<p class="do">${esc(r.name)} is getting close</p><p>Its public papers came out ${on(r.papers.day)}. ${usual(r.papers.day)} You can't buy it yet.</p>`
      : `<p class="do">You can't buy ${esc(r.name)} yet</p><p>${r.stage === "secret" ? secret(r) : r.asked ? "It hasn't handed in any papers." : NOLOOK}${r.note ? ` ${esc(r.note)}` : ""}</p><p>${then()}</p>`;
    return `<section class="way"><h3>Famous companies coming to the stock market</h3>${opened}${next}<div class="row"><button class="btn" data-go="ipos">See the whole list</button></div></section>`;
  }

  /* ---- special offers: a company swaps its own shares for shares of a daughter company, or buys them back, and whoever owns fewer than 100 goes first ---- */
  /* what an offer should bring in dollars: with 99 shares, and with the shares that the own money buys. A broker's fee comes off that, and it can be more than all of it (engine/lab_fee.py) */
  const gain = o => {
    const each = o.brings?.[0] || 0, p = o.most ? Math.min(o.price, o.most) : o.price, n = Math.floor(S().budget / p), money = x => usd(x, x < 10 ? 2 : 0);
    return each > 0 && {p, n, bring: Math.min(n, 99) * each, all: money(99 * each), mine: n && n < 99 ? money(n * each) : ""};
  };
  const less = (o, mail) => { const g = gain(o); return g ? `, and if its fee is much smaller than what this should bring: about ${g.all} with 99 shares${g.mine && !mail ? `, or ${g.mine} with your ${usd(S().budget, 0)}` : ""}` : ""; };
  const brings = o => {
    const g = gain(o), own = usd(S().budget, 0);
    if (!g) return "";
    const mine = g.mine ? ` Your ${own} ${g.n === 1 ? "buys one, and that brings" : `buys ${g.n}, and they bring`} about ${g.mine}.` : g.n ? "" : ` One costs more than your ${own}.`;
    return `<p class="small">Bought for ${usd(g.p)}, 99 shares would bring about <b>${g.all}</b> more than they cost, if ${o.kind === "swap" ? "the prices stay like this" : `it pays ${usd(o.brings[1])} in the end`}.${mine} Your broker's fee comes off that.</p>`;
  };
  const swapStep = o => { const n = desk.eastern().day, past = desk.past;
    return o.off ? "off" : !o.end ? "unread" : !o.first ? "all" : !o.buy && !past(o.last) ? "late" : n < o.buy ? "wait" : o.buy && !past(o.buy) ? o.worth && o.worth[0] >= 1 + D.offers.least ? "buy" : "leave" : !past(o.last) ? o.worth && o.worth[0] < 1 ? "turn" : "tell" : n < o.sell ? "hold" : !past(o.sell) ? "sell" : "over"; };
  const running = () => (D.offers?.swaps || []).filter(o => !["unread", "all", "late", "over"].includes(swapStep(o)));
  const long = d => new Date(d + "T12:00:00Z").toLocaleDateString("en-US", {month: "long", year: "numeric", timeZone: "UTC"});
  const theDay = d => d ? `${WEEK[weekday(d)]}, ${nice(d)}` : "not known yet";
  function swapSay(o, mail) {
    const step = swapStep(o), a = esc(o.name), b = esc(o.partner || "the other company"), shut = d => D.half.includes(d) ? "1 PM" : "4 PM";
    const gives = `For every $100 of ${a} you'd get ${o.worth ? `about ${usd(100 * o.worth[0], 0)}` : `up to ${usd(100 * (o.dollar || 1), 0)}`} in ${b} shares.`;
    return {wait: [`${a} swaps its shares`, `${gives} Owners of fewer than 100 shares go first. <b>Don't buy yet. The day to buy is ${theDay(o.buy)}.</b> Ask your broker the 3 questions before that.`],
      buy: [`Buy up to 99 shares of ${a} today`, `Shortly before the market closes at ${shut(o.buy)} in New York. One costs about ${usd(o.price)}, and how many you take is your choice. ${gives} Only do it if your broker said yes to the 3 questions${less(o, mail)}.`],
      leave: [`Leave the swap of ${a}`, o.worth ? `It gives only about ${usd(100 * o.worth[0], 0)} for every $100 now, and the rule wants at least ${usd(100 + 100 * D.offers.least, 0)}.` : "A price is missing, so nobody can say what it's worth today."],
      tell: [`Own ${a}? Tell your broker now`, `Say: "I want to take part in the exchange offer of ${a} with all my shares. I own fewer than 100, so please mark them as an odd lot." The last day is ${theDay(o.last)}, but many brokers want to know some days earlier. The day to buy was ${theDay(o.buy)}. If you missed it, leave this one.`],
      turn: [`Don't swap ${a} right now`, `It gives less than it costs: only about ${o.worth && usd(100 * o.worth[0])} in ${b} shares for every $100. If that's still so on the last day, ${theDay(o.last)}, keep your shares out of the swap and sell them. Did you already tell your broker? Until the end you can take them back.`],
      hold: [`Wait for your ${b} shares`, `They come some days after the swap. The day to sell them is ${theDay(o.sell)}.`], sell: [`Sell your ${b} shares today`, `Before the market closes at ${shut(o.sell)} in New York.`],
      off: [`${a} called its swap off`, "If you bought the stock only for that, sell it."], over: [`The swap of ${a} is over`, `The day to sell the ${b} shares was ${theDay(o.sell)}.`],
      all: [`Leave the swap of ${a}`, "Owners of few shares don't go first in it."], late: [`Leave the swap of ${a}`, `It ends ${theDay(o.last)}, and that's too soon to buy now.`],
      unread: [`A paper from ${a} needs a look`, `It came out ${on(o.filed)} and is about a swap, but the program couldn't read the terms. It may be for something else than normal shares.`]}[step];
  }
  /* an offer that pays money. The day to buy, the highest price and the day to look again come from the engine, and they are the ones of the tested rule */
  const cashStep = o => { const n = desk.eastern().day, past = desk.past, ended = o.last && past(o.last);
    return o.off ? "off" : !o.last || !o.most || o.many || o.odd ? ended ? "gone" : "unread" : !o.buy ? ended ? "gone" : "late" : n < o.buy ? "wait" : !past(o.buy) ? o.price && o.price <= o.most ? "buy" : "dear"
      : o.fit === false && !o.got ? ended ? "gone" : "missed" : !ended ? n >= o.look && o.price > o.high ? "turn" : "tell" : n < o.back ? "hold" : "over"; };
  const pays = o => o.kind === "fund" ? `${o.part < 100 ? `${+o.part.toFixed(1)}% of ` : ""}what its holdings are worth, about ${usd(o.low)}` : o.low === o.high ? usd(o.low) : `${usd(o.low)} to ${usd(o.high)}`;
  function cashSay(o, mail) {
    const a = esc(o.name), most = o.most && usd(o.most), cost = o.price && usd(o.price), offer = o.low && pays(o);
    return {wait: [`${a} buys back its own shares`, `It pays ${offer} for each one. Owners of fewer than 100 shares go first. <b>Don't buy yet. The day to buy is ${theDay(o.buy)}, and only if one costs at most ${most} then.</b>${cost ? ` It costs ${cost} now.` : ""}`],
      buy: [`Buy up to 99 shares of ${a} today`, `<b>Pay at most ${most} for each one.</b> A limit order does that for you. It cost ${cost} at the last close, and the company pays ${offer}. How many you take is your choice. Only do it if your broker said yes to the 3 questions${less(o, mail)}.`],
      dear: [`${a} costs too much right now`, `Today is the day to buy it, but only for at most ${most}, because the company pays ${offer}. ${cost ? `It cost ${cost} at the last close.` : "Its price is missing."} Put in a limit order at ${most}, or leave it.`],
      missed: [`Leave the offer of ${a}`, `On the day to buy, ${theDay(o.buy)}, one cost ${usd(o.was || 0)}. The rule wanted at most ${most}.`],
      tell: [`Own ${a}? Tell your broker now`, `Say: "I want to take part in the tender offer of ${a} with all my shares, at whatever price it pays in the end. I own fewer than 100, so please mark them as an odd lot." The last day is ${theDay(o.last)}, but many brokers want to know some days earlier. The day to buy was ${theDay(o.buy)}. If you missed it, leave this one.`],
      turn: [`Own ${a}? Sell it on the market instead`, `One costs ${cost} there, and the offer pays ${o.kind === "fund" ? "about" : "at most"} ${usd(o.high || 0)}. Did you already tell your broker that you want to take part? Then take your shares back first.`],
      hold: [`Wait for the money from ${a}`, `The offer ended ${on(o.last)}.${o.paid ? ` It pays ${usd(o.paid)} for each share.` : ""} The money should be there by ${theDay(o.back)}.`],
      over: [`The offer of ${a} is over`, `${o.paid ? `It paid ${usd(o.paid)} for each share. ` : ""}On the day to buy, ${theDay(o.buy)}, one cost ${o.was ? usd(o.was) : "less than that"}.`],
      off: [`${a} called its offer off`, "If you bought the stock only for that, sell it."], late: [`Leave the offer of ${a}`, `It ends ${theDay(o.last)}, and that's too soon to buy now.`], gone: ["", ""],
      unread: [`The offer of ${a} needs a look`, o.many ? "The paper names more than one price, for different kinds of shares. Look there which one is meant." : o.odd ? `The paper says ${offer}, but the stock costs ${cost}. That can't be right, so perhaps it was split.` : "The program couldn't read what it pays."]}[cashStep(o)];
  }
  const DUE = ["buy", "dear", "tell", "turn", "off"], due = () => (D.offers?.cash || []).filter(o => DUE.includes(cashStep(o)));
  /* on the first page: what to do now, the next day to buy, and what this is */
  function special() {
    const x = D.offers;
    if (!x) return "";
    const rank = step => ({buy: 0, sell: 0, turn: 0, off: 0, tell: 1})[step] ?? 2;       /* what has to be done today comes first */
    const say = [...running().map(o => [rank(swapStep(o)), swapSay(o)]), ...due().map(o => [rank(cashStep(o)), cashSay(o)])].sort((a, b) => a[0] - b[0]).map(x => x[1]), next = x.cash.filter(o => cashStep(o) === "wait").sort((a, b) => a.buy < b.buy ? -1 : 1)[0], [n, won] = D.exams.offers.both;
    const then = next ? `The next day to buy is ${theDay(next.buy)}: ${esc(next.name)}, if one costs at most ${usd(next.most)} then.` : "";
    const own = x.own, m = own?.marks.length ? z(own.marks) : null, mine = !own ? "" : `<p class="small quiet">${m ? `A practice account that does only this has ${usd(m[1])}. The same money in the fund: ${usd(m[2])}.` : `A practice account that does only this starts ${onDay(own.opens)}.`}</p>`;
    const look = `${mine}<div class="row"><button class="btn" data-go="offers">Open special offers</button></div>`;
    if (say.length) return `<section class="way"><h3>Special offers</h3>${say.map(([head, text]) => `<p class="do">${head}</p><p>${text}</p>`).join("")}${then ? `<p class="small quiet">${then}</p>` : ""}${look}</section>`;
    return `<section class="way"><h3>Special offers</h3><p class="do">Nothing to do right now</p>${then ? `<p><b>${then}</b></p>` : ""}<p>Some companies buy back their own shares, or swap them for shares of a daughter company, and pay a little more than they cost. Owners of fewer than 100 shares go first. In past-data tests ${won} of ${n} such offers did better than the S&amp;P 500 fund. But a broker's fee can eat all of that.</p>${x.day ? "" : `<p class="small quiet">The first look is still to come.</p>`}${look}</section>`;
  }
  /* the practice account that does nothing else, so that everybody can see whether the steps still work */
  function offerAccount(graph) {
    const a = D.offers?.own;
    if (!a) return "";
    const n = desk.eastern().day, part = partOf(a), start = usd(a.start, 0), end = a.marks.length ? z(a.marks) : null, over = a.did.filter(d => d.gain != null), ahead = over.filter(d => d.gain > d.fund).length;
    const rule = `It never puts more than ${part} of its money into one offer, and never buys more than ${a.shares} shares. The rest waits in the S&amp;P 500 fund. No broker's fee is taken off.${a.on ? "" : " It doesn't start anything new right now."}`;
    const list = (head, rows) => rows.length ? `<h3>${head}</h3><ul class="lines">${rows.join("")}</ul>` : "", what = (d, text, more = "") => `<li><p><b>${nice(d, d.slice(0, 4) !== n.slice(0, 4))}</b> ${text}</p>${more}</li>`;
    const has = h => `<li><p>${h.over ? `The offer of <b>${esc(h.name)}</b> is over, and ${h.kind === "swap" ? `new shares worth about ${usd(h.now)} are` : `about ${usd(h.now)} is`} on the way.`
      : `<b>${+h.n.toFixed(2)} ${h.n === 1 ? "share" : "shares"} of ${esc(h.name)}</b>, bought ${on(h.since)} for ${usd(h.usd)}. Now worth ${usd(h.now)}. The offer ends ${on(h.end)}.`}</p></li>`;
    const plan = o => o.side === "buy" ? o.price > o.usd ? `It leaves ${esc(o.name)} out, because one share costs more than ${part} of its money.` : `Buy ${esc(o.name)} for up to ${usd(o.usd, 0)}, if ${o.most ? `one costs at most ${usd(o.most)}` : `it gives at least ${usd(100 * o.least, 0)} for every $100`}.`
      : o.above ? `Sell ${esc(o.name)} on the market, but only if one costs more than ${usd(o.above)} the evening before.` : o.under ? `Sell ${esc(o.name)}, but only if the swap gives less than $100 for every $100 by then.` : o.why === "swapped" ? `Sell the new shares from ${esc(o.name)}.` : `Sell ${esc(o.name)}, because the offer was called off.`;
    const made = d => `<p class="small quiet">The money in it made ${dir(d.gain, 1)}, and the same money in the fund ${dir(d.fund, 1)}.</p>`, name = d => esc(d.name), price = d => usd(d.price);
    const did = d => what(d.day, d.what === "bought" ? `Bought ${d.n} ${d.n === 1 ? "share" : "shares"} of ${name(d)} at ${price(d)}.` : d.what === "paid" ? `${name(d)} paid ${price(d)} for each share.${d.sure ? "" : " The papers don't say it clearly, so this is the least that it can be."}`
      : d.what === "sold" ? `Sold ${d.why === "swapped" ? `the new shares from ${name(d)}` : name(d)} at ${price(d)}${{"called off": ", because the offer was called off", "the market pays more": ", because the market paid more than the offer", "gives too little": ", because the swap gave less than it cost"}[d.why] || ""}.`
      : `Left ${name(d)} out${{"too expensive": `. One cost ${price(d)}, and at most ${usd(d.most || 0)} was allowed`, "too cheap": `, because one cost only ${price(d)}`, "not worth it": ". The swap gave too little", "too big": `, because one share costs more than ${part} of its money`}[d.why] || ", because a price was missing"}.`, d.gain == null ? "" : made(d));
    const top = `<section class="panel own"><h2>A practice account that does only this</h2>`;
    if (!end) return `${top}<p>It starts ${onDay(a.opens)} with <b>${start}</b> of practice money, and follows the steps on this page by itself. ${rule}</p>${list("What it ordered", a.orders.map(o => what(o.day, plan(o))))}</section>`;
    const cell = (label, c, v) => `<div><dt>${KEY(c)}${label}</dt><dd class="${tone(Math.round((v - a.start) * 100))}">${cents(v - a.start)}<small>Total return ${signed(v / a.start - 1)}</small><small>${start} is now ${usd(v)}</small></dd></div>`, gap = end[1] - end[2], days = a.marks.length;
    const news = [...a.did].reverse().map(did);
    return `${top}<p>It follows the steps on this page by itself, since ${nice(a.opened, 1)}. ${rule}</p>
${graph ? `<dl class="totals">${cell("This account", COLOR.offers, end[1])}${cell("The same money in the S&amp;P 500 fund", "fund", end[2])}</dl><div class="chart" data-chart="offers"></div>` : ""}
<p>${!graph ? "" : Math.abs(gap) < .5 ? "It's level with the fund." : `It's <b>${usd(Math.abs(gap))} ${gap > 0 ? "ahead of" : "behind"}</b> the fund.`}${over.length ? ` ${plural(over.length, "offer is", "offers are")} over, and ${ahead} of them did better than the fund.` : " No offer is over yet."}${days < 252 ? " Less than a year is mostly luck." : ""}</p>
<div class="pair"><div>${list("What it has now", a.holds.map(has))}${list("What it ordered", a.orders.map(o => what(o.day, plan(o))))}</div><div>${list("What it did", news.slice(0, 6))}${news.length > 6 ? `<details><summary>See the other ${news.length - 6}</summary><ul class="lines">${news.slice(6).join("")}</ul></details>` : ""}</div></div></section>`;
  }
  function offers() {
    const x = D.offers, e = D.exams.swaps, m = D.exams.offers, top = `<h1 tabindex="-1">Special offers</h1>`;
    if (!x) return `${top}<div class="panel" style="margin-top:12px"><p>This fills in after the next morning run.</p></div>`;
    const cell = (a, b) => `<div><dt>${a}</dt><dd>${b}</dd></div>`, near = list => list.reduce((a, b) => Math.abs(b[0] - S().budget) < Math.abs(a[0] - S().budget) ? b : a), fee = m.fees[ui.fee] ? ui.fee : "0", size = near(m.fees[fee] || m.sizes), PART = {.1: "A tenth of your money", .25: "A quarter", .5: "Half", 1: "All of it"}, quarter = size[1].find(r => r[0] === .25), n = desk.eastern().day;
    const small = list => `<p class="small quiet">${list.filter(Boolean).map(t => t + ".").join(" ")}</p>`, old = o => o.worth && o.day !== n && `Worked out with the prices of ${theDay(o.day)}`, moved = o => o.moved && "The last day was moved, and that can happen again. Look here every day";
    const swap = o => { const [head, text] = swapSay(o); return `<li class="ipo"><p class="do">${head}</p><p>${text}</p>${o.last && o.first && o.buy && !o.off ? `<dl class="three">${cell("Buy", nice(o.buy))}${cell("Last day", nice(o.last))}${cell("Sell", nice(o.sell))}</dl>` : ""}${["wait", "buy"].includes(swapStep(o)) ? brings(o) : ""}
${["off", "over", "unread", "all"].includes(swapStep(o)) ? "" : small([moved(o), o.dollar && !o.ratio && `It promises ${usd(100 * o.dollar)} for every $100`, o.limit && !o.ratio && `At most ${+o.limit.toFixed(4)} new shares for each of yours`, o.ratio && `You get ${+o.ratio.toFixed(4)} new shares for each of yours`, old(o)])}${src(o.url, "The paper at the SEC")}${o.book ? " " + src(o.book, "All the terms") : ""}</li>`; };
    const cash = o => { const [head, text] = cashSay(o), step = cashStep(o), c = o.changed; return `<li class="ipo"><p class="do">${head}</p><p>${text}</p>${["wait", "buy", "dear"].includes(step) ? `<dl class="three">${cell("Buy", nice(o.buy))}${cell("Pay at most", usd(o.most))}${cell("Last day", nice(o.last))}</dl>${brings(o)}` : ""}
${["wait", "buy", "dear", "tell", "turn"].includes(step) ? small([moved(o), c && `The company changed its price ${on(c[0])}. Before, it was ${c[1] === c[2] ? usd(c[1]) : `${usd(c[1])} to ${usd(c[2])}`}`, o.kind === "range" && "It picks the final price at the end", o.value_day && `What its holdings are worth changes every day, and this is from ${nice(o.value_day)}`, old(o)]) : ""}${src(o.url, "The paper at the SEC")}</li>`; };
    const wide = Math.max(...e.rows.map(r => r[3])), deep = -Math.min(...e.rows.map(r => r[3]), 0), all = wide + deep, list = x.cash.filter(o => cashStep(o) !== "gone");
    /* swaps that are only announced. A person wrote them down in offers.toml, with the source */
    const soon = (x.soon || []).map(o => `<li class="ipo"><p class="do">${esc(o.name)} plans a swap</p><p>${esc(o.what)}</p><p class="small quiet">${o.late ? `It was expected ${esc(o.when)}, but it hasn't started.` : `Expected ${esc(o.when)}.`} Don't buy anything for it yet. Once it starts, the steps stand here.</p>${src(o.url, `${esc(o.source)}, ${nice(o.day, 1)}`)}</li>`);
    const swaps = `<section class="panel"><h2>Swaps</h2>${x.swaps.length ? `<ul class="lines">${x.swaps.map(swap).join("")}</ul>` : `<p>None is open right now. There is only about one a year.</p>`}${soon.length ? `<h3 class="next">Announced, not started yet</h3><ul class="lines">${soon.join("")}</ul>` : ""}</section>`;
    const taxed = (x.taxed || []).map(esc), without = [x.cheap && `${plural(x.cheap, "more offer")} for a stock under ${usd(x.low)}`, taxed.length && `the ${taxed.length > 1 ? "offers" : "offer"} of ${taxed.join(" and ")}, because the company's home country keeps a part of the money`].filter(Boolean);
    const money = `<section class="panel"><h2>Offers that pay money</h2>${list.length ? `<ul class="lines">${list.map(cash).join("")}</ul>` : `<p>None is open right now.</p>`}${without.length ? `<p class="small quiet">Left out: ${without.join(". And ")}.</p>` : ""}</section>`;
    return `<div class="head">${top}${x.day ? `<span class="quiet small">Looked up ${nice(x.day, 1)}</span>` : ""}</div><p class="small ondesk">Some companies buy back their own shares, or swap them for shares of a daughter company, and pay a little more than they cost. Owners of fewer than 100 shares go first. Every morning the program looks through the SEC's new papers for such offers. ${x.own ? "The two big practice accounts stay out of it, and a small one of its own does nothing else" : "It only shows them, and the AI's practice money stays out of it"}.${!x.day ? " Its first look is still to come." : x.missed ? " The SEC didn't fully answer this time, so a new one can be missing." : ""}</p>
${x.swaps.length ? swaps + money : money + swaps}
${part(() => offerAccount(false), "The practice account")}
<div class="cols"><section class="panel"><h2>How an offer of money works</h2><ol class="count"><li>A company buys back some of its own shares, and pays more than they cost on the market. It names one price, or a range and picks the price at the end.</li><li>Most of the time too many people want that, and each of them sells only a part. But whoever owns fewer than 100 shares, and offers all of them, goes first.</li>
<li>Buy ${x.buy_days} trading days before the last day, at most 99 shares, and never for more than the highest price that stands here. It's ${pct(x.cheaper)} under what the offer should pay. If the company names a range, that's the middle between what the stock costs and the top of the range.</li><li>Tell your broker right away that you want to take part with all of them, as an "odd lot". That's the word for fewer than 100 shares.</li><li>Look here again ${x.look_days - 1} trading days before the end. If the stock costs more than the offer can pay, sell it on the market instead.</li><li>The money comes about ${x.back_days} trading days after the last day.</li></ol></section>
<section class="panel"><h2>How a swap works</h2><ol class="count"><li>A big company wants to part with a daughter company. So it offers its owners a trade: your shares for shares of the daughter, and for every $100 you get about $108.</li>
<li>Here too, whoever owns fewer than 100 shares and swaps all of them goes first.</li><li>Buy ${x.buy_days} trading days before the last day. Whole shares only, at most 99, and only if it still gives at least ${usd(100 + 100 * x.least, 0)} for every $100.</li><li>Tell your broker right away that you want to swap all of them, as an "odd lot".</li><li>If it gives less than $100 for every $100 on the last day, take your shares back and sell them. In the test that never happened.</li><li>Sell the new shares ${x.sell_days} trading days after the last day.</li></ol></section>
<section class="panel"><h2>Ask your broker 3 things first</h2><ol class="count"><li>Can I take part in tender offers and exchange offers of companies?</li><li>Will you mark my shares as an odd lot, so that I go first?</li><li>What does it cost, and until when do I have to tell you?</li></ol><p>Without a clear yes to the first two, don't buy. Not every broker does this.</p><p>The third one matters as much. Some brokers take nothing, others $38 or even $100 for each offer. In the tests, 99 shares in an offer of money brought ${usd(m.dollars.money[0], 0)} more than the fund on average, and in the middle case ${usd(m.dollars.money[1], 0)}.</p></section>
<section class="panel"><h2>What can go wrong</h2><ul class="bullets"><li>For two or three weeks a part of your money is in one single stock. ${esc(e.worst[0])} fell ${pct(-e.worst[2])} during its swap in ${long(e.worst[1])}, when the whole market crashed.</li><li>The company can call the offer off. ${esc(m.worst[0])} did that in ${long(m.worst[1])}, and it ended ${pct(-m.worst[2])} behind the fund.</li><li>It can move the last day or change the price. And a program reads these papers, so check the price and the last day in the paper before you buy.</li><li>Your broker can miss it, or not mark the odd lot. Then you only sell a part.</li><li>Taxes aren't in these numbers, and your broker's fee only where it says so. If you don't pay taxes in the U.S., up to 30% of the money can be held back. Ask your broker which form you need. Canada keeps a part from everybody abroad when one of its companies does this, so the program leaves those offers out.</li></ul></section>
<section class="panel"><h2>What offers of money made in a test</h2><p class="small quiet">Past-data tests, not real results. The rule was written down before each of them ran.</p><dl class="three">${cell("Better than the fund", `${m.money[1]} of ${m.money[0]}`)}${cell("Lead on average", signed(m.money[2]))}${cell("Days until the money", m.days)}</dl>
<p>The first test had ${m.known[0]} offers and failed, because there were too few of them. Then the same rule got ${m.n} offers of companies that it had never seen, and passed: ${m.won} of them did better than the S&amp;P 500 fund, by ${pct(m.lead, 1)} on average. A better guess of the final price added ${m.guess[0]} more and passed too: ${m.guess[1]} were ahead, by ${pct(m.guess[2], 1)}.</p><p>Later it turned out that the program had missed some old offers, because their papers use other words. ${m.missed[0]} of them were worth buying. ${m.missed[1]} did better than the fund, and all ${m.missed[0]} together by ${pct(m.missed[2], 1)} on average.</p><p>But it got weaker. Since 2023 only ${m.recent[0]} were worth buying, and they made about as much as the fund.</p></section>
<section class="panel"><h2>What swaps made in a test</h2><p class="small quiet">Past-data test, not a real result. Its rule was written down before it ran too.</p><dl class="three">${cell("Better than the fund", `${e.won} of ${e.n}`)}${cell("Lead on average", signed(e.lead))}${cell("Days until sold", e.days)}</dl>
<p>It got weaker. Until 2016 all ${e.early[0]} were ahead of the S&amp;P 500 fund, since then ${e.late[1]} of ${e.late[0]}, by ${pct(e.late[2])} on average. The last ten years alone are too few to prove anything.</p>
<details><summary>All ${e.n}, one by one</summary><p class="small quiet">How much better than the fund each one did, from the buy to the sale. Blue is ahead, grey is behind.</p><ol class="bars" style="--zero:${(100 * deep / all).toFixed(1)}%">${[...e.rows].reverse().map(([y, a, b, v]) => `<li><span class="small quiet">${y}</span><span>${esc(a)} <span class="quiet">to ${esc(b)}</span><i class="${v < 0 ? "less" : "more"}" style="width:${(100 * Math.abs(v) / all).toFixed(1)}%"></i></span><b>${signed(v)}</b></li>`).join("")}</ol></details></section>
<section class="panel"><h2>How much money?</h2><p>That's your choice. But ask for your broker's fee first, because it matters a lot. What does it take for each offer?</p><div class="seg" style="margin:12px 0" role="group" aria-label="Your broker's fee for each offer">${["0", ...Object.keys(m.fees)].map(f => `<button data-fee="${f}" aria-pressed="${f === fee}">${+f ? "$" + f : "Nothing"}</button>`).join("")}</div>
<p>With ${usd(size[0], 0)} and never more than 99 shares, both kinds together would have been this far ahead of the fund each year in the past-data tests. A minus means behind it:</p><table><thead><tr><th scope="col">In each offer</th><th scope="col">Since 2001</th><th scope="col">Last 10 years</th><th scope="col">Since 2023</th></tr></thead><tbody>${size[1].map(([p, a, b, c]) => `<tr><th scope="row">${PART[p]}</th><td>${signed(a)}</td><td>${signed(b)}</td><td>${signed(c)}</td></tr>`).join("")}</tbody></table>
${+fee ? size[1].every(r => r[2] <= 0) ? `<p><b>With this fee and so little money it isn't worth it.</b> The fee is bigger than what the offers bring.</p>` : size[1].some(r => r[2] <= 0) ? `<p>A fee weighs less if more money goes into one offer. But then one bad offer takes more away.</p>` : `<p>With this much money the fee took only a part of the lead.</p>`
  : `<p><b>With a fee of $38 the line "Half" would say ${near(m.fees[38])[1].find(r => r[0] === .5).slice(1, 4).map(v => signed(v)).join(", ").replace(/, ([^,]*)$/, " and $1")}.</b></p>`}<p>With a quarter in each offer it was ahead in ${quarter[4]} of ${m.years} years. In between, the money waits in the fund.</p><p class="small quiet">The AI's two big accounts never put more than a tenth into one stock. The more goes into one offer, the more one bad one can take away. ${D.exams.tried_before.toLocaleString("en-US")} rules were tried here in all, so don't count on the same again.</p></section></div>
${x.odd.length ? `<section class="panel"><h2>Not read</h2><p class="small quiet">These papers have an odd shape, and the program couldn't read them.</p><ul class="lines">${x.odd.map(o => `<li>${esc(o.company)}, ${nice(o.day)} ${src(o.url, "The paper")}</li>`).join("")}</ul></section>` : ""}`;
  }

  /* what $100 became in each of the three. One that began later starts on the fund's line, where the fund was on that day */
  function wholeLine(el) {
    const {days, lines} = journey(), on = ALL.filter(k => lines[k].length > 1);
    if (!on.length) return;
    const first = on.reduce((a, b) => lines[b][0].x < lines[a][0].x ? b : a), road = lines[first].map(p => ({...p, y: 100 * p.f / began(first)})), at = x => { let r = road[0]; for (const p of road) if (p.x <= x + 1e-9) r = p; return r.y; };
    way(el, days, 100, [...on.map(k => ({name: k === "offers" ? "Offers" : NAME[k].split(" ")[0], c: COLOR[k], pts: lines[k].map(p => ({...p, y: at(p.x) * p.v / p.f}))})), {name: "S&P 500", c: "fund", pts: road}], "What $100 became");
  }
  /* only the one that is shown on top */
  function mineLine(el, k = shown(), name = "AI") {
    const {days, lines} = journey(), pts = lines[k];
    way(el, days, began(k), [{name, c: COLOR[k], pts: pts.map(p => ({...p, y: p.v}))}, {name: "S&P 500", c: "fund", pts: pts.map(p => ({...p, y: p.f}))}]);
  }
  /* the whole way from the first dollar on. The left and right arrow keys read it point by point */
  function way(el, days, base, set, what = "The practice money") {
    const every = set.flatMap(s => s.pts.map(p => p.y)), from = Math.min(...set.map(s => s.pts[0].x)), to = Math.max(...set.map(s => z(s.pts).x)), W = Math.max(260, el.clientWidth), H = W < 500 ? 250 : 320, R = 74, L = 62, T = 14, B = 30;
    const wide = Math.max(...every, base) - Math.min(...every, base), step = [.1, .2, .5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000].find(s => s >= base / 1000 && wide / s <= 4) || 250000;
    const lo = Math.floor(Math.min(...every, base) / step) * step, rows = Math.max(1, Math.ceil((Math.max(...every, base) - lo) / step - 1e-9)), hi = lo + rows * step;
    const x = v => L + (v - from) / (to - from) * (W - L - R), y = v => T + (hi - v) / (hi - lo) * (H - T - B), path = p => p.map((q, i) => `${i ? "L" : "M"}${x(q.x).toFixed(1)} ${y(q.y).toFixed(1)}`).join("");
    let grid = "", seen = -99, month = "";
    for (let r = 0; r <= rows; r++) { const v = lo + r * step; grid += `<line class="major" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"${Math.abs(v - base) < step / 100 ? ' style="stroke:var(--quiet)"' : ""}/><text x="${L - 7}" y="${y(v) + 4}" text-anchor="end">${usd(v, step < 1 ? 2 : 0)}</text>`; }
    days.forEach((d, i) => { const X = x(i), m = d.slice(0, 7), mark = days.length <= 12 || m !== month && month; month = m; if (!mark || i < from) return;
      grid += `<line class="minor" x1="${X}" x2="${X}" y1="${T}" y2="${H - B}"/>`; if (X - seen > 58 && X < W - R - 30) { grid += `<text x="${X}" y="${H - 9}">${days.length <= 12 ? nice(d) : MONTHS[+m.slice(5) - 1] + (m.endsWith("-01") ? " " + m.slice(0, 4) : "")}</text>`; seen = X; } });
    const ends = set.map(s => ({t: s.name, v: z(s.pts).y, y: y(z(s.pts).y)})).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 17);
    const over = z(ends).y - (H - B); if (over > 0) ends.forEach((e, i) => e.y = Math.min(e.y, H - B - 17 * (ends.length - 1 - i)));
    el.innerHTML = `<p class="read quiet" aria-live="off"></p><svg viewBox="0 0 ${W} ${H}" height="${H}" tabindex="0" role="img" aria-label="${what} from ${nice(days[from], 1)} on, in dollars. ${ends.map(e => `${esc(e.t)} ${usd(e.v)}`).join(", ")}. The left and right arrow keys read one point at a time.">${grid}
<defs><clipPath id="sofar-${el.dataset.chart}"><rect x="0" y="0" width="${W - R + 6}" height="${H}"/></clipPath></defs><g clip-path="url(#sofar-${el.dataset.chart})">${[...set].reverse().map(s => `${s.c === "fund" ? "" : `<path class="halo" d="${path(s.pts)}"/>`}<path class="ln ${s.c}" d="${path(s.pts)}"/>`).join("")}</g>${set.filter(s => s.c !== "fund").map(s => `<circle class="nib ${s.c}" r="5" cx="${x(z(s.pts).x)}" cy="${y(z(s.pts).y)}"/>`).join("")}${ends.map(e => `<text class="end" x="${W - R + 9}" y="${e.y + 5}">${esc(e.t)}</text>`).join("")}<g class="cross" hidden><line y1="${T}" y2="${H - B}" stroke="var(--text)" stroke-width="1"/></g></svg>`;
    if (/\bgo\b/.test(app.className)) move(el.querySelector("clipPath rect"), [{transform: `translateX(${L - W + R - 6}px)`}, {transform: "none"}], {duration: 1300, delay: 160, easing: "cubic-bezier(.35,.1,.3,1)", fill: "backwards"});
    const svg = el.querySelector("svg"), read = el.querySelector(".read"), cross = el.querySelector(".cross"), stops = [...new Set(set.flatMap(s => s.pts.map(p => p.x)))].sort((a, b) => a - b), n = stops.length, by = (s, q) => { let r = null; for (const p of s.pts) if (p.x <= q + 1e-9) r = p; return r; };
    let i = n - 1;
    const show = (k, on = true) => { i = Math.max(0, Math.min(n - 1, k)); const got = set.map(s => [s, by(s, stops[i])]).filter(g => g[1]), when = got.map(g => g[1]).sort((a, b) => b.x - a.x)[0];
      read.innerHTML = on ? `<span>${when.name}</span>${got.map(([s, p]) => `<span>${esc(s.name)} <b style="color:var(--text)">${usd(p.y)}</b></span>`).join("")}` : `<span>Slide along the graph to read any moment.${hi - lo < base * .05 ? " It's zoomed in, so small gaps look big." : ""}</span>`;
      cross.toggleAttribute("hidden", !on); cross.firstChild.setAttribute("x1", x(stops[i])); cross.firstChild.setAttribute("x2", x(stops[i])); };
    show(n - 1, false);
    svg.addEventListener("pointermove", e => { const q = svg.getBoundingClientRect(), at = (e.clientX - q.left) * W / q.width; show(stops.reduce((a, p, k) => Math.abs(x(p) - at) < Math.abs(x(stops[a]) - at) ? k : a, 0)); });
    svg.addEventListener("pointerleave", () => show(n - 1, false));
    svg.addEventListener("keydown", e => { const go = {ArrowLeft: -1, ArrowRight: 1, PageUp: -21, PageDown: 21}[e.key]; if (go) { e.preventDefault(); show(i + go); read.setAttribute("aria-live", "polite"); } });
    svg.addEventListener("blur", () => show(n - 1, false));
  }

  /* ---- messages that can sit on top of any screen ---- */
  const newer = `<div class="note"><p>A newer page is ready.</p><div class="row"><button class="btn main" data-act="reload">Load it</button></div></div>`;
  function notices() {
    const out = [], st = D.status, old = desk.age(), last = st.data_day;
    if (ui.newer && ui.tab !== "tickets") out.push(newer);                     /* on the first page it stands at the very top */
    if (st.state === "alarm") out.push(`<div class="note bad"><h2>The AI stopped itself</h2><p>${esc(st.text)}</p><p class="small quiet">No new tickets until this is fixed. To see more, run <b>status</b> with the button on GitHub, or type <b>carbon status</b> on a computer.</p></div>`);
    if (D.paused) out.push(`<div class="note"><h2>StockPrediction is paused</h2><p>It isn't loading prices or making decisions. To start it again, run <b>resume</b> with the button on GitHub, or type <b>carbon resume</b> on a computer.</p></div>`);
    if (D.loading) out.push(progress());
    if (desk.stale()) out.push(`<div class="note bad"><h2>No new tickets right now</h2><p>Prices are ${plural(old, "trading day")} old. The morning run hasn't loaded any since ${WEEK[weekday(last)]}, ${nice(last)}.</p><p class="small quiet">Old prices make bad tickets, so buys are hidden until it catches up. Sell tickets stay.</p></div>`);
    else if (st.state === "waiting") out.push(`<div class="note"><p>Prices for ${nice(st.wanted)} aren't out yet, so this uses ${nice(last)}. It will try again on its next run.</p></div>`);
    if (shown() !== "offers") for (const b of D.modes[S().mode].brakes) out.push(`<div class="note bad"><h2>A brake is on</h2><p>${esc(b.text)}</p></div>`);
    const down = D.health.filter(h => h.status === "down");
    if (down.length && ui.tab !== "report") out.push(`<div class="note"><p>${esc(down.map(h => h.name).join(" and "))} didn't answer on the last run. The AI works without ${down.length > 1 ? "them" : "it"} and trusts its scores less.</p><div class="row"><button class="btn link" data-go="report">See every source</button></div></div>`);
    if (!box.ok) out.push(`<div class="note bad"><p>This browser isn't letting the app save. Anything you mark will be lost when you close it. Turn off private browsing, then open it again.</p></div>`);
    const marks = Object.values(S().marks).some(m => m.status === "copied"), today = desk.eastern().day;
    if (marks && !D.demo && (S().backup || S().first) && plus(S().backup || S().first, 30) <= today && (S().hush.backup || "") < plus(today, -6))
      out.push(`<div class="note"><p>${S().backup ? "Your last backup is more than a month old." : "You haven't saved a backup yet."} Your marks live only in this browser.</p><div class="row"><button class="btn" data-act="backup">Save a backup</button><button class="btn link" data-hush="backup">Not now</button></div></div>`);
    if (online && iphone && !navigator.standalone && !S().hush.ios) out.push(`<div class="note"><p>On iPhone, Safari can erase what you marked after 7 days without a visit. Tap Share, then "Add to Home Screen", and open it from there.</p><div class="row"><button class="btn link" data-hush="ios">I did it</button></div></div>`);
    return out.join("");
  }
  const progress = () => `<div class="note"><h2>Loading price history</h2><p>${D.loading.done} of ${D.loading.total} days. The free plan allows 5 a minute, so the first load takes up to 2 hours. If it stops, it picks up where it left off.</p><div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="${D.loading.total}" aria-valuenow="${D.loading.done}" aria-label="Days loaded"><i style="width:${100 * D.loading.done / D.loading.total}%"></i></div></div>`;
  function noData() {
    return `<div style="max-width:620px"><h1 tabindex="-1">No prices yet</h1><div class="panel" style="margin-top:16px">${D.loading ? progress() : ""}<p>StockPrediction needs stock prices before it can make its first ticket.${D.status.text ? ` ${esc(D.status.text)}` : ""}</p>
<ol style="padding-left:20px;margin:12px 0"><li>Get the free keys. <b>carbon setup</b> tells you where to click.</li><li>Put them in the file called <b>.env</b>.</li><li>Run <b>carbon run</b>. The first time takes up to 2 hours.</li></ol>
<p class="quiet small">To look around first, run <b>carbon demo</b>. It makes a year of made-up trades and says so on every screen.</p></div></div>`;
  }

  /* ---- choosing a mode ---- */
  const TIMES = ["1 month", "3 months", "6 months", "1 year", "3 years", "5 years", "10 years"];
  const times = () => `<div class="seg" style="margin:12px 0" role="group" aria-label="How long you would hold">${TIMES.map(x => `<button data-odds="${x}" aria-pressed="${x === ui.odds}">${x}</button>`).join("")}</div>`;
  function odds(m, extra = "") {
    const t = ui.odds, o = D.odds[m][t], b = S().budget, drop = D.exams.worst_drop, flip = o.beats_fund >= 45 && o.beats_fund <= 55;
    const to = x => usd(b * (1 + x / 100));
    return `<div class="panel card"><h2>${NAME[m]}</h2><p class="small quiet">${m === "short" ? "5 stocks, a fifth of the money in each" : "Up to 18 stocks, half of them picked by the analysts"}</p>
<dl><div><dt>Chance of beating the S&amp;P 500 fund over ${t}</dt><dd>${o.beats_fund}%${flip ? " <small>About a coin flip</small>" : ""}</dd></div>
<div><dt>Chance of losing money</dt><dd>${o.loses_money}% <small>The fund: ${o.fund_loses_money}%</small></dd></div>
<div><dt>Average result for ${usd(b, b % 1 ? 2 : 0)}</dt><dd>${to(o.average)} <small>The fund: ${to(o.fund_average)}</small></dd></div>
<div><dt>1 time in 20, it did worse than this</dt><dd>${to(o.bad_case)} <small>The fund: ${to(o.fund_bad_case)}</small></dd></div>
<div><dt>Biggest drop along the way, 2001 to 2026</dt><dd>−${drop[m]}% <small>The fund: −${drop.fund}%</small></dd></div></dl>${extra}</div>`;
  }
  const oddsNote = `<p class="small quiet" style="margin-top:14px;max-width:80ch">Past-data test, February 2001 to November 2026. Real results can be lower or negative. Companies that dropped out of the index are missing from the old prices, which makes both modes look better than they were. In a fairer test that had them in it, short term made ${pct(D.exams.how_good.fair.short, 1)} a year and the fund ${pct(D.exams.how_good.fair.fund, 1)}, so these odds are too rosy. Long term only had S&amp;P 500 companies to pick from here. The real one picks from about 1,750, and since 2021 that made less.</p>`;
  function choose() {
    const [n, won] = D.exams.offers.both;
    return `<h1 tabindex="-1">Which one do you want to follow?</h1><p style="margin:12px 0 14px;max-width:62ch">All three run all the time with practice money. You can switch whenever you like, and switching never sells anything.</p><p class="small ondesk" style="margin:0">How long would you hold?</p><div class="desk">${times()}</div>
<div class="cards">${KINDS.map(m => odds(m, `<button class="btn" data-pick="${m}">Follow ${NAME[m].toLowerCase()}</button>`)).join("")}</div>
<section class="panel"><h2>Special offers</h2><p>${meaning()}</p><p style="margin-top:8px">It takes a few weeks each time, and there are days when you have to do something. In past-data tests ${won} of ${n} such offers did better than the S&amp;P 500 fund. But it only works with a broker who takes little or nothing for them.</p><button class="btn" data-pick="offers" style="margin-top:12px">Follow special offers</button></section>
<div class="ondesk" style="max-width:none">${oddsNote}<p class="small quiet" style="margin-top:10px;max-width:80ch">This is a learning project, not financial advice. The AI trades practice money only. Copy a trade only with money that you can afford to lose.</p></div>`;
  }

  /* ---- tickets ---- */
  function sure(n) { return `<div class="sure"><i aria-hidden="true">${Array.from({length: 10}, (_, k) => `<b class="${k < n ? "on" : ""}" style="--k:${k}"></b>`).join("")}</i><span>${n} out of 10</span></div>`; }
  const share = p => p >= .9995 ? "all" : pct(p);
  function maker(t) {
    if (t.reason === "alone" || t.reason === "round") return NAME[t.mode].toLowerCase();
    const w = t.who.map(x => WHO[x]);
    return `${w.join(" and ")}${t.mode !== S().mode ? `, ${NAME[t.mode].toLowerCase()}` : ""}`;
  }
  function practice(m) {
    const x = D.modes[m], n = D.limits.practice_days;
    if (x.days >= n) return "";
    return `<p class="practice">Practice period, day ${Math.max(1, x.days)} of ${n}. The AI hasn't been graded yet.</p>`;
  }
  function ticket(t, i) {
    const buy = t.side === "buy", b = S().budget, normal = D.normal["63"], r = t.odds && t.odds.map(x => hundred(x));
    if (r) r[1] = 100 - r[0] - r[2];
    const nn = normal.map(x => hundred(x)); nn[1] = 100 - nn[0] - nn[2];
    const start = t.account || D.limits.start, asking = ui.ask === t.id, broke = buy && t.mine < .01;
    const side = buy ? "Buy" : `Sell ${share(t.part) === "all" ? "all your" : share(t.part) + " of your"}`, head = `${side} ${esc(t.sym)}`;
    const cell = (n, v) => `<div><dt>${n}</dt><dd>${v}</dd></div>`, by = t.fill && (buy || !desk.past(t.fill)) ? desk.deadline(t.fill) : "";
    const say = buy ? broke ? "Your budget is all in use, so there's nothing to buy with." : t.short_of ? "Smaller than usual, because that's all you have left." : "" : by ? "" : "It stays here until you mark it.";
    return `<li class="stack" style="--i:${Math.min(i, 5)}" data-stack="${esc(t.id)}"><article class="ticket paper" aria-label="${head}">
<div class="t1"><b>${side} <strong>${esc(t.sym)}</strong></b><p class="amount">${usd(t.mine)} <small>${buy ? `of your ${usd(b, b % 1 ? 2 : 0)}` : "at the last price"}</small></p><p class="who">${esc(t.name)}. From ${esc(maker(t))}</p></div>
<dl class="cells">${by ? cell("Copy by", by[0].toUpperCase() + by.slice(1)) : ""}${buy ? (t.skip ? cell("Skip it above", usd(t.skip)) : "") + (t.starter ? cell("Its size", "A fifth of your money") : cell("The AI put in", `${usd(t.usd, 0)} <span class="more">of its ${usd(start, 0)}</span>`)) : cell("How much", t.part >= .9995 ? "Everything you hold in it" : `${pct(t.part)} of it. Keep the rest`)}</dl>
<dl class="fields">${buy && t.sure != null ? `<div><dt>How sure</dt><dd>${sure(t.sure)}</dd></div>` : ""}
<div><dt>Why</dt><dd>${esc(t.why.join(". "))}.${buy && t.who[0] === "rider" && t.who.length === 1 ? " Every one of the Rider's 10 stocks gets an equal slot." : ""}</dd></div>${t.worry.length ? `<div><dt>Worry</dt><dd>${esc(t.worry.join(". "))}.</dd></div>` : ""}
${r ? `<div><dt>3 months</dt><dd>Buy ${r[0]}&ensp;Hold ${r[1]}&ensp;Sell ${r[2]} <span class="quiet">(normal is ${nn[0]}, ${nn[1]}, ${nn[2]})</span></dd></div>` : ""}</dl>
${t.ai?.at ? `<p class="said">The AI ${buy ? "bought" : "sold"} it at ${oclock(t.ai.at)} on ${nice(t.ai.at)}, for ${usd(t.ai.price)} a share.</p>` : ""}${say ? `<p class="said">${say}</p>` : ""}${practice(t.mode)}
<div class="perf">${asking ? `<form class="ask" data-form="price" data-id="${esc(t.id)}"><label for="price">What price did you get?</label><div class="row"><input class="price" id="price" name="price" type="number" inputmode="decimal" min="0.01" step="any" required value="${t.ref ? t.ref.toFixed(2) : ""}"><button class="btn main yes">${buy ? "Save my copy" : "Save my sale"}</button><button type="button" class="btn link" data-act="cancel">Cancel</button></div></form>`
      : `${broke ? "" : `<button class="btn yes" data-copy="${esc(t.id)}">${buy ? "I copied it" : "I sold it"}</button>`}<button class="btn no" data-skip="${esc(t.id)}">Skip</button><button class="btn link" data-facts="${esc(t.id)}">See the facts</button>`}</div></article></li>`;
  }
  function sheet(k) {
    const copied = k.status === "copied", slide = ui.slide === k.id ? "slide" : "", n = copied ? k.usd / k.price : 0, word = copied ? (k.side === "buy" ? "Copied" : "Sold") : "Skipped";
    return `<li class="stack marked" data-stack="${esc(k.id)}"><article class="ticket paper"><div class="t1"><b>${k.side === "buy" ? "Buy" : "Sell"} <strong>${esc(k.sym)}</strong></b><span class="stamp ${slide}">${word}</span><p class="who">${esc(k.name)}</p></div></article>
<div class="sheet paper ${copied ? "" : "skip"} ${slide}">${copied ? `<p class="small">Your copy</p><p class="pen">${usd(k.usd)}</p><p class="pen2">${n.toFixed(4)} shares<br>at ${usd(k.price)}, ${nice(k.day)}</p>` : `<p>You skipped this one.</p>`}<button class="btn link" data-undo="${esc(k.id)}">Undo</button></div></li>`;
  }
  function slip(x) {
    const {t, k, status} = x, ai = t.ai, side = t.side === "buy" ? "Buy" : "Sell";
    const word = {copied: t.side === "sell" ? "Sold" : "Copied", skipped: "Skipped", expired: "Expired", none: "Nothing to do", idle: "On hold"}[status];
    const did = !ai ? "" : ai.status === "filled" ? `The AI ${t.side === "buy" ? "bought" : "sold"} at ${usd(ai.price)}${ai.at ? `, ${oclock(ai.at)}` : ""}` : ai.at ? `The AI ${t.side === "buy" ? "bought" : "sold"} at ${usd(ai.price)}, ${oclock(ai.at)}` : ai.status === "open" ? "The AI's order is still open" : ai.status === "above the skip price" ? `The AI skipped it too: ${usd(ai.price)} was above the skip price` : `The AI's order: ${esc(ai.status)}`;
    const mine = k?.status === "copied" ? `You: ${usd(k.usd)} at ${usd(k.price)}. ` : "";
    return `<li class="${status}"><div><b>${side} ${esc(t.sym)}</b><small>${mine}${did}</small></div><div class="how">${k ? `<button class="link" data-undo="${esc(k.id)}" aria-label="Undo ${side} ${esc(t.sym)}">Undo</button> ` : ""}${word}</div></li>`;
  }
  const slips = x => `<ul class="slips">${x.map((s, i) => (i && x[i - 1].at === s.at ? "" : `<li class="day"><h3>${nice(s.at, s.at.slice(0, 4) !== desk.eastern().day.slice(0, 4))}</h3></li>`) + slip(s)).join("")}</ul>`;
  function tickets() {
    const m = S().mode, open = desk.openTickets(), fresh = [...ui.fresh].map(id => S().marks[id]).filter(k => k && (k.mode === m || k.side === "sell")), r = desk.round();
    const sells = open.filter(t => t.side === "sell"), buys = open.filter(t => t.side === "buy"), old = desk.pastTickets(m).filter(x => !ui.fresh.has(x.t.id));
    const wait = m === "short" && !r;
    let empty = "";
    if (!open.length && !wait && !desk.stale() && D.status.state !== "alarm" && !fresh.length) {
      const waiting = D.modes[m].list?.wait;
      empty = `<div class="panel"><h2>No trades this week</h2><p>${waiting && m === "short" ? "The S&amp;P 500 fund is lower than it was 24 months ago. After a fall like that, riding winners has lost badly, so the AI's money waits in the fund." : m === "short" ? "Short term only changes its list on the first Saturday of the month, so there's nothing new to copy." : "Nothing looked strong enough, so the AI's money stays in the S&amp;P 500 fund."}</p></div>`;
    }
    return `<div class="head"><h1 tabindex="-1">Tickets</h1><span class="quiet small">Prices through ${WEEK[weekday(D.status.data_day)]}, ${nice(D.status.data_day)}</span></div>
${m === "short" ? roundCard(r) : ""}
${sells.length ? `<section aria-label="To sell"><ul>${sells.map(ticket).join("")}</ul></section>` : ""}${fresh.length ? `<ul>${fresh.map(sheet).join("")}</ul>` : ""}
${buys.length ? `<section aria-label="To buy"><ul>${buys.map((t, i) => ticket(t, sells.length + i)).join("")}</ul></section>` : ""}${buys.some(t => t.sure != null) ? `<p class="foot">"How sure" sets the size of a trade. It isn't a chance of being right.</p>` : ""}${empty}
${budgetCard()}
${old.length ? `<section><h2>Past tickets</h2>${old.some(x => x.status === "none") ? `<p class="small ondesk" style="margin:-2px 0 10px">"Nothing to do" means a sale of something you never copied.</p>` : ""}${slips(old.slice(0, ui.more))}${old.length > ui.more ? `<button class="btn" style="margin-top:14px" data-act="more">Show more</button>` : ""}</section>` : ""}`;
  }
  function budgetCard() {
    const a = desk.inUse("long"), b = desk.inUse("short"), left = Math.max(0, S().budget - a - b);
    return `<section class="panel"><h2>${usd(left)} of your ${usd(S().budget, S().budget % 1 ? 2 : 0)} isn't in picks</h2><p class="small quiet">It can stay in cash or in an S&amp;P 500 fund. ${a && b ? `${usd(a)} is in long term and ${usd(b)} in short term.` : ""} Your score counts it as ${S().park === "fund" ? "sitting in the fund" : "cash"}. You can change that in Settings.</p></section>`;
  }
  function roundCard(r) {
    if (!r) {
      const now = desk.current();
      if (D.modes.short.list?.wait) return `<section class="panel"><h2>Short term is waiting</h2><p>The S&amp;P 500 fund is lower than it was 24 months ago. After a fall like that, riding winners has lost badly, so the AI's money waits in the fund. You can start a round when it holds stocks again.</p></section>`;
      return `<section class="panel" id="round"><h2>Start a round</h2><p>You get buy tickets for the AI's ${now.length} current stocks${now.length ? `: ${now.map(x => esc(x.sym)).join(", ")}` : ""}. When the round ends, you get tickets to sell them.</p>
<p style="margin-top:12px;font-weight:600">How long?</p><div class="row" style="margin-top:8px">${D.limits.rounds.map(n => `<button class="btn" data-round="${n}">${plural(n, "month")}</button>`).join("")}<button class="btn" data-round="0">No end date</button></div>
<details><summary>See the odds first</summary>${times()}${odds("short")}${oddsNote}</details></section>`;
    }
    const x = desk.roundResult(r), over = x.done && (x.copied || desk.winding(r)), row = (n, v, extra = "") => `<tr><th scope="row">${n}</th><td>${dir(v)}</td><td>${extra}</td></tr>`;
    const table = `<table style="margin-top:8px"><thead><tr><th scope="col">Who</th><th scope="col">Change</th><th scope="col"><span class="vh">Money</span></th></tr></thead><tbody>${row("You", x.me, `${x.dollars < 0 ? "−" : "+"}${usd(Math.abs(x.dollars))}`)}${row("The AI", x.ai)}${row("S&amp;P 500 fund", x.fund)}</tbody></table>`;
    if (over) return `<section class="panel"><h2>Your round is over</h2><p>${nice(r.start, 1)} to ${nice(r.end && r.end < desk.eastern().day ? r.end : desk.eastern().day, 1)}. ${x.copied ? `You copied ${plural(x.copied, "stock")}.` : "You didn't copy any stocks."}</p>${table}<p class="small quiet" style="margin:8px 0">One round is mostly luck, good or bad.</p><button class="btn main" data-act="closeround">Finish this round</button></section>`;
    return `<section class="panel"><h2>${r.months ? `${r.months}-month round` : "Round with no end date"}</h2><p class="small quiet">Started ${nice(r.start, 1)}.${r.end ? ` Ends ${nice(r.end, 1)}.` : ""} ${desk.winding(r) ? "It only sells now." : r.end ? "On the last Saturday before that, you get tickets to sell everything you copied in it." : ""}</p>${x.copied ? `<details><summary>How it's going</summary>${table}</details>` : ""}${desk.winding(r) ? "" : `<button class="btn link" data-act="stopround">End it now</button>`}</section>`;
  }

  /* ---- scoreboard ---- */
  function board() { return `<div class="head"><h1 tabindex="-1">Scoreboard</h1></div>${shown() !== "offers" ? boardBody(false) : offerAccount(true) || `<div class="panel"><p>There's no practice account for special offers yet.</p></div>`}`; }
  function boardData() {
    const m = D.modes[S().mode], me = desk.myLine(S().mode), mine = me && ui.since !== "ai" && me.days.length > 1;
    let days = m.days_line, ai = m.ai, fund = m.fund, line = null;
    const h = D.hours[S().mode], d = h[h.length - 1], p = d?.pts[d.pts.length - 1];             /* the newest hour, until the official close of that day is in */
    const rough = m.opened && d && d.day > days[days.length - 1] ? {day: d.day, ai: p.v / D.limits.start * 100, fund: p.b / D.limits.start * 100, open: !p.end || p.miss > 0 || d.rough} : null;
    if (mine) {
      const k = days.findIndex(d => d >= me.days[0]), a = ai[Math.max(0, k - 1)], f = fund[Math.max(0, k - 1)];
      days = days.slice(k); ai = ai.slice(k).map(x => x / a * 100); fund = fund.slice(k).map(x => x / f * 100);
      if (rough) { rough.ai *= 100 / a; rough.fund *= 100 / f; }
      const by = new Map(me.days.map((d, i) => [d, me.line[i]])); line = days.map(d => by.get(d) ?? null);
    }
    else { days = ["start", ...days]; ai = [100, ...ai]; fund = [100, ...fund]; line = null; }      /* the point where everyone began, so the first day already draws a line */
    return {days, ai, fund, rough, me: line, mine, has: !!me && me.days.length > 1};
  }
  const z = x => x[x.length - 1];
  const drop = x => { let top = -1e9, d = 0; for (const v of x) if (v != null) { top = Math.max(top, v); d = Math.max(d, 1 - v / top); } return d; };
  const point = d => d === "start" ? "Start" : nice(d, 1);
  function earned(m) {
    const from = D.limits.start, now = from * z(m.ai) / 100, fund = from * z(m.fund) / 100, up = Math.round(now) - from;
    return `<p class="earned"><span>${up < 0 ? "Lost so far" : "Earned so far"}</span><b class="${tone(up)}">${up > 0 ? "+" : up < 0 ? "−" : ""}${usd(Math.abs(up), 0)}</b></p><p>The AI's ${usd(from, 0)} of practice money is now <b>${usd(now, 0)}</b>. In the S&amp;P 500 fund it would be ${usd(fund, 0)}.</p>`;
  }
  const oclock = at => { const [h, m] = at.slice(11).split(":").map(Number); return `${h % 12 || 12}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`; };
  const KEY = c => `<svg width="26" height="8" aria-hidden="true"><path class="ln ${c}" d="M1 4H25"/></svg>`;
  const cents = v => `${v > .004 ? "+" : v < -.004 ? "−" : ""}${usd(Math.abs(v))}`;
  /* the day of the hourly graph that is open now, and its neighbours */
  function hourDay() {
    const h = D.hours[S().mode], i = h.findIndex(d => d.day === ui.hour.day), k = i < 0 ? h.length - 1 : i;
    return {h, d: h[k], back: h[k - 1], on: h[k + 1]};
  }
  /* how it managed the money, hour by hour: a graph with every sale and buy on it, and the same in words */
  function hourly() {
    const {h, d, back, on} = hourDay(), x = D.today?.modes[S().mode], live = D.today?.day === d?.day;
    if (!d) return "";
    const all = ui.hour.all && h.length > 1, z1 = d.pts[d.pts.length - 1], now = d.day === desk.eastern().day, base = D.limits.start;
    const last = h[h.length - 1].pts[h[h.length - 1].pts.length - 1], read = all ? [last.v - base, last.b - base] : [z1.c, z1.f];
    const lines = (list, right) => `<ul class="lines">${list.map(r => `<li><button class="idea" data-stock="${esc(r.sym)}"><span><b>${esc(r.sym)}</b> ${esc(r.name)}</span><span class="num">${right(r)}</span></button></li>`).join("")}</ul>`;
    const fold = (list, right) => `${lines(list.slice(0, 5), right)}${list.length > 5 ? `<details><summary>See the other ${list.length - 5}</summary>${lines(list.slice(5), right)}</details>` : ""}`;
    const one = t => `${t.why === "emergency" ? "Emergency sale: " : ""}${t.side === "sell" ? "Sold" : "Bought"} <b>${esc(t.sym)}</b> at ${usd(t.price)}${t.gain == null ? "" : `, ${pct(Math.abs(t.gain), 1)} ${t.gain < 0 ? "below" : "above"} what it paid`}`;
    const did = p => { const s = p.did.filter(t => t.side === "sell").length, b = p.did.length - s;
      return !p.did.length ? `<p class="small quiet">${p.end ? "The market closed." : "No trades."}</p>` : p.did.length < 4 ? p.did.map(t => `<p class="small">${one(t)}</p>`).join("")
        : `<details><summary>${s ? `Sold ${s}${b ? " and bought " + b : ""}` : `Bought ${b}`} stocks</summary>${p.did.map(t => `<p class="small">${one(t)}</p>`).join("")}</details>`; };
    const off = d.real ? Math.abs(z1.v - d.real[0]) : null;
    const sure = d.rough ? `This day was only a rough guess, because its buys got the day's average price, and that comes out at night.${d.real ? ` The real result: the AI ${cents(d.real[0] - z1.v + z1.c)}, the fund ${cents(d.real[1] - z1.b + z1.f)}.` : " From the next day on, every hour is exact."}`
      : `${z1.miss ? `${z1.miss === 1 ? "One stock" : `${z1.miss} stocks`} had no price at ${oclock(z1.at)}, so ${z1.miss === 1 ? "its" : "their"} last known price counts.` : `Every sale and buy counts at the price of its own minute, and every stock at its price at that hour.`}${off == null || !z1.end ? "" : off < 1 ? ` The official closing prices gave the same value${off < .02 ? " to the cent" : `, ${usd(off)} apart`}.` : ` The official closing prices came out ${usd(off)} apart from the last point.`}`;
    const wait = r => r.over ? `<span class="small quiet">${r.over === "waits" ? "no price today, waits" : r.over === "above the skip price" ? "too expensive all day" : r.over === "not filled" ? "no price today" : esc(r.over)}</span>` : `${r.price == null ? "" : usd(r.price)} <span class="small quiet">${r.high ? "above its limit" : r.side === "sell" ? "to sell" : "to buy"}</span>`;
    const stock = r => r.missing ? `<span class="small quiet">No price</span>` : `<span class="${tone(r.usd)}">${cents(r.usd)}</span>${r.move == null ? "" : ` <span class="small quiet">${dir(r.move)}</span>`}${r.held ? "" : `<br><span class="small quiet">sold</span>`}`;
    return `<section class="panel hourly"><h2>Hour by hour</h2>${h.length > 1 ? `<div class="seg" role="group" aria-label="What the graph shows"><button data-hall="0" aria-pressed="${!all}">One day</button><button data-hall="1" aria-pressed="${all}">Every hour so far</button></div>` : ""}
${all ? "" : `<div class="days"><button class="btn link" data-hday="${back?.day || ""}" ${back ? "" : "disabled"} aria-label="The day before">‹</button><h3 aria-live="polite">${now ? "Today, " : ""}${WEEK[weekday(d.day)]}, ${nice(d.day)}</h3><button class="btn link" data-hday="${on?.day || ""}" ${on ? "" : "disabled"} aria-label="The next day">›</button></div>`}
<dl class="reads"><div><dt>${KEY("ai")}The AI</dt><dd class="${tone(read[0])}">${cents(read[0])}</dd></div><div><dt>${KEY("fund")}Same money in the fund</dt><dd>${cents(read[1])}</dd></div></dl><div class="chart" data-chart="hours"></div>
${all ? `<p class="small quiet">One point for every hour that the AI looked, since it started with ${usd(base, 0)}.</p>` : `<p class="small quiet">${sure}</p>
<h3>What it did</h3><ol class="hours">${[...d.pts].reverse().map(p => `<li><div><b>${p.end ? "The close" : oclock(p.at)}</b><span>AI <b class="${tone(p.c)}">${cents(p.c)}</b></span><span>Fund ${cents(p.f)}</span></div>${did(p)}</li>`).join("")}</ol>
${live && x.waiting.length ? `<h3>Still to trade</h3>${fold(x.waiting, wait)}` : ""}${live && x.stocks?.length ? `<h3>What each stock did today</h3>${fold(x.stocks, stock)}` : ""}`}</section>`;
  }
  /* before the first closing prices: what is ordered, and when the pen starts */
  function waiting(m, side) {
    const all = m.tickets.filter(t => t.side === "buy"), fill = all.map(t => t.fill).sort()[0], buys = all.filter(t => t.fill === fill).sort((a, b) => b.usd - a.usd);
    const rest = 1 - buys.reduce((a, t) => a + t.usd, 0) / D.limits.start;
    const lines = x => `<ul class="lines">${x.map(t => `<li><button class="idea" data-stock="${esc(t.sym)}"><span><b>${esc(t.sym)}</b> ${esc(t.name)}</span><span class="num">${usd(t.usd, 0)}</span></button></li>`).join("")}</ul>`;
    const rough = D.hours[S().mode].length, strip = rough ? "" : `<div class="chart" data-chart="board"></div>`, title = side ? "<h2>Scoreboard</h2>" : `<h2>${NAME[S().mode]}</h2>`;
    if (!fill) return `<section class="panel">${title}<p>The practice account opens with its first trades. The score starts then, at 100 for everyone.</p>${strip}</section>`;
    return `<section class="panel">${title}<p>The AI starts with <b>${usd(D.limits.start, 0)}</b> of practice money. Its first orders buy on ${nice(fill, 1)}.${D.work ? ` To choose them it scored ${D.work.scored.toLocaleString("en-US")} stocks and read ${D.work.stories.toLocaleString("en-US")} news stories.` : ""}</p><p style="margin-top:8px"><b>The score starts on the morning of ${nice(plus(fill, 1))},</b> with the official closing prices.${rough ? "" : " While the market is open, a graph shows every hour how it's going."}</p>${strip}</section>
<section class="panel"><h2>What it ordered</h2>${lines(buys.slice(0, 6))}${buys.length > 6 ? `<details><summary>See the other ${buys.length - 6}</summary>${lines(buys.slice(6))}</details>` : ""}${rest > .01 ? `<p class="small quiet" style="margin-top:8px">The other ${usd(D.limits.start * rest, 0)} goes into the S&amp;P 500 fund.</p>` : ""}</section>`;
  }
  const gap = x => Math.abs(x) < .05 ? "The AI and the fund are level." : `The AI is <b>${Math.abs(x).toFixed(1)} points ${x > 0 ? "ahead of" : "behind"}</b> the fund.`;
  function boardBody(side) {
    const m = D.modes[S().mode], k = S().mode;
    const byHour = part(hourly, "The hourly graph");
    if (!m.opened) return byHour + waiting(m, side);
    const b = boardData();
        const halves = Object.entries(m.halves).map(([h, x]) => [h === "rider" ? "The Rider's half" : h === "analysts" ? "The analysts' half" : null, x]).filter(x => x[0]);
    const parts = [...halves, ["A typical random picker", m.random], ["S&amp;P 500 fund", m.fund]], far = Math.max(10, ...parts.map(x => Math.abs(z(x[1]) - 100)));
    const pick = ([n, v], i) => { const g = z(v) - 100; return `<div class="half" style="--i:${i * 3}"><span>${n}</span><b>${z(v).toFixed(1)}</b><span class="small quiet">fell ${(drop(v) * 100).toFixed(0)}% at worst</span><span class="track" aria-hidden="true"><i class="${g < 0 ? "neg" : ""}" style="${g < 0 ? "right" : "left"}:50%;width:${Math.abs(g) / far * 50}%"></i></span></div>`; };
    return `${byHour}<section class="panel">${side ? "<h2>Scoreboard</h2>" : `<h2>${NAME[k]}</h2>`}<p class="small quiet">Practice results since ${nice(b.mine ? b.days[0] : m.days_line[0], 1)}. Everyone starts at 100.${m.days < 252 ? " Less than a year of results is mostly luck." : ""}</p>
${earned(m)}<dl class="reads">${[["The AI", b.ai, "ai"], ...(b.me ? [["You", b.me, "me"]] : []), ["S&amp;P 500 fund", b.fund, "fund"]].map(([n, v, c]) => `<div><dt>${KEY(c)}${n}</dt><dd>${z(v) == null ? "–" : z(v).toFixed(1)}<small>fell ${(drop(v) * 100).toFixed(0)}% at worst</small></dd></div>`).join("")}</dl><p>${gap(z(b.ai) - z(b.fund))}</p>
${b.has ? `<div class="seg" style="margin:10px 0" role="group" aria-label="Start of the chart"><button data-since="auto" aria-pressed="${ui.since !== "ai"}">Since my first copy</button><button data-since="ai" aria-pressed="${ui.since === "ai"}">Since the AI started</button></div>` : ""}
<div class="chart" data-chart="board"></div>
<details><summary>See the numbers behind the chart</summary><div class="scroll" tabindex="0" role="region" aria-label="Scores by date"><table><thead><tr><th scope="col">Date</th><th scope="col">AI</th>${b.me ? "<th scope=col>You</th>" : ""}<th scope="col">Fund</th></tr></thead><tbody>${b.days.map((d, i) => (b.days.length - 1 - i) % 5 ? "" : `<tr><th scope="row">${point(d)}</th><td>${b.ai[i].toFixed(1)}</td>${b.me ? `<td>${b.me[i] == null ? "" : b.me[i].toFixed(1)}</td>` : ""}<td>${b.fund[i].toFixed(1)}</td></tr>`).reverse().join("")}</tbody></table></div></details></section>
<div class="${side ? "" : "cols"}"><section class="panel"><h2>Which part is working</h2><p class="small quiet">Since the AI started. The middle line is 100, where everyone began.</p>${parts.map(pick).join("")}
<p class="small quiet" style="margin-top:8px">Random pickers make the same trades on the same days with random stocks. The AI is ahead of ${pct(m.beats)} of them.</p></section>
${holdings(m, k)}</div>`;
  }
  function holdings(m, k) {
    const mine = Object.values(desk.holdings(k)).sort((a, b) => b.worth - a.worth);
    return `${mine.length ? `<section class="panel"><h2>What you hold</h2><table><thead><tr><th scope="col">Stock</th><th scope="col">Worth</th><th scope="col">Change</th></tr></thead><tbody>${mine.map(p => `<tr><th scope="row"><b>${esc(p.sym)}</b> <span class="quiet small">${esc(p.name)}</span></th><td>${usd(p.worth)}</td><td>${dir(p.worth / p.cost - 1)}</td></tr>`).join("")}</tbody></table></section>` : ""}
<section class="panel"><h2>What the AI holds</h2><p class="small quiet">Practice account: ${usd(m.value, 0)}. ${pct(m.fund_part)} is in the S&amp;P 500 fund${m.cash_part > .004 ? ` and ${pct(m.cash_part)} in cash` : ""}.</p>
${m.holdings.length ? `${held(m.holdings.slice(0, 6))}${m.holdings.length > 6 ? `<details><summary>See the other ${m.holdings.length - 6}</summary>${held(m.holdings.slice(6))}</details>` : ""}` : `<p style="margin-top:8px">No stocks right now. All of it is in the fund${m.cash_part > .004 ? " and cash" : ""}.</p>`}</section>`;
  }
  const held = x => `<ul class="lines">${x.map(h => `<li><button class="idea" data-stock="${esc(h.sym)}"><span><b>${esc(h.sym)}</b> ${esc(h.name)}</span><span class="num">${pct(h.w, 1)}</span><span class="small quiet">${cap(WHO[h.half])}, since ${nice(h.since, 1)}</span><span class="num small">${dir(h.gain)}</span></button>${h.why.length ? `<p class="small">${esc(h.why.join(". "))}.</p>` : ""}</li>`).join("")}</ul>`;

  /* ---- ideas ---- */
  const rows = () => D.ideas?.rows || [];
  function ideaRow(r, i) {
    const o = r.o[1].map(x => hundred(x));
    return `<li><button class="idea" data-stock="${esc(r.s)}" style="--i:${Math.min(i ?? 0, 24)}"><span class="rank">${i ?? ""}</span><span><b>${esc(r.s)}</b> ${esc(r.n)}</span><span class="num odds3"><i>${o[0]}</i><i>${100 - o[0] - o[1]}</i><i>${o[1]}</i></span><span class="small quiet">${esc(r.k)}${r.q && !r.q.ok ? ". Blocked by the skeptic" : ""}</span><span class="num small quiet">score ${r.z.toFixed(2).replace("-", "−")}</span><span class="ink" style="width:calc((100% - 78px) * ${Math.max(0, Math.min(1, r.z / 3)).toFixed(3)})" aria-hidden="true"></span></button></li>`;
  }
  function found() {
    const q = ui.query.trim().toLowerCase(), all = rows();
    if (!q) return `<h2>Top 30 today</h2><ul class="lines">${all.slice(0, 30).map((r, i) => ideaRow(r, i + 1)).join("")}</ul>`;
    const hit = all.map((r, i) => [r, i]).filter(([r]) => r.s.toLowerCase().startsWith(q) || r.n.toLowerCase().includes(q)).slice(0, 30);
    return hit.length ? `<h2>${hit.length === 30 ? "First 30 matches" : plural(hit.length, "match", "matches")}</h2><ul class="lines">${hit.map(([r, i]) => ideaRow(r, i + 1)).join("")}</ul>` : `<p>No match for "${esc(ui.query)}". It only scores US stocks above $5.50 that trade at least $20 million a day.</p>`;
  }
  function ideas() {
    if (!rows().length) return `<h1 tabindex="-1">Ideas</h1><div class="panel" style="margin-top:12px"><p>The list appears after the first run.</p></div>`;
    const n = D.normal["63"].map(x => hundred(x)), pins = S().pins.map(s => rows().find(r => r.s === s)).filter(Boolean);
    return `<div class="head"><h1 tabindex="-1">Ideas</h1><span class="quiet small">${rows().length.toLocaleString()} stocks scored on ${nice(D.ideas.day)}</span></div>
<p class="small ondesk">The three numbers are the chances to beat the S&amp;P 500, stay close to it, or trail it over 3 months. Normal is ${n[0]} / ${100 - n[0] - n[2]} / ${n[2]}. An honest ratio only leans a few points. A high place on this list is not a trade: only tickets are. The ink line under each name is its score.</p>
<form role="search" style="margin:0 0 16px" data-form="none"><label for="q" class="vh">Find a stock</label><input id="q" type="search" placeholder="Find a stock by name or ticker" value="${esc(ui.query)}" autocomplete="off"></form>
${pins.length ? `<section class="panel ledger"><h2>Your pins</h2><ul class="lines">${pins.map(r => ideaRow(r)).join("")}</ul></section>` : ""}<section class="panel ledger" id="found">${found()}</section>`;
  }
  function openStock(sym, t) {
    const r = rows().find(x => x.s === sym), i = rows().indexOf(r), votes = D.report.votes, names = D.ideas?.analysts || [], held = ["long", "short"].flatMap(k => D.modes[k].holdings.filter(h => h.sym === sym));
    const label = {"21": "1 month", "63": "3 months", "252": "1 year"}, facts = r?.f?.length ? r.f : t?.facts || [];
    const bar = v => v == null ? `<span class="small quiet">No data</span>` : `<span class="track"><i class="${v < 0 ? "neg" : ""}" style="${v < 0 ? `right:50%;width:${-v / 3 * 50}%` : `left:50%;width:${v / 3 * 50}%`}"></i></span>`;
    const pin = S().pins.includes(sym), d = document.getElementById("dlg");
    d.innerHTML = `<div class="dlg"><div class="bar"><div style="margin-right:auto"><h2 id="dt">${esc(sym)}</h2><p>${esc(r?.n || t?.name || "")}</p></div><button class="btn" data-act="close">Close</button></div>
${r ? `<p class="small quiet">${esc(r.k || "No sector on file")}. Last price ${usd(r.p)} on ${nice(D.ideas.day)}. Number ${i + 1} of ${rows().length}.</p>${held.length ? `<p class="small">The AI holds it: ${held.map(h => `${WHO[h.half]}, ${pct(h.w, 1)} of the account`).join("; ")}.</p>` : ""}
<h3>Buy, hold or sell</h3><table><thead><tr><th scope="col">Over</th><th scope="col">Buy</th><th scope="col">Hold</th><th scope="col">Sell</th><th scope="col">Normal</th></tr></thead><tbody>${D.ideas.horizons.map((h, k) => { const [a, c] = r.o[k].map(x => hundred(x)), n = D.normal[h].map(x => hundred(x)); return `<tr><th scope="row">${label[h] || h + " days"}</th><td>${a}</td><td>${100 - a - c}</td><td>${c}</td><td>${n[0]}, ${100 - n[0] - n[2]}, ${n[2]}</td></tr>`; }).join("")}</tbody></table>
<p class="small quiet">Out of 100. "Buy" means that it beats the S&amp;P 500 by more than half its usual swing.</p>
${r.u != null ? `<h3>How sure</h3>${sure(r.u)}<p class="small quiet">Sets the size of the trade. It isn't a chance of being right.</p>` : ""}
<h3>How each analyst voted</h3><div class="vote small quiet" aria-hidden="true"><span>Analyst</span><span>Against, for</span><span class="num">Score</span><span class="num">Votes</span></div>${names.map((a, k) => `<div class="vote"><span>${esc(D.names[a])}</span>${bar(r.a[k])}<span class="num">${r.a[k] == null ? "" : signedNum(r.a[k])}</span><span class="num quiet">${Math.round(votes[a] || 0)}</span></div>`).join("")}
<p class="small quiet">Scores run from −3 to +3. ${pct(r.d)} of the votes had data.</p>
${r.y.length ? `<h3>For</h3>${list(r.y)}` : ""}${r.c.length ? `<h3>Against</h3>${list(r.c)}` : ""}
<h3>The skeptic</h3>${r.q ? r.q.t.length ? `<ul class="bullets">${r.q.t.map(([k, x]) => `<li>${esc(x)}. <b>${k === "block" ? "Blocks a buy" : "Halves the size"}</b></li>`).join("")}</ul>` : "<p>No objections.</p>" : `<p class="quiet">Not checked. It only looks at the best ideas and at stocks the AI holds.</p>`}` : `<p>It isn't scored today. ${held.length ? "The AI still holds it." : "It may have dropped below the size or price limits."}</p>`}
${t ? `<h3>This ticket</h3><p>Decided ${when(t.at)} Eastern, using prices through ${nice(t.day, 1)}. ${t.ref ? `Last price then: ${usd(t.ref)}.` : ""}</p>` : ""}
<h3>When each fact was public</h3>${facts.length || r ? `<table><tbody>${r ? `<tr><th scope="row">Closing price of ${nice(D.ideas.day)}</th><td>${nice(D.ideas.day, 1)}</td></tr>` : ""}${facts.map(([x, d]) => `<tr><th scope="row">${esc(x)}</th><td>${when(d)}</td></tr>`).join("")}</tbody></table>` : `<p class="quiet">Nothing on file.</p>`}
<div class="row" style="margin-top:18px"><button class="btn" data-pin="${esc(sym)}">${pin ? "Unpin it" : "Pin it"}</button><span class="small quiet">Pin stocks that you already own to keep an eye on them.</span></div></div>`;
    d.setAttribute("aria-labelledby", "dt");
    popup(true);
    d.scrollTop = 0;
  }
  const signedNum = x => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(1);

  /* ---- booms ---- */
  const STAGE = {Building: "Real work is growing and the crowd isn't there yet", Early: "Research is growing, business isn't yet", Crowded: "Already popular, or insiders and new shares are cashing in", Fading: "The excitement is dropping and so are the prices", Quiet: "Nothing unusual"};
  /* ---- famous companies on their way to the stock market ---- */
  const src = (url, text) => /^https:\/\//.test(url || "") ? `<a class="src" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${text}</a>` : `<span class="src">${text}</span>`;
  const told = d => d.length === 7 ? `${MONTHS[+d.slice(5) - 1]} ${d.slice(0, 4)}` : nice(d, 1), on = d => `${d.length === 7 ? "in" : "on"} ${told(d)}`;
  const howToBuy = "You can buy it once it trades, often some hours after the market opens. The price in the news is the one that big investors paid the night before, and you can't get that one.";
  const secret = r => `${r.by ? `${esc(r.by)} reported` : "It said"} ${on(r.secret)} that it handed in secret papers.`;
  /* from the public papers to the first day: how long it took the ones that opened */
  function took() {
    const n = D.ipos.open.map(o => o.wait).filter(x => x > 0), a = Math.min(...n), b = Math.max(...n);
    return n.length > 1 ? {a, b, text: `The last ${n.length} opened ${a === b ? a : `${a} to ${b}`} days after`} : null;
  }
  const usual = (day, t = took()) => !t ? "" : plus(day, t.b) < desk.eastern().day ? `${t.text} theirs, so this one takes longer.` : `${t.text} theirs, so that would be ${t.a === t.b ? `around ${nice(plus(day, t.a))}` : `between ${nice(plus(day, t.a))} and ${nice(plus(day, t.b))}`}.`;
  const then = (t = took()) => `When it hands in public papers, this page says so.${t ? ` ${t.text} that.` : ""}`;
  /* did waiting help others? A past-data test, engine/lab_new.py. The page only says what passed the rule there */
  const waited = () => D.exams.new_stocks?.waits["3"].both, calmly = (x = waited()) => x ? `Don't rush: ${x.cheaper} of the ${x.n} big ones that opened since January 2025 were a better buy 3 months later (past-data test).` : "";
  const worth = v => v >= 1e9 ? `$${(v / 1e9).toFixed(1).replace(".0", "")} billion` : `$${Math.round(v / 1e6)} million`;
  const NOLOOK = "Its papers couldn't be looked up yet.";
  const WAY = ["Secret papers", "Public papers", "Date set", "Open"], STEP = {none: 0, secret: 1, papers: 2, dated: 3};
  function company(r) {
    const n = STEP[r.stage], d = r.date, h = r.headline, range = p => p.split(/\s*-\s*/).map(x => /^[\d.,]+$/.test(x) ? "$" + x : esc(x)).join(" to ");
    const say = r.stage === "dated" ? `<b>It opens ${onDay(d.day)}</b>${d.sym ? ` as ${esc(d.sym)}` : ""}${d.exchange ? ` on ${esc(d.exchange)}` : ""}${d.price ? `, for about ${range(d.price)} a share` : ""}. The day can still move.`
      : r.stage === "papers" ? `Its public papers came out ${on(r.papers.day)}${r.newer ? `, and the newest ones ${on(r.newer.day)}` : ""}. ${usual(r.papers.day)}`
      : r.gone ? `It took its papers back ${on(r.gone)}.` : r.secret ? secret(r) : r.note ? "" : r.asked ? "No papers, and no date." : NOLOOK;
    const read = [r.papers && src((r.newer || r.papers).url, "Read its papers at the SEC"), r.url && src(r.url, `${esc(r.source)}, ${told(r.day || r.secret)}`), h && h.url !== r.url && src(h.url, `Newest headline: ${esc(h.title)} (${esc(h.site)}, ${nice(h.day, 1)})`)].filter(Boolean);
    return `<li class="ipo"><h3>${esc(r.name)} <span class="quiet">${esc(r.what)}</span></h3>${n ? `<ol class="steps" aria-label="Step ${n} of 4: ${WAY[n - 1].toLowerCase()}">${WAY.map((w, i) => `<li${i < n ? ' class="on"' : ""}>${w}</li>`).join("")}</ol>` : ""}${say ? `<p>${say}</p>` : ""}${r.note ? `<p>${esc(r.note)}</p>` : ""}${read.join("")}</li>`;
  }
  function pause() {
    const x = D.exams.new_stocks, w = x?.waits, cell = (k, n) => `<div><dt>${n} later</dt><dd>${w[k].both.cheaper} of ${w[k].both.n}</dd><dd class="small">cheaper, the middle one by ${pct(1 - w[k].both.middle)}</dd></div>`;
    return !x ? "" : `<p class="do">Waiting 3 months was better most of the time</p><dl class="three">${cell("1", "1 month")}${cell("3", "3 months")}${cell("6", "6 months")}</dl>
<p class="small quiet">Past-data test, ${x.tried} ways to wait: every company that opened since ${nice(x.since, 1)} with at least $100 million traded on its first day. The price is compared with the end of that day, while the money waited in the S&amp;P 500 fund. Of ordinary big stocks, ${hundred(w["3"].others.cheaper)} of 100 were cheaper after 3 months, the middle one by ${pct(1 - w["3"].others.middle)}. Two years are a short time, and a few ran away at once, so the next one can be different.</p>`;
  }
  function ipos() {
    const x = D.ipos, top = `<h1 tabindex="-1">On their way</h1>`;
    if (!x || !x.soon.length && !x.open.length) return `${top}<div class="panel" style="margin-top:12px"><p>This fills in after the next morning run.</p></div>`;
    const near = x.soon.filter(r => r.stage !== "none"), far = x.soon.filter(r => r.stage === "none"), no = x.missed || [];
    const lost = [no.includes("sec") && "the SEC", no.includes("hackernews") && "the headlines"].filter(Boolean), pick = x.open[0];
    return `<div class="head">${top}${x.day ? `<span class="quiet small">Looked up ${nice(x.day, 1)}</span>` : ""}</div><p class="small ondesk">Famous companies that aren't on the stock market yet, so nobody can simply buy them. The first day on it is called an IPO. The AI looks for new papers, dates and headlines every morning.${!x.day ? " Its first look is still to come." : lost.length ? ` ${cap(and(lost))} didn't fully answer this time, so something new can be missing.` : ""}</p>
${near.length ? `<section class="panel"><h2>Getting ready</h2><p class="small quiet">Most companies go through these 4 steps. The papers tell how a company earns its money and what could go wrong. At first only the SEC sees them, the office that watches over the stock market.</p><ul class="lines">${near.map(company).join("")}</ul></section>` : ""}
<section class="panel"><h2>Dates that are set</h2>${x.dates && x.dates_day !== x.day ? `<p class="small quiet">The calendar didn't answer since ${nice(x.dates_day, 1)}, so this can be old.</p>` : ""}${!x.dates ? `<p class="quiet">The calendar of openings didn't answer, so this part is missing.</p>` : x.dates.length ? `<ul class="lines">${x.dates.map(d => `<li><b>${esc(d.name)}</b>${d.sym ? ` (${esc(d.sym)})` : ""}, ${WEEK[weekday(d.day)]}, ${nice(d.day)}${d.usd ? `<br><span class="small quiet">It wants to raise ${worth(d.usd)}.</span>` : ""}</li>`).join("")}</ul>` : `<p>No big opening has a date in the next ${x.ahead} days.</p>`}</section>
<section class="panel"><h2>When one of them opens</h2>${pause()}<ul class="bullets"><li>${howToBuy}</li><li>The AI itself waits longer. It only picks stocks with a year of prices${pick ? `, so it could buy ${esc(pick.name)} from ${nice(pick.pick_from, 1)} on` : ""}.</li></ul></section>
${far.length ? `<section class="panel"><h2>No papers yet</h2><ul class="lines">${far.map(company).join("")}</ul></section>` : ""}
${x.open.length ? `<section class="panel"><h2>Opened not long ago</h2><ul class="lines">${x.open.map(o => `<li class="ipo"><h3>${esc(o.name)} <span class="quiet">${esc(o.sym)}, since ${nice(o.opened)}</span></h3><dl class="three"><div><dt>Big investors paid</dt><dd>${o.offer ? usd(o.offer) : "Not known"}</dd></div><div><dt>First day's end</dt><dd>${usd(o.close)}</dd></div><div><dt>Now</dt><dd>${usd(o.last)}</dd></div></dl>
<p class="small quiet">${o.first ? `The first trade was at ${usd(o.first)}. ` : ""}Since the end of its first day it ${o.last >= o.close ? "rose" : "fell"} ${pct(Math.abs(o.last / o.close - 1))}. Its cheapest day ended at ${usd(o.low)}, on ${nice(o.low_day)}.</p>${o.offer ? src(o.offer_from.url, `What big investors paid: ${esc(o.offer_from.source)}`) : ""}</li>`).join("")}</ul></section>` : ""}`;
  }

  function booms() {
    const b = D.booms;
    if (!b.month) return `<h1 tabindex="-1">Booms</h1><div class="panel" style="margin-top:12px"><p>Themes are measured on the first Saturday of the month. This fills in after the first one.</p></div>`;
    const groups = Object.keys(STAGE).map(s => [s, b.themes.filter(t => t.stage === s)]).filter(g => g[1].length);
    return `<div class="head"><h1 tabindex="-1">Booms</h1><span class="quiet small">Measured ${nice(b.month, 1)}</span></div><p class="small ondesk">In past data since 1963, industries that had doubled in a year beat the market over the next year only 45% of the time. So a boom alone is no reason to buy.</p>
<section class="panel"><h2>Where each theme stands</h2>${hill(b.themes)}</section>
<section class="panel stages">${groups.map(([s, x]) => `<h2>${s}</h2><p class="small quiet">${STAGE[s]}</p><ul class="lines">${x.map(t => `<li><details><summary>${esc(t.name)}</summary><h3>Evidence</h3>${t.evidence.length ? list(t.evidence) : `<p class="quiet">No source answered for this theme yet.</p>`}
<h3 style="margin-top:12px">Its companies</h3><ul class="bullets">${t.companies.map(([q, n, p]) => `<li><b>${esc(q)}</b>${n === q ? "" : " " + esc(n)}, about ${pct(p)} of its business</li>`).join("")}</ul>${t.past.length > 1 ? `<p class="small quiet" style="margin-top:10px">Before: ${runs(t.past)}</p>` : ""}</details></li>`).join("")}</ul>`).join("")}</section>
<section class="panel"><h2>Suggested new themes</h2>${b.suggested.length ? `<p class="small quiet">Phrases that spread through new company filings. To follow one, add it to themes.toml.</p><ul class="bullets">${b.suggested.map(x => `<li><b>${esc(x.phrase)}</b>: ${x.companies} companies now, ${x.before} a year ago</li>`).join("")}</ul>` : `<p class="quiet">None this month.</p>`}</section>`;
  }
  /* a boom starts quiet, builds, gets crowded and fades: one dot for each theme */
  function hill(themes) {
    const W = Math.min(720, Math.max(300, (innerWidth >= 1000 ? 720 : innerWidth - (innerWidth >= 720 ? 92 : 68)))), H = 190, at = ["Quiet", "Early", "Building", "Crowded", "Fading"], y = [138, 124, 78, 34, 88], x = i => W * (.1 + .2 * i);
    const path = `M0 142C${x(0)} 142 ${x(0) + 10} 140 ${x(1)} ${y[1]}S${x(2) - 14} 104 ${x(2)} ${y[2]}S${x(3) - W * .07} ${y[3]} ${x(3)} ${y[3]}S${x(4) - 16} 74 ${x(4)} ${y[4]}S${W - 8} 118 ${W} 124`;
    let k = 0;
    const n = at.map(s => themes.filter(t => t.stage === s).length);
    return `<svg class="hill" viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${at.map((s, i) => `${s}: ${n[i]}`).join(", ")}"><path class="ln ai trace" pathLength="1" d="${path}"/>${at.map((s, i) => `${Array.from({length: Math.min(n[i], 12)}, (_, q) => `<circle r="6" cx="${x(i) + (q % 3 - (Math.min(n[i], 3) - 1) / 2) * 15}" cy="${y[i] - 15 - Math.floor(q / 3) * 14}" style="--i:${k++}"/>`).join("")}<text x="${x(i)}" y="${H - 6}">${s}</text><text class="n" x="${x(i)}" y="${H - 21}">${n[i]}</text>`).join("")}</svg>`;
  }
  const runs = p => { const o = []; for (const [m, s] of p) if (!o.length || o[o.length - 1][1] !== s) o.push([m, s]); return o.map(([m, s]) => `${s} from ${MONTHS[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`).join(", "); };

  /* ---- report card ---- */
  function report() {
    const r = D.report, start = !r.days, h = r.horizon, line = r.votes_line, first = line[0]?.votes || r.votes, order = Object.keys(r.votes).sort((a, b) => r.votes[b] - r.votes[a]);
    const table = (cap, head, body) => `<table><caption class="vh">${cap}</caption><thead><tr>${head.map(x => `<th scope="col">${x}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table>`;
    const groups = [...new Set(D.exams.rows.map(x => x.group))], RULE = {data: "Too little data", price: "Price too low", buyout: "Buyout signed", trouble: "Late filing or auditor trouble", offering: "New shares offered", chatter: "Far more posts than normal", jump: "Jumped with no report", earnings: "Earnings report soon", officers: "Officers selling", short: "Many shares sold short"};
    const ok = {ok: "Working", down: "Down", off: "Off", waiting: "Waiting", never: "Not tried yet", demo: "Sample data"};
    return `<div class="head"><h1 tabindex="-1">Report card</h1></div><div class="cols">${lastWork()}
<section class="panel"><h2>Is it skill?</h2>${ruler(r.chance)}<dl class="facts" style="margin-top:14px"><div><dt>Chance of real skill</dt><dd>${pct(r.chance)}<small class="quiet">${start ? "Starting guess, not measured" : r.days < 252 ? "Still mostly the starting guess of 75%" : "From graded days"}</small></dd></div>
<div><dt>Days graded</dt><dd>${r.days}<small class="quiet">A day is graded after ${h} trading days</small></dd></div><div><dt>Average daily score</dt><dd>${r.ic == null ? "None yet" : signedDec(r.ic)}<small class="quiet">0 is no skill. A steady 0.04 would be very good</small></dd></div>
<div><dt>Predictions written down</dt><dd>${r.predictions}<small class="quiet">${r.late ? `${r.late} were late, so they don't count` : "One for each trading day"}</small></dd></div></dl></section>
<section class="panel"><h2>Do the chances come true?</h2>${r.calibration.length ? `<p class="small quiet">Stocks grouped by the buy chance they were given. The two numbers should be close.</p>${table("Buy chances against what happened", ["Stocks graded", "Given", "Really won"], r.calibration.map(c => `<tr><th scope="row">${c[1].toLocaleString()}</th><td>${pct(c[2])}</td><td>${pct(c[3])}</td></tr>`).join(""))}` : `<p>The first grades come ${h} trading days after the first run. Until then there's nothing to show.</p>`}</section>
<section class="panel"><h2>Votes over time</h2><p class="small quiet">Each analyst earns or loses votes by its own record, at most 2 points a month.</p><div class="votes" style="margin-top:10px">${order.map(a => `<div><p class="small">${esc(D.names[a])}</p><p><b>${Math.round(r.votes[a])}</b> <span class="small quiet">started at ${Math.round(first[a] || 0)}</span></p>${line.length > 1 ? spark(line.map(x => x.votes[a] || 0), esc(D.names[a])) : ""}</div>`).join("")}</div></section>
<section class="panel"><h2>Mistakes</h2>${r.losing ? `<ul class="bullets">${r.look.map(x => `<li>${esc(x)}</li>`).join("")}</ul>${table("Why trades lost", ["Reason", "Trades"], Object.entries(r.tags).sort((a, b) => b[1] - a[1]).map(([k, n]) => `<tr><th scope="row">${esc(k)}</th><td>${n}</td></tr>`).join(""))}` : `<p>No losing trades have been sorted yet.</p>`}
${r.mistakes.length ? `<details><summary>Trades that ended behind the fund</summary><div class="scroll" tabindex="0" role="region" aria-label="Trades behind the fund">${table("Trades behind the fund", ["Stock", "It", "Fund", "Reason"], r.mistakes.map(m => `<tr><th scope="row">${esc(m.sym)}<br><span class="small quiet">${nice(m.at)}</span></th><td>${signed(m.gain)}</td><td>${signed(m.fund_gain)}</td><td>${esc(m.tag || (m.gain >= 0 ? "Made money, but less than the fund" : "Not sorted yet"))}</td></tr>`).join(""))}</div></details>` : ""}</section>
<section class="panel"><h2>Did the skeptic help?</h2>${r.skeptic.some(x => x.graded) ? `<p class="small quiet">What the stocks it warned about did over the next 3 months, compared with the fund. Below zero means that the warning helped.</p>${table("The skeptic's rules", ["Warning", "Times", "After"], r.skeptic.map(x => `<tr><th scope="row">${esc(RULE[x.rule] || x.rule)}</th><td>${x.fired}</td><td>${x.after == null ? "Too early" : signed(x.after)}</td></tr>`).join(""))}` : `<p>It takes ${h} trading days to tell.</p>`}</section>
<section class="panel"><h2>The hours it trades at</h2>${["buy", "sell"].map(k => { const t = r.times[k], good = t.edge >= 0, w = k === "buy" ? ["bought", good ? "cheaper" : "more expensive"] : ["sold", good ? "more" : "less"];
      return `<p>${t.n ? `It ${w[0]} ${plural(t.n, "time")} at a minute of its own. On average that was <b>${pct(Math.abs(t.edge), 2)} ${w[1]}</b> than the average price of the day.${t.n < 30 ? " That's too few to call it skill or luck." : ""}` : `It hasn't ${w[0]} at a minute of its own yet, so there's nothing to measure.`}</p>`; }).join("")}</section>
<section class="panel"><h2>The economy reader</h2><p>${D.warnings.length ? `${plural(D.warnings.length, "warning")} on: ${esc(D.warnings.join(". "))}.` : "No warnings are on."}</p><p>So far its cash has ${Math.abs(r.econ) < .5 ? "made no difference" : r.econ > 0 ? `saved the practice account ${usd(r.econ, 0)}` : `cost the practice account ${usd(-r.econ, 0)}`}.</p></section>
<section class="panel"><h2>The shadow brain</h2><p>${r.in_charge === "trained" ? "The trained price brain is in charge, and the voting analysts are the shadow." : "The voting analysts are in charge, and a trained price brain is the shadow."} ${r.challenger?.days && r.challenger.ready === false ? `It has ${r.challenger.days} of the 126 graded days it needs before it can be compared.` : r.challenger?.days ? `It has been compared on ${plural(r.challenger.days, "day")}. ${r.challenger.wins ? "It did clearly better, so it takes over at the next monthly review." : "It hasn't clearly beaten the brain in charge."}` : "It makes predictions but never trades. It needs 126 graded days before it can be compared."}</p>${Object.keys(r.research).length ? `<p class="small quiet">New ideas tried: ${Object.values(r.research).reduce((a, b) => a + b, 0)}. Passed on to shadow tests: ${r.found.length}.</p>${r.found.length ? `<ul class="bullets">${r.found.map(x => `<li>${esc(x.words)}. <span class="quiet">${esc(x.why)}. ${x.votes ? `It has ${x.votes} votes` : "No votes yet"}.</span></li>`).join("")}</ul>` : ""}` : ""}</section>
<section class="panel"><h2>Past-data tests</h2><p class="small quiet">These use old prices, not live results. More than ${D.exams.tried_before.toLocaleString()} recipes were tried, and the best of many tries is usually luck.</p>${groups.map(g => `<details><summary>${esc(g)}</summary><ul class="lines">${D.exams.rows.filter(x => x.group === g).map(x => `<li><b>${esc(x.name)}</b><p class="small">${esc(x.result)}.</p><p class="small quiet">${esc(x.say)}.</p></li>`).join("")}</ul></details>`).join("")}</section>
<section class="panel"><h2>Sources</h2>${table("Every source", ["Source", "Status"], D.health.map(x => `<tr><th scope="row">${esc(x.name)}<br><span class="small quiet">${esc(x.used)}</span></th><td>${x.status === "down" ? `<b class="down">${ok.down}</b>` : `<span style="white-space:nowrap">${ok[x.status] || esc(x.status)}</span>`}${x.note && !D.demo ? `<br><span class="small quiet">${esc(x.note)}</span>` : ""}</td></tr>`).join(""))}</section></div>`;
  }
  /* counted from what the newest run saved */
  function lastWork() {
    const w = D.work, n = x => x.toLocaleString("en-US");
    if (!w) return "";
    const facts = [["Stocks scored", w.scored, `Of ${n(w.looked)} big enough to trade. On average ${pct(w.data)} of the votes had data`], ["Companies' financial reports", w.books, "Sales, profit, cash and debt, from the SEC"], ["Filings read", w.filings, "Deals, offerings and warnings of the last 100 days"], ["Insider trades", w.insiders, "What officers and directors did with their own shares in the last 100 days"], ["Purchases in Congress", w.congress, "What its members reported in the last 90 days"], ["Famous investors", w.investors, "Whose 10 biggest stocks it knows"], ["News stories", w.stories, `About ${plural(w.storied, "stock")}, from the last 30 days`], ["Posts", w.posts, "Only for its best ideas"]];
    return `<section class="panel"><h2>What it did last</h2><p class="small quiet">Finished with prices through ${nice(w.day, 1)}.</p><dl class="facts" style="margin-top:8px">${facts.map(([a, v, t]) => `<div><dt>${a}</dt><dd>${n(v)}<small class="quiet">${t}</small></dd></div>`).join("")}</dl>
<details><summary>What each analyst could judge</summary><p class="small quiet">The share of stocks it had enough data for. Without data it doesn't vote.</p>${Object.entries(w.analysts).map(([a, x]) => `<div class="half"><span>${esc(D.names[a] || a)}</span><b></b><span class="num">${pct(x)}</span></div>`).join("")}</details></section>`;
  }
  /* a ruler from 0 to 100% with a mark at the chance of real skill */
  function ruler(p) {
    const x = v => 14 + v * 292;
    return `<svg class="ruler" viewBox="0 0 320 62" role="img" aria-label="Chance of real skill: ${pct(p)}. 50% is a coin flip"><path d="M${x(0)} 30H${x(1)}" stroke="var(--text)" stroke-width="1.5"/>${Array.from({length: 21}, (_, i) => `<path d="M${x(i / 20)} 30v${i % 10 ? i % 2 ? 5 : 9 : 14}" stroke="var(--text)" stroke-width="${i % 10 ? 1 : 1.5}"/>`).join("")}<text x="${x(0)}" y="59" text-anchor="middle">0%</text><text x="${x(.5)}" y="59" text-anchor="middle">Coin flip</text><text x="${x(1) + 12}" y="59" text-anchor="end">100%</text><path class="at" d="M${x(p)} 27l-8-14h16z" fill="var(--text)"/></svg>`;
  }
  const signedDec = x => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(3);
  function spark(v, name) {
    const hi = 30, x = i => (i / (v.length - 1) * 100).toFixed(1), y = a => (28 - a / hi * 26).toFixed(1);
    return `<svg viewBox="0 0 100 30" preserveAspectRatio="none" role="img" aria-label="${name}: from ${v[0].toFixed(0)} to ${v[v.length - 1].toFixed(0)} votes"><path class="ln ai" vector-effect="non-scaling-stroke" d="M${v.map((a, i) => `${x(i)} ${y(a)}`).join("L")}"/></svg>`;
  }

  /* ---- settings ---- */
  function settings() {
    const s = S(), L = D.limits, r = desk.round(), seg = (key, opts, now) => `<div class="seg" role="group">${opts.map(([v, n]) => `<button data-set="${key}|${v}" aria-pressed="${now === v}">${n}</button>`).join("")}</div>`;
    return `<div class="head"><h1 tabindex="-1">Settings</h1></div><div class="cols">
<section class="panel"><h2>My budget</h2><form data-form="budget" class="row"><label for="budget" class="vh">Budget in dollars</label><input id="budget" name="budget" type="number" inputmode="decimal" min="1" step="any" required value="${s.budget}" style="width:150px"><button class="btn">Save budget</button></form><p class="small quiet" style="margin-top:8px">Tickets are scaled to this. It stays on this device. Use only money that you can afford to lose.</p>
<h3 style="margin-top:14px">Money that isn't in picks</h3><p class="small quiet" style="margin-bottom:6px">Where you keep it, so that your score is right.</p>${seg("park", [["fund", "S&amp;P 500 fund"], ["cash", "Cash"]], s.park)}</section>
<section class="panel"><h2>My mode</h2>${seg("mode", ALL.map(k => [k, NAME[k]]), shown())}<p class="small quiet" style="margin-top:8px">Switching never sells anything. Sell tickets for stocks that you copied in the other mode keep coming.</p>
<p style="margin-top:10px">${r ? `Your round ${r.end ? `ends ${nice(r.end, 1)}` : "has no end date"}.` : "No short-term round is running."}</p>${r && !desk.winding(r) ? `<p class="small quiet">Change how long it lasts, counted from ${nice(r.start, 1)}:</p>${seg("round", [...L.rounds.map(n => [String(n), plural(n, "month")]), ["0", "No end"]], String(r.months || 0))}` : ""}
<details><summary>See the odds for both</summary>${times()}<div class="cards">${odds("short")}${odds("long")}</div>${oddsNote}</details></section>
<section class="panel"><h2>Look</h2>${seg("look", [["auto", "Same as my device"], ["light", "Light"], ["dark", "Dark"]], s.look)}</section>
<section class="panel"><h2>Backup</h2><p class="small quiet">What you mark lives in this browser only. It isn't sent anywhere and doesn't follow you to another device.${s.backup ? ` Last backup: ${nice(s.backup, 1)}.` : ""}</p><div class="row" style="margin-top:10px"><button class="btn" data-act="backup">Save a backup</button><label class="btn" style="display:inline-flex;align-items:center" for="restore" tabindex="0" role="button">Restore a backup</label><input id="restore" type="file" accept="application/json,.json" class="vh" tabindex="-1"></div>${ui.restore ? `<p style="margin-top:8px" role="alert">${esc(ui.restore)}</p>` : ""}</section>
${online ? `<section class="panel"><h2>This page's lock</h2><p class="small quiet">If you let this device remember the key, anyone who can open this browser can open the page.</p><button class="btn" data-act="forget" style="margin-top:8px">Forget the key on this device</button></section>` : ""}
<section class="panel"><h2>What the AI isn't allowed to do</h2>${list([`Put more than ${pct(L.position)} of the long-term account in one of the analysts' stocks, ${pct(L.theme)} in one theme, or ${pct(L.sector)} in one sector`, "Change these limits, even when it learns", `Buy stocks under ${usd(L.min_price)}, leveraged funds, options or crypto, or bet that a stock will fall`, "Connect to a brokerage or place a real order", "Change or delete an old prediction or practice trade", L.x_usd ? `Spend more than ${usd(L.x_usd, 0)} a month on tweets` : "Spend money. Paid sources are off"])}</section>
<section class="panel"><h2>About</h2><p>StockPrediction is a learning project and not financial advice. A practice account proves nothing in its first months. Copy a trade only with money that you can afford to lose.</p><p class="small quiet" style="margin-top:8px">Made ${when(D.made_at.slice(0, 16))} Eastern. Version ${esc(D.version)}.</p></section></div>`;
  }

  /* ---- line chart ---- */
  function charts() {
    document.querySelectorAll("[data-chart]").forEach(el => {
      try { if (el.dataset.chart === "hours") return hourLine(el); if (el.dataset.chart === "whole") return wholeLine(el); if (el.dataset.chart === "mine") return mineLine(el); if (el.dataset.chart === "offers") return mineLine(el, "offers", "Account"); const b = boardData(); if (b.days.length) lines(el, b); }
      catch (e) { el.innerHTML = broke("This graph", e); }
    });
  }
  /* the hourly graph. One day in dollars since the close before it, or every hour since the start. A triangle marks a sale or a buy */
  function hourLine(el) {
    const {h, d} = hourDay(), all = ui.hour.all && h.length > 1, days = all ? h : [d], base = D.limits.start, z0 = days[0].pts[0], pts = [{x: 0, a: all ? z0.v - z0.c - base : 0, f: all ? z0.b - z0.f - base : 0, did: []}], starts = [];
    let from = 0;
    for (const q of days) { starts.push([from, q.day]); for (const p of q.pts) pts.push({x: from + p.m, a: all ? p.v - base : p.c, f: all ? p.b - base : p.f, did: p.did, p, day: q.day}); from += q.length; }
    const W = Math.max(260, el.clientWidth), H = W < 500 ? 236 : 280, R = 76, L = 56, T = 16, B = 30, n = pts.length, last = pts[n - 1];
    const every = pts.flatMap(p => [p.a, p.f]), span = Math.max(...every) - Math.min(...every), step = [2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].find(s => span / s <= 4) || 50000;
    let lo = Math.floor(Math.min(...every) / step) * step, hi = Math.ceil(Math.max(...every) / step) * step;
    if (hi - lo < 2 * step) { hi += step; if (hi - lo < 2 * step) lo -= step; }
    const x = m => L + m / from * (W - L - R), y = v => T + (hi - v) / (hi - lo) * (H - T - B), bucks = v => `${v > 0 ? "+" : v < 0 ? "−" : ""}$${Math.abs(v).toLocaleString("en-US")}`;
    const time = m => clockText(`${Math.floor((570 + m) / 60)}:${String((570 + m) % 60).padStart(2, "0")}`), path = k => pts.map((p, i) => `${i ? "L" : "M"}${x(p.x).toFixed(1)} ${y(p[k]).toFixed(1)}`).join("");
    const name = p => p.p ? `${all ? `${nice(p.day)}, ` : ""}${p.p.end ? "the close" : oclock(p.p.at)}` : all ? "The start" : "The close before";
    let grid = "", seen = -99;
    for (let v = lo; v <= hi + 1e-9; v += step) grid += `<line class="major" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"${v === 0 ? ' style="stroke:var(--quiet)"' : ""}/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${bucks(v)}</text>`;
    if (all) for (const [m, q] of starts) { const far = x(m) - seen > 62 && x(m) < W - R - 24; if (far || starts.length < 40) grid += `<line class="minor" x1="${x(m)}" x2="${x(m)}" y1="${T}" y2="${H - B}"/>`; if (far) { grid += `<text x="${x(m)}" y="${H - 9}">${nice(q)}</text>`; seen = x(m); } }
    else for (let m = 30; m <= from; m += 60) grid += `<line class="minor" x1="${x(m)}" x2="${x(m)}" y1="${T}" y2="${H - B}"/>${(m - 30) % 120 ? "" : `<text x="${x(m)}" y="${H - 9}" text-anchor="middle">${time(m)}</text>`}`;
    const ends = [["AI", "a"], ["S&P 500", "f"]].map(([t, k]) => ({t, v: last[k], y: y(last[k])})).sort((a, b) => a.y - b.y);
    ends[1].y = Math.max(ends[1].y, ends[0].y + 17);
    const over = ends[1].y - (H - B); if (over > 0) ends.forEach(e => e.y -= over);
    const mark = p => { const X = x(p.x), Y = y(p.a), s = p.did.some(t => t.side === "sell"), b = p.did.some(t => t.side === "buy"); return `${b ? `<path class="tri" d="M${X - 6} ${Y - 9}h12l-6 -10z"/>` : ""}${s ? `<path class="tri" d="M${X - 6} ${Y + 9}h12l-6 10z"/>` : ""}`; };
    const some = k => pts.some(p => p.did.some(t => t.side === k)), key = [some("buy") && `<svg width="14" height="12" aria-hidden="true"><path class="tri" d="M1 11h12l-6 -10z"/></svg> bought`, some("sell") && `<svg width="14" height="12" aria-hidden="true"><path class="tri" d="M1 1h12l-6 10z"/></svg> sold`].filter(Boolean).join("&ensp;");
    el.innerHTML = `<p class="read quiet" aria-live="off"></p><svg viewBox="0 0 ${W} ${H}" height="${H}" tabindex="0" role="img" aria-label="${all ? "Every hour so far" : nice(d.day)}, in dollars. ${ends.map(e => `${esc(e.t)} ${cents(e.v)}`).join(", ")}. The left and right arrow keys read one hour at a time.">${grid}
<g class="sofar"><path class="ln fund" d="${path("f")}"/><path class="halo" d="${path("a")}"/><path class="ln ai" d="${path("a")}"/>${pts.slice(1).map((p, i) => i === n - 2 || n < 40 ? `<circle class="nib" r="${i === n - 2 ? 5 : 3.5}" cx="${x(p.x)}" cy="${y(p.a)}"/>` : "").join("")}${pts.map(mark).join("")}</g>${ends.map(e => `<text class="end" x="${x(last.x) + 9}" y="${e.y + 5}">${esc(e.t)}</text>`).join("")}<g class="cross" hidden><line y1="${T}" y2="${H - B}" stroke="var(--text)" stroke-width="1"/></g></svg>${key ? `<p class="small quiet key">${key}</p>` : ""}`;
    const svg = el.querySelector("svg"), read = el.querySelector(".read"), cross = el.querySelector(".cross");
    let i = n - 1;
    const show = (k, on = true) => { i = Math.max(0, Math.min(n - 1, k)); const p = pts[i], b = p.did.filter(t => t.side === "buy").length, s = p.did.length - b;
      read.innerHTML = on ? `<span>${name(p)}</span><span>AI <b style="color:var(--text)">${cents(p.a)}</b></span><span>S&amp;P 500 <b style="color:var(--text)">${cents(p.f)}</b></span>${s ? `<span>sold ${s}</span>` : ""}${b ? `<span>bought ${b}</span>` : ""}` : `<span>Slide along the line to read any hour.</span>`;
      cross.toggleAttribute("hidden", !on); cross.firstChild.setAttribute("x1", x(p.x)); cross.firstChild.setAttribute("x2", x(p.x)); };
    show(n - 1, false);
    svg.addEventListener("pointermove", e => { const q = svg.getBoundingClientRect(), at = (e.clientX - q.left) * W / q.width; show(pts.reduce((a, p, k) => Math.abs(x(p.x) - at) < Math.abs(x(pts[a].x) - at) ? k : a, 0)); });
    svg.addEventListener("pointerleave", () => show(n - 1, false));
    svg.addEventListener("keydown", e => { const go = {ArrowLeft: -1, ArrowRight: 1}[e.key]; if (go) { e.preventDefault(); show(i + go); read.setAttribute("aria-live", "polite"); } });
    svg.addEventListener("blur", () => show(n - 1, false));
  }
  function lines(el, b) {
    const W = Math.max(260, el.clientWidth), H = W < 500 ? 266 : 330, R = 76, L = 44, T = 22, B = 42, r = b.rough, solid = b.days.length, n = solid + !!r, add = (v, q) => r ? [...v, q] : v;
    const name = i => i === solid ? `${nice(r.day)}${r.open ? ", so far" : ""}` : point(b.days[i]);                /* the last stretch is the newest hour, in dots while that day is still going on */
    const series = [["AI", add(b.ai, r?.ai), "ai"], ...(b.me ? [["You", add(b.me, null), "me"]] : []), ["S&P 500", add(b.fund, r?.fund), "fund"]], all = series.flatMap(s => s[1]).filter(x => x != null);
    let lo = Math.min(...all, 98), hi = Math.max(...all, 102);
    const step = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500].find(s => (hi - lo) / s <= 5) || 1000;
    lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
    const x = i => L + (n < 2 ? 0 : i / (n - 1)) * (W - L - R), y = v => T + (hi - v) / (hi - lo) * (H - T - B);
    const path = v => { let d = "", on = false; v.forEach((a, i) => { if (a == null) { on = false; return; } d += `${on ? "L" : "M"}${x(i).toFixed(1)} ${y(a).toFixed(1)}`; on = true; }); return d; };
    const ends = series.map(([name, v]) => { const e = v[n - 1] ?? v[solid - 1]; return {name, v: e, y: y(e ?? 100)}; }).sort((a, c) => a.y - c.y);
    for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 17);
    const over = ends[ends.length - 1].y - (H - B); if (over > 0) ends.forEach((e, i) => e.y = Math.min(e.y, H - B - 17 * (ends.length - 1 - i)));
    let grid = "", months = "", seen = null, lastX = -99;
    for (let v = lo; v <= hi + 1e-9; v += step / 5) { const big = Math.abs(v / step - Math.round(v / step)) < 1e-6; grid += `<line class="${big ? "major" : "minor"}" x1="${L}" x2="${W - R}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}"${Math.abs(v - 100) < 1e-6 ? ' style="stroke:var(--quiet)"' : ""}/>${big ? `<text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${Math.round(v)}</text>` : ""}`; }
    for (let q = 0; q <= 24; q++) grid = `<line class="minor" x1="${L + q * (W - L - R) / 24}" x2="${L + q * (W - L - R) / 24}" y1="${T}" y2="${H - B}"/>` + grid;
    for (let q = 10; q < W; q += 20) grid += `<circle class="hole" cx="${q}" cy="6" r="3.5"/><circle class="hole" cx="${q}" cy="${H - 6}" r="3.5"/>`;
    b.days.forEach((d, i) => { if (d === "start") return; const m = d.slice(0, 7); if (m !== seen) { if (seen && x(i) - lastX > 64 && x(i) < W - R - 20) { months += `<text x="${x(i)}" y="${H - 23}">${MONTHS[+m.slice(5) - 1]}${m.endsWith("-01") ? " " + m.slice(0, 4) : ""}</text>`; lastX = x(i); } seen = m; } });
    el.innerHTML = `<p class="read quiet" aria-live="off"></p><svg viewBox="0 0 ${W} ${H}" height="${H}" tabindex="0" role="img" aria-label="Scores from ${point(b.days[0])} to ${name(n - 1)}. ${ends.map(e => `${esc(e.name)} ${e.v?.toFixed(1)}`).join(", ")}. The left and right arrow keys read one day at a time.">${grid}${months}
<defs><clipPath id="sofar"><rect x="0" y="0" width="${W - R + 5}" height="${H}"/></clipPath></defs><g clip-path="url(#sofar)">${[...series].reverse().map(([, v, c]) => `${c === "ai" ? `<path class="halo" d="${path(v)}"/>` : ""}<path class="ln ${c}" d="${path(v.slice(0, solid))}"/>${r && v[solid] != null ? `<path class="ln ${c} ${r.open ? "rough" : ""}" d="${path(v.map((q, i) => i < solid - 1 ? null : q))}"/>` : ""}`).join("")}</g><circle class="nib" r="5" cx="0" cy="0" transform="translate(${x(n - 1)} ${y(series[0][1][n - 1])})"/>${ends.map(e => `<text class="end" x="${W - R + 7}" y="${e.y + 5}">${esc(e.name)}</text>`).join("")}<g class="cross" hidden><line y1="${T}" y2="${H - B}" stroke="var(--text)" stroke-width="1"/></g></svg>`;
    if (/\bgo\b/.test(app.className) && n > 2) {             /* the pen draws the line once, when the strip comes onto the desk */
      const k = Math.min(90, n), pts = Array.from({length: k}, (_, q) => Math.round(q * (n - 1) / (k - 1))), o = {duration: 1300, delay: 160, easing: "cubic-bezier(.35,.1,.3,1)", fill: "backwards"};
      move(el.querySelector("#sofar rect"), [{transform: `translateX(${L - W + R - 5}px)`}, {transform: "none"}], o);
      move(el.querySelector(".nib"), pts.map(i => ({transform: `translate(${x(i)}px,${y(series[0][1][i])}px)`})), o);
    }
    const svg = el.querySelector("svg"), read = el.querySelector(".read"), cross = el.querySelector(".cross");
    let i = n - 1;
    const show = (k, on = true) => { i = Math.max(0, Math.min(n - 1, k)); read.innerHTML = !on ? n < 2 ? "" : `<span>Slide along the strip to read any day.${r?.open ? " The dotted end is today so far." : ""}</span>` : `<span>${name(i)}</span>${series.map(([a, v]) => v[i] == null ? "" : `<span>${esc(a)} <b style="color:var(--text)">${v[i].toFixed(1)}</b></span>`).join("")}`;
      cross.toggleAttribute("hidden", !on); cross.firstChild.setAttribute("x1", x(i)); cross.firstChild.setAttribute("x2", x(i)); };
    show(n - 1, false);
    svg.addEventListener("pointermove", e => { const q = svg.getBoundingClientRect(); show(Math.round(((e.clientX - q.left) * W / q.width - L) / (W - L - R) * (n - 1))); });
    svg.addEventListener("pointerleave", () => show(n - 1, false));
    svg.addEventListener("keydown", e => { const go = {ArrowLeft: -1, ArrowRight: 1, PageUp: -21, PageDown: 21}[e.key]; if (go) { e.preventDefault(); show(i + go); read.setAttribute("aria-live", "polite"); } });
    svg.addEventListener("blur", () => show(n - 1, false));
  }

  /* ---- what happens on a tap ---- */
  const find = id => desk.openTickets().find(t => t.id === id);
  const focus = sel => { const e = document.querySelector(sel); if (e) e.focus({preventScroll: true}); };
  function change(then) { save(); draw(); if (then) focus(then); }
  /* the special offers are a view of their own. Money, rounds and tickets always belong to one of the two big ones, so that choice stays */
  function setMode(m) { if (shown() !== m || !S().mode) ui.go = "go go-deal"; S().pad = m === "offers" ? m : null; if (m !== "offers") S().mode = m; else S().mode ||= "short"; ui.ask = null; ui.more = 12; }
  const TAKE = "[data-go],[data-mode],[data-pick],[data-copy],[data-skip],[data-undo],[data-facts],[data-stock],[data-pin],[data-round],[data-odds],[data-fee],[data-since],[data-hall],[data-hday],[data-set],[data-hush],[data-act]";
  document.addEventListener("click", e => {
    const b = e.target.closest(TAKE);
    if (!b) return;
    const d = b.dataset;
    ui.say = "";
    if (d.go === "offers") { setMode("offers"); ui.tab = "tickets"; ui.fresh.clear(); change("[data-mode=offers]"); scrollTo(0, 0); }
    else if (d.go) { const all = [...TABS.map(t => t[0]), "settings"], way = all.indexOf(d.go) - all.indexOf(ui.tab); ui.go = way ? `go go-${way > 0 ? "right" : "left"}` : ""; ui.tab = d.go; ui.ask = null; ui.fresh.clear(); draw(); scrollTo(0, 0); focus("h1"); }
    else if (d.mode) { setMode(d.mode); ui.fresh.clear(); change(`[data-mode=${d.mode}]`); }
    else if (d.pick) { setMode(d.pick); change("h1"); scrollTo(0, 0); }
    else if (d.copy) { ui.ask = d.copy; draw(); const p = document.getElementById("price"); p?.focus({preventScroll: true}); p?.select(); }
    else if (d.skip) { const t = find(d.skip); if (!t) return; before(t.id); desk.mark(t, "skipped"); ui.slide = t.id; ui.fresh.add(t.id); ui.say = `Skipped ${t.sym}`; change(`[data-undo="${CSS.escape(t.id)}"]`); }
    else if (d.undo) { before(d.undo); desk.undo(d.undo); ui.fresh.delete(d.undo); ui.say = "Undone"; change(`[data-stack="${CSS.escape(d.undo)}"] .btn`); }
    else if (d.facts) { const t = find(d.facts); if (t) openStock(t.sym, t.at ? t : null); }
    else if (d.stock) openStock(d.stock);
    else if (d.pin) { const p = S().pins, k = p.indexOf(d.pin); k < 0 ? p.push(d.pin) : p.splice(k, 1); save(); b.textContent = k < 0 ? "Unpin it" : "Pin it"; ui.repaint = true; }
    else if (d.round != null) { desk.startRound(+d.round); ui.go = "go go-deal"; change("h1"); }
    else if (d.odds) { ui.odds = d.odds; const open = b.closest("details"); draw(); if (open) document.querySelectorAll("details").forEach(x => { if (x.querySelector("[data-odds]")) x.open = true; }); focus(`[data-odds="${d.odds}"]`); }
    else if (d.fee) { ui.fee = d.fee; draw(); focus(`[data-fee="${d.fee}"]`); }
    else if (d.hall) { ui.hour.all = d.hall === "1"; draw(); focus(`[data-hall="${d.hall}"]`); }
    else if (d.hday) { const way = d.hday < hourDay().d.day ? "The day before" : "The next day"; ui.hour.day = d.hday; draw(); focus(`[aria-label="${way}"]:not([disabled])`); }
    else if (d.since) { ui.since = d.since; draw(); focus(`[data-since=${d.since}]`); }
    else if (d.set) { const [k, v] = d.set.split("|"); if (k === "mode") setMode(v); else if (k === "round") { const r = desk.round(); r.months = +v; r.end = +v ? months(r.start, +v) : null; } else S()[k] = v; change(`[data-set="${d.set}"]`); }
    else if (d.hush) { S().hush[d.hush] = desk.eastern().day; change("h1"); }
    else act(d.act, b);
  });
  function act(a) {
    if (a === "cancel") { const id = ui.ask; ui.ask = null; draw(); focus(`[data-copy="${CSS.escape(id)}"]`); }
    if (a === "more") { ui.more += 24; draw(); }
    if (a === "close") popup(false);
    if (a === "steps") { focus("#main h1"); document.querySelector("#main h1")?.scrollIntoView({block: "start", behavior: still.matches ? "auto" : "smooth"}); }
    if (a === "reload") location.reload();
    if (a === "begin") { setMode("short"); change("#round .btn"); document.getElementById("round")?.scrollIntoView({block: "center", behavior: still.matches ? "auto" : "smooth"}); }
    if (a === "stopround") { desk.round().stopped = true; change("h1"); }
    if (a === "closeround") { const r = desk.round(); r.closed = desk.eastern().day; r.result = desk.roundResult(r); change("h1"); }
    if (a === "forget") forget().then(() => location.reload());
    if (a === "backup") {
      const day = desk.eastern().day, name = `carbon-copy-backup-${day}.json`, text = JSON.stringify({app: "carbon-copy", saved: {...S(), backup: day}}, null, 1), done = () => { S().backup = day; save(); draw(); };
      const load = () => { const u = URL.createObjectURL(new Blob([text], {type: "application/json"})), l = document.createElement("a"); l.href = u; l.download = name; l.click(); setTimeout(() => URL.revokeObjectURL(u), 1000); done(); };
      let f = null;                                                 /* an app on an iPhone's Home Screen can't download, but it can share a file, for example to Files */
      try { f = iphone && new File([text], name, {type: "application/json"}); if (!f || !navigator.canShare?.({files: [f]})) f = null; } catch { f = null; }
      f ? navigator.share({files: [f]}).then(done, e => { if (e.name !== "AbortError") load(); }) : load();
    }
  }
  document.addEventListener("submit", e => {
    e.preventDefault();
    const f = e.target, k = f.dataset.form;
    if (k === "price") {
      const t = find(f.dataset.id), p = parseFloat(f.price.value);
      if (!t || !(p > 0)) return;
      before(t.id); desk.mark(t, "copied", p); ui.ask = null; ui.slide = t.id; ui.fresh.add(t.id);
      ui.say = `${t.side === "buy" ? "Copied" : "Sold"} ${t.sym}`; change(`[data-undo="${CSS.escape(t.id)}"]`);
    }
    if (k === "budget") { const x = parseFloat(f.budget.value); if (x > 0) { desk.setBudget(hundred(x) / 100); ui.say = "Budget saved"; change("[data-form=budget] .btn"); } }
  });
  document.addEventListener("input", e => { if (e.target.id === "q") { ui.query = e.target.value; document.getElementById("found").innerHTML = found(); } });
  document.addEventListener("keydown", e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches("label[role=button]")) { e.preventDefault(); document.getElementById("restore").click(); } });
  document.addEventListener("change", e => {
    if (e.target.id !== "restore" || !e.target.files[0]) return;
    e.target.files[0].text().then(t => { const x = valid(JSON.parse(t)); if (!x) throw 0; box.set(x); desk = Desk(D, x, clock); ui.restore = `Restored ${plural(Object.values(x.marks).filter(m => m.status !== "folded").length, "marked ticket")}.`; draw(); })
      .catch(() => { ui.restore = "That file isn't a StockPrediction backup, so nothing was changed."; draw(); });
  });
  function valid(f) {
    const s = f?.app === "carbon-copy" && f.saved;
    if (!s || s.v !== 1 || !(s.budget > 0) || typeof s.marks !== "object" || !Array.isArray(s.rounds) || !Array.isArray(s.pins)) return null;
    for (const m of Object.values(s.marks)) if (typeof m.sym !== "string" || !["long", "short"].includes(m.mode) || m.status === "copied" && !(m.price > 0 && m.usd >= 0)) return null;
    return s;
  }
  /* iPhones from before 2022 have no showModal, so there the sheet is a plain box over the page */
  const dlg = document.getElementById("dlg"), shutSheet = () => { if (ui.repaint) { ui.repaint = false; draw(); } };
  function popup(on) {
    if (dlg.showModal) { if (on && !dlg.open) dlg.showModal(); if (!on) dlg.close(); return; }
    dlg.className = "flat"; dlg.setAttribute("role", "dialog"); dlg.toggleAttribute("open", on);
    if (!on) shutSheet();
  }
  dlg.addEventListener("click", e => { if (e.target === dlg) popup(false); });
  dlg.addEventListener("close", shutSheet);
  /* the same page in another tab: take over what was marked there, so neither tab wipes the other's marks */
  addEventListener("storage", e => { if (e.key === storeKey && e.newValue) { desk = Desk(D, box.get(), clock); if (document.querySelector("dialog[open]") || ui.ask) ui.repaint = true; else draw(); } });
  let wide = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; charts(); } });
  /* an open page asks for a newer one every 2 minutes. The same code with new numbers comes in by itself, unless something is being filled in */
  const calm = () => !document.querySelector("dialog[open]") && !ui.ask && !/^(INPUT|SELECT)$/.test(document.activeElement?.tagName || "");
  const check = () => document.hidden || fetch("version.json", {cache: "no-store"}).then(r => r.json()).then(v => {
    if (!(v.made_at > D.made_at) || ui.newer) return;
    if (v.code !== D.code) { ui.newer = true; draw(); }
    else if (calm()) return fresh().then(d => { if (!(d.made_at > D.made_at) || !calm()) return; D = d; desk = Desk(D, box.get(), clock); ui.say = "New numbers came in"; draw(); });
  }).catch(() => {});
  if (online) { check(); setInterval(check, 120000); document.addEventListener("visibilitychange", check); }
  document.addEventListener("letters", e => e.detail.push(...letters()));
  draw();
  document.body.dataset.ready = "1";
}
