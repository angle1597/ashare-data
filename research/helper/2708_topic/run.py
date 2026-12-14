#!/usr/bin/env python3
"""2708 snapshot observation-layer field trial wiring (local copy only).

Wires the two 2703-cleared snapshot fields into a LOCAL COPY of the
observation-watchlist judgement and runs the funnel on the 2026-12-14
observation watchlist. NO formal signal is issued.

Sources (stated explicitly; nothing invented):
  - Snapshot 2026-12-14 (2697 landing, local only, not in repo):
    ~/workspace/2697_task/snapshot/snapshot_20261214.csv.gz
    columns: snapshot_date,fetch_time_cst,symbol,code,name,trade,settlement,
    open,high,low,volume,amount,turnoverratio,ticktime,changepercent,
    pricechange,mktcap,nmc,per,pb,buy,sell
  - Panel known amount/turnover segment ends 2026-12-08 (local):
    ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
    columns: date,code,symbol,open,high,low,close,volume,amount,prev_close,
    isST,turnover,source
  - Observation watchlist definition: 2700_topic report (inheriting 2682),
    2026-12-14 rows: placeholder version [sh603378,sz001234,sz002743,sz002816]
    (incl. 3 never-in-formal names), carryover version [sz001234].
    Formal list = []. Both versions labelled
    OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL.
  - Field gates from 2703_topic: amount bound check low*volume<=amount<=
    high*volume with 0.1% tolerance (day unusable if tol-viol rate>0.5%);
    turnover implied float shares vs panel 6-day median implied shares,
    absdev>1% flagged/excluded in observation judgement.

Equivalence with baostock amount/turn same-day is UNVERIFIED (no overlap
day). Observation layer only; does not unlock fail-closed, not a signal.
"""
import argparse, csv, gzip, os, statistics
from collections import defaultdict

MAINBOARD_PREFIX = ("600","601","603","605","000","001","002","003")
PANEL_KNOWN_END = "2026-12-08"
TURN_MEDIAN_START = "2026-12-01"   # 6 known days 12-01..12-08 (2703)
AMOUNT_TOL = 0.001                 # 0.1%
AMOUNT_DAY_MAX_VIOL_RATE = 0.005   # 0.5% (2703 observation condition)
TURN_FLAG_ABSDEV = 0.01            # >1% flag/exclude (2703)
WATCHLIST_PLACEHOLDER = ["sh603378","sz001234","sz002743","sz002816"]
WATCHLIST_CARRYOVER = ["sz001234"]
LABEL = "OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL"

def f(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

def judge(sym, snap, panel_median_shares):
    """Local-copy observation judgement for one symbol. Returns dict."""
    r = snap.get(sym)
    if r is None:
        return dict(symbol=sym, in_snapshot=False, verdict="DROP_NOT_IN_SNAPSHOT")
    vol, amt, trade = f(r["volume"]), f(r["amount"]), f(r["trade"])
    low, high, turn = f(r["low"]), f(r["high"]), f(r["turnoverratio"])
    d = dict(symbol=sym, name=r["name"], in_snapshot=True, trade=trade,
             volume=vol, amount=amt, turnoverratio=turn)
    if not (vol > 0 and amt > 0 and trade > 0):
        d["verdict"] = "DROP_ZERO_OR_MISSING"; return d
    vwap = amt / vol
    d["vwap"] = vwap; d["vwap_over_trade"] = vwap / trade
    d["amount_strict_inside"] = low * vol <= amt <= high * vol
    d["amount_tol_ok"] = low * vol * (1 - AMOUNT_TOL) <= amt <= high * vol * (1 + AMOUNT_TOL)
    if turn > 0 and sym in panel_median_shares:
        implied = vol / (turn / 100.0)
        ratio = implied / panel_median_shares[sym]
        d["turn_ratio_vs_panel_median6"] = ratio
        d["turn_absdev_pct"] = abs(ratio - 1) * 100
        d["turnover_flag_gt1pct"] = abs(ratio - 1) > TURN_FLAG_ABSDEV
    else:
        d["turn_ratio_vs_panel_median6"] = None
        d["turnover_flag_gt1pct"] = True  # no baseline -> flag, never silent-use
        d["turn_note"] = "no_panel_baseline_or_zero_turnover"
    if not d["amount_tol_ok"]:
        d["verdict"] = "DROP_AMOUNT_BOUND_VIOL"
    elif d["turnover_flag_gt1pct"]:
        d["verdict"] = "FLAGGED_TURNOVER_OUTLIER_EXCLUDED_FROM_OBSERVATION"
    else:
        d["verdict"] = "RETAINED_OBSERVATION_ONLY"
    return d

def funnel(name, symbols, snap, panel_median_shares):
    print(f"\n-- funnel {name} ({LABEL}) --")
    rows = [judge(s, snap, panel_median_shares) for s in symbols]
    n0 = len(rows)
    n_snap = sum(r["in_snapshot"] for r in rows)
    n_active = sum(r.get("verdict") != "DROP_ZERO_OR_MISSING" and r["in_snapshot"] for r in rows)
    n_amt = sum(bool(r.get("amount_tol_ok")) for r in rows)
    n_flag = sum(bool(r.get("turnover_flag_gt1pct")) for r in rows)
    n_ret = sum(r["verdict"] == "RETAINED_OBSERVATION_ONLY" for r in rows)
    print(f"funnel {name}: watchlist={n0} -> in_snapshot={n_snap} -> active={n_active} "
          f"-> amount_tol_ok={n_amt} -> turnover_flagged_gt1pct={n_flag} "
          f"-> retained_observation_only={n_ret}")
    for r in rows:
        if r["in_snapshot"] and "vwap" in r:
            print(f"  {r['symbol']} {r['name']} trade={r['trade']:.3f} volume={r['volume']:.0f} "
                  f"amount={r['amount']:.0f} vwap={r['vwap']:.6f} vwap/trade={r['vwap_over_trade']:.6f} "
                  f"amount_strict_inside={r['amount_strict_inside']} amount_tol_ok={r['amount_tol_ok']} "
                  f"turnoverratio={r['turnoverratio']:.5f} "
                  f"turn_ratio_vs_panel_median6={r['turn_ratio_vs_panel_median6'] if r['turn_ratio_vs_panel_median6'] is None else round(r['turn_ratio_vs_panel_median6'],6)} "
                  f"turn_absdev_pct={r.get('turn_absdev_pct', float('nan')):.4f} "
                  f"turnover_flag={r['turnover_flag_gt1pct']} verdict={r['verdict']}")
        else:
            print(f"  {r['symbol']} verdict={r['verdict']}")
    return rows

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=os.path.expanduser(
        "~/workspace/2697_task/snapshot/snapshot_20261214.csv.gz"))
    ap.add_argument("--panel", default=os.path.expanduser(
        "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
    args = ap.parse_args()
    print("== 2708 snapshot observation-layer fields wired into watchlist judgement (local copy) ==")
    print(f"snapshot={args.snapshot}")
    print(f"panel={args.panel} panel_known_amount_turnover_end={PANEL_KNOWN_END}")
    print(f"label={LABEL} formal_signal_issued=0 formal_pass=0")

    with gzip.open(args.snapshot, "rt", encoding="utf-8") as fh:
        all_rows = list(csv.DictReader(fh))
    snap = {r["symbol"]: r for r in all_rows if r["code"][:3] in MAINBOARD_PREFIX}
    dates = sorted({r["snapshot_date"] for r in all_rows})
    print(f"funnel snapshot_rows={len(all_rows)} mainboard_rows={len(snap)} snapshot_dates={dates}")

    # panel 6-day median implied float shares (2703 B2 baseline)
    implied_by_sym = defaultdict(list)
    with gzip.open(args.panel, "rt", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if TURN_MEDIAN_START <= r["date"] <= PANEL_KNOWN_END:
                vol, turn = f(r["volume"]), f(r["turnover"])
                if vol > 0 and turn > 0:
                    implied_by_sym[r["symbol"]].append(vol / (turn / 100.0))
    panel_median = {s: statistics.median(v) for s, v in implied_by_sym.items()}
    print(f"panel_median6_baseline_symbols={len(panel_median)} window={TURN_MEDIAN_START}..{PANEL_KNOWN_END}")

    # day-level gates over whole mainboard active set (replicates 2703 counts)
    active = {s: r for s, r in snap.items()
              if f(r["volume"]) > 0 and f(r["amount"]) > 0 and f(r["trade"]) > 0}
    tol_viol = [s for s, r in active.items()
                if not (f(r["low"]) * f(r["volume"]) * (1 - AMOUNT_TOL) <= f(r["amount"])
                        <= f(r["high"]) * f(r["volume"]) * (1 + AMOUNT_TOL))]
    strict_viol = [s for s, r in active.items()
                   if not (f(r["low"]) * f(r["volume"]) <= f(r["amount"]) <= f(r["high"]) * f(r["volume"]))]
    ratios = {}
    for s, r in active.items():
        if f(r["turnoverratio"]) > 0 and s in panel_median:
            ratios[s] = (f(r["volume"]) / (f(r["turnoverratio"]) / 100.0)) / panel_median[s]
    gt1 = [s for s, v in ratios.items() if abs(v - 1) > TURN_FLAG_ABSDEV]
    within01 = sum(abs(v - 1) <= 0.001 for v in ratios.values())
    print(f"\n== day-level gates (mainboard active={len(active)}) ==")
    print(f"amount strict_viol={len(strict_viol)} tol0.1pct_viol={len(tol_viol)} "
          f"tol_viol_rate_pct={len(tol_viol)/len(active)*100:.3f} (<=0.5 required) "
          f"amount_day_usable={len(tol_viol)/len(active) <= AMOUNT_DAY_MAX_VIOL_RATE}")
    print(f"turnover ratio_n={len(ratios)} within0.1pct={within01} ({within01/len(ratios)*100:.2f}%) "
          f"flag_gt1pct={len(gt1)} median_ratio={statistics.median(ratios.values()):.6f}")
    print("crosscheck_vs_2703: tol_viol 0, strict_viol 5, flag_gt1pct 16, within0.1pct 98.81% expected")

    funnel("watchlist_placeholder_20261214", WATCHLIST_PLACEHOLDER, snap, panel_median)
    funnel("watchlist_carryover_20261214", WATCHLIST_CARRYOVER, snap, panel_median)

    print("\n== verdict ==")
    print("observation_layer_wiring=OK_LOCAL_COPY_ONLY (amount bound check + turnover outlier flag)")
    print("equivalence_unverified: no same-day baostock amount/turn overlap "
          "(panel stops 2026-12-08, snapshot 2026-12-14); single snapshot day; "
          "outlier causes unverified; NOT for formal rules / fail-closed unlock")
    print(f"{LABEL} formal_signal_issued=0 formal_pass=0")

if __name__ == "__main__":
    main()
