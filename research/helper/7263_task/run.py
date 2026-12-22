#!/usr/bin/env python3
"""7263 acceptance: settle.py on ledger COPY + synthetic cases. Real ledger untouched."""
import hashlib, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from settle import settle, SETTLE_FIELDS

LEDGER = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
sha_before = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
ledger = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
daily = pd.read_csv(DAILY, dtype={"code": str}, usecols=["date", "code", "close"])
daily["code"] = daily["code"].str.zfill(6)
print(f"ledger rows={len(ledger)} sha256={sha_before[:12]} daily_maxdate={daily.date.max()}")

out, stats, holds = settle(ledger, daily)
print(f"pass1 stats={stats} holds={holds}")
print(f"pass1 status={out.status.value_counts().to_dict()} entry_filled={(out.entry_price!='').sum()}")
assert stats["entry_filled_now"] == 18 and stats["hold"] == 0 and stats["inconsistent"] == 0
assert (out.status == "open").sum() == 18 and (out.status == "pending_entry").sum() == 15
# only settlement fields changed
for c in ledger.columns:
    if c not in SETTLE_FIELDS:
        assert (out[c].astype(str) == ledger[c].astype(str)).all(), c
print("non-settlement fields unchanged: OK")
# entry dates all 2026-12-22, prices match daily close
chk = out[out.entry_price != ""].merge(
    daily, left_on=["entry_date", "code"], right_on=["date", "code"], how="left")
assert chk.close.notna().all() and (abs(chk.entry_price.astype(float) - chk.close) < 1e-9).all()
assert set(chk.entry_date) == {"2026-12-22"}
print("entry 18/18 = 2026-12-22 close, price match: OK")
# idempotent
out2, stats2, _ = settle(out, daily)
assert stats2["entry_filled_now"] == 0 and stats2["closed_now"] == 0
assert out2.equals(out)
print(f"pass2 stats={stats2} idempotent: OK")

# synthetic: closed leg (signal 12-01 -> entry +1, exit +11), missing code HOLD, non-62 skip
cols = list(ledger.columns)
def mk(leg_id, line, sig, code):
    r = {c: "" for c in cols}
    r.update(leg_id=leg_id, line=line, signal_date=sig, code=code,
             entry_kind="T+1_close", status="pending_entry")
    return r
syn = pd.DataFrame([mk("syn-closed", "62", "2026-12-01", "000001"),
                    mk("syn-missing", "62", "2026-12-01", "999999"),
                    mk("syn-548", "548", "2026-12-01", "000001")], columns=cols)
sout, sstats, sholds = settle(syn, daily)
print(f"synthetic stats={sstats} holds={sholds}")
print(sout[["leg_id", "entry_date", "entry_price", "exit_date", "exit_price", "net_ret", "status"]].to_string(index=False))
r = sout.iloc[0]
assert r.status == "closed" and abs(float(r.net_ret) - (float(r.exit_price)/float(r.entry_price)-1-0.005)) < 1e-6  # net_ret rounded to 6dp
assert sout.iloc[1].status == "pending_entry" and sstats["hold"] == 1
assert sout.iloc[2].status == "pending_entry" and sstats["skipped_non62"] == 1
sout2, sstats2, _ = settle(sout, daily)
assert sout2.equals(sout) and sstats2["closed_now"] == 0
print("synthetic closed/HOLD/non62/idempotent: OK")

sha_after = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
assert sha_before == sha_after
print(f"real ledger untouched sha256={sha_after[:12]}: OK")
print("ALL_ACCEPTANCE_PASS formal_pass=0")
