#!/usr/bin/env python3
"""7282 locked copy of settle_all_v3.py: flock on ledger+.lock for whole --apply run + pid-unique tmp; logic unchanged."""
"""62/548/632 formal paper ledger settlement step v3 (7279, extends 7270 v2).

7279 gate: 7270 claimed 548 had no frozen entry gate -- wrong. The frozen
548 script (18w-work/548_qturn_lowcold.py build()) skips isST[entry],
prev_close<3 and open>=1.095*prev_close sealed, exactly like 632. 548 legs
are recorded on pubDate evening before the entry open exists, so v3 applies
the same gates at entry-fill time for 548 too: fail -> rejected_<reason>,
entry blank, never counts toward the formal 30. 62 unchanged (its frozen
entry is T+1 close of an already-screened candidate).

7270 gate: 632 legs are recorded live before signal_date 09:30 (7269
guard), i.e. before the signal-day open exists, so the frozen buyable
gates from ann632_daily.funnel (isST unknown/1, prev_close<3,
open>=1.095*prev_close sealed) cannot be applied at recording time.
7267 settle_all filled the signal open unconditionally, which would
book a sealed/ST/low-price leg as buyable. v2 applies those exact
gates at entry-fill time: fail -> status=rejected_<reason>, entry
fields stay blank, leg never counts toward the formal 30. Missing
isST column/value = HOLD (fail-closed, never fill). 62/548 unchanged
(no entry gate in their frozen funnel definitions; not invented here).

Frozen specs (paper-shadow/SPEC.md), mirroring shadow_ledger.py shifts:
62: T signal, entry code row signal+1 close, exit signal+11 close.
548: signal_date=pubDate (may be non-trading), entry first global trade
day > pubDate at open (code must have a row that day, else HOLD), exit
entry row+5 close. 632: entry signal_date open, exit signal row+5 close.
Cost 0.5% all lines. Suspended days have no row and are skipped in row
shifts. Only settlement fields change:
entry_date/entry_price/exit_date/exit_price/net_ret/status.
pending_entry -> open (entry filled) -> closed (exit+net_ret filled).
Missing row/price = HOLD unchanged, reported, never substituted.
Filled fields are never overwritten; inconsistency is reported, not fixed.
Default dry-run; --apply writes. Idempotent: second run changes nothing.
Usage: settle.py [--ledger PATH] [--daily PATH] [--apply]
"""
import argparse, hashlib, os, sys
import pandas as pd

COST = 0.005
SETTLE_FIELDS = ["entry_date", "entry_price", "exit_date", "exit_price",
                 "net_ret", "status"]


def settle(ledger: pd.DataFrame, daily: pd.DataFrame):
    """Return (new_ledger, stats dict, hold list). Pure, no I/O."""
    out = ledger.copy()
    for c in SETTLE_FIELDS:
        out[c] = out[c].fillna("").astype(str)
    by_code = {}
    d = daily.sort_values(["code", "date"])
    for code, sub in d.groupby("code", sort=False):
        rows = sub.reset_index(drop=True)
        by_code[code] = (rows, {dt: i for i, dt in enumerate(rows["date"])})

    trade_days = sorted(daily["date"].unique())

    def shift(code, sig_date, k, field="close"):
        if code not in by_code:
            return None
        rows, pos = by_code[code]
        i = pos.get(sig_date)
        if i is None or i + k >= len(rows):
            return None
        r = rows.iloc[i + k]
        return r if pd.notna(r[field]) and float(r[field]) > 0 else None

    def entry_row(line, code, sig):
        # returns (row, price_field, exit_anchor_date, exit_k, state)
        # state: ok / waiting / hold
        if line == "62":
            e = shift(code, sig, 1, "close")
            if e is not None:
                return e, "close", sig, 11, "ok"
            rows, pos = by_code.get(code, (None, {}))
            if sig in pos and pos[sig] == len(rows) - 1:
                return None, "close", sig, 11, "waiting"
            return None, "close", sig, 11, "hold"
        if line == "632":
            e = shift(code, sig, 0, "open")
            if e is not None:
                return e, "open", sig, 5, "ok"
            # signal day not yet in daily = waiting; past but no row = hold
            if trade_days and sig > trade_days[-1]:
                return None, "open", sig, 5, "waiting"
            return None, "open", sig, 5, "hold"
        # 548: first global trade day strictly after pubDate
        buy = next((t for t in trade_days if t > sig), None)
        if buy is None:
            return None, "open", None, 5, "waiting"
        e = shift(code, buy, 0, "open")
        if e is None:
            return None, "open", buy, 5, "hold"
        return e, "open", buy, 5, "ok"

    EXIT_K = {"62": 11, "548": 5, "632": 5}

    stats = dict(entry_filled_now=0, closed_now=0, waiting_entry=0, waiting_exit=0, hold=0,
                 inconsistent=0, skipped_unknown_line=0, rejected_unbuyable=0)
    holds = []
    for idx, leg in out.iterrows():
        line = str(leg["line"])
        if line not in EXIT_K:
            stats["skipped_unknown_line"] += 1
            holds.append(f"{leg['leg_id']} unknown_line={line}")
            continue
        if str(leg["status"]).startswith("rejected_"):
            continue
        code, sig = str(leg["code"]).zfill(6), str(leg["signal_date"])
        # exit anchor: 62/632 anchor on signal_date; 548 anchors on entry_date
        anchor = sig
        if not leg["entry_price"]:
            e, field, anchor, _k, state = entry_row(line, code, sig)
            if e is None:
                if state == "waiting":
                    stats["waiting_entry"] += 1
                else:
                    stats["hold"] += 1
                    holds.append(f"{leg['leg_id']} entry_row_missing")
                continue
            if line in ("548", "632"):
                rows, pos = by_code[code]
                i = pos[str(e["date"])]
                prev_close = float(rows.iloc[i - 1]["close"]) if i > 0 else None
                isst = e.get("isST") if hasattr(e, "get") else None
                reason = None
                if prev_close is None or pd.isna(prev_close):
                    holds.append(f"{leg['leg_id']} entry_gate_prev_close_missing")
                    stats["hold"] += 1
                    continue
                if isst is None or pd.isna(isst):
                    holds.append(f"{leg['leg_id']} entry_gate_isST_missing")
                    stats["hold"] += 1
                    continue
                if int(isst) == 1:
                    reason = "st"
                elif prev_close < 3:
                    reason = "lowprice"
                elif float(e["open"]) >= 1.095 * prev_close:
                    reason = "sealed"
                if reason:
                    out.at[idx, "status"] = f"rejected_{reason}"
                    stats["rejected_unbuyable"] += 1
                    holds.append(f"{leg['leg_id']} rejected_{reason} "
                                 f"open={float(e['open'])} prev_close={prev_close}")
                    continue
            out.at[idx, "entry_date"] = str(e["date"])
            out.at[idx, "entry_price"] = f"{float(e[field]):.4f}".rstrip("0").rstrip(".")
            out.at[idx, "status"] = "open"
            stats["entry_filled_now"] += 1
            leg = out.loc[idx]
        if line == "548":
            anchor = str(leg["entry_date"])
        if leg["entry_price"] and not leg["exit_price"]:
            x = shift(code, anchor, EXIT_K[line], "close")
            if x is None:
                rows, pos = by_code.get(code, (None, {}))
                if anchor in pos and pos[anchor] + EXIT_K[line] >= len(rows):
                    stats["waiting_exit"] += 1
                else:
                    stats["hold"] += 1
                    holds.append(f"{leg['leg_id']} exit_row_missing")
                continue
            entry_p = float(leg["entry_price"])
            exit_p = float(x["close"])
            out.at[idx, "exit_date"] = str(x["date"])
            out.at[idx, "exit_price"] = f"{exit_p:.4f}".rstrip("0").rstrip(".")
            out.at[idx, "net_ret"] = f"{exit_p / entry_p - 1 - COST:.6f}"
            out.at[idx, "status"] = "closed"
            stats["closed_now"] += 1
        # consistency check, report only
        row = out.loc[idx]
        expect = ("closed" if row["exit_price"] else
                  "open" if row["entry_price"] else "pending_entry")
        if row["status"] != expect:
            stats["inconsistent"] += 1
            holds.append(f"{row['leg_id']} status={row['status']} expect={expect}")
    return out, stats, holds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=os.path.expanduser(
        "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"))
    ap.add_argument("--daily", default=os.path.expanduser(
        "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    ledger = pd.read_csv(a.ledger, dtype=str, keep_default_na=False)
    daily = pd.read_csv(a.daily, dtype={"code": str})
    daily = daily[[c for c in ["date", "code", "open", "close", "isST"]
                   if c in daily.columns]]
    daily["code"] = daily["code"].str.zfill(6)
    before = hashlib.sha256(open(a.ledger, "rb").read()).hexdigest()
    out, stats, holds = settle(ledger, daily)
    counts = out["status"].value_counts().to_dict()
    print(f"SETTLE stats={stats} status_counts={counts} "
          f"daily_maxdate={daily['date'].max()} apply={a.apply}")
    for h in holds:
        print(f"HOLD {h}")
    changed = int((out[SETTLE_FIELDS].values !=
                   ledger[SETTLE_FIELDS].fillna("").astype(str).values)
                  .any(axis=1).sum())
    print(f"SETTLE changed_rows={changed} ledger_sha256_before={before[:12]}")
    if a.apply and changed:
        tmp = f"{a.ledger}.tmp{os.getpid()}"
        out.to_csv(tmp, index=False)
        os.replace(tmp, a.ledger)
        after = hashlib.sha256(open(a.ledger, "rb").read()).hexdigest()
        print(f"SETTLE applied ledger_sha256_after={after[:12]}")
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
