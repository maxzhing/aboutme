/* Draws every screen from the data in this file and the marks on this device. */
function App(D, storeKey, clock, online) {
  const box = {get() { try { return JSON.parse(localStorage.getItem(storeKey)); } catch { return null; } },
    set(v) { try { localStorage.setItem(storeKey, JSON.stringify(v)); box.ok = true; } catch { box.ok = false; } }, ok: true};
  let desk = Desk(D, box.get(), clock);
  const S = () => desk.S, save = () => box.set(desk.S);
  const app = document.getElementById("app");
  const ui = {tab: "tickets", ask: null, slide: null, fresh: new Set(), odds: "1 year", query: "", since: "auto", more: 12, busy: null, say: ""};
  const NAME = {long: "Long term", short: "Short term"}, WHO = {rider: "the Rider", analysts: "the analysts", short: "short term", round: "StockPrediction"};
  const TABS = [["tickets", "Tickets", "M4 5h16v5a2 2 0 0 0 0 4v5H4v-5a2 2 0 0 0 0-4z"], ["board", "Scoreboard", "M4 18l5-7 4 4 7-10"], ["ideas", "Ideas", "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5L20 20"],
    ["booms", "Booms", "M4 20h16M6 20v-5M11 20V11M16 20V5"], ["report", "Report", "M6 4h12v16H6zM9 9h6M9 13h6"]];
  const cap = x => x[0].toUpperCase() + x.slice(1), hundred = x => Math.round(x * 100 + 1e-6);
  const icon = p => `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${p}"/></svg>`;
  const tone = x => x > 0 ? "up" : x < 0 ? "down" : "";
  const dir = (x, d = 1) => `<span class="${tone(x)}">${signed(x, d)}</span>`;
  const list = (x, c = "bullets") => `<ul class="${c}">${x.map(y => `<li>${esc(y)}</li>`).join("")}</ul>`;
  const when = t => t ? (t.length > 10 ? `${nice(t, 1)}, ${clockText(t.slice(11, 16))}` : nice(t, 1)) : "";
  const clockText = h => { const [a, b] = h.split(":").map(Number); return `${a % 12 || 12}${b ? ":" + String(b).padStart(2, "0") : ""} ${a < 12 ? "AM" : "PM"}`; };

  /* ---- frame ---- */
  function draw() {
    document.documentElement.dataset.theme = S().look === "auto" ? "" : S().look;
    if (!S().look || S().look === "auto") delete document.documentElement.dataset.theme;
    const top = scrollY;
    if (!hasData()) app.innerHTML = frame(noData(), false);
    else if (!S().mode) app.innerHTML = frame(choose(), false);
    else app.innerHTML = frame(({tickets, board, ideas, booms, report, settings})[ui.tab](), true);
    charts();
    scrollTo(0, top);
    ui.slide = null;
  }
  const hasData = () => D.modes.long.opened || D.ideas || D.modes.long.tickets.length || D.modes.short.tickets.length;
  function frame(body, full) {
    const two = full && ui.tab === "tickets";
    return `${D.demo ? `<p class="demo" role="note">Demo. Every company, price and result here is made up.</p>` : ""}
<header class="top wrap"><div class="bar"><span class="mark">StockPrediction</span>
${full ? `<nav class="tabs" aria-label="Screens">${TABS.map(([k, n, p]) => `<button data-go="${k}" ${ui.tab === k ? 'aria-current="page"' : ""}>${icon(p)}${n}</button>`).join("")}</nav>
<button class="icon" data-go="settings" aria-label="Settings" ${ui.tab === "settings" ? 'aria-current="page"' : ""}>${icon("M4 7h10M18 7h2M4 17h2M10 17h10M16 4.5v5M8 14.5v5")}</button>` : ""}</div>
${full ? `<div class="pads" role="group" aria-label="Which AI account to show">${["short", "long"].map(k => `<button class="pad" data-mode="${k}" aria-pressed="${S().mode === k}"><b>${NAME[k]}</b><span>${k === "short" ? "5 stocks, for months" : "More stocks, for years"}</span></button>`).join("")}</div>` : ""}</header>
<main class="wrap ${two ? "two" : ""}" id="main">${full ? `<div>${notices()}${body}</div>${two ? `<aside class="side" aria-label="Scoreboard">${boardBody(true)}</aside>` : ""}` : body}</main><div class="vh" role="status" aria-live="polite" id="say">${esc(ui.say)}</div>`;
  }

  /* ---- messages that can sit on top of any screen ---- */
  function notices() {
    const out = [], st = D.status, old = desk.age(), last = st.data_day;
    if (ui.newer) out.push(`<div class="note"><p>A newer page is ready.</p><div class="row"><button class="btn main" data-act="reload">Load it</button></div></div>`);
    if (st.state === "alarm") out.push(`<div class="note bad"><h2>The AI stopped itself</h2><p>${esc(st.text)}</p><p class="small quiet">No new tickets until this is fixed. Run <b>carbon status</b> on your computer to see more.</p></div>`);
    if (D.paused) out.push(`<div class="note"><h2>StockPrediction is paused</h2><p>It isn't loading prices or making decisions. Run <b>carbon resume</b> on your computer to start it again.</p></div>`);
    if (D.loading) out.push(progress());
    if (desk.stale()) out.push(`<div class="note bad"><h2>No new tickets right now</h2><p>Prices are ${plural(old, "trading day")} old. The computer that runs StockPrediction hasn't loaded any since ${WEEK[weekday(last)]}, ${nice(last)}.</p><p class="small quiet">Old prices make bad tickets, so buys are hidden until it catches up. Sell tickets stay.</p></div>`);
    else if (st.state === "waiting") out.push(`<div class="note"><p>Prices for ${nice(st.wanted)} aren't out yet, so this uses ${nice(last)}. It will try again on its next run.</p></div>`);
    for (const b of D.modes[S().mode].brakes) out.push(`<div class="note bad"><h2>A brake is on</h2><p>${esc(b.text)}</p></div>`);
    const down = D.health.filter(h => h.status === "down");
    if (down.length && ui.tab !== "report") out.push(`<div class="note"><p>${esc(down.map(h => h.name).join(" and "))} didn't answer on the last run. The AI works without ${down.length > 1 ? "them" : "it"} and trusts its scores less.</p><div class="row"><button class="btn link" data-go="report">See every source</button></div></div>`);
    if (!box.ok) out.push(`<div class="note bad"><p>This browser isn't letting the app save. Anything you mark will be lost when you close it. Turn off private browsing, then open it again.</p></div>`);
    const marks = Object.values(S().marks).some(m => m.status === "copied"), today = desk.eastern().day;
    if (marks && !D.demo && (S().backup || S().first) && plus(S().backup || S().first, 30) <= today && (S().hush.backup || "") < plus(today, -6))
      out.push(`<div class="note"><p>${S().backup ? "Your last backup is more than a month old." : "You haven't saved a backup yet."} Your marks live only in this browser.</p><div class="row"><button class="btn" data-act="backup">Save a backup</button><button class="btn link" data-hush="backup">Not now</button></div></div>`);
    const ios = /iP(hone|ad|od)/.test(navigator.userAgent);
    if (online && ios && !navigator.standalone && !S().hush.ios) out.push(`<div class="note"><p>On iPhone, Safari can erase what you marked after 7 days without a visit. Tap Share, then "Add to Home Screen", and open it from there.</p><div class="row"><button class="btn link" data-hush="ios">I did it</button></div></div>`);
    return out.join("");
  }
  const progress = () => `<div class="note"><h2>Loading price history</h2><p>${D.loading.done} of ${D.loading.total} days. The free plan allows 5 a minute, so the first load takes up to 2 hours. If it stops, it picks up where it left off.</p><div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="${D.loading.total}" aria-valuenow="${D.loading.done}" aria-label="Days loaded"><i style="width:${100 * D.loading.done / D.loading.total}%"></i></div></div>`;
  function noData() {
    return `<div style="max-width:620px"><h1 tabindex="-1">No prices yet</h1><div class="panel" style="margin-top:14px">${D.loading ? progress() : ""}<p>StockPrediction needs stock prices before it can make its first ticket.${D.status.text ? ` ${esc(D.status.text)}` : ""}</p>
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
  const oddsNote = `<p class="small quiet" style="margin-top:12px">Past-data test, February 2001 to November 2026. Real results can be lower or negative. Companies that dropped out of the index are missing from the old prices, which makes both modes look better than they were.</p>`;
  function choose() {
    return `<h1 tabindex="-1">Which one do you want to follow?</h1><p style="margin:8px 0;max-width:64ch">Both run all the time with practice money. You can switch whenever you like, and switching never sells anything.</p><p class="small quiet">How long would you hold?</p>${times()}
<div class="cards">${["short", "long"].map(m => odds(m, `<button class="btn" data-pick="${m}">Follow ${NAME[m].toLowerCase()}</button>`)).join("")}</div>${oddsNote}
<p class="small quiet" style="margin-top:12px;max-width:70ch">This is a learning project, not financial advice. The AI trades practice money only. Copy a trade only with money that you can afford to lose.</p>`;
  }

  /* ---- tickets ---- */
  function sure(n) { return `<div class="sure"><i aria-hidden="true">${Array.from({length: 10}, (_, k) => `<b class="${k < n ? "on" : ""}"></b>`).join("")}</i><span>${n} out of 10</span></div>`; }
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
  function ticket(t) {
    const buy = t.side === "buy", b = S().budget, m = D.modes[t.mode], normal = D.normal["63"], r = t.odds && t.odds.map(x => hundred(x));
    if (r) r[1] = 100 - r[0] - r[2];
    const nn = normal.map(x => hundred(x)); nn[1] = 100 - nn[0] - nn[2];
    const start = t.account || D.limits.start, asking = ui.ask === t.id;
    const head = buy ? `Buy ${esc(t.sym)}` : `Sell ${share(t.part) === "all" ? "all your" : share(t.part) + " of your"} ${esc(t.sym)}`;
    const money = buy ? (t.mine < .01 ? `<p class="amount">$0.00 <small>of your ${usd(b, b % 1 ? 2 : 0)}</small></p><p class="small">Your budget is all in use, so there's nothing to buy with.</p>`
        : `<p class="amount">${usd(t.mine)} <small>of your ${usd(b, b % 1 ? 2 : 0)}</small></p>${t.starter ? `<p class="small">One of the AI's 5 stocks, a fifth of your money</p>` : `<p class="small">The AI put in ${usd(t.usd, 0)} of its ${usd(start, 0)}</p>`}${t.short_of ? `<p class="small">Smaller than usual, because that's all you have left.</p>` : ""}`)
      : `<p class="amount">${usd(t.mine)} <small>at the last price</small></p><p class="small">${t.part >= .9995 ? "Everything you hold in it" : `${pct(t.part)} of what you hold in it. Keep the rest`}</p>`;
    const by = buy ? `Copy by ${desk.deadline(t.fill)}` : t.fill && !desk.past(t.fill) ? `Copy by ${desk.deadline(t.fill)}` : "Stays here until you mark it";
    return `<li class="stack" data-stack="${esc(t.id)}"><article class="ticket paper" aria-label="${head}">
<div class="t1"><b>${head}</b><span>${by}</span></div><p class="who">${esc(t.name)}. From ${esc(maker(t))}</p>
<div class="big">${money}${buy && t.skip ? `<p class="small">Skip it if the price is above ${usd(t.skip)}</p>` : ""}</div>
<dl class="fields">${buy && t.sure != null ? `<div><dt>How sure</dt><dd>${sure(t.sure)}<span class="quiet">Sets the size of the trade. It isn't a chance of being right</span></dd></div>` : ""}
${buy && t.who[0] === "rider" && t.who.length === 1 ? `<div><dt>Size</dt><dd>An equal slot, the same for each of the Rider's 10 stocks</dd></div>` : ""}
${r ? `<div><dt>3 months</dt><dd>Buy ${r[0]}&ensp;Hold ${r[1]}&ensp;Sell ${r[2]}<br><span class="quiet">Normal is ${nn[0]}, ${nn[1]}, ${nn[2]}</span></dd></div>` : ""}
<div><dt>Why</dt><dd>${esc(t.why.join(". "))}.</dd></div>${t.worry.length ? `<div><dt>Worry</dt><dd>${esc(t.worry.join(". "))}.</dd></div>` : ""}</dl>
${practice(t.mode)}
<div class="perf">${asking ? `<form class="ask" data-form="price" data-id="${esc(t.id)}"><label for="price">What price did you get?</label><div class="row"><input class="price" id="price" name="price" type="number" inputmode="decimal" min="0.01" step="any" required value="${t.ref ? t.ref.toFixed(2) : ""}"><button class="btn main">${buy ? "Save my copy" : "Save my sale"}</button><button type="button" class="btn link" data-act="cancel">Cancel</button></div></form>`
      : `${buy && t.mine < .01 ? "" : `<button class="btn main" data-copy="${esc(t.id)}">${buy ? "I copied it" : "I sold it"}</button>`}<button class="btn" data-skip="${esc(t.id)}">Skip</button><button class="btn link" data-facts="${esc(t.id)}">See the facts</button>`}</div></article></li>`;
  }
  function sheet(k) {
    const copied = k.status === "copied", slide = ui.slide === k.id ? "slide" : "";
    const n = copied ? (k.usd / k.price) : 0;
    return `<li class="stack marked"><article class="ticket paper" style="padding-bottom:12px"><div class="t1"><b>${k.side === "buy" ? "Buy" : "Sell"} ${esc(k.sym)}</b><span>${copied ? (k.side === "buy" ? "Copied" : "Sold") : "Skipped"}</span></div><p class="who">${esc(k.name)}</p></article>
<div class="sheet paper ${copied ? "" : "skip"} ${slide}">${copied ? `<p class="amount">${usd(k.usd)}</p><p>${k.side === "buy" ? "Bought" : "Sold"} ${n.toFixed(4)} shares at ${usd(k.price)} on ${nice(k.day)}</p>` : `<p>You skipped this one.</p>`}<button class="btn link" data-undo="${esc(k.id)}">Undo</button></div></li>`;
  }
  function slip(x) {
    const {t, k, status} = x, ai = t.ai, side = t.side === "buy" ? "Buy" : "Sell";
    const word = {copied: t.side === "sell" ? "Sold" : "Copied", skipped: "Skipped", expired: "Expired", none: "Nothing to do", idle: "On hold"}[status];
    const did = !ai ? "" : ai.status === "filled" ? `The AI ${t.side === "buy" ? "bought" : "sold"} at ${usd(ai.price)}` : ai.status === "open" ? "The AI's order is still open" : ai.status === "above the skip price" ? `The AI skipped it too: ${usd(ai.price)} was above the skip price` : `The AI's order: ${esc(ai.status)}`;
    const mine = k?.status === "copied" ? `You: ${usd(k.usd)} at ${usd(k.price)}. ` : status === "none" ? "You never copied this one. " : "";
    return `<li class="${status}"><div><b>${side} ${esc(t.sym)}</b> ${word}<small>${nice(x.at)}. ${mine}${did}</small></div>${k ? `<button class="link" data-undo="${esc(k.id)}" aria-label="Undo ${side} ${esc(t.sym)}">Undo</button>` : ""}</li>`;
  }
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
${buys.length ? `<section aria-label="To buy"><ul>${buys.map(ticket).join("")}</ul></section>` : ""}${empty}
${budgetCard()}
${old.length ? `<section><h2>Past tickets</h2><ul class="slips">${old.slice(0, ui.more).map(slip).join("")}</ul>${old.length > ui.more ? `<button class="btn" data-act="more">Show more</button>` : ""}</section>` : ""}`;
  }
  function budgetCard() {
    const a = desk.inUse("long"), b = desk.inUse("short"), left = Math.max(0, S().budget - a - b);
    return `<section class="panel"><h2>${usd(left)} of your ${usd(S().budget, S().budget % 1 ? 2 : 0)} isn't in picks</h2><p class="small quiet">It can stay in cash or in an S&amp;P 500 fund. ${a && b ? `${usd(a)} is in long term and ${usd(b)} in short term.` : ""} Your score counts it as ${S().park === "fund" ? "sitting in the fund" : "cash"}. You can change that in Settings.</p></section>`;
  }
  function roundCard(r) {
    if (!r) {
      const now = desk.current();
      if (D.modes.short.list?.wait) return `<section class="panel"><h2>Short term is waiting</h2><p>The S&amp;P 500 fund is lower than it was 24 months ago. After a fall like that, riding winners has lost badly, so the AI's money waits in the fund. You can start a round when it holds stocks again.</p></section>`;
      return `<section class="panel"><h2>Start a round</h2><p>You get buy tickets for the AI's ${now.length} current stocks${now.length ? `: ${now.map(x => esc(x.sym)).join(", ")}` : ""}. When the round ends, you get tickets to sell them.</p>
<p style="margin-top:12px;font-weight:600">How long?</p><div class="row" style="margin-top:8px">${D.limits.rounds.map(n => `<button class="btn" data-round="${n}">${plural(n, "month")}</button>`).join("")}<button class="btn" data-round="0">No end date</button></div>
<details><summary>See the odds first</summary>${times()}${odds("short")}${oddsNote}</details></section>`;
    }
    const x = desk.roundResult(r), over = x.done && (x.copied || desk.winding(r)), row = (n, v, extra = "") => `<tr><th scope="row">${n}</th><td>${dir(v)}</td><td>${extra}</td></tr>`;
    const table = `<table style="margin-top:8px"><thead><tr><th scope="col">Who</th><th scope="col">Change</th><th scope="col"><span class="vh">Money</span></th></tr></thead><tbody>${row("You", x.me, `${x.dollars < 0 ? "−" : "+"}${usd(Math.abs(x.dollars))}`)}${row("The AI", x.ai)}${row("S&amp;P 500 fund", x.fund)}</tbody></table>`;
    if (over) return `<section class="panel"><h2>Your round is over</h2><p>${nice(r.start, 1)} to ${nice(r.end && r.end < desk.eastern().day ? r.end : desk.eastern().day, 1)}. ${x.copied ? `You copied ${plural(x.copied, "stock")}.` : "You didn't copy any stocks."}</p>${table}<p class="small quiet" style="margin:8px 0">One round is mostly luck, good or bad.</p><button class="btn main" data-act="closeround">Finish this round</button></section>`;
    return `<section class="panel"><h2>${r.months ? `${r.months}-month round` : "Round with no end date"}</h2><p class="small quiet">Started ${nice(r.start, 1)}.${r.end ? ` Ends ${nice(r.end, 1)}.` : ""} ${desk.winding(r) ? "It only sells now." : r.end ? "On the last Saturday before that, you get tickets to sell everything you copied in it." : ""}</p>${x.copied ? `<details><summary>How it's going</summary>${table}</details>` : ""}${desk.winding(r) ? "" : `<button class="btn link" data-act="stopround">End it now</button>`}</section>`;
  }

  /* ---- scoreboard ---- */
  function board() { return `<div class="head"><h1 tabindex="-1">Scoreboard</h1></div>${boardBody(false)}`; }
  function boardData() {
    const m = D.modes[S().mode], me = desk.myLine(S().mode), mine = me && ui.since !== "ai" && me.days.length > 1;
    let days = m.days_line, ai = m.ai, fund = m.fund, line = null;
    if (mine) {
      const k = days.findIndex(d => d >= me.days[0]), a = ai[Math.max(0, k - 1)], f = fund[Math.max(0, k - 1)];
      days = days.slice(k); ai = ai.slice(k).map(x => x / a * 100); fund = fund.slice(k).map(x => x / f * 100);
      const by = new Map(me.days.map((d, i) => [d, me.line[i]])); line = days.map(d => by.get(d) ?? null);
    }
    return {days, ai, fund, me: line, mine, has: !!me && me.days.length > 1};
  }
  const drop = x => { let top = -1e9, d = 0; for (const v of x) if (v != null) { top = Math.max(top, v); d = Math.max(d, 1 - v / top); } return d; };
  function boardBody(side) {
    const m = D.modes[S().mode], k = S().mode;
    if (!m.opened) return `<section class="panel">${side ? "<h2>Scoreboard</h2>" : ""}<p>The practice account opens with its first trades. The score starts then, at 100 for everyone.</p></section>`;
    const b = boardData(), z = x => x[x.length - 1], act = b.me && z(b.me);
    const rows = [["The AI", z(b.ai), drop(b.ai)], ...(b.me ? [["You", act, drop(b.me)]] : []), ["S&amp;P 500 fund", z(b.fund), drop(b.fund)]];
    const halves = Object.entries(m.halves).map(([h, x]) => [h === "rider" ? "The Rider's half" : h === "analysts" ? "The analysts' half" : null, x]).filter(x => x[0]);
    const pick = (x, i) => `<tr><th scope="row">${x[0]}</th><td>${z(x[1]).toFixed(1)}</td><td>${(drop(x[1]) * 100).toFixed(0)}%</td></tr>`;
    return `<section class="panel">${side ? "<h2>Scoreboard</h2>" : `<h2>${NAME[k]}</h2>`}<p class="small quiet">Practice results since ${nice(b.days[0], 1)}. Everyone starts at 100.${m.days < 252 ? " Less than a year of results is mostly luck." : ""}</p>
${b.has ? `<div class="seg" style="margin:10px 0" role="group" aria-label="Start of the chart"><button data-since="auto" aria-pressed="${ui.since !== "ai"}">Since my first copy</button><button data-since="ai" aria-pressed="${ui.since === "ai"}">Since the AI started</button></div>` : ""}
<div class="chart" data-chart="board"></div>
<table style="margin-top:10px"><thead><tr><th scope="col">Score</th><th scope="col">Now</th><th scope="col">Biggest drop</th></tr></thead><tbody>${rows.map(r => `<tr><th scope="row">${r[0]}</th><td>${r[1] == null ? "" : r[1].toFixed(1)}</td><td>${(r[2] * 100).toFixed(0)}%</td></tr>`).join("")}</tbody></table>
<details><summary>See the numbers behind the chart</summary><div class="scroll" tabindex="0" role="region" aria-label="Scores by date"><table><thead><tr><th scope="col">Date</th><th scope="col">AI</th>${b.me ? "<th scope=col>You</th>" : ""}<th scope="col">Fund</th></tr></thead><tbody>${b.days.map((d, i) => (b.days.length - 1 - i) % 5 ? "" : `<tr><th scope="row">${nice(d, 1)}</th><td>${b.ai[i].toFixed(1)}</td>${b.me ? `<td>${b.me[i] == null ? "" : b.me[i].toFixed(1)}</td>` : ""}<td>${b.fund[i].toFixed(1)}</td></tr>`).reverse().join("")}</tbody></table></div></details></section>
<section class="panel"><h2>Which part is working</h2><table><thead><tr><th scope="col">Since the AI started</th><th scope="col">Now</th><th scope="col">Biggest drop</th></tr></thead><tbody>${halves.map(pick).join("")}${pick(["A typical random picker", m.random])}</tbody></table>
<p class="small quiet" style="margin-top:8px">Random pickers make the same trades on the same days with random stocks. The AI is ahead of ${pct(m.beats)} of them.</p></section>
${holdings(m, k)}`;
  }
  function holdings(m, k) {
    const mine = Object.values(desk.holdings(k)).sort((a, b) => b.worth - a.worth);
    return `${mine.length ? `<section class="panel"><h2>What you hold</h2><table><thead><tr><th scope="col">Stock</th><th scope="col">Worth</th><th scope="col">Change</th></tr></thead><tbody>${mine.map(p => `<tr><th scope="row"><b>${esc(p.sym)}</b> <span class="quiet small">${esc(p.name)}</span></th><td>${usd(p.worth)}</td><td>${dir(p.worth / p.cost - 1)}</td></tr>`).join("")}</tbody></table></section>` : ""}
<section class="panel"><h2>What the AI holds</h2><p class="small quiet">Practice account: ${usd(m.value, 0)}. ${pct(m.fund_part)} is in the S&amp;P 500 fund${m.cash_part > .004 ? ` and ${pct(m.cash_part)} in cash` : ""}.</p>
${m.holdings.length ? `<ul class="lines">${m.holdings.map(h => `<li><button class="idea" data-stock="${esc(h.sym)}"><span><b>${esc(h.sym)}</b> ${esc(h.name)}</span><span class="num">${pct(h.w, 1)}</span><span class="small quiet">${cap(WHO[h.half])}, since ${nice(h.since, 1)}</span><span class="num small">${dir(h.gain)}</span></button>${h.why.length ? `<p class="small">${esc(h.why.join(". "))}.</p>` : ""}</li>`).join("")}</ul>` : `<p style="margin-top:8px">No stocks right now. All of it is in the fund${m.cash_part > .004 ? " and cash" : ""}.</p>`}</section>`;
  }

  /* ---- ideas ---- */
  const rows = () => D.ideas?.rows || [];
  function ideaRow(r, i) {
    const o = r.o[1].map(x => hundred(x));
    return `<li><button class="idea" data-stock="${esc(r.s)}"><span><b>${i != null ? i + ". " : ""}${esc(r.s)}</b> ${esc(r.n)}</span><span class="num">${o[0]} / ${100 - o[0] - o[1]} / ${o[1]}</span><span class="small quiet">${esc(r.k)}${r.q && !r.q.ok ? ". Blocked by the skeptic" : ""}</span><span class="num small quiet">score ${r.z.toFixed(2).replace("-", "−")}</span></button></li>`;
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
<p class="small quiet" style="max-width:70ch">The three numbers are the chances to beat the S&amp;P 500, stay close to it, or trail it over 3 months. Normal is ${n[0]} / ${100 - n[0] - n[2]} / ${n[2]}. An honest ratio only leans a few points. A high place on this list is not a trade: only tickets are.</p>
<form role="search" style="margin:14px 0" data-form="none"><label for="q" class="vh">Find a stock</label><input id="q" type="search" placeholder="Find a stock by name or ticker" value="${esc(ui.query)}" autocomplete="off"></form>
${pins.length ? `<section class="panel"><h2>Your pins</h2><ul class="lines">${pins.map(r => ideaRow(r)).join("")}</ul></section>` : ""}<section class="panel" id="found">${found()}</section>`;
  }
  function openStock(sym, t) {
    const r = rows().find(x => x.s === sym), i = rows().indexOf(r), votes = D.report.votes, names = D.ideas?.analysts || [], held = ["long", "short"].flatMap(k => D.modes[k].holdings.filter(h => h.sym === sym));
    const label = {"21": "1 month", "63": "3 months", "252": "1 year"}, facts = r?.f?.length ? r.f : t?.facts || [];
    const bar = v => v == null ? `<span class="small quiet">No data</span>` : `<span class="track"><i class="${v < 0 ? "neg" : ""}" style="${v < 0 ? `right:50%;width:${-v / 3 * 50}%` : `left:50%;width:${v / 3 * 50}%`}"></i></span>`;
    const pin = S().pins.includes(sym), d = document.getElementById("dlg");
    d.innerHTML = `<div class="dlg"><div class="bar"><div style="margin-right:auto"><h2 style="font-size:22px" id="dt">${esc(sym)}</h2><p>${esc(r?.n || t?.name || "")}</p></div><button class="btn" data-act="close">Close</button></div>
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
    if (!d.open) d.showModal();
    d.scrollTop = 0;
  }
  const signedNum = x => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(1);

  /* ---- booms ---- */
  const STAGE = {Building: "Real work is growing and the crowd isn't there yet", Early: "Research is growing, business isn't yet", Crowded: "Already popular, or insiders and new shares are cashing in", Fading: "The excitement is dropping and so are the prices", Quiet: "Nothing unusual"};
  function booms() {
    const b = D.booms;
    if (!b.month) return `<h1 tabindex="-1">Booms</h1><div class="panel" style="margin-top:12px"><p>Themes are measured on the first Saturday of the month. This fills in after the first one.</p></div>`;
    const groups = Object.keys(STAGE).map(s => [s, b.themes.filter(t => t.stage === s)]).filter(g => g[1].length);
    return `<div class="head"><h1 tabindex="-1">Booms</h1><span class="quiet small">Measured ${nice(b.month, 1)}</span></div><p class="small quiet" style="max-width:70ch;margin-bottom:14px">In past data since 1963, industries that had doubled in a year beat the market over the next year only 45% of the time. So a boom alone is no reason to buy.</p>
${groups.map(([s, x]) => `<section class="panel"><h2>${s}</h2><p class="small quiet">${STAGE[s]}</p><ul class="lines">${x.map(t => `<li><details><summary>${esc(t.name)}</summary><h3>Evidence</h3>${t.evidence.length ? list(t.evidence) : `<p class="quiet">No source answered for this theme yet.</p>`}
<h3 style="margin-top:12px">Its companies</h3><ul class="bullets">${t.companies.map(([q, n, p]) => `<li><b>${esc(q)}</b> ${esc(n === q ? "" : n)}, about ${pct(p)} of its business</li>`).join("")}</ul>${t.past.length > 1 ? `<p class="small quiet" style="margin-top:10px">Before: ${runs(t.past)}</p>` : ""}</details></li>`).join("")}</ul></section>`).join("")}
<section class="panel"><h2>Suggested new themes</h2>${b.suggested.length ? `<p class="small quiet">Phrases that spread through new company filings. To follow one, add it to themes.toml.</p><ul class="bullets">${b.suggested.map(x => `<li><b>${esc(x.phrase)}</b>: ${x.companies} companies now, ${x.before} a year ago</li>`).join("")}</ul>` : `<p class="quiet">None this month.</p>`}</section>`;
  }
  const runs = p => { const o = []; for (const [m, s] of p) if (!o.length || o[o.length - 1][1] !== s) o.push([m, s]); return o.map(([m, s]) => `${s} from ${MONTHS[+m.slice(5, 7) - 1]} ${m.slice(0, 4)}`).join(", "); };

  /* ---- report card ---- */
  function report() {
    const r = D.report, start = !r.days, h = r.horizon, line = r.votes_line, first = line[0]?.votes || r.votes, order = Object.keys(r.votes).sort((a, b) => r.votes[b] - r.votes[a]);
    const table = (cap, head, body) => `<table><caption class="vh">${cap}</caption><thead><tr>${head.map(x => `<th scope="col">${x}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table>`;
    const groups = [...new Set(D.exams.rows.map(x => x.group))], RULE = {data: "Too little data", price: "Price too low", buyout: "Buyout signed", trouble: "Late filing or auditor trouble", offering: "New shares offered", chatter: "Far more posts than normal", jump: "Jumped with no report", earnings: "Earnings report soon", officers: "Officers selling", short: "Many shares sold short"};
    const ok = {ok: "Working", down: "Down", off: "Off", waiting: "Waiting", never: "Not tried yet", demo: "Sample data"};
    return `<div class="head"><h1 tabindex="-1">Report card</h1></div><div class="cols">
<section class="panel"><h2>Is it skill?</h2><dl class="facts" style="margin-top:8px"><div><dt>Chance of real skill</dt><dd>${pct(r.chance)}<small class="quiet">${start ? "Starting guess, not measured" : r.days < 252 ? "Still mostly the starting guess of 75%" : "From graded days"}</small></dd></div>
<div><dt>Days graded</dt><dd>${r.days}<small class="quiet">A day is graded after ${h} trading days</small></dd></div><div><dt>Average daily score</dt><dd>${r.ic == null ? "None yet" : signedDec(r.ic)}<small class="quiet">0 is no skill. A steady 0.04 would be very good</small></dd></div>
<div><dt>Predictions written down</dt><dd>${r.predictions}<small class="quiet">${r.late ? `${r.late} were late, so they don't count` : "One for each trading day"}</small></dd></div></dl></section>
<section class="panel"><h2>Do the chances come true?</h2>${r.calibration.length ? `<p class="small quiet">Stocks grouped by the buy chance they were given. The two numbers should be close.</p>${table("Buy chances against what happened", ["Stocks graded", "Given", "Really won"], r.calibration.map(c => `<tr><th scope="row">${c[1].toLocaleString()}</th><td>${pct(c[2])}</td><td>${pct(c[3])}</td></tr>`).join(""))}` : `<p>The first grades come ${h} trading days after the first run. Until then there's nothing to show.</p>`}</section>
<section class="panel"><h2>Votes over time</h2><p class="small quiet">Each analyst earns or loses votes by its own record, at most 2 points a month.</p><div class="votes" style="margin-top:10px">${order.map(a => `<div><p class="small">${esc(D.names[a])}</p><p><b>${Math.round(r.votes[a])}</b> <span class="small quiet">started at ${Math.round(first[a] || 0)}</span></p>${line.length > 1 ? spark(line.map(x => x.votes[a] || 0), esc(D.names[a])) : ""}</div>`).join("")}</div></section>
<section class="panel"><h2>Mistakes</h2>${r.losing ? `<ul class="bullets">${r.look.map(x => `<li>${esc(x)}</li>`).join("")}</ul>${table("Why trades lost", ["Reason", "Trades"], Object.entries(r.tags).sort((a, b) => b[1] - a[1]).map(([k, n]) => `<tr><th scope="row">${esc(k)}</th><td>${n}</td></tr>`).join(""))}` : `<p>No losing trades have been sorted yet.</p>`}
${r.mistakes.length ? `<details><summary>Trades that ended behind the fund</summary><div class="scroll" tabindex="0" role="region" aria-label="Trades behind the fund">${table("Trades behind the fund", ["Stock", "It", "Fund", "Reason"], r.mistakes.map(m => `<tr><th scope="row">${esc(m.sym)}<br><span class="small quiet">${nice(m.at)}</span></th><td>${signed(m.gain)}</td><td>${signed(m.fund_gain)}</td><td>${esc(m.tag || (m.gain >= 0 ? "Made money, but less than the fund" : "Not sorted yet"))}</td></tr>`).join(""))}</div></details>` : ""}</section>
<section class="panel"><h2>Did the skeptic help?</h2>${r.skeptic.some(x => x.graded) ? `<p class="small quiet">What the stocks it warned about did over the next 3 months, compared with the fund. Below zero means that the warning helped.</p>${table("The skeptic's rules", ["Warning", "Times", "After"], r.skeptic.map(x => `<tr><th scope="row">${esc(RULE[x.rule] || x.rule)}</th><td>${x.fired}</td><td>${x.after == null ? "Too early" : signed(x.after)}</td></tr>`).join(""))}` : `<p>It takes ${h} trading days to tell.</p>`}</section>
<section class="panel"><h2>The economy reader</h2><p>${D.warnings.length ? `${plural(D.warnings.length, "warning")} on: ${esc(D.warnings.join(". "))}.` : "No warnings are on."}</p><p>So far its cash has ${Math.abs(r.econ) < .5 ? "made no difference" : r.econ > 0 ? `saved the practice account ${usd(r.econ, 0)}` : `cost the practice account ${usd(-r.econ, 0)}`}.</p></section>
<section class="panel"><h2>The shadow brain</h2><p>${r.in_charge === "trained" ? "The trained price brain is in charge, and the voting analysts are the shadow." : "The voting analysts are in charge, and a trained price brain is the shadow."} ${r.challenger?.days && r.challenger.ready === false ? `It has ${r.challenger.days} of the 126 graded days it needs before it can be compared.` : r.challenger?.days ? `It has been compared on ${plural(r.challenger.days, "day")}. ${r.challenger.wins ? "It did clearly better, so it takes over at the next monthly review." : "It hasn't clearly beaten the brain in charge."}` : "It makes predictions but never trades. It needs 126 graded days before it can be compared."}</p>${Object.keys(r.research).length ? `<p class="small quiet">New ideas tried: ${Object.values(r.research).reduce((a, b) => a + b, 0)}. Passed on to shadow tests: ${r.found.length}.</p>${r.found.length ? `<ul class="bullets">${r.found.map(x => `<li>${esc(x.words)}. <span class="quiet">${esc(x.why)}. ${x.votes ? `It has ${x.votes} votes` : "No votes yet"}.</span></li>`).join("")}</ul>` : ""}` : ""}</section>
<section class="panel"><h2>Past-data tests</h2><p class="small quiet">These use old prices, not live results. More than ${D.exams.tried_before.toLocaleString()} recipes were tried, and the best of many tries is usually luck.</p>${groups.map(g => `<details><summary>${esc(g)}</summary><ul class="lines">${D.exams.rows.filter(x => x.group === g).map(x => `<li><b>${esc(x.name)}</b><p class="small">${esc(x.result)}.</p><p class="small quiet">${esc(x.say)}.</p></li>`).join("")}</ul></details>`).join("")}</section>
<section class="panel"><h2>Sources</h2>${table("Every source", ["Source", "Status"], D.health.map(x => `<tr><th scope="row">${esc(x.name)}<br><span class="small quiet">${esc(x.used)}</span></th><td>${x.status === "down" ? `<b class="down">${ok.down}</b>` : `<span style="white-space:nowrap">${ok[x.status] || esc(x.status)}</span>`}${x.note && !D.demo ? `<br><span class="small quiet">${esc(x.note)}</span>` : ""}</td></tr>`).join(""))}</section></div>`;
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
<section class="panel"><h2>My mode</h2>${seg("mode", [["short", "Short term"], ["long", "Long term"]], s.mode)}<p class="small quiet" style="margin-top:8px">Switching never sells anything. Sell tickets for stocks that you copied in the other mode keep coming.</p>
<p style="margin-top:10px">${r ? `Your round ${r.end ? `ends ${nice(r.end, 1)}` : "has no end date"}.` : "No short-term round is running."}</p>${r && !desk.winding(r) ? `<p class="small quiet">Change how long it lasts, counted from ${nice(r.start, 1)}:</p>${seg("round", [...L.rounds.map(n => [String(n), plural(n, "month")]), ["0", "No end"]], String(r.months || 0))}` : ""}
<details><summary>See the odds for both</summary>${times()}<div class="cards">${odds("short")}${odds("long")}</div>${oddsNote}</details></section>
<section class="panel"><h2>Look</h2>${seg("look", [["auto", "Same as my device"], ["light", "Light"], ["dark", "Dark"]], s.look)}</section>
<section class="panel"><h2>Backup</h2><p class="small quiet">What you mark lives in this browser only. It isn't sent anywhere and doesn't follow you to another device.${s.backup ? ` Last backup: ${nice(s.backup, 1)}.` : ""}</p><div class="row" style="margin-top:10px"><button class="btn" data-act="backup">Save a backup</button><label class="btn" style="display:inline-flex;align-items:center" for="restore" tabindex="0" role="button">Restore a backup</label><input id="restore" type="file" accept="application/json,.json" class="vh" tabindex="-1"></div>${ui.restore ? `<p style="margin-top:8px" role="alert">${esc(ui.restore)}</p>` : ""}</section>
${online ? `<section class="panel"><h2>This page's lock</h2><p class="small quiet">If you let this device remember the key, anyone who can open this browser can open the page.</p><button class="btn" data-act="forget" style="margin-top:8px">Forget the key on this device</button></section>` : ""}
<section class="panel"><h2>What the AI isn't allowed to do</h2>${list([`Put more than ${pct(L.position)} of the long-term account in one of the analysts' stocks, ${pct(L.theme)} in one theme, or ${pct(L.sector)} in one sector`, "Change these limits, even when it learns", `Buy stocks under ${usd(L.min_price)}, leveraged funds, options or crypto, or bet that a stock will fall`, "Connect to a brokerage or place a real order", "Change or delete an old prediction or practice trade", L.x_usd ? `Spend more than ${usd(L.x_usd, 0)} a month on tweets` : "Spend money. Paid sources are off"])}</section>
<section class="panel"><h2>About</h2><p>StockPrediction is a learning project and not financial advice. A practice account proves nothing in its first months. Copy a trade only with money that you can afford to lose.</p><p class="small quiet" style="margin-top:8px">Made ${when(D.made_at.slice(0, 16))} Eastern. Version ${esc(D.version)}.</p></section></div>`;
  }

  /* ---- line chart ---- */
  function charts() { document.querySelectorAll("[data-chart]").forEach(el => { const b = boardData(); if (b.days.length) lines(el, b); }); }
  function lines(el, b) {
    const W = Math.max(260, el.clientWidth), H = W < 500 ? 230 : 280, R = 84, L = 34, T = 8, B = 24, n = b.days.length;
    const series = [["AI", b.ai, "ai"], ...(b.me ? [["You", b.me, "me"]] : []), ["S&P 500", b.fund, "fund"]], all = series.flatMap(s => s[1]).filter(x => x != null);
    let lo = Math.min(...all, 98), hi = Math.max(...all, 102);
    const step = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500].find(s => (hi - lo) / s <= 5) || 1000;
    lo = Math.floor(lo / step) * step; hi = Math.ceil(hi / step) * step;
    const x = i => L + (n < 2 ? 0 : i / (n - 1)) * (W - L - R), y = v => T + (hi - v) / (hi - lo) * (H - T - B);
    const path = v => { let d = "", on = false; v.forEach((a, i) => { if (a == null) { on = false; return; } d += `${on ? "L" : "M"}${x(i).toFixed(1)} ${y(a).toFixed(1)}`; on = true; }); return d; };
    const ends = series.map(([name, v]) => ({name, v: v[n - 1], y: y(v[n - 1] ?? 100)})).sort((a, c) => a.y - c.y);
    for (let i = 1; i < ends.length; i++) ends[i].y = Math.max(ends[i].y, ends[i - 1].y + 17);
    const over = ends[ends.length - 1].y - (H - B); if (over > 0) ends.forEach((e, i) => e.y = Math.min(e.y, H - B - 17 * (ends.length - 1 - i)));
    let grid = "", months = "", seen = null, lastX = -99;
    for (let v = lo; v <= hi + 1e-9; v += step) grid += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)" stroke-width="${v === 100 ? 1.5 : .7}"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
    b.days.forEach((d, i) => { const m = d.slice(0, 7); if (m !== seen) { if (seen && x(i) - lastX > 64 && x(i) < W - R - 20) { months += `<text x="${x(i)}" y="${H - 6}">${MONTHS[+m.slice(5) - 1]}${m.endsWith("-01") ? " " + m.slice(0, 4) : ""}</text>`; lastX = x(i); } seen = m; } });
    el.innerHTML = `<p class="read quiet" aria-live="off"></p><svg viewBox="0 0 ${W} ${H}" height="${H}" tabindex="0" role="img" aria-label="Scores from ${nice(b.days[0], 1)} to ${nice(b.days[n - 1], 1)}. ${ends.map(e => `${esc(e.name)} ${e.v?.toFixed(1)}`).join(", ")}. The left and right arrow keys read one day at a time.">${grid}${months}
${[...series].reverse().map(([, v, c]) => `<path class="ln ${c}" d="${path(v)}"/>`).join("")}${ends.map(e => `<text class="end" x="${W - R + 7}" y="${e.y + 5}">${esc(e.name)}</text>`).join("")}<g class="cross" hidden><line y1="${T}" y2="${H - B}" stroke="var(--text)" stroke-width="1"/></g></svg>`;
    const svg = el.querySelector("svg"), read = el.querySelector(".read"), cross = el.querySelector(".cross");
    let i = n - 1;
    const show = (k, on = true) => { i = Math.max(0, Math.min(n - 1, k)); read.innerHTML = `<span>${nice(b.days[i], 1)}</span>${series.map(([a, v]) => v[i] == null ? "" : `<span>${esc(a)} <b style="color:var(--text)">${v[i].toFixed(1)}</b></span>`).join("")}`;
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
  function setMode(m) { S().mode = m; ui.ask = null; ui.more = 12; }
  const TAKE = "[data-go],[data-mode],[data-pick],[data-copy],[data-skip],[data-undo],[data-facts],[data-stock],[data-pin],[data-round],[data-odds],[data-since],[data-set],[data-hush],[data-act]";
  document.addEventListener("click", e => {
    const b = e.target.closest(TAKE);
    if (!b) return;
    const d = b.dataset;
    ui.say = "";
    if (d.go) { ui.tab = d.go; ui.ask = null; ui.fresh.clear(); draw(); scrollTo(0, 0); focus("h1"); }
    else if (d.mode) { setMode(d.mode); ui.fresh.clear(); change(`[data-mode=${d.mode}]`); }
    else if (d.pick) { setMode(d.pick); change("h1"); scrollTo(0, 0); }
    else if (d.copy) { ui.ask = d.copy; draw(); const p = document.getElementById("price"); p?.focus({preventScroll: true}); p?.select(); }
    else if (d.skip) { const t = find(d.skip); if (!t) return; desk.mark(t, "skipped"); ui.fresh.add(t.id); ui.say = `Skipped ${t.sym}`; change(`[data-undo="${CSS.escape(t.id)}"]`); }
    else if (d.undo) { desk.undo(d.undo); ui.fresh.delete(d.undo); ui.say = "Undone"; change(`[data-stack="${CSS.escape(d.undo)}"] .btn`); }
    else if (d.facts) { const t = find(d.facts); if (t) openStock(t.sym, t.at ? t : null); }
    else if (d.stock) openStock(d.stock);
    else if (d.pin) { const p = S().pins, k = p.indexOf(d.pin); k < 0 ? p.push(d.pin) : p.splice(k, 1); save(); b.textContent = k < 0 ? "Unpin it" : "Pin it"; ui.repaint = true; }
    else if (d.round != null) { desk.startRound(+d.round); change("h1"); }
    else if (d.odds) { ui.odds = d.odds; const open = b.closest("details"); draw(); if (open) document.querySelectorAll("details").forEach(x => { if (x.querySelector("[data-odds]")) x.open = true; }); focus(`[data-odds="${d.odds}"]`); }
    else if (d.since) { ui.since = d.since; draw(); focus(`[data-since=${d.since}]`); }
    else if (d.set) { const [k, v] = d.set.split("|"); if (k === "mode") setMode(v); else if (k === "round") { const r = desk.round(); r.months = +v; r.end = +v ? months(r.start, +v) : null; } else S()[k] = v; change(`[data-set="${d.set}"]`); }
    else if (d.hush) { S().hush[d.hush] = desk.eastern().day; change("h1"); }
    else act(d.act, b);
  });
  function act(a) {
    if (a === "cancel") { const id = ui.ask; ui.ask = null; draw(); focus(`[data-copy="${CSS.escape(id)}"]`); }
    if (a === "more") { ui.more += 24; draw(); }
    if (a === "close") document.getElementById("dlg").close();
    if (a === "reload") location.reload();
    if (a === "stopround") { desk.round().stopped = true; change("h1"); }
    if (a === "closeround") { const r = desk.round(); r.closed = desk.eastern().day; r.result = desk.roundResult(r); change("h1"); }
    if (a === "forget") forget().then(() => location.reload());
    if (a === "backup") {
      S().backup = desk.eastern().day; save();
      const u = URL.createObjectURL(new Blob([JSON.stringify({app: "carbon-copy", saved: S()}, null, 1)], {type: "application/json"})), l = document.createElement("a");
      l.href = u; l.download = `carbon-copy-backup-${S().backup}.json`; l.click(); setTimeout(() => URL.revokeObjectURL(u), 1000); draw();
    }
  }
  document.addEventListener("submit", e => {
    e.preventDefault();
    const f = e.target, k = f.dataset.form;
    if (k === "price") {
      const t = find(f.dataset.id), p = parseFloat(f.price.value);
      if (!t || !(p > 0)) return;
      desk.mark(t, "copied", p); ui.ask = null; ui.slide = t.id; ui.fresh.add(t.id);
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
  document.getElementById("dlg").addEventListener("click", e => { if (e.target.id === "dlg") e.target.close(); });
  document.getElementById("dlg").addEventListener("close", () => { if (ui.repaint) { ui.repaint = false; draw(); } });
  /* the same page in another tab: take over what was marked there, so neither tab wipes the other's marks */
  addEventListener("storage", e => { if (e.key === storeKey && e.newValue) { desk = Desk(D, box.get(), clock); if (document.querySelector("dialog[open]") || ui.ask) ui.repaint = true; else draw(); } });
  let wide = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== wide) { wide = innerWidth; charts(); } });
  if (online) fetch("version.json", {cache: "no-store"}).then(r => r.json()).then(v => { if (v.made_at > D.made_at) { ui.newer = true; draw(); } }).catch(() => {});
  draw();
  document.body.dataset.ready = "1";
}
