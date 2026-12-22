#!/usr/bin/env python3
"""7270 acceptance: settle_all_v2 632 entry gates + real-ledger dry-run."""
import hashlib, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settle_all_v2 import settle

COLS = ["leg_id","line","signal_date","code","entry_date","entry_price",
        "entry_kind","exit_date","exit_price","net_ret","status",
        "missing_fields","proxy_fields","recorded_at","spec_ref","note"]
def leg(lid, line, sig, code):
    r = {c: "" for c in COLS}
    r.update(leg_id=lid, line=line, signal_date=sig, code=code,
             status="pending_entry")
    return r

days = [f"2026-12-{d:02d}" for d in range(21, 30)]
def bars(code, opens, closes, isst):
    return [dict(date=d, code=code, open=o, close=c, isST=s)
            for d, o, c, s in zip(days, opens, closes, isst)]

rows = []
rows += bars("600001", [10,11,10,10,10,10,10,10,10], [10]*9, [0]*9)      # sealed: open11>=1.095*10
rows += bars("600002", [10,10,10,10,10,10,10,10,10], [10]*9, [0,1,0,0,0,0,0,0,0])  # ST on signal day
rows += bars("600003", [2.5,2.5,2.5,2.5,2.5,2.5,2.5,2.5,2.5], [2.5]*9, [0]*9)     # prev_close<3
rows += bars("600004", [10,10.2,10,10,10,10,10,11,10], [10,10,10,10,10,10,10,11,10], [0]*9)  # normal
daily = pd.DataFrame(rows)
ledger = pd.DataFrame([leg(f"632-2026-12-22-60000{i}", "632", "2026-12-22", f"60000{i}")
                       for i in range(1, 5)], columns=COLS)
out, stats, holds = settle(ledger, daily)
st = dict(zip(out.leg_id, out.status))
print("synthetic status:", st)
print("synthetic stats:", stats)
for h in holds: print("HOLD", h)
assert st["632-2026-12-22-600001"] == "rejected_sealed"
assert st["632-2026-12-22-600002"] == "rejected_st"
assert st["632-2026-12-22-600003"] == "rejected_lowprice"
assert st["632-2026-12-22-600004"] == "closed"
assert (out.loc[out.status.str.startswith("rejected"), "entry_price"] == "").all()
# idempotent
out2, stats2, _ = settle(out, daily)
assert out2.equals(out) and stats2["rejected_unbuyable"] == 0, stats2
print("idempotent ok")
# missing isST column -> HOLD, never fill
out3, stats3, holds3 = settle(ledger, daily.drop(columns=["isST"]))
assert (out3.status == "pending_entry").all() and stats3["hold"] == 4, (out3.status, stats3)
print("missing-isST fail-closed ok:", holds3[0])

# real ledger dry-run (read-only)
lp = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
dp = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
sha0 = hashlib.sha256(open(lp, "rb").read()).hexdigest()
led = pd.read_csv(lp, dtype=str, keep_default_na=False)
day = pd.read_csv(dp, dtype={"code": str})
day["code"] = day["code"].str.zfill(6)
print("real ledger rows:", len(led), "lines:", led.line.value_counts().to_dict(),
      "status:", led.status.value_counts().to_dict(),
      "daily_maxdate:", day.date.max(), "has_isST:", "isST" in day.columns)
o, s, h = settle(led, day)
print("real dry stats:", s, "status_after:", o.status.value_counts().to_dict())
print("real dry holds:", h[:5])
sha1 = hashlib.sha256(open(lp, "rb").read()).hexdigest()
assert sha0 == sha1
print("real ledger untouched sha256[:12]:", sha0[:12])
print("ALL PASS")
