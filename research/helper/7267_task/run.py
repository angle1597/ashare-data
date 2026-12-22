#!/usr/bin/env python3
"""7267 acceptance: settle_all extends 7263 settle.py (62-only) to 548/632.
Synthetic legs + real-ledger dry-run (read-only, real ledger untouched)."""
import hashlib, importlib.util, pathlib
import pandas as pd

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("settle_all", HERE / "settle_all.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

# synthetic daily: code A trades 2026-12-01..12-28 weekdays-ish (all days), open=100+i, close=200+i
days = [f"2026-12-{d:02d}" for d in range(1, 29)]
daily = pd.DataFrame([{"date": d, "code": "000001", "open": 100 + i, "close": 200 + i}
                      for i, d in enumerate(days)] +
                     [{"date": d, "code": "000002", "open": 50 + i, "close": 60 + i}
                      for i, d in enumerate(days) if d != "2026-12-07"])  # suspended 12-07
COLS = ["leg_id", "line", "signal_date", "code", "entry_date", "entry_price",
        "entry_kind", "exit_date", "exit_price", "net_ret", "status",
        "missing_fields", "proxy_fields", "recorded_at", "spec_ref", "note"]
def leg(lid, line, sig, code):
    r = {c: "" for c in COLS}
    r.update(leg_id=lid, line=line, signal_date=sig, code=code,
             status="pending_entry", note="synthetic")
    return r
ledger = pd.DataFrame([
    leg("62-syn", "62", "2026-12-01", "000001"),      # entry 12-02 close201, exit 12-12 close211
    leg("548-syn", "548", "2026-12-05", "000001"),    # pubDate; entry 12-06 open105, exit 12-11 close210
    leg("632-syn", "632", "2026-12-03", "000001"),    # entry 12-03 open102, exit 12-08 close207
    leg("548-hold", "548", "2026-12-06", "000002"),   # entry day 12-07 suspended -> HOLD
    leg("999-syn", "999", "2026-12-01", "000001"),    # unknown line -> skipped+reported
    leg("62-wait", "62", "2026-12-28", "000001"),     # latest row -> waiting_entry
], columns=COLS)
out, stats, holds = mod.settle(ledger, daily)
print("synthetic stats", stats)
print("synthetic holds", holds)
for _, r in out.iterrows():
    print(r["leg_id"], r["entry_date"], r["entry_price"], r["exit_date"],
          r["exit_price"], r["net_ret"], r["status"])
by = {r["leg_id"]: r for _, r in out.iterrows()}
assert (by["62-syn"]["entry_date"], by["62-syn"]["entry_price"]) == ("2026-12-02", "201")
assert (by["62-syn"]["exit_date"], by["62-syn"]["exit_price"], by["62-syn"]["status"]) == ("2026-12-12", "211", "closed")
assert (by["548-syn"]["entry_date"], by["548-syn"]["entry_price"]) == ("2026-12-06", "105")
assert (by["548-syn"]["exit_date"], by["548-syn"]["exit_price"], by["548-syn"]["status"]) == ("2026-12-11", "210", "closed")
assert (by["632-syn"]["entry_date"], by["632-syn"]["entry_price"]) == ("2026-12-03", "102")
assert (by["632-syn"]["exit_date"], by["632-syn"]["exit_price"], by["632-syn"]["status"]) == ("2026-12-08", "207", "closed")
assert by["548-hold"]["status"] == "pending_entry" and not by["548-hold"]["entry_price"]
assert by["999-syn"]["status"] == "pending_entry" and stats["skipped_unknown_line"] == 1
assert stats["waiting_entry"] == 1 and stats["hold"] == 1 and stats["inconsistent"] == 0
# net_ret = exit/entry-1-0.005
assert abs(float(by["548-syn"]["net_ret"]) - (210/105 - 1 - 0.005)) < 1e-9
# idempotent + non-settle fields unchanged
out2, stats2, _ = mod.settle(out, daily)
assert (out2[mod.SETTLE_FIELDS].values == out[mod.SETTLE_FIELDS].values).all(), "not idempotent"
nons = [c for c in COLS if c not in mod.SETTLE_FIELDS]
assert (out[nons].values == ledger[nons].values).all(), "non-settle field changed"
print("synthetic idempotent=True non_settle_unchanged=True")

# real ledger dry-run (read-only)
led_path = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
daily_path = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
sha_before = hashlib.sha256(led_path.read_bytes()).hexdigest()
real = pd.read_csv(led_path, dtype=str, keep_default_na=False)
rdaily = pd.read_csv(daily_path, dtype={"code": str}, usecols=["date", "code", "open", "close"])
rdaily["code"] = rdaily["code"].str.zfill(6)
rout, rstats, rholds = mod.settle(real, rdaily)
print("real rows", len(real), "lines", real["line"].value_counts().to_dict(),
      "daily_maxdate", rdaily["date"].max())
print("real dry stats", rstats, "status", rout["status"].value_counts().to_dict(), "holds", rholds)
rout2, _, _ = mod.settle(rout, rdaily)
assert (rout2[mod.SETTLE_FIELDS].values == rout[mod.SETTLE_FIELDS].values).all()
sha_after = hashlib.sha256(led_path.read_bytes()).hexdigest()
print("real ledger sha unchanged", sha_before == sha_after, sha_before[:12])
assert sha_before == sha_after
print("formal_pass=0 closed=0/30 548=0/30 632=0/30")
print("ALL PASS")
