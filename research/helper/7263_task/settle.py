#!/usr/bin/env python3
"""62 formal paper ledger settlement step (7263, ready for 17:40 writer).

Frozen spec (paper-shadow/SPEC.md#62): T signal, T+1 close buy, hold 10d
close sell, cost 0.5%. Mirrors shadow_ledger.py shift convention: entry =
code's row signal+1, exit = code's row signal+11 (suspended days have no
row and are skipped, same as shadow). Only settlement fields change:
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

    def shift(code, sig_date, k):
        if code not in by_code:
            return None
        rows, pos = by_code[code]
        i = pos.get(sig_date)
        if i is None or i + k >= len(rows):
            return None
        r = rows.iloc[i + k]
        return r if pd.notna(r["close"]) and float(r["close"]) > 0 else None

    stats = dict(entry_filled_now=0, closed_now=0, waiting_entry=0, waiting_exit=0, hold=0,
                 inconsistent=0, skipped_non62=0)
    holds = []
    for idx, leg in out.iterrows():
        if str(leg["line"]) != "62":
            stats["skipped_non62"] += 1
            continue
        code, sig = str(leg["code"]).zfill(6), str(leg["signal_date"])
        if not leg["entry_price"]:
            e = shift(code, sig, 1)
            if e is None:
                # distinguish waiting (signal is latest row) vs missing
                rows, pos = by_code.get(code, (None, {}))
                if sig in pos and pos[sig] == len(rows) - 1:
                    stats["waiting_entry"] += 1
                else:
                    stats["hold"] += 1
                    holds.append(f"{leg['leg_id']} entry_row_missing")
                continue
            out.at[idx, "entry_date"] = str(e["date"])
            out.at[idx, "entry_price"] = f"{float(e['close']):.4f}".rstrip("0").rstrip(".")
            out.at[idx, "status"] = "open"
            stats["entry_filled_now"] += 1
            leg = out.loc[idx]
        if leg["entry_price"] and not leg["exit_price"]:
            x = shift(code, sig, 11)
            if x is None:
                rows, pos = by_code.get(code, (None, {}))
                if sig in pos and pos[sig] + 11 >= len(rows):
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
    daily = pd.read_csv(a.daily, dtype={"code": str},
                        usecols=["date", "code", "close"])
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
        tmp = a.ledger + ".tmp"
        out.to_csv(tmp, index=False)
        os.replace(tmp, a.ledger)
        after = hashlib.sha256(open(a.ledger, "rb").read()).hexdigest()
        print(f"SETTLE applied ledger_sha256_after={after[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
