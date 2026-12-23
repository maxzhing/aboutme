"""Runs `carbon run` by itself, Tuesday to Saturday at 6:15 in the morning New York time. A missed run starts when the computer wakes."""
import os
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from . import cal, config

NAME = "carbon-copy"


def program():
    return [sys.executable, "-m", "engine.cli", "run", "--quiet"]


def local_times():
    """6:15 AM New York time on this computer's clock. Two times if the two places change their clocks on different days. Running twice is harmless."""
    y = cal.now().year
    out = set()
    for m in (1, 3, 4, 7, 10, 11):
        for d in (2, 15, 28):
            t = datetime(y, m, d, 6, 15, tzinfo=cal.ET)
            here = t.astimezone()
            out.add(((here.date() - t.date()).days, here.hour, here.minute))
    return sorted(out)


def plist():
    times = "".join(f"<dict><key>Weekday</key><integer>{(w + s) % 7}</integer><key>Hour</key><integer>{h}</integer><key>Minute</key><integer>{m}</integer></dict>" for w in range(2, 7) for s, h, m in local_times())
    args = "".join(f"<string>{escape(a)}</string>" for a in program())
    log = escape(str(config.data_dir("logs") / "schedule.txt"))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>Label</key><string>{NAME}</string><key>ProgramArguments</key><array>{args}</array><key>WorkingDirectory</key><string>{escape(str(config.ROOT))}</string>
<key>StartCalendarInterval</key><array>{times}</array><key>RunAtLoad</key><true/><key>StandardOutPath</key><string>{log}</string><key>StandardErrorPath</key><string>{log}</string></dict></plist>
"""


def systemd():
    args = " ".join(f'"{a}"' for a in program())
    service = f"[Unit]\nDescription=StockPrediction morning run\n[Service]\nType=oneshot\nWorkingDirectory={config.ROOT}\nExecStart={args}\n"
    timer = "[Unit]\nDescription=StockPrediction, Tuesday to Saturday\n[Timer]\nOnCalendar=Tue..Sat 06:15 America/New_York\nPersistent=true\n[Install]\nWantedBy=timers.target\n"
    return service, timer


def task_xml():
    days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    trig = "".join(f"<CalendarTrigger><StartBoundary>2026-01-01T{h:02d}:{m:02d}:00</StartBoundary><Enabled>true</Enabled><ScheduleByWeek><WeeksInterval>1</WeeksInterval><DaysOfWeek>"
                   + "".join(f"<{days[(w + s) % 7]}/>" for w in range(2, 7)) + "</DaysOfWeek></ScheduleByWeek></CalendarTrigger>" for s, h, m in local_times())
    a = program()
    exe = a[0].replace("python.exe", "pythonw.exe")                     # no black window in the morning
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task"><Triggers>{trig}<LogonTrigger><Enabled>true</Enabled><Delay>PT2M</Delay></LogonTrigger></Triggers>
<Settings><StartWhenAvailable>true</StartWhenAvailable><DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries><RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
<MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy><ExecutionTimeLimit>PT4H</ExecutionTimeLimit></Settings>
<Actions><Exec><Command>{escape(exe)}</Command><Arguments>{escape(' '.join(a[1:]))}</Arguments><WorkingDirectory>{escape(str(config.ROOT))}</WorkingDirectory></Exec></Actions></Task>
"""


def places():
    h = Path.home()
    return {"Darwin": [h / "Library/LaunchAgents" / f"{NAME}.plist"], "Linux": [h / ".config/systemd/user" / f"{NAME}.service", h / ".config/systemd/user" / f"{NAME}.timer"],
            "Windows": [config.data_dir("cache") / "schedule.xml"]}.get(platform.system(), [])


def _do(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    return None if r.returncode == 0 else (r.stderr or r.stdout).strip()[:300] or f"{args[0]} failed"


def install():
    """Returns None, or what went wrong."""
    f, s = places(), platform.system()
    if not f:
        return f"Automatic runs aren't built for {s}"
    f[0].parent.mkdir(parents=True, exist_ok=True)
    try:
        if s == "Darwin":
            f[0].write_text(plist())
            _do("launchctl", "bootout", f"gui/{os.getuid()}/{NAME}")
            return _do("launchctl", "bootstrap", f"gui/{os.getuid()}", str(f[0]))
        if s == "Linux":
            for path, text in zip(f, systemd()):
                path.write_text(text)
            return _do("systemctl", "--user", "daemon-reload") or _do("systemctl", "--user", "enable", "--now", f"{NAME}.timer")
        f[0].write_text(task_xml(), encoding="utf-16")
        return _do("schtasks", "/Create", "/F", "/TN", NAME, "/XML", str(f[0]))
    except OSError as e:
        return str(e)


def remove():
    s = platform.system()
    if s == "Darwin":
        _do("launchctl", "bootout", f"gui/{os.getuid()}/{NAME}")
    elif s == "Linux":
        _do("systemctl", "--user", "disable", "--now", f"{NAME}.timer")
    elif s == "Windows":
        return _do("schtasks", "/Delete", "/F", "/TN", NAME)
    for f in places():
        f.unlink(missing_ok=True)
    return None


def installed():
    if platform.system() == "Windows":
        return _do("schtasks", "/Query", "/TN", NAME) is None
    return bool(places()) and places()[-1].exists()


def notify(title, text):
    """A desktop message. If the computer can't show one, nothing is lost."""
    s = platform.system()
    try:
        if s == "Darwin":
            subprocess.run(["osascript", "-e", "on run a", "-e", "display notification (item 2 of a) with title (item 1 of a)", "-e", "end run", title, text], capture_output=True, timeout=10)
        elif s == "Linux":
            subprocess.run(["notify-send", title, text], capture_output=True, timeout=10)
        elif s == "Windows":
            ps = ("Add-Type -AssemblyName System.Windows.Forms;$n=New-Object System.Windows.Forms.NotifyIcon;$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;"
                  "$n.ShowBalloonTip(10000,$env:CARBON_T,$env:CARBON_M,'Info');Start-Sleep 11;$n.Dispose()")
            subprocess.Popen(["powershell", "-NoProfile", "-Command", ps], env={**os.environ, "CARBON_T": title, "CARBON_M": text}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        pass
