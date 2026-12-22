#!/usr/bin/env python3
"""7279 acceptance: 548 candidate producer + settle_all_v3 548 entry gate."""
import datetime as dt, hashlib, os, subprocess, sys, tempfile
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import funnel548_candidates as f548
import settle_all_v3 as settle

results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

# --- synthetic trade days: 90 weekdays ending 2027-04-15 (pubDate) ---
days, d = [], dt.date(2027, 4, 15)
while len(days) < 90:
    if d.weekday() < 5:
        days.append(d.isoformat())
    d -= dt.timedelta(days=1)
days = sorted(days)
PUB = days[-1]

def closes_series(kind):
    # 90 closes; lowcold: drift down 12->10 (pos60 low, ret20<0)
    if kind == "lowcold":
        return {t: 12 - 2 * i / 89 for i, t in enumerate(days)}
    if kind == "hot":  # rising: pos60=1
        return {t: 10 + 2 * i / 89 for i, t in enumerate(days)}
    if kind == "warm":  # low range position but ret20>0: dip then bounce
        vals = [12 - 3 * i / 68 for i in range(69)] + \
               [9 + 0.5 * i / 20 for i in range(1, 22)]
        return {t: v for t, v in zip(days, vals)}
    raise ValueError(kind)

daily_by_code = {"000001": closes_series("lowcold"),
                 "000002": closes_series("hot"),
                 "000003": closes_series("warm"),
                 "000004": closes_series("lowcold"),
                 "000005": closes_series("lowcold")}
empty_ledger = pd.DataFrame(columns=["line", "code", "signal_date", "status"])
flips = [("000001", "2027-03-31", PUB), ("000002", "2027-03-31", PUB),
         ("000003", "2027-03-31", PUB), ("000004", "2027-03-31", PUB),
         ("000005", "2027-03-31", "2027-04-14")]  # stale pubDate
cands, drops = f548.judge(flips, empty_ledger, daily_by_code, days, PUB)
check("producer_lowcold_only",
      [c["code"] for c in cands] == ["000001", "000004"],
      f"cands={[c['code'] for c in cands]} drops={drops}")
check("producer_stale_not_emitted",
      ("000005", "2027-04-14", "stale_pubdate_not_emitted") in drops)

# dedup180 against ledger leg 100 days before PUB
led = pd.DataFrame([{"line": "548", "code": "000001",
                     "signal_date": "2027-01-05", "status": "closed"}])
cands2, drops2 = f548.judge(flips[:1], led, daily_by_code, days, PUB)
check("producer_dedup180", cands2 == [] and "dedup180" in drops2[0][2],
      f"drops={drops2}")
# rejected leg does not block re-entry
led_r = led.assign(status="rejected_sealed")
cands3, _ = f548.judge(flips[:1], led_r, daily_by_code, days, PUB)
check("producer_rejected_not_blocking", len(cands3) == 1)
# insufficient history
ok, reason, _, _ = f548.lowcold("000001", PUB, daily_by_code, days[-30:])
check("producer_insufficient_history", not ok and reason == "insufficient_history")

# --- settle_all_v3: 548 entry gate synthetic ---
def mk_daily(code, entry_open, isst, prev_close=10.0):
    rows = []
    base = dt.date(2027, 4, 15)
    # 8 trade rows: pub-? entry is first day > pub (2027-04-15 Thu -> 04-16)
    dates = ["2027-04-14", "2027-04-15", "2027-04-16", "2027-04-19",
             "2027-04-20", "2027-04-21", "2027-04-22", "2027-04-23",
             "2027-04-26"]
    for i, t in enumerate(dates):
        rows.append({"date": t, "code": code,
                     "open": entry_open if t == "2027-04-16" else prev_close,
                     "close": prev_close if i < 2 else entry_open,
                     "isST": isst if t == "2027-04-16" else 0})
    return rows

def mk_leg(code):
    return {"leg_id": f"548-2027-04-15-{code}", "line": "548",
            "signal_date": "2027-04-15", "code": code, "entry_date": "",
            "entry_price": "", "entry_kind": "next_open", "exit_date": "",
            "exit_price": "", "net_ret": "", "status": "pending_entry",
            "missing_fields": "", "proxy_fields": "",
            "recorded_at": "2027-04-15 17:40", "spec_ref": "x", "note": ""}

daily = pd.DataFrame(
    mk_daily("000001", 10.5, 0) +          # ok
    mk_daily("000002", 11.0, 0) +          # sealed >=1.095*10
    mk_daily("000003", 10.5, 1) +          # ST
    mk_daily("000004", 2.9, 0, prev_close=2.8))  # lowprice
ledger = pd.DataFrame([mk_leg(c) for c in
                       ("000001", "000002", "000003", "000004")])
out, stats, holds = settle.settle(ledger, daily)
st = dict(zip(out["code"], out["status"]))
check("settle548_gate", st == {"000001": "closed", "000002": "rejected_sealed",
                               "000003": "rejected_st",
                               "000004": "rejected_lowprice"},
      f"status={st} stats={stats}")
out2, stats2, _ = settle.settle(out, daily)
check("settle548_idempotent",
      stats2["entry_filled_now"] == 0 and stats2["closed_now"] == 0
      and stats2["rejected_unbuyable"] == 0, f"stats2={stats2}")

# --- real inputs, dry only ---
LEDGER = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
with tempfile.TemporaryDirectory() as td:
    cand_csv = os.path.join(td, "cand548.csv")
    open(cand_csv, "w").write("stale,previous,day\n1,2,3\n")
    r = subprocess.run([sys.executable, os.path.join(HERE, "funnel548_candidates.py"),
                        "--date", "2026-12-23", "--out", cand_csv],
                       capture_output=True, text=True)
    print(r.stdout.strip())
    body = open(cand_csv).read()
    check("real_producer_zero_header_only",
          r.returncode == 0 and body.strip() == "line,signal_date,code,note"
          and "candidates=0" in r.stdout, f"body={body.strip()!r}")
r = subprocess.run([sys.executable, os.path.join(HERE, "settle_all_v3.py")],
                   capture_output=True, text=True)
print(r.stdout.strip())
check("real_settle_dry_changed18", "changed_rows=18" in r.stdout)
sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
real = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
check("real_ledger_untouched",
      sha0 == sha1 and len(real) == 33
      and (real["status"] == "pending_entry").all()
      and (real["entry_price"] == "").all(),
      f"sha={sha0[:12]} rows={len(real)}")
# em548 funnel has no candidates output / no lowcold (gap evidence)
em = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/disclosure-wiring/em548_daily.py")).read()
check("gap_em548_no_candidates_no_lowcold",
      "candidates" not in em.split("def funnel")[1].split("if __name__")[0]
      .replace("flip_candidates", "").replace("formal_leg_candidates", "")
      and "pos60" not in em)
v2 = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-loop/7270_task/settle_all_v2.py")).read()
check("gap_v2_548_ungated", 'if line == "632":' in v2)

n_ok = sum(ok for _, ok, _ in results)
print(f"RESULT {n_ok}/{len(results)}")
sys.exit(0 if n_ok == len(results) else 1)
