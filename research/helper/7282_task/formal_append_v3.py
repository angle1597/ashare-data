#!/usr/bin/env python3
"""7282 locked copy of formal_append_v2.py: flock on ledger+.lock for whole --apply run + pid-unique tmp; logic unchanged."""
"""Formal paper ledger daily append, 62 line, v2 (7278).

Same frozen 62 spec/funnel as paper-formal/formal_append.py; only the
booking guards change. v1 holes closed here:
1. No recording-time guard: `formal_append.py 2026-12-21 --apply` run on
   12-23 appends backdated legs whose T+1 entry close is already known
   (same backfill class 7269 closed for 548/632, never closed for 62).
   v2: recorded date (Asia/Shanghai) must equal signal_date, else
   REFUSE late_recording / future_signal, exit 2, ledger untouched.
   A missed day loses those legs (distribution only), never backfills.
   Actual 12-21/12-22 legs were recorded same-day 18:54/18:46, and the
   17:40 writer runs same-day, so the strict rule costs nothing.
2. No data-landed check: run before the day's bars land (or on a
   non-trading day) and v1 prints candidates=0 and exits 0, looking
   like a legit empty day; a partial incremental silently skews the
   cross-section percentiles. v2: signal_date absent from daily ->
   REFUSE no_data; universe < 90% of prior trading day's universe ->
   REFUSE partial_data. Both exit 2 so the writer knows to rerun
   after gap-fill, same day.
3. Non-atomic write: v1 `out.to_csv(LEDGER)` truncates the sole formal
   ledger in place. v2 writes ledger+'.tmp' then os.replace, like
   settle_all_v2 / formal_append_548_632_v3 already do.

Usage: formal_append_v2.py YYYY-MM-DD [--apply]
       [--ledger PATH] [--daily PATH] [--now "YYYY-MM-DD HH:MM"]
--now/--ledger/--daily exist for acceptance tests only; production
defaults are the real ledger/daily and Shanghai now.
"""
import argparse, datetime as dt, os, sys
import pandas as pd

DAILY = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
LEDGER = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
COLS = ["leg_id", "line", "signal_date", "code", "entry_date", "entry_price",
        "entry_kind", "exit_date", "exit_price", "net_ret", "status",
        "missing_fields", "proxy_fields", "recorded_at", "spec_ref", "note"]


def universe_guard(universe, prior_universe):
    """None if ok, else refusal reason. Partial incremental bars skew
    percentiles, so a universe far below the prior day's is not data."""
    if universe == 0:
        return "no_data"
    if prior_universe and universe < 0.9 * prior_universe:
        return "partial_data"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--ledger", default=LEDGER)
    ap.add_argument("--daily", default=DAILY)
    ap.add_argument("--now", default=None,
                    help="Shanghai wall time YYYY-MM-DD HH:MM (tests)")
    a = ap.parse_args()
    date = a.date
    assert date >= "2026-12-21", "formal legs only from 2026-12-21"
    now = (dt.datetime.strptime(a.now, "%Y-%m-%d %H:%M") if a.now else
           dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
           .replace(tzinfo=None))
    rec_date = now.strftime("%Y-%m-%d")
    if rec_date != date:
        reason = "late_recording" if rec_date > date else "future_signal"
        print(f"REFUSE {reason} signal_date={date} recorded_date={rec_date} "
              f"missed legs are distribution-only, never backfilled")
        return 2

    df = pd.read_csv(a.daily, dtype={"code": str},
                     usecols=["date", "code", "open", "close", "volume",
                              "amount", "isST", "turnover"])
    dates = sorted(df["date"].unique())
    universe = int((df["date"] == date).sum())
    prior = [d for d in dates if d < date]
    prior_universe = int((df["date"] == prior[-1]).sum()) if prior else 0
    refusal = universe_guard(universe, prior_universe)
    if refusal:
        print(f"REFUSE {refusal} signal_date={date} universe={universe} "
              f"prior_universe={prior_universe} daily_maxdate={dates[-1]} "
              f"rerun same day after gap-fill lands")
        return 2

    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    df["row_idx"] = g.cumcount()
    df["ret"] = g["close"].pct_change()
    df["amt_used"] = df["amount"].where(df["amount"].notna(),
                                        df["volume"] * df["close"])
    df["amt_is_proxy"] = df["amount"].isna()
    df["amt20"] = g["amt_used"].transform(lambda s: s.rolling(20).mean())
    df["amt20_proxy_days"] = g["amt_is_proxy"].transform(
        lambda s: s.rolling(20).sum())
    df["r20"] = g["close"].transform(lambda s: s / s.shift(20) - 1)
    df["hi60"] = g["close"].transform(lambda s: s.rolling(60).max())
    df["off60"] = df["close"] / df["hi60"] - 1
    df["maxabs61"] = g["ret"].transform(lambda s: s.abs().rolling(61).max())
    df["last_isst"] = g["isST"].transform(lambda s: s.ffill())

    day = df[df["date"] == date].copy()
    print(f"FUNNEL62 date={date} universe={len(day)} "
          f"isST_blank={int(day['isST'].isna().sum())} "
          f"amount_blank={int(day['amount'].isna().sum())} "
          f"turnover_blank={int(day['turnover'].isna().sum())} "
          f"ST={int((day['isST'] == 1).sum())}")
    elig = day[(day["row_idx"] >= 119) & (day["close"] >= 3)
               & (day["maxabs61"] <= 0.25) & (day["last_isst"] == 0)].copy()
    n_elig = len(elig)
    elig = elig.dropna(subset=["amt20", "r20", "off60"])
    for c in ("amt20", "r20", "off60"):
        elig["pct_" + c] = elig[c].rank(pct=True)
    cand = elig[(elig["pct_amt20"] <= 0.20) & (elig["pct_r20"] > 0.60)
                & (elig["pct_off60"] <= 0.20)].sort_values("code")
    burst = len(cand) > 20
    print(f"FUNNEL62 elig={n_elig} elig_ranked={len(elig)} "
          f"candidates={len(cand)} burst={int(burst)} "
          f"codes={list(cand['code'])}")
    bad = cand[cand["isST"].isna() | cand["amount"].isna()
               | cand["turnover"].isna() | (cand["amt20_proxy_days"] > 0)
               | (cand["isST"] != 0)]
    if len(bad):
        print(f"FORMAL_GUARD_BLOCKED codes={list(bad['code'])} "
              f"proxy_days={list(bad['amt20_proxy_days'])}")
        return 0
    if burst:
        print("BURST_DAY no formal legs")
        return 0
    stamp = now.strftime("%Y-%m-%d %H:%M")
    rows = []
    for _, r in cand.iterrows():
        rows.append({
            "leg_id": f"62-{date}-{r['code']}", "line": "62",
            "signal_date": date, "code": r["code"], "entry_date": "",
            "entry_price": "", "entry_kind": "T+1_close", "exit_date": "",
            "exit_price": "", "net_ret": "", "status": "pending_entry",
            "missing_fields": "", "proxy_fields": "", "recorded_at": stamp,
            "spec_ref": "paper-shadow/SPEC.md#62",
            "note": (f"pct_amt20={r['pct_amt20']:.4f};"
                     f"pct_r20={r['pct_r20']:.4f};"
                     f"pct_off60={r['pct_off60']:.4f};"
                     f"close={r['close']};candidate_all_recorded;"
                     "8slot_seed0_at_review;hold10d;cost0.5%")})
    old = (pd.read_csv(a.ledger, dtype=str, keep_default_na=False)
           if os.path.exists(a.ledger) else pd.DataFrame(columns=COLS))
    seen = set(old["leg_id"]) if len(old) else set()
    new = [r for r in rows if r["leg_id"] not in seen]
    print(f"FORMAL62 new_legs={len(new)} total_after={len(old) + len(new)} "
          f"apply={a.apply}")
    if a.apply and new:
        out = pd.concat([old, pd.DataFrame(new, columns=COLS)],
                        ignore_index=True)
        tmp = f"{a.ledger}.tmp{os.getpid()}"
        out.to_csv(tmp, index=False)
        os.replace(tmp, a.ledger)
    counts = {}
    for r in list(old.to_dict("records")) + new:
        counts[str(r["line"])] = counts.get(str(r["line"]), 0) + 1
    print(f"FORMAL_COUNTS {counts}")
    return 0


# 7282: serialize ledger writers. All three writers read-modify-write the
# sole formal ledger with the same tmp name and no lock; overlapping runs
# (17:40 sequence vs manual rerun vs 09:10 runner append) lose legs.
import fcntl as _fcntl
_LOCK_FD = None
def _acquire_ledger_lock():
    global _LOCK_FD
    if "--apply" not in sys.argv:
        return
    ledger = os.path.expanduser(
        "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
    if "--ledger" in sys.argv:
        ledger = sys.argv[sys.argv.index("--ledger") + 1]
    _LOCK_FD = open(ledger + ".lock", "a+")
    _fcntl.flock(_LOCK_FD, _fcntl.LOCK_EX)  # held until process exit

if __name__ == "__main__":
    _acquire_ledger_lock()
    sys.exit(main())
