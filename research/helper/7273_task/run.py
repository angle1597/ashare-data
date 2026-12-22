#!/usr/bin/env python3
"""7273 acceptance: runner v2 timezone/stale/backdate fixes. No real
ledger/funnel/append touched; fake step scripts in a temp dir."""
import datetime as dt, hashlib, os, subprocess, sys, tempfile
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.join(HERE, "runner632_schedule_v2.py")
LEDGER = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def run(args):
    return subprocess.run([sys.executable, RUNNER] + args,
                          capture_output=True, text=True)


before = sha(LEDGER)
print("vm_local_now", dt.datetime.now().isoformat(timespec="seconds"),
      "shanghai_now", dt.datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"))
ok = total = 0


def check(name, cond, extra=""):
    global ok, total
    total += 1
    ok += bool(cond)
    print(name, "OK" if cond else "FAIL", extra)


# 1 timezone: scheduler instants in UTC must land in Shanghai windows
r = run(["--now-utc", "2026-12-23 01:10:00"])
check("utc0110_is_shanghai0910_preopen", r.returncode == 0 and "mode=preopen" in r.stdout)
r = run(["--now-utc", "2026-12-23 12:30:00"])
check("utc1230_is_shanghai2030_evening", r.returncode == 0 and "mode=evening" in r.stdout
      and "append forbidden" in r.stdout)
r = run(["--now-utc", "2026-12-23 01:25:00"])  # 09:25 Shanghai
check("utc0125_shanghai0925_refuse", r.returncode == 2 and "REFUSE" in r.stdout)
r = run(["--now", "2026-12-23 17:40:00"])
check("shanghai1740_refuse", r.returncode == 2)

with tempfile.TemporaryDirectory() as td:
    cand = os.path.join(td, "candidates632.csv")
    marker = os.path.join(td, "append_called.txt")

    def fake(name, body):
        p = os.path.join(td, name)
        open(p, "w").write(body)
        return p

    append_fake = fake("append_fake.py",
                       "import sys\nopen(%r,'w').write(' '.join(sys.argv))\n" % marker)
    # 2 stale candidates: funnel writes nothing (zero-row morning)
    funnel_zero = fake("funnel_zero.py", "print('zero rows, writes nothing')\n")
    open(cand, "w").write("line,signal_date,code,note\n632,2026-12-23,000001,stale\n")
    r = run(["--now", "2026-12-23 09:10:00", "--apply", "--funnel", funnel_zero,
             "--append", append_fake, "--candidates", cand])
    check("stale_candidates_cleared_append_skipped",
          r.returncode == 0 and not os.path.exists(marker)
          and open(cand).read().strip() == "line,signal_date,code,note",
          r.stdout.strip().splitlines()[-1] if r.stdout else "")
    # 3 slow funnel crossing 09:25: abort, no backdated append
    funnel_slow = fake("funnel_slow.py",
                       "import sys,time\ntime.sleep(3)\n"
                       "out=sys.argv[sys.argv.index('--candidates-out')+1]\n"
                       "open(out,'w').write('line,signal_date,code,note\\n632,2026-12-23,000001,x\\n')\n")
    r = run(["--now", "2026-12-23 09:24:58", "--apply", "--funnel", funnel_slow,
             "--append", append_fake, "--candidates", cand])
    check("slow_funnel_crossing_0925_aborts",
          r.returncode == 2 and "ABORT" in r.stdout and not os.path.exists(marker))
    # 4 normal preopen: append called, recorded_at stamped at append start
    funnel_one = fake("funnel_one.py",
                      "import sys\nout=sys.argv[sys.argv.index('--candidates-out')+1]\n"
                      "open(out,'w').write('line,signal_date,code,note\\n632,2026-12-23,000001,x\\n')\n")
    r = run(["--now", "2026-12-23 09:10:00", "--apply", "--funnel", funnel_one,
             "--append", append_fake, "--candidates", cand])
    called = open(marker).read() if os.path.exists(marker) else ""
    check("normal_preopen_append_stamped",
          r.returncode == 0 and "--recorded-at 2026-12-23 09:10:0" in called, called)
    # 5 evening never appends even with stale candidate file present
    os.remove(marker)
    r = run(["--now", "2026-12-23 20:30:00", "--apply", "--funnel", funnel_zero,
             "--append", append_fake, "--candidates", cand])
    check("evening_never_appends", r.returncode == 0 and not os.path.exists(marker))

print(f"cases {ok}/{total}")
rows = open(LEDGER, encoding="utf-8").read().strip().splitlines()
print("ledger rows", len(rows) - 1, "sha before", before[:12],
      "after", sha(LEDGER)[:12], "unchanged", before == sha(LEDGER))
sys.exit(0 if ok == total else 1)
