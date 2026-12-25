"""The `carbon` command."""
import argparse
import os
import shutil
import sys
import webbrowser
from datetime import timedelta

from . import VERSION, cal, config, ledger

HELP = {"setup": "Get the free keys, check every source, and switch on the morning run", "run": "Do this morning's work now", "day": "Visit the open market: sell and buy what is due today, and add a point to the hourly graph", "open": "Open the app", "status": "Is it healthy? What is missing?",
        "pause": "Stop working until you resume", "resume": "Start again. Add 'rider' or 'short' to take off that brake", "demo": "Make a year of made-up trades and open it", "backtest": "Replay 20 years of real prices",
        "skilltest": "Prove that it can't fool itself", "research": "Try a few new ideas on 60 years of data", "times": "Test on 2 years of prices whether the time of day matters", "sells": "The same for selling", "train": "Refit the starting brain on all past prices", "publish": "Put the locked page online",
        "cloud": "Used by GitHub's computers: get the memory back, save it, or put the page on Vercel"}


class Busy(RuntimeError):
    pass


class OneAtATime:
    """Two runs at once could write the ledger twice, so the second one steps aside. The system frees the lock if a run dies."""

    def __enter__(self):
        self.f = open(config.data_dir("run.lock"), "w")
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Busy from None
        return self

    def __exit__(self, *a):
        self.f.close()


def store():
    from .store import Store
    return Store()


def app(s, cfg, now, demo=False):
    """Rebuild the app from the database. The locked page only exists if there is a good passphrase."""
    from . import appdata, page, publish
    return page.build(appdata.build(s, cfg, now, demo), None if demo else publish.phrase())


def watch(s, cfg, now, say=print, days=1):
    """Famous companies on their way to the stock market, and special offers. They're only shown, so nothing in here may ever stop a run."""
    from . import ipos, special
    for look, what in ((ipos.look, "companies that are about to open"), (special.look, "special offers")):
        try:
            look(s, cfg, now, say, days=days)
        except Exception as e:
            s.rollback()
            say(f"The look at {what} didn't work ({type(e).__name__}).")


def third(s, cfg, now, say=print):
    """The practice account that does nothing but special offers. Returns whether it wrote something down. It has its own money, so it may never stop a run either."""
    from . import offers
    try:
        return offers.step(s, cfg, now, say)
    except Exception as e:
        s.rollback()
        say(f"The practice account for special offers didn't work ({type(e).__name__}).")
        return False


def cmd_run(a):
    from . import history, publish, schedule
    from .gather import Gather
    from .odds import TooGoodToBeTrue
    from .run import Engine
    say = (lambda *x: None) if a.quiet else print
    cfg, now = config.load(), cal.now()
    with OneAtATime():
        s = store()
        bad = ledger.verify(s)
        if bad and not list(ledger.folder().glob("*.tmp")):
            print("The permanent record doesn't add up, so nothing was run: " + "; ".join(bad[:3]))
            return 2
        before = {r[0] for r in s.rows("SELECT id FROM orders")}
        g = Gather(s, cfg, now, say)
        try:
            state = Engine(s, cfg, now, g, say).run()
        except TooGoodToBeTrue as e:
            app(s, cfg, now)
            print(e)
            schedule.notify("StockPrediction stopped itself", "Something looked too good to be true. Open the app to see why.")
            return 3
        if state == "ok" and now.weekday() == 5 and history.ready():
            from . import research
            research.search(s, cfg, now, 6)                          # a few new ideas each quiet Saturday. Every try is written down
        watch(s, cfg, now, say)
        wrote = third(s, cfg, now, say)
        if state == "done" and not wrote and os.environ.get("GITHUB_OUTPUT"):      # tells GitHub that the memory is the same as before
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write("same=yes\n")
        files = app(s, cfg, now)
        new = [r for r in s.rows("SELECT id, side, fill_day FROM orders") if r[0] not in before]
        if new and state == "ok":
            schedule.notify("StockPrediction", f"{len(new)} new practice trade{'s' if len(new) > 1 else ''}. Open the app to see the tickets.")
        to = publish.settings()
        if to.get("auto") and len(files) > 1:
            why = publish.push(to["repo"])
            say("The online page is up to date." if why is None else f"The online page wasn't updated. {why}")
    say(f"The app is at {files[0]}")
    return 1 if state == "no_data" else 0


def cmd_day(a):
    from . import daytime
    from .sources import Finnhub
    cfg, now = config.load(), cal.now()
    with OneAtATime():
        s = store()
        if ledger.verify(s):
            print("The permanent record doesn't add up, so nothing was traded.")
            return 2
        why, got = daytime.visit(s, cfg, now, Finnhub(cfg))
        if why:
            print(why)
        if got and os.environ.get("GITHUB_OUTPUT"):                  # tells GitHub to save the memory. A look alone isn't saved
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write("traded=yes\n")
        if not why and os.environ.get("GITHUB_REPOSITORY"):
            from . import cloud
            cloud.hours(up=True)
        if got or not why:
            watch(s, cfg, now, days=4)                               # the morning run does this. Only if that hasn't worked for days
            app(s, cfg, now)


def cmd_open(a):
    f = config.home() / "out" / "carbon-copy.html"
    if not f.exists():
        app(store(), config.load(), cal.now())
    print(f)
    webbrowser.open(f.as_uri())


def cmd_demo(a):
    from . import demo
    from .store import Store
    home = config.home() / "data" / "demo"
    if home.exists():
        shutil.rmtree(home)                                         # made-up data only, in a folder of its own
    os.environ["CARBON_HOME"] = str(home)
    cfg, s = config.load(), Store()
    cfg["offers"]["on"] = True                                      # the sample app shows every part of the app, also the account that the owner hasn't started yet
    print("Making a year of made-up trades. This takes about a minute.")
    w, _ = demo.play(s, cfg, days=a.days, say=print)
    now = demo.mornings(w.days[-1], cal.as_date(w.days[-1]) + timedelta(1))[-1]
    f = app(s, cfg, now, demo=True)[0]
    print(f"Ledger check: {'fine' if not ledger.verify(s) else ledger.verify(s)}\nDemo page: {f}")
    if not a.no_open:
        webbrowser.open(f.as_uri())


def cmd_setup(a):
    from . import checks, history, model, publish, schedule
    if a.remove_schedule:
        print(schedule.remove() or "The morning run is off.")
        return 0
    cfg, s, env = config.load(), store(), config.ROOT / ".env"
    if not env.exists():
        shutil.copy(config.ROOT / ".env.example", env)
        os.chmod(env, 0o600)
        print(f"I made an empty file for your keys: {env}\n")
    todo = checks.missing_keys()
    if todo:
        print("1. Keys that are still missing. Open the file .env in any text editor and paste each one after its = sign.\n   Everything here is free, and StockPrediction also runs without the ones you skip.\n")
        for name, label, why, steps in todo:
            print(f"   {name}  ({label}: {why})")
            for k, x in enumerate(steps, 1):
                print(f"      {k}. {x}")
        print()
    else:
        print("1. All keys are there.\n")
    print("2. One real call to every source:")
    checks.check(cfg, s, cal.now())
    print("\n3. The language model that reads news (110 MB, once):")
    why = model.download()
    print(f"   {'Ready' if why is None else why + '. Until then a simple word list judges the tone'}")
    print("\n4. The list of companies and industries, and 20 years of old prices (500 MB, once):")
    if a.no_history:
        print("   Skipped")
    else:
        try:
            history.prepare()
            print("   Ready")
        except Exception as e:
            print(f"   It didn't work: {type(e).__name__}. Run carbon setup again later")
    print("\n5. The morning run, Tuesday to Saturday at 6:15 New York time:")
    if a.no_schedule:
        print("   Left off. Turn it on with: carbon setup")
    elif schedule.installed() and not a.yes:
        print("   Already on")
    elif a.yes or sys.stdin.isatty() and input("   Switch it on? (y/n) ").strip().lower().startswith("y"):
        print(f"   {schedule.install() or 'On. A missed run starts when the computer wakes up'}")
    else:
        print("   Left off")
    if not publish.phrase():
        print("\nFor the page on your phone, pick a passphrase, put it in .env, and run carbon publish.")
    print("\nNext: carbon run. The first time takes up to 2 hours, because the free price plan allows 5 calls a minute.")


def cmd_status(a):
    import json
    from . import appdata, model, schedule
    s, cfg = store(), config.load()
    st = s.get("status") or {}
    print(f"StockPrediction {VERSION}" + (", PAUSED" if s.get("paused") else ""))
    print(f"  Last run        {st.get('at', 'never')} ({st.get('state', 'no data yet')}){'. ' + st['text'] if st.get('text') else ''}")
    print(f"  Prices through  {st.get('data_day') or 'none yet'}")
    print(f"  Morning run     {'on GitHub' if os.environ.get('GITHUB_ACTIONS') else 'on' if schedule.installed() else 'off'}")
    print(f"  Tone reader     {'FinBERT' if model.ready() else 'word list (run carbon setup to get FinBERT)'}")
    bad = ledger.verify(s)
    print(f"  Ledger          {len(ledger.files())} files, {'every link checks out' if not bad else 'PROBLEM: ' + '; '.join(bad)}")
    for k, acc in (s.get("accounts") or {}).items():
        r = s.rows("SELECT body FROM marks WHERE mode=? ORDER BY day DESC LIMIT 1", (k,))
        if r:
            x = json.loads(r[0][0])
            n = acc.get("days", 0)
            print(f"  {'Long term' if k == 'long' else 'Short term':<15} AI ${x['value']:,.2f}, same money in the S&P 500 fund ${x['bench']:,.2f}, after {n} trading day{'' if n == 1 else 's'}")
            did = dict(s.rows("SELECT status, COUNT(*) FROM orders WHERE mode=? GROUP BY status", (k,)))
            print(f"                  Orders: {', '.join(f'{c} {w}' for w, c in sorted(did.items()))}")
            whole = [d for d in appdata.hours({k: [json.loads(b) | dict(day=d) for d, b in s.rows("SELECT day, body FROM marks WHERE mode=?", (k,))]})[k] if d["real"] and d["pts"][-1]["end"]]
            if whole:
                d = whole[-1]
                print(f"                  Hourly graph on {d['day']}{', a rough day' if d['rough'] else ''}: its last point was ${abs(d['pts'][-1]['v'] - d['real'][0]):,.2f} away from the official value, and ${abs(d['pts'][-1]['b'] - d['real'][1]):,.2f} for the fund")
        for h, half in acc["halves"].items():
            if half["brake"].get("out"):
                print(f"  BRAKE           {h} is in the fund." + (f" carbon resume {h} takes the brake off" if h != "analysts" else ""))
    own = s.get("offers")
    if own:
        print(f"  Special offers  " + (f"AI ${own['marks'][-1][1]:,.2f}, same money in the S&P 500 fund ${own['marks'][-1][2]:,.2f}, after {len(own['marks'])} trading day{'' if len(own['marks']) == 1 else 's'}"
                                       if own["marks"] else f"starts on {own['opens']} with ${own['start']:,}") + f". In {len(own['pos'])} offers now, {len(own['orders'])} orders waiting")
    if cfg["paid"]["x_monthly_usd"]:
        from .sources import X
        print(f"  Tweets          {X(cfg, store=s).left()} posts left this month")
    from .appdata import work
    w = work(s)
    if w:
        print(f"  Its last work, on prices through {w['day']}{' (written late, so it never counts as live)' if w['late'] else ''}")
        print(f"    {w['scored']:,} stocks scored of {w['looked']:,} looked at. On average {w['data']:.0%} of the votes had data")
        print("    Stocks each analyst could judge: " + ", ".join(f"{a} {x:.0%}" for a, x in w["analysts"].items()))
        print(f"    {w['books']:,} companies' financial reports, {w['filings']:,} filings read, {w['insiders']:,} insider trades, {w['stories']:,} news stories about {w['storied']:,} stocks, {w['posts']:,} posts")
        for k, x in w["waiting"].items():
            if x["fill"]:
                print(f"    Waiting orders, {k} term: {x['buys']} to buy for ${x['usd']:,}, {x['sells']} to sell. The biggest is ${x['most']:,}. They fill on {x['fill']}")
    print("  Sources")
    for r in s.rows("SELECT source, status, last_ok, note FROM health ORDER BY source"):
        print(f"    {r[0]:<14}{r[1]:<9}{(r[2] or 'never')[:10]:<12}{r[3]}")
    return 1 if bad else 0


def cmd_pause(a):
    s = store()
    s.set("paused", True)
    s.commit()
    app(s, config.load(), cal.now())
    print("Paused. Nothing runs until you type: carbon resume")


def cmd_resume(a):
    with OneAtATime():
        s, now = store(), cal.now()
        if a.what:
            mode = "long" if a.what == "rider" else "short"
            accs = s.get("accounts") or {}
            h = accs.get(mode, {}).get("halves", {}).get(a.what)
            if not h or not h["brake"].get("out"):
                print("That brake isn't on.")
                return 1
            fund = s.rows("SELECT body FROM marks WHERE mode=? ORDER BY day DESC LIMIT 1", (mode,))
            import json
            h["brake"], h["best"] = {}, h["index"] / json.loads(fund[0][0])["fund"]
            s.set("accounts", accs)
            text = f"You took the brake off {'the Rider' if a.what == 'rider' else 'short term'}. It picks stocks again on the first Saturday of the month."
            s.set("events", (s.get("events") or []) + [dict(at=now.isoformat(timespec="seconds"), day=str(now.date()), kind="brake", text=text)])
            ledger.append(s, now.date(), dict(made_at=now.isoformat(timespec="seconds"), version=VERSION, brake_off=a.what))
            print(text)
        s.set("paused", False)
        s.commit()
        app(s, config.load(), now)
    if not a.what:
        print("Running again. Missed days are caught up on the next run, and nothing is back-dated.")


def cmd_backtest(a):
    from . import backtest
    backtest.main()


def cmd_skilltest(a):
    from . import skilltest
    print(f"Made-up markets where the true skill is known, {a.runs} for each level:")
    bad = skilltest.verdict(skilltest.run(runs=a.runs))
    print("Passed" if not bad else "FAILED: " + "; ".join(bad))
    return 1 if bad else 0


def cmd_research(a):
    from . import research
    research.main(store(), config.load(), cal.now(), a.ideas)


def cmd_times(a):
    from . import lab_times
    lab_times.main(store(), config.load(), cal.now())


def cmd_sells(a):
    from . import lab_sells
    lab_sells.main(store(), config.load(), cal.now())


def cmd_train(a):
    from . import train
    train.main()


def cmd_publish(a):
    from . import publish
    repo = a.repo or publish.settings().get("repo")
    bad = publish.problems(repo)
    if bad:
        print("\n".join(bad))
        return 1
    if a.stop:
        publish.remember(auto=False)
        print("The page no longer updates by itself. To take it down, delete the repository on GitHub.")
        return 0
    print(f"This puts the locked page at {publish.address(repo)}\nAnyone can download it, but it can't be read without your passphrase. Your budget and the trades you copied are never in it.")
    if not a.yes and input("Go ahead? (y/n) ").strip().lower()[:1] != "y":
        print("Nothing was published.")
        return 1
    s = store()
    app(s, config.load(), cal.now())
    why = publish.push(repo)
    if why:
        print(why)
        return 1
    publish.remember(repo=repo, auto=True)
    print(f"Done. It updates after every morning run. If the address shows nothing, open https://github.com/{repo}/settings/pages and pick the gh-pages branch.")


def cmd_cloud(a):
    from . import cloud
    try:
        getattr(cloud, a.what)()
    except cloud.CloudError as e:
        print(e)
        return 1


def parser():
    p = argparse.ArgumentParser(prog="carbon", description="StockPrediction: a stock AI that trades practice money. It never touches a real account.")
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True, metavar="command")
    c = {k: sub.add_parser(k, help=h, description=h) for k, h in HELP.items()}
    c["run"].add_argument("--quiet", action="store_true", help="print only problems")
    c["demo"].add_argument("--days", type=int, default=252, help="trading days")
    c["demo"].add_argument("--no-open", action="store_true")
    c["setup"].add_argument("--yes", action="store_true", help="switch the morning run on without asking")
    c["setup"].add_argument("--no-schedule", action="store_true")
    c["setup"].add_argument("--no-history", action="store_true", help="skip the 500 MB of old prices")
    c["setup"].add_argument("--remove-schedule", action="store_true", help="switch the morning run off")
    c["skilltest"].add_argument("--runs", type=int, default=200)
    c["research"].add_argument("--ideas", type=int, default=12)
    c["resume"].add_argument("what", nargs="?", choices=["rider", "short"])
    c["cloud"].add_argument("what", choices=["start", "save", "page"])
    c["publish"].add_argument("--repo", help="like your-name/carbon-page")
    c["publish"].add_argument("--yes", action="store_true")
    c["publish"].add_argument("--stop", action="store_true", help="stop updating it after each run")
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        return globals()[f"cmd_{a.cmd}"](a) or 0
    except Busy:
        print("Another run is still working. Try again when it's done.")
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Everything finished so far is saved.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
