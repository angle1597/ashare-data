#!/usr/bin/env python3
"""4167: 62 paper-trading one-sided slippage ledger judge.

Reads ledger.csv in this directory. If absent, writes ledger_template.csv
(header only) and judges synthetic dry-run scenarios only (NOT real data).
Kill line: pooled median one-sided slippage > 0.15% -> downgrade,
judgeable only with >=30 valid legs and >=10 buys and >=10 sells.
Slippage (positive = adverse cost):
  buy : (fill_price - ref_price) / ref_price
  sell: (ref_price - fill_price) / ref_price
"""
import csv
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "ledger.csv"
TEMPLATE = HERE / "ledger_template.csv"

FIELDS = [
    "leg_id",            # unique, e.g. 62-20261216-600000-B01; duplicates excluded
    "trade_date",        # execution date YYYY-MM-DD
    "code",              # 6-digit A-share code
    "side",              # buy | sell
    "ref_price",         # signal reference price, frozen before execution (see report.md)
    "ref_price_source",  # e.g. entry_close / exit_close (backtest bookkeeping price)
    "fill_price",        # paper fill price actually recorded in execution window
    "fill_price_source", # e.g. quote_at_order / vwap_window; never backfilled ref close
    "shares",            # paper shares (>0)
    "signal_time",       # when signal was frozen, ISO8601
    "fill_time",         # when paper fill price was recorded, ISO8601
    "executable",        # 1 if genuinely executable (not sealed limit-up buy / limit-down sell / suspended)
    "note",              # free text; mark unverified items as 未核实
]

KILL = 0.0015          # 0.15% one-sided
MIN_LEGS, MIN_SIDE = 30, 10


def slippage(side, ref, fill):
    return (fill - ref) / ref if side == "buy" else (ref - fill) / ref


def valid_legs(rows):
    """Return (legs, funnel dict). A leg counts only if filled, executable,
    prices positive, side known, leg_id unique."""
    funnel = {"rows": len(rows), "excluded": 0, "valid": 0}
    seen, legs = set(), []
    for r in rows:
        try:
            side = str(r.get("side", "")).strip().lower()
            ref, fill = float(r["ref_price"]), float(r["fill_price"])
            leg_id = str(r.get("leg_id", "")).strip()
            ok = (side in ("buy", "sell") and ref > 0 and fill > 0
                  and str(r.get("executable", "")).strip() in ("1", "true", "True")
                  and leg_id and leg_id not in seen)
        except (KeyError, TypeError, ValueError):
            ok = False
        if not ok:
            funnel["excluded"] += 1
            continue
        seen.add(leg_id)
        legs.append({"side": side, "slip": slippage(side, ref, fill)})
    funnel["valid"] = len(legs)
    return legs, funnel


def judge(legs):
    buys = [l["slip"] for l in legs if l["side"] == "buy"]
    sells = [l["slip"] for l in legs if l["side"] == "sell"]
    pooled = [l["slip"] for l in legs]
    med = statistics.median(pooled) if pooled else None
    judgeable = len(legs) >= MIN_LEGS and len(buys) >= MIN_SIDE and len(sells) >= MIN_SIDE
    if not judgeable:
        status = "NOT_JUDGEABLE"
    elif med > KILL:
        status = "KILL_TRIGGERED_DOWNGRADE"
    else:
        status = "PASS_NO_DOWNGRADE"
    return {
        "legs": len(legs), "buys": len(buys), "sells": len(sells),
        "median_pooled": med,
        "median_buy": statistics.median(buys) if buys else None,
        "median_sell": statistics.median(sells) if sells else None,
        "judgeable": judgeable, "status": status,
    }


def fmt(x):
    return "n/a" if x is None else f"{x * 100:.4f}%"


def print_result(label, res, funnel=None):
    print(f"[{label}] legs={res['legs']} buys={res['buys']} sells={res['sells']}"
          + (f" rows={funnel['rows']} excluded={funnel['excluded']}" if funnel else ""))
    print(f"[{label}] median_one_sided_slippage pooled={fmt(res['median_pooled'])} "
          f"buy={fmt(res['median_buy'])} sell={fmt(res['median_sell'])} kill_line=>{KILL*100:.2f}%")
    print(f"[{label}] status={res['status']}")


def synthetic(n_buy, n_sell, slip):
    """Synthetic legs with constant adverse slippage; dry-run only, not real."""
    rows = []
    for i in range(n_buy):
        rows.append({"leg_id": f"SYN-B{i}", "side": "buy", "ref_price": 10.0,
                     "fill_price": 10.0 * (1 + slip), "executable": "1"})
    for i in range(n_sell):
        rows.append({"leg_id": f"SYN-S{i}", "side": "sell", "ref_price": 10.0,
                     "fill_price": 10.0 * (1 - slip), "executable": "1"})
    return rows


def dry_run():
    print("=== SYNTHETIC DRY-RUN (干跑, 非真实纸面数据, 不计入62纸面0/30) ===")
    # 1) insufficient legs: 29 legs (15 buy / 14 sell), even with huge slippage
    legs, funnel = valid_legs(synthetic(15, 14, 0.01))
    r1 = judge(legs); print_result("dry1_insufficient_29legs", r1, funnel)
    assert r1["status"] == "NOT_JUDGEABLE" and r1["legs"] == 29
    # 1b) 30 legs but only 9 sells -> still not judgeable
    legs, funnel = valid_legs(synthetic(21, 9, 0.01))
    r1b = judge(legs); print_result("dry1b_30legs_9sells", r1b, funnel)
    assert r1b["status"] == "NOT_JUDGEABLE"
    # 2) judgeable, median 0.10% <= 0.15% -> no downgrade
    legs, funnel = valid_legs(synthetic(15, 15, 0.0010))
    r2 = judge(legs); print_result("dry2_judgeable_pass", r2, funnel)
    assert r2["status"] == "PASS_NO_DOWNGRADE" and abs(r2["median_pooled"] - 0.0010) < 1e-12
    # 2b) exactly at kill line 0.15% -> not triggered (strictly greater)
    legs, _ = valid_legs(synthetic(15, 15, 0.0015))
    r2b = judge(legs); print_result("dry2b_exactly_0.15pct", r2b)
    assert r2b["status"] == "PASS_NO_DOWNGRADE"
    # 3) judgeable, median 0.20% > 0.15% -> kill triggered
    legs, funnel = valid_legs(synthetic(15, 15, 0.0020))
    r3 = judge(legs); print_result("dry3_judgeable_kill", r3, funnel)
    assert r3["status"] == "KILL_TRIGGERED_DOWNGRADE" and abs(r3["median_pooled"] - 0.0020) < 1e-12
    # sign check: favourable fill gives negative slippage on both sides
    assert slippage("buy", 10.0, 9.9) < 0 and slippage("sell", 10.0, 10.1) < 0
    print("dry_run_assertions=PASS (insufficient / pass / kill / boundary / sign)")


def main():
    dry_run()
    print("=== REAL LEDGER ===")
    if not LEDGER.exists():
        with TEMPLATE.open("w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()
        print(f"ledger.csv not found; wrote empty template {TEMPLATE.name} (header only)")
        print("real_legs=0 status=NOT_JUDGEABLE (62 paper 0/30, awaiting real legs)")
        return 0
    with LEDGER.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    legs, funnel = valid_legs(rows)
    print_result("real", judge(legs), funnel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
