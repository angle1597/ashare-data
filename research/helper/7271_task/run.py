#!/usr/bin/env python3
"""7271 acceptance: synthetic verdicts, replay equivalence vs frozen funnel
low-cold formula, real increment-only run, ledger untouched."""
import datetime as dt, hashlib, os, sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import funnel632_provisional as F

LEDGER = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()

# ---- synthetic ----
cal = [str(d.date()) for d in pd.bdate_range("2026-08-03", periods=100)]
base = cal[-1]  # disclose evening of last bar day
def bars(closes):
    return pd.DataFrame({"close": closes}, index=cal)
flat_down = [10.0] * 80 + [10.0 - 0.05 * i for i in range(20)]  # pos60 low, ret20<0
rising = [5.0 + 0.05 * i for i in range(100)]                    # pos60=1, ret20>0
by_code = {c: bars(flat_down) for c in
           ["600001", "600003", "600004", "600005", "600006"]}
by_code["600002"] = bars(rising)
D = dt.date.fromisoformat(base)
def row(code, cat, stage, title, sig, ts, art):
    return dict(code=code, signal_date=sig, announce_date=ts[:10], disclose_ts=ts,
                bucket="post" if sig == "" else "", signal_pending="1" if sig == "" else "0",
                category=cat, stage=stage, title=title, art_code=art)
rows = [
    # 600001 candidate: prior win 100d before earliest signal
    row("600001", "contract", "plan", "甲:项目中标公告", str(D - dt.timedelta(days=99)), "", "A1"),
    row("600001", "increase", "plan", "甲:增持股份计划", "", base + " 18:00:00", "A2"),
    # 600002 drop_lowcold
    row("600002", "contract", "plan", "乙:项目中标公告", str(D - dt.timedelta(days=99)), "", "B1"),
    row("600002", "increase", "plan", "乙:增持股份计划", "", base + " 18:00:00", "B2"),
    # 600003 boundary_hold_sequence: prior 360d before earliest, range crosses 365
    row("600003", "contract", "plan", "丙:项目中标公告", str(D + dt.timedelta(days=1 - 360)), "", "C1"),
    row("600003", "increase", "plan", "丙:增持股份计划", "", base + " 18:00:00", "C2"),
    # 600004 drop_sequence: no prior
    row("600004", "increase", "plan", "丁:增持股份计划", "", base + " 18:00:00", "D2"),
    # 600005 drop_dedup180: historical keep 30d ago (prior win 200d before that)
    row("600005", "contract", "plan", "戊:项目中标公告", str(D - dt.timedelta(days=230)), "", "E1"),
    row("600005", "increase", "plan", "戊:增持股份计划", str(D - dt.timedelta(days=30)), "", "E2"),
    row("600005", "increase", "plan", "戊:增持股份计划", "", base + " 18:00:00", "E3"),
    # 600006 pre-morning candidate: disclose 08:00 next calendar day
    row("600006", "contract", "plan", "己:项目中标公告", str(D - dt.timedelta(days=99)), "", "F1"),
    row("600006", "increase", "plan", "己:增持股份计划", "",
        str(D + dt.timedelta(days=1)) + " 08:00:00", "F2"),
]
res, _ = F.judge_pending(pd.DataFrame(rows), by_code, cal)
got = {r["code"]: r["verdict"] for r in res}
print("synthetic verdicts:", got)
expect = {"600001": "candidate", "600002": "drop_lowcold",
          "600003": "boundary_hold_sequence", "600004": "drop_sequence",
          "600005": "drop_dedup180", "600006": "candidate"}
assert got == expect, (got, expect)
cand = [r for r in res if r["verdict"] == "candidate"]
sig = str(D + dt.timedelta(days=1))
ok_rows, ok_rej = F.confirm_candidates(
    [r for r in cand if r["code"] == "600001"], sig,
    dt.datetime.fromisoformat(base + " 21:00"))
late_rows, late_rej = F.confirm_candidates(
    cand, sig, dt.datetime.fromisoformat(sig + " 09:30"))
print("confirm ok:", ok_rows, ok_rej, "| confirm late rejects:", late_rej)
assert len(ok_rows) == 1 and not ok_rej
assert not late_rows and len(late_rej) == 2

# ---- replay equivalence: provisional low-cold == frozen funnel formula ----
allr = F.load_classified()
pmap = F.prior_map(allr)
seq, keep = F.historical_keep(allr, pmap)
bars_df, cal_real, by_real = F.load_bars()
cal_idx = {d: i for i, d in enumerate(cal_real)}
checked = passed = 0
for code, sd in keep:
    if sd < "2026-01-01" or sd not in cal_idx:
        continue
    t = cal_idx[sd]
    g = by_real[code].reindex(cal_real)
    cf = g["close"].ffill()
    if t < 61 or pd.isna(cf.iloc[t - 1]) or pd.isna(cf.iloc[t - 21]):
        continue
    w = cf.iloc[t - 60:t]
    pos_f = (cf.iloc[t - 1] - w.min()) / (w.max() - w.min())
    ret_f = cf.iloc[t - 1] / cf.iloc[t - 21] - 1
    lc = F.lowcold(by_real, cal_real, code, cal_real[t - 1])
    assert lc is not None and abs(lc[0] - pos_f) < 1e-12 and abs(lc[1] - ret_f) < 1e-12, (code, sd)
    checked += 1
    passed += int(pos_f <= 0.40 and ret_f <= 0)
print(f"replay 2026 keep={sum(1 for _, s in keep if s >= '2026-01-01')} "
      f"checked={checked} lowcold_pass={passed} equivalence exact")

# ---- real increment-only (no EM refresh): pending triggers visible? ----
res_real, _ = F.judge_pending(allr, by_real, cal_real)
led = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
print(f"real increment-only: daily_maxdate={cal_real[-1]} hist_keep={len(keep)} "
      f"pending_triggers={len(res_real)} verdicts={[r['verdict'] for r in res_real]}")
print(f"real ledger rows={len(led)} status={led.status.value_counts().to_dict()} "
      f"sha256[:12]={sha1[:12]} untouched={sha0 == sha1}")
assert sha0 == sha1
print("ALL PASS")
