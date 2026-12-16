#!/usr/bin/env python3
"""5072: 62 seed0 ledger rolling-window length comparison 12/24/36 months.

Closed trades only, grouped by entry_date, net_r_05 (0.5% cost).
Windows: [start, start+L months), starts every 6 months anchored at
2021-03-01 (month of first entry 2021-03-31). Primary set = full windows
only (end <= 2026-12-01, i.e. last full window of every length ends
2026-09-01). The 2026-09-01.. tail stub and the next (incomplete) window
of each length are reported separately, never in the primary shares.
Weekly t: entry ISO-week means -> single-sample t (ddof=1); overlapping
holds / overlapping windows => descriptive only, not independent OOS.
No refitting: this slices a fixed ledger, it is not true out-of-sample.
"""
import csv, math, statistics
from collections import defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parent / "5062_task" / "ledger_62_seed0.csv"
ANCHOR = date(2021, 3, 1)
DATA_END = date(2026, 12, 1)  # exclusive; exits through 2026-11-30
STEP_M = 6
LENGTHS = (12, 24, 36)

def add_months(d, m):
    y = d.year + (d.month - 1 + m) // 12
    mo = (d.month - 1 + m) % 12 + 1
    return date(y, mo, 1)

def load():
    rows = []
    with open(LEDGER, newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] != "closed":
                continue
            rows.append((date.fromisoformat(r["entry_date"]),
                         float(r["net_r_05"]), r["code"]))
    rows.sort()
    return rows

def stats(sel):
    """sel: list of (entry_date, net, code) -> dict"""
    n = len(sel)
    if n == 0:
        return dict(n=0, mean=float("nan"), median=float("nan"),
                    win=float("nan"), weeks=0, wt=float("nan"), total=0.0)
    nets = [x[1] for x in sel]
    by_week = defaultdict(list)
    for d, net, _ in sel:
        iso = d.isocalendar()
        by_week[(iso[0], iso[1])].append(net)
    wk = [statistics.fmean(v) for v in by_week.values()]
    if len(wk) > 1 and statistics.pstdev(wk) > 0:
        wt = statistics.fmean(wk) / (statistics.stdev(wk) / math.sqrt(len(wk)))
    else:
        wt = float("nan")
    return dict(n=n, mean=statistics.fmean(nets),
                median=statistics.median(nets),
                win=sum(1 for x in nets if x > 0) / n,
                weeks=len(wk), wt=wt, total=sum(nets))

def fmt_window(label, start, end, s, flag=""):
    return (f"| {label} | {start} | {end} | {s['n']} | {s['mean']*100:+.2f}% | "
            f"{s['median']*100:+.2f}% | {s['win']*100:.1f}% | {s['weeks']} | "
            f"{s['wt']:+.2f} | {s['total']:+.4f} |{flag}")

def main():
    rows = load()
    out = []
    out.append(f"ledger={LEDGER.name} closed={len(rows)} "
               f"entry {rows[0][0]}..{rows[-1][0]}")
    full = stats(rows)
    out.append(f"FULL n={full['n']} mean={full['mean']:.6f} "
               f"median={full['median']:.6f} win={full['win']:.4f} "
               f"weeks={full['weeks']} weekly_t={full['wt']:.4f} "
               f"sum={full['total']:.4f}")
    # reconciliation vs 5062
    assert len(rows) == 913 and full["weeks"] == 262
    assert abs(full["mean"] - 0.009518) < 5e-7, full["mean"]

    summaries = {}
    for L in LENGTHS:
        wins, partial = [], None
        k = 0
        while True:
            start = add_months(ANCHOR, STEP_M * k)
            end = add_months(start, L)
            if start >= DATA_END:
                break
            sel = [x for x in rows if start <= x[0] < end]
            s = stats(sel)
            if end <= DATA_END:
                wins.append((start, end, s))
            else:
                partial = (start, end, s)  # first incomplete window only
                break
            k += 1
        summaries[L] = (wins, partial)
        out.append("")
        out.append(f"## {L}M windows (step 6M, full only in primary)")
        out.append("| 窗 | 起 | 止(不含) | 笔数 | 净均 | 净中位 | 胜率 | 周数 | 周t | 净和 |")
        out.append("|---|---|---|---|---|---|---|---|---|---|")
        for i, (st, en, s) in enumerate(wins, 1):
            out.append(fmt_window(f"{L}M-{i}", st, en, s))
        if partial:
            st, en, s = partial
            obs_end = min(en, DATA_END)
            out.append(fmt_window(f"{L}M-partial*", st, en, s,
                                  f" 实际观测至{obs_end}(不含),不计入份额"))
        means = [s["mean"] for _, _, s in wins]
        wts = [s["wt"] for _, _, s in wins]
        wins_sorted = sorted(wins, key=lambda w: w[2]["mean"])
        worst, best = wins_sorted[0], wins_sorted[-1]
        pos = sum(1 for m in means if m > 0)
        pos_t = sum(1 for t in wts if t > 0)
        sig = sum(1 for t in wts if t >= 2)
        neg_t = min(wins, key=lambda w: w[2]["wt"])
        q = statistics.quantiles(means, n=4) if len(means) > 1 else [float("nan")]*3
        out.append(f"SUMMARY {L}M: windows={len(wins)} pos_mean={pos}/{len(wins)}"
                   f"={pos/len(wins):.3f} pos_weekly_t={pos_t}/{len(wins)}"
                   f" weekly_t>=2:{sig}/{len(wins)}"
                   f" median_window_mean={statistics.median(means)*100:+.3f}%"
                   f" q1={q[0]*100:+.3f}% q3={q[2]*100:+.3f}%"
                   f" range=[{min(means)*100:+.3f}%,{max(means)*100:+.3f}%]"
                   f" sd_window_mean={statistics.stdev(means)*100:.3f}%"
                   f" n_per_window=[{min(s['n'] for _,_,s in wins)},"
                   f"{max(s['n'] for _,_,s in wins)}]"
                   f" winrate_range=[{min(s['win'] for _,_,s in wins)*100:.1f}%,"
                   f"{max(s['win'] for _,_,s in wins)*100:.1f}%]")
        out.append(f"  worst_by_mean {worst[0]}..{worst[1]} n={worst[2]['n']} "
                   f"mean={worst[2]['mean']*100:+.3f}% win={worst[2]['win']*100:.1f}% "
                   f"weekly_t={worst[2]['wt']:+.3f}")
        out.append(f"  best_by_mean  {best[0]}..{best[1]} n={best[2]['n']} "
                   f"mean={best[2]['mean']*100:+.3f}% win={best[2]['win']*100:.1f}% "
                   f"weekly_t={best[2]['wt']:+.3f}")
        out.append(f"  worst_by_weekly_t {neg_t[0]}..{neg_t[1]} n={neg_t[2]['n']} "
                   f"mean={neg_t[2]['mean']*100:+.3f}% weekly_t={neg_t[2]['wt']:+.3f}")

    # tail stub excluded from every full window (all end 2026-09-01)
    tail = [x for x in rows if x[0] >= date(2026, 9, 1)]
    ts = stats(tail)
    out.append("")
    out.append(f"TAIL_STUB entry>=2026-09-01 (excluded from all full windows): "
               f"n={ts['n']} mean={ts['mean']*100:+.3f}% win={ts['win']*100:.1f}% "
               f"weeks={ts['weeks']} weekly_t={ts['wt']:+.3f} sum={ts['total']:+.4f}")
    head = [x for x in rows if x[0] < ANCHOR]
    out.append(f"HEAD entry<{ANCHOR}: n={len(head)}")
    # non-overlapping check for reference (step = length, same anchor)
    out.append("")
    out.append("NONOVERLAP_REF (step=length, full windows only, descriptive):")
    for L in LENGTHS:
        parts, k = [], 0
        while True:
            start = add_months(ANCHOR, L * k)
            end = add_months(start, L)
            if end > DATA_END:
                break
            s = stats([x for x in rows if start <= x[0] < end])
            parts.append(f"{start}..{end} n={s['n']} mean={s['mean']*100:+.2f}% "
                         f"win={s['win']*100:.1f}% wt={s['wt']:+.2f}")
            k += 1
        out.append(f"  {L}M: " + " ; ".join(parts))
    out.append("")
    out.append("formal_pass=0")
    text = "\n".join(out) + "\n"
    (HERE / "output.txt").write_text(text)
    print(text, end="")

if __name__ == "__main__":
    main()
