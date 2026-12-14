#!/usr/bin/env python3
"""2851 turnover上限全量核: 流式读3年主板面板, 核2846草案上限100(百分数口径)是否误杀真实行.
只核分布, 不改判据数值. 自包含, csv+gzip逐行, 仅存turnover float数组算分位.
"""
import csv, gzip, heapq, math, os
from array import array
from collections import defaultdict

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt")
CAP_PCT = 100.0  # 2846草案 TURNOVER_MAX_PCT, 百分数口径

def pct(sorted_vals, q):
    """线性插值分位 (numpy默认linear口径), q in [0,1]."""
    n = len(sorted_vals)
    if n == 0:
        return float("nan")
    if n == 1:
        return sorted_vals[0]
    pos = q * (n - 1)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return sorted_vals[lo]
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)

def main():
    vals = array("d")
    by_source = defaultdict(lambda: array("d"))
    rows = blank = invalid = negative = zero = 0
    gt = {1: 0, 10: 0, 50: 0, 83.45: 0, 100: 0}
    top10 = []  # heap of (turnover, date, code)
    date_min = date_max = None
    with gzip.open(PANEL, "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows += 1
            d = row.get("date", "")
            date_min = d if date_min is None or d < date_min else date_min
            date_max = d if date_max is None or d > date_max else date_max
            raw = (row.get("turnover") or "").strip()
            if raw == "":
                blank += 1
                continue
            try:
                v = float(raw)
            except ValueError:
                invalid += 1
                continue
            if not math.isfinite(v):
                invalid += 1
                continue
            if v < 0:
                negative += 1
            if v == 0:
                zero += 1
            vals.append(v)
            by_source[row.get("source", "")].append(v)
            for t in gt:
                if v > t:
                    gt[t] += 1
            item = (v, d, row.get("code", ""))
            if len(top10) < 10:
                heapq.heappush(top10, item)
            elif v > top10[0][0]:
                heapq.heapreplace(top10, item)
    s = sorted(vals)
    n = len(s)
    # 百分数换算口径: 假设raw为小数(fraction), pct=raw*100, pct>100 <=> raw>1
    pct_gt100 = gt[1]
    pct_max = s[-1] * 100 if n else float("nan")
    lines = []
    lines.append(f"panel={PANEL}")
    lines.append(f"rows={rows} date_min={date_min} date_max={date_max}")
    lines.append(f"turnover_nonempty_finite={n} blank={blank} invalid_or_nonfinite={invalid} negative={negative} zero={zero}")
    lines.append(f"raw_min={s[0]:.6g} raw_median={pct(s,0.5):.6g} raw_p90={pct(s,0.9):.6g} raw_p99={pct(s,0.99):.6g} raw_p999={pct(s,0.999):.6g} raw_p9999={pct(s,0.9999):.6g} raw_max={s[-1]:.6g}")
    lines.append("raw_gt_counts " + " ".join(f">{t}={c}" for t, c in gt.items()))
    lines.append(f"raw_gt100_share={gt[100]/n:.6g}" if n else "raw_gt100_share=nan")
    lines.append(f"if_raw_is_fraction_pct_x100: pct_median={pct(s,0.5)*100:.6g} pct_max={pct_max:.6g} pct_gt100_count={pct_gt100} pct_gt100_share={pct_gt100/n:.6g}")
    lines.append(f"cap100_if_raw_is_percent: killed_rows={gt[100]} (raw>100) headroom_max_to_cap={CAP_PCT - s[-1]:.6g}")
    lines.append(f"cap100_if_filler_writes_fraction: trigger_requires_fraction>100 i.e. true_pct>10000; a true 135% day written as 1.35 passes cap; max_fraction_equiv_of_panel_max={s[-1]/100:.6g} << 100 so cap never triggers on fraction-filled data")
    lines.append("by_source:")
    for src in sorted(by_source):
        a = sorted(by_source[src])
        lines.append(f"  source={src!r} n={len(a)} median={pct(a,0.5):.6g} p99={pct(a,0.99):.6g} max={a[-1]:.6g} gt10={sum(1 for v in a if v>10)} gt100={sum(1 for v in a if v>100)}")
    lines.append("top10_raw_turnover:")
    for v, d, code in sorted(top10, reverse=True):
        lines.append(f"  date={d} code={code} turnover={v:.6g}")
    lines.append(f"OVERALL item=2851 rows={rows} nonempty={n} raw_median={pct(s,0.5):.6g} raw_p99={pct(s,0.99):.6g} raw_p999={pct(s,0.999):.6g} raw_max={s[-1]:.6g} raw_gt1={gt[1]} raw_gt10={gt[10]} raw_gt100={gt[100]} pct_x100_gt100={pct_gt100} pct_x100_max={pct_max:.6g} cap100_percent_kills={gt[100]} formal_pass=0 trials=0_new paper_only=1 no_network=1")
    text = "\n".join(lines) + "\n"
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(text, end="")

if __name__ == "__main__":
    main()
