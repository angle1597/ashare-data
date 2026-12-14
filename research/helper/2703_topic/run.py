#!/usr/bin/env python3
"""2703 snapshot amount/turnover caliber comparison.

Inputs (local only, no network):
  - 2697 Sina snapshot 2026-12-14: ~/workspace/2697_task/snapshot/snapshot_20261214.csv.gz
  - panel (baostock-aligned amount/turnover known segment ends 2026-12-08):
    ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz

Checks:
  A. snapshot amount vs close x volume bounds: low*volume <= amount <= high*volume,
     vwap=amount/volume vs close; calibrated against panel known-segment days.
  B. turnoverratio implied float shares vs snapshot nmc (same payload, circular)
     and vs panel-implied float shares / known float market cap (external).
Equivalence with baostock amount/turn on the same day is NOT verified here:
panel amount/turnover stop at 2026-12-08, snapshot is 2026-12-14, no overlap day.
"""
import argparse
import csv
import gzip
import os
import statistics
from collections import defaultdict

MAINBOARD_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
PANEL_CALIB_START = "2026-11-24"   # last 11 known amount/turnover trading days
PANEL_KNOWN_END = "2026-12-08"     # panel amount/turnover stop here (manifest)
TURN_MEDIAN_DAYS = 6               # 2026-12-01..2026-12-08


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def quant(vals):
    vals = sorted(vals)
    n = len(vals)

    def q(p):
        return vals[min(n - 1, int(p * n))]

    return (f"n={n} min={vals[0]:.6f} p1={q(0.01):.6f} p5={q(0.05):.6f} "
            f"median={statistics.median(vals):.6f} p95={q(0.95):.6f} "
            f"p99={q(0.99):.6f} max={vals[-1]:.6f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=os.path.expanduser(
        "~/workspace/2697_task/snapshot/snapshot_20261214.csv.gz"))
    ap.add_argument("--panel", default=os.path.expanduser(
        "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
    args = ap.parse_args()

    print("== 2703 snapshot amount/turnover caliber comparison ==")
    print(f"snapshot={args.snapshot}")
    print(f"panel={args.panel} panel_known_amount_turnover_end={PANEL_KNOWN_END}")

    with gzip.open(args.snapshot, "rt", encoding="utf-8") as fh:
        all_rows = list(csv.DictReader(fh))
    snap = {r["symbol"]: r for r in all_rows if r["code"][:3] in MAINBOARD_PREFIX}
    print(f"funnel snapshot_rows={len(all_rows)} mainboard_rows={len(snap)}")
    active = {s: r for s, r in snap.items()
              if f(r["volume"]) > 0 and f(r["amount"]) > 0 and f(r["trade"]) > 0}
    print(f"funnel mainboard_active(volume>0,amount>0,trade>0)={len(active)} "
          f"zero_or_missing={len(snap) - len(active)} "
          f"examples={sorted(set(snap) - set(active))}")

    panel = defaultdict(dict)
    with gzip.open(args.panel, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if PANEL_CALIB_START <= r["date"] <= PANEL_KNOWN_END:
                panel[r["date"]][r["symbol"]] = r
    calib_dates = sorted(panel)
    print(f"panel_calib_dates={calib_dates} rows_per_day="
          f"{[len(panel[d]) for d in calib_dates]}")

    # ---- A. amount bounds: snapshot ----
    print("\n== A snapshot amount vs low/high x volume bounds ==")
    strict_viol, tol_viol = [], []
    vwap_close = []
    for sym, r in sorted(active.items()):
        v, a = f(r["volume"]), f(r["amount"])
        lo, hi, trade = f(r["low"]), f(r["high"]), f(r["trade"])
        vwap_close.append(a / (v * trade))
        if not (lo * v <= a <= hi * v):
            rel = a / (lo * v) - 1 if a < lo * v else a / (hi * v) - 1
            strict_viol.append((sym, r["name"], a / v, lo, hi, rel))
        if not (lo * v * 0.999 <= a <= hi * v * 1.001):
            tol_viol.append(sym)
    print(f"snapshot amount_bounds strict_inside={len(active) - len(strict_viol)}/{len(active)} "
          f"strict_viol={len(strict_viol)} tol0.1pct_viol={len(tol_viol)}")
    for sym, name, vwap, lo, hi, rel in strict_viol:
        print(f"  strict_viol {sym} {name} vwap={vwap:.6f} low={lo} high={hi} rel_beyond={rel:.3e}")
    print(f"snapshot amount/(volume*trade) {quant(vwap_close)}")
    print(f"snapshot amount_median_yuan={statistics.median([f(r['amount']) for r in active.values()]):.0f}")

    # ---- A2. amount bounds: panel known-segment calibration ----
    print("\n== A2 panel known-segment amount bounds calibration ==")
    panel_medians, panel_viol_rates = [], []
    for d in calib_dates:
        rows = [r for r in panel[d].values()
                if f(r["volume"]) > 0 and f(r["amount"]) > 0 and f(r["low"]) > 0]
        viol = [r for r in rows
                if not (f(r["low"]) * f(r["volume"]) <= f(r["amount"])
                        <= f(r["high"]) * f(r["volume"]))]
        rat = [f(r["amount"]) / (f(r["volume"]) * f(r["close"])) for r in rows]
        panel_medians.append(statistics.median(rat))
        panel_viol_rates.append(len(viol) / len(rows))
        print(f"panel {d} amount_bounds strict_viol={len(viol)}/{len(rows)} "
              f"({len(viol)/len(rows)*100:.3f}%) vwap/close {quant(rat)}")
    print(f"panel_daily_vwap_close_median_range=[{min(panel_medians):.6f},{max(panel_medians):.6f}] "
          f"panel_daily_strict_viol_rate_range_pct=[{min(panel_viol_rates)*100:.3f},"
          f"{max(panel_viol_rates)*100:.3f}]")

    # ---- B1. turnover internal vs nmc (same payload, circular) ----
    print("\n== B1 turnoverratio implied float shares vs snapshot nmc (same payload) ==")
    ratios, pp_diffs = [], []
    for r in active.values():
        v, turn, trade, nmc = (f(r["volume"]), f(r["turnoverratio"]),
                               f(r["trade"]), f(r["nmc"]))
        if turn > 0 and nmc > 0:
            implied_shares = v / (turn / 100)
            ratios.append(implied_shares * trade / (nmc * 10000))
            calc_turn = v / (nmc * 10000 / trade) * 100
            pp_diffs.append(abs(calc_turn - turn))
    print(f"implied_float_mktcap/(nmc*1e4) {quant(ratios)}")
    print(f"abs(calc_turn_from_nmc - turnoverratio)_pp max={max(pp_diffs):.3e} "
          f"median={statistics.median(pp_diffs):.3e}")
    print("note: nmc unit inferred as 1e4 yuan (ratio~1 only at that scale); "
          "same-payload identity, turnoverratio appears derived from nmc, "
          "so this proves unit/definition consistency only, NOT independent equivalence")
    print(f"nmc_zero={sum(1 for r in snap.values() if f(r['nmc']) == 0)} "
          f"nmc_gt_mktcap={sum(1 for r in snap.values() if f(r['nmc']) > f(r['mktcap']) * 1.0001)} "
          f"nmc_eq_mktcap={sum(1 for r in snap.values() if f(r['nmc']) == f(r['mktcap']))}"
          f"/{len(snap)}")

    # ---- B2. turnover external vs panel-implied float shares / known float mktcap ----
    print("\n== B2 turnoverratio implied float shares vs panel known segment ==")

    def implied_panel(date, sym):
        r = panel[date].get(sym)
        if not r:
            return None
        v, t = f(r["volume"]), f(r["turnover"])
        return v / (t / 100) if v > 0 and t > 0 else None

    median_dates = calib_dates[-TURN_MEDIAN_DAYS:]
    print(f"panel_median_window={median_dates}")
    ratios, worst = [], []
    for sym, r in active.items():
        v, turn = f(r["volume"]), f(r["turnoverratio"])
        ips = [implied_panel(d, sym) for d in median_dates]
        ips = [x for x in ips if x]
        if turn > 0 and len(ips) >= 3:
            ratio = (v / (turn / 100)) / statistics.median(ips)
            ratios.append(ratio)
            worst.append((abs(ratio - 1), sym, r["name"], ratio))
    n = len(ratios)
    for thr in (0.001, 0.01, 0.05):
        cnt = sum(1 for x in ratios if abs(x - 1) > thr)
        print(f"snap_implied_shares/panel_median6 absdev>{thr*100:g}pct: {cnt}/{n} ({cnt/n*100:.2f}%)")
    print(f"snap_implied_shares/panel_median6 {quant(ratios)}")
    print("worst_outliers (cause unverified: float-share change vs definition diff):")
    for dev, sym, name, ratio in sorted(worst, reverse=True)[:10]:
        print(f"  {sym} {name} ratio={ratio:.6f} absdev={dev*100:.2f}%")
    # known float market cap form: panel-median float shares x snapshot close vs nmc
    print("known_float_mktcap form: panel_median6_float_shares*snapshot_trade "
          "vs snapshot nmc*1e4 gives the same ratio distribution inverted "
          "(nmc implied shares = turnover implied shares, see B1)")

    # panel internal baseline: last known day vs prior-5 median
    base = []
    for sym in active:
        ip = implied_panel(calib_dates[-1], sym)
        ips = [implied_panel(d, sym) for d in median_dates[:-1]]
        ips = [x for x in ips if x]
        if ip and len(ips) >= 3:
            base.append(ip / statistics.median(ips))
    nb = len(base)
    for thr in (0.001, 0.01):
        cnt = sum(1 for x in base if abs(x - 1) > thr)
        print(f"panel_baseline {calib_dates[-1]}/prior5_median absdev>{thr*100:g}pct: "
              f"{cnt}/{nb} ({cnt/nb*100:.2f}%)")
    print(f"panel_baseline_ratio {quant(base)}")

    print(f"snapshot turnoverratio_pct {quant([f(r['turnoverratio']) for r in active.values() if f(r['turnoverratio']) > 0])}")
    print(f"panel {calib_dates[-1]} turnover_pct "
          f"{quant([f(r['turnover']) for r in panel[calib_dates[-1]].values() if f(r['turnover']) > 0])}")

    # ---- decision (observation layer only; thresholds are this item's gate) ----
    print("\n== decision: observation layer only ==")
    amount_ok = (len(tol_viol) / len(active) <= 0.005
                 and min(panel_medians) <= statistics.median(vwap_close) <= max(panel_medians))
    within01 = sum(1 for x in ratios if abs(x - 1) <= 0.001) / n
    turn_ok = within01 >= 0.98 and abs(statistics.median(ratios) - 1) <= 0.001
    print(f"amount_gate tol_viol_rate={len(tol_viol)/len(active)*100:.3f}pct (<=0.5pct) "
          f"vwap_close_median_in_panel_range={min(panel_medians) <= statistics.median(vwap_close) <= max(panel_medians)} "
          f"-> amount_observation_ok={amount_ok}")
    print(f"turnover_gate within0.1pct_share={within01*100:.2f}pct (>=98pct) "
          f"median_ratio={statistics.median(ratios):.6f} -> turnover_observation_ok={turn_ok} "
          f"(flag/exclude absdev>1pct names in observation use)")
    print("equivalence_unverified: no same-day baostock amount/turn overlap "
          "(panel stops 2026-12-08, snapshot 2026-12-14); single snapshot day; "
          "outlier causes unverified; NOT for formal rules / fail-closed unlock")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
