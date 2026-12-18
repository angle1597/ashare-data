#!/usr/bin/env python3
"""HELPER 6757: 2026-12-18 prev_close vs 2026-12-17 close continuity check.

Mechanism: daily return denominator is prev_close; ex-rights adjustments or
data misalignment must be identified before using 12-18 returns.
Diagnostic only, no strategy, formal_pass=0.
"""
import csv
import gzip
import hashlib
import statistics
from collections import Counter
from pathlib import Path

SRC = Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
D_PREV = "2026-12-17"
D_CUR = "2026-12-18"


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v


def pctile(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac


def main():
    h = hashlib.sha256()
    with open(SRC, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    print(f"manifest src={SRC}")
    print(f"manifest sha256={h.hexdigest()} bytes={SRC.stat().st_size}")
    print(f"manifest dates prev={D_PREV} cur={D_CUR} trial_count=1 diagnostic_only=1")

    rows = {D_PREV: {}, D_CUR: {}}
    dup = Counter()
    total_scanned = 0
    with gzip.open(SRC, "rt", newline="") as fh:
        reader = csv.DictReader(fh)
        print(f"columns={','.join(reader.fieldnames or [])}")
        for r in reader:
            total_scanned += 1
            d = r["date"]
            if d not in rows:
                continue
            sym = r["symbol"]
            if sym in rows[d]:
                dup[d] += 1
            rows[d][sym] = r

    print("funnel:")
    print(f"  scanned_rows={total_scanned}")
    for d in (D_PREV, D_CUR):
        print(f"  rows_{d}={len(rows[d])} duplicate_symbol_rows={dup[d]}")
    prev_syms = set(rows[D_PREV])
    cur_syms = set(rows[D_CUR])
    both = sorted(prev_syms & cur_syms)
    print(f"  only_{D_PREV}={len(prev_syms - cur_syms)}")
    print(f"  only_{D_CUR}={len(cur_syms - prev_syms)}")
    print(f"  both_days={len(both)}")

    exact = 0
    within_0001 = 0
    over_0001 = []
    missing = 0
    nonpos = 0
    diffs = []       # prev_close_cur - close_prev (signed)
    absdiffs = []
    reldiffs = []    # (prev_close_cur - close_prev) / close_prev
    for sym in both:
        close_prev = fnum(rows[D_PREV][sym]["close"])
        prev_close_cur = fnum(rows[D_CUR][sym]["prev_close"])
        if close_prev is None or prev_close_cur is None:
            missing += 1
            continue
        if close_prev <= 0 or prev_close_cur <= 0:
            nonpos += 1
            continue
        diff = prev_close_cur - close_prev
        diffs.append(diff)
        absdiffs.append(abs(diff))
        reldiffs.append(diff / close_prev)
        if diff == 0.0:
            exact += 1
        if abs(diff) <= 0.001:
            within_0001 += 1
        else:
            over_0001.append((sym, rows[D_CUR][sym]["code"], close_prev, prev_close_cur, diff, diff / close_prev))

    n = len(diffs)
    print(f"  comparable_both_valid={n} missing={missing} nonpositive={nonpos}")
    print(f"prev_close_eq_prev_close_exact={exact} ({exact/n*100:.4f}% of comparable)" if n else "prev_close_eq=NA")
    print(f"abs_dev_le_0.001={within_0001} ({within_0001/n*100:.4f}%)" if n else "")
    print(f"abs_dev_gt_0.001={len(over_0001)} ({len(over_0001)/n*100:.4f}%)" if n else "")

    buckets = [
        ("abs=0", lambda a: a == 0),
        ("0<abs<=0.001", lambda a: 0 < a <= 0.001),
        ("0.001<abs<=0.01", lambda a: 0.001 < a <= 0.01),
        ("0.01<abs<=0.05", lambda a: 0.01 < a <= 0.05),
        ("0.05<abs<=0.10", lambda a: 0.05 < a <= 0.10),
        ("0.10<abs<=0.50", lambda a: 0.10 < a <= 0.50),
        ("abs>0.50", lambda a: a > 0.50),
    ]
    print("abs_dev_distribution_yuan:")
    for name, pred in buckets:
        c = sum(1 for a in absdiffs if pred(a))
        print(f"  {name}: {c} ({c/n*100:.4f}%)" if n else f"  {name}: {c}")

    rel_buckets = [
        ("abs_rel=0", lambda a: a == 0),
        ("0<abs_rel<=0.01%", lambda a: 0 < a <= 0.0001),
        ("0.01%<abs_rel<=0.1%", lambda a: 0.0001 < a <= 0.001),
        ("0.1%<abs_rel<=1%", lambda a: 0.001 < a <= 0.01),
        ("1%<abs_rel<=5%", lambda a: 0.01 < a <= 0.05),
        ("abs_rel>5%", lambda a: a > 0.05),
    ]
    absrel = [abs(x) for x in reldiffs]
    print("abs_rel_dev_distribution:")
    for name, pred in rel_buckets:
        c = sum(1 for a in absrel if pred(a))
        print(f"  {name}: {c} ({c/n*100:.4f}%)" if n else f"  {name}: {c}")

    if absdiffs:
        s = sorted(absdiffs)
        print("abs_dev_yuan_stats: "
              f"median={statistics.median(s):.6f} mean={statistics.fmean(s):.6f} "
              f"p90={pctile(s,0.90):.6f} p99={pctile(s,0.99):.6f} max={s[-1]:.6f}")
        sr = sorted(absrel)
        print("abs_rel_dev_stats: "
              f"median={statistics.median(sr)*100:.6f}% mean={statistics.fmean(sr)*100:.6f}% "
              f"p90={pctile(sr,0.90)*100:.6f}% p99={pctile(sr,0.99)*100:.6f}% max={sr[-1]*100:.6f}%")
        print(f"signed_dev_counts pos={sum(1 for d in diffs if d>0)} neg={sum(1 for d in diffs if d<0)} zero={sum(1 for d in diffs if d==0)}")

    over_sorted = sorted(over_0001, key=lambda t: abs(t[4]), reverse=True)
    print("top_abs_dev_samples_code_only_name_unverified:")
    for sym, code, cp, pc, diff, rel in over_sorted[:10]:
        print(f"  code={code} symbol={sym} close_1217={cp:.4f} prev_close_1218={pc:.4f} "
              f"diff={diff:+.4f} rel={rel*100:+.4f}%")
    rel_sorted = sorted(over_0001, key=lambda t: abs(t[5]), reverse=True)
    print("top_abs_rel_dev_samples_code_only_name_unverified:")
    for sym, code, cp, pc, diff, rel in rel_sorted[:10]:
        print(f"  code={code} symbol={sym} close_1217={cp:.4f} prev_close_1218={pc:.4f} "
              f"diff={diff:+.4f} rel={rel*100:+.4f}%")

    # 12-18 return median: primary definition close/prev_close-1 (all 12-18 rows),
    # plus cross-checks on both-days subset and vs 12-17 close denominator.
    def ret_stats(label, vals):
        if not vals:
            print(f"{label}: n=0")
            return
        sv = sorted(vals)
        print(f"{label}: n={len(vals)} median={statistics.median(sv)*100:.6f}% "
              f"mean={statistics.fmean(sv)*100:.6f}% p25={pctile(sv,0.25)*100:.6f}% "
              f"p75={pctile(sv,0.75)*100:.6f}% min={sv[0]*100:.4f}% max={sv[-1]*100:.4f}% "
              f"up={sum(1 for v in vals if v>0)} down={sum(1 for v in vals if v<0)} flat={sum(1 for v in vals if v==0)}")

    rets_all = []
    for sym, r in rows[D_CUR].items():
        c, pc = fnum(r["close"]), fnum(r["prev_close"])
        if c is not None and pc is not None and pc > 0:
            rets_all.append(c / pc - 1)
    ret_stats("ret_1218_close_over_prev_close_all_rows", rets_all)

    rets_both_pc, rets_both_cp = [], []
    for sym in both:
        c = fnum(rows[D_CUR][sym]["close"])
        pc = fnum(rows[D_CUR][sym]["prev_close"])
        cp = fnum(rows[D_PREV][sym]["close"])
        if c is not None and pc is not None and pc > 0:
            rets_both_pc.append(c / pc - 1)
        if c is not None and cp is not None and cp > 0:
            rets_both_cp.append(c / cp - 1)
    ret_stats("ret_1218_close_over_prev_close_both_days", rets_both_pc)
    ret_stats("ret_1218_close_over_close_1217_both_days", rets_both_cp)
    print("reference_6721_median=-0.357% (to verify against ret_1218_close_over_prev_close_all_rows)")

    print("formal_pass=0")


if __name__ == "__main__":
    main()
