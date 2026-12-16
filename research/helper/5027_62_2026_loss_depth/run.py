#!/usr/bin/env python3
"""5027: 62 seed0 ledger 2026 loss-depth composition audit (续5023). Audit only, no rule change.
Loss def: net_r_05 <= 0 (5023 avg_loss def; empirically no net==0, so = net<0). Win: net>0.
Quantiles: linear interpolation on sorted sample (type-7)."""
import csv, statistics, collections, math, os, sys
from datetime import date

CANDS = [
    os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "ledger_62_seed0.csv"),
]
src = next((p for p in CANDS if os.path.exists(p)), None)
if not src:
    print("HOLD ledger_62_seed0.csv not found"); sys.exit(1)
rows_all = list(csv.DictReader(open(src)))
rows = []
for r in rows_all:
    if r["status"] != "closed":
        continue
    r = dict(r)
    r["net"] = float(r["net_r_05"]); r["gross"] = float(r["gross_r"])
    r["hold"] = int(r["hold_days"]); r["defer"] = int(r["defer_days"])
    r["entry"] = date.fromisoformat(r["entry_date"]); r["year"] = r["entry"].year
    r["month"] = r["entry_date"][:7]
    rows.append(r)
print(f"LEDGER_SRC {src} bytes {os.path.getsize(src)}")
print(f"ROWS total={len(rows_all)} closed={len(rows)} open_excluded={len(rows_all)-len(rows)}")
print(f"DEF loss=net_r_05<=0 win=net_r_05>0 net_eq0={sum(r['net']==0 for r in rows)} quantile=linear_type7")

def q(xs, p):
    xs = sorted(xs)
    if not xs: return float("nan")
    if len(xs) == 1: return xs[0]
    h = (len(xs)-1)*p; lo = int(math.floor(h)); hi = min(lo+1, len(xs)-1)
    return xs[lo] + (h-lo)*(xs[hi]-xs[lo])

def week_t(rs):
    by = collections.defaultdict(list)
    for r in rs:
        iso = r["entry"].isocalendar(); by[(iso[0], iso[1])].append(r["net"])
    wm = [statistics.mean(v) for v in by.values()]
    if len(wm) < 2: return len(wm), float("nan"), float("nan")
    sd = statistics.stdev(wm)
    return len(wm), statistics.mean(wm), (statistics.mean(wm)/(sd/math.sqrt(len(wm))) if sd else float("nan"))

def fmt(x, nd=4):
    return "nan" if x != x else f"{x:+.{nd}f}"

periods = [("2021-25", [r for r in rows if r["year"] <= 2025]),
           ("2026", [r for r in rows if r["year"] == 2026]),
           ("2021-24_ex2025", [r for r in rows if r["year"] <= 2024])]

print("\n-- RECONCILE 5023 (entry-year, 0.5% net) --")
for lab, rs in periods:
    xs = [r["net"] for r in rs]; wins = [x for x in xs if x > 0]; losses = [x for x in xs if x <= 0]
    nw, wm, wt = week_t(rs)
    print(f"PERIOD {lab} n={len(rs)} net_mean={fmt(statistics.mean(xs),6)} net_med={fmt(statistics.median(xs),6)} "
          f"win={len(wins)/len(xs):.4f} avg_win={fmt(statistics.mean(wins))} avg_loss={fmt(statistics.mean(losses))} "
          f"weeks={nw} week_t={wt:+.3f} sum_net={fmt(sum(xs))}")
print("5023_REF 2026 n=126 net_mean=-0.009595 win=0.3889 avg_loss=-0.0604 week_t=-1.290 | "
      "2021-25 n=787 net_mean=+0.012578 win=0.5159 avg_loss=-0.0496 week_t=+2.211")

print("\n-- LOSS DEPTH (losses only; shares: of_losses / of_all) --")
loss_stats = {}
for lab, rs in periods:
    xs = [r["net"] for r in rs]; losses = sorted([x for x in xs if x <= 0])
    n, nl = len(rs), len(losses); s = sum(losses)
    worst5 = losses[:5]
    ex = {k: (statistics.mean(losses[k:]) if nl > k else float("nan")) for k in (1, 3, 5, 10)}
    loss_stats[lab] = dict(n=n, nl=nl, mean=statistics.mean(losses), med=statistics.median(losses),
                           p10=q(losses,.10), p25=q(losses,.25), ex=ex, worst5_share=sum(worst5)/s)
    print(f"LOSS {lab} n_all={n} n_loss={nl} share_loss={nl/n:.4f} avg_loss={fmt(statistics.mean(losses),6)} "
          f"med_loss={fmt(statistics.median(losses),6)} p5={fmt(q(losses,.05),6)} p10={fmt(q(losses,.10),6)} "
          f"p25={fmt(q(losses,.25),6)} p75={fmt(q(losses,.75),6)} min={fmt(losses[0],6)} sum_loss={fmt(s)}")
    for thr in (-0.10, -0.15, -0.20):
        c = sum(x <= thr for x in losses)
        print(f"  TAIL {lab} le{thr:.0%} count={c} share_of_losses={c/nl:.4f} share_of_all={c/n:.4f}")
    print(f"  WORST {lab} worst1={fmt(losses[0],6)} worst5_sum={fmt(sum(worst5))} worst5_share_of_loss_sum={sum(worst5)/s:.4f} "
          f"worst10_share={sum(losses[:10])/s:.4f}")
    print(f"  EXWORST {lab} ex1_avg_loss={fmt(ex[1],6)} ex3_avg_loss={fmt(ex[3],6)} ex5_avg_loss={fmt(ex[5],6)} ex10_avg_loss={fmt(ex[10],6)}")
    # depth buckets among losses
    buckets = [("(0,-2%]", -0.02, 0.0), ("(-2,-5%]", -0.05, -0.02), ("(-5,-10%]", -0.10, -0.05),
               ("(-10,-15%]", -0.15, -0.10), ("<=-15%", -9, -0.15)]
    parts = []
    for blab, lo, hi in buckets:
        c = sum(lo < x <= hi for x in losses) if lo > -9 else sum(x <= hi for x in losses)
        parts.append(f"{blab}:{c}({c/nl:.3f})")
    print(f"  BUCKETS {lab} " + " ".join(parts))
    # worst 5 detail
    wr = sorted([r for r in rs if r["net"] <= 0], key=lambda r: r["net"])[:5]
    print(f"  WORST5_DETAIL {lab} " + "; ".join(f"{r['code']} {r['entry_date']} net={r['net']:+.4f} hold={r['hold']} defer={r['defer']}" for r in wr))

a, b = loss_stats["2021-25"], loss_stats["2026"]
print(f"\nDIFF 2026-minus-2021-25 avg_loss={fmt(b['mean']-a['mean'],6)} med_loss={fmt(b['med']-a['med'],6)} "
      f"p10={fmt(b['p10']-a['p10'],6)} p25={fmt(b['p25']-a['p25'],6)} share_loss={b['nl']/b['n']-a['nl']/a['n']:+.4f}")
for k in (1, 3, 5, 10):
    print(f"DIFF_EXWORST{k} avg_loss_2026={fmt(b['ex'][k],6)} avg_loss_2021-25={fmt(a['ex'][k],6)} gap={fmt(b['ex'][k]-a['ex'][k],6)} "
          f"gap_remaining_vs_full={(b['ex'][k]-a['ex'][k])/(b['mean']-a['mean']):.3f}")
# how much of 2026 extra loss sum vs applying prior avg_loss to 2026 loss count
print(f"EXTRA_LOSS 2026_loss_sum={fmt(b['mean']*b['nl'])} at_prior_avg_loss={fmt(a['mean']*b['nl'])} extra={fmt((b['mean']-a['mean'])*b['nl'])} "
      f"worst5_2026_sum_share_of_extra=see_WORST_above")

print("\n-- WIN CONTROL (wins only) --")
for lab, rs in periods:
    xs = [r["net"] for r in rs]; wins = sorted([x for x in xs if x > 0], reverse=True)
    print(f"WIN {lab} n_win={len(wins)} share={len(wins)/len(xs):.4f} avg_win={fmt(statistics.mean(wins),6)} "
          f"med_win={fmt(statistics.median(wins),6)} p75={fmt(q(wins,.75),6)} p90={fmt(q(wins,.90),6)} max={fmt(wins[0],6)} "
          f"ge+10%_of_all={sum(x>=0.10 for x in xs)/len(xs):.4f} ge+20%_of_all={sum(x>=0.20 for x in xs)/len(xs):.4f} "
          f"best5_share_of_win_sum={sum(wins[:5])/sum(wins):.4f} exbest5_avg_win={fmt(statistics.mean(wins[5:]),6)}")

def subgroup(title, keyfn):
    print(f"\n-- {title} --")
    for lab, rs in periods[:2]:
        groups = collections.defaultdict(list)
        for r in rs: groups[keyfn(r)].append(r)
        for g in sorted(groups, key=str):
            gr = groups[g]; xs = [r["net"] for r in gr]; losses = [x for x in xs if x <= 0]
            print(f"  {lab} {g} n={len(gr)} share_all={len(gr)/len(rs):.4f} net_mean={fmt(statistics.mean(xs),6)} "
                  f"win={sum(x>0 for x in xs)/len(xs):.4f} n_loss={len(losses)} "
                  f"avg_loss={fmt(statistics.mean(losses),6) if losses else 'nan'} sum_net={fmt(sum(xs))}")

subgroup("DEFER defer_days>0 vs =0", lambda r: "defer>0" if r["defer"] > 0 else "defer=0")
subgroup("HOLD hold_days exact", lambda r: f"hold={r['hold']}")
subgroup("HOLD hold>10 vs =10", lambda r: "hold>10" if r["hold"] > 10 else "hold=10")

print("\n-- 2026 BY ENTRY MONTH (loss detail) --")
for m in range(1, 13):
    rs = [r for r in rows if r["year"] == 2026 and r["entry"].month == m]
    if not rs:
        print(f"2026-{m:02d} n=0"); continue
    xs = [r["net"] for r in rs]; losses = sorted([x for x in xs if x <= 0])
    print(f"2026-{m:02d} n={len(rs)} net_mean={fmt(statistics.mean(xs),6)} win={sum(x>0 for x in xs)/len(xs):.3f} "
          f"n_loss={len(losses)} share_loss={len(losses)/len(rs):.3f} "
          f"avg_loss={fmt(statistics.mean(losses),6) if losses else 'nan'} "
          f"med_loss={fmt(statistics.median(losses),6) if losses else 'nan'} "
          f"worst={fmt(losses[0],6) if losses else 'nan'} sum_loss={fmt(sum(losses)) if losses else '+0.0000'} sum_net={fmt(sum(xs))}")
print("\n-- 2026 LOSS CONCENTRATION BY MONTH --")
rs26 = [r for r in rows if r["year"] == 2026]; l26 = [r for r in rs26 if r["net"] <= 0]
tot_loss_sum = sum(r["net"] for r in l26)
bym = collections.defaultdict(list)
for r in l26: bym[r["month"]].append(r["net"])
for m in sorted(bym, key=lambda m: sum(bym[m])):
    print(f"  {m} n_loss={len(bym[m])} sum_loss={fmt(sum(bym[m]))} share_of_2026_loss_sum={sum(bym[m])/tot_loss_sum:.4f} avg_loss={fmt(statistics.mean(bym[m]),6)}")

print("\n-- CODE REPEAT A: global ledger count (all 913 closed, code appears >=2 vs =1) --")
global_cnt = collections.Counter(r["code"] for r in rows)
print(f"GLOBAL unique_codes={len(global_cnt)} codes_ge2={sum(v>=2 for v in global_cnt.values())} codes_eq1={sum(v==1 for v in global_cnt.values())} max_count={max(global_cnt.values())}")
subgroup("REPEAT_A global>=2 vs =1", lambda r: "global>=2" if global_cnt[r["code"]] >= 2 else "global=1")

print("\n-- CODE REPEAT B: within-period count (code appears >=2 within that period vs =1; periods computed separately) --")
for lab, rs in periods[:2]:
    cnt = collections.Counter(r["code"] for r in rs)
    print(f"WITHIN {lab} unique_codes={len(cnt)} codes_ge2={sum(v>=2 for v in cnt.values())} max_count={max(cnt.values())}")
    for g, gr in [("within>=2", [r for r in rs if cnt[r["code"]] >= 2]), ("within=1", [r for r in rs if cnt[r["code"]] == 1])]:
        if not gr:
            print(f"  {lab} {g} n=0"); continue
        xs = [r["net"] for r in gr]; losses = [x for x in xs if x <= 0]
        print(f"  {lab} {g} n={len(gr)} share_all={len(gr)/len(rs):.4f} net_mean={fmt(statistics.mean(xs),6)} "
              f"win={sum(x>0 for x in xs)/len(xs):.4f} n_loss={len(losses)} "
              f"avg_loss={fmt(statistics.mean(losses),6) if losses else 'nan'} sum_net={fmt(sum(xs))}")

print("\n-- CODE REPEAT C (extra): 2026 code had appeared in 2021-25 vs first-ever in 2026 --")
prior_codes = {r["code"] for r in rows if r["year"] <= 2025}
for g, gr in [("seen_2021-25", [r for r in rs26 if r["code"] in prior_codes]),
              ("new_in_2026", [r for r in rs26 if r["code"] not in prior_codes])]:
    xs = [r["net"] for r in gr]; losses = [x for x in xs if x <= 0]
    print(f"  2026 {g} n={len(gr)} share_all={len(gr)/len(rs26):.4f} net_mean={fmt(statistics.mean(xs),6)} "
          f"win={sum(x>0 for x in xs)/len(xs):.4f} n_loss={len(losses)} avg_loss={fmt(statistics.mean(losses),6) if losses else 'nan'} sum_net={fmt(sum(xs))}")
rep26 = [c for c, v in collections.Counter(r["code"] for r in rs26).items() if v >= 2]
print(f"2026_REPEAT_CODES n_codes={len(rep26)} " + "; ".join(
    f"{c}x{sum(r['code']==c for r in rs26)} nets=" + ",".join(f"{r['net']:+.4f}" for r in rs26 if r["code"] == c)
    for c in sorted(rep26)))

print("\n-- PER-YEAR LOSS (context) --")
for y in range(2021, 2027):
    rs = [r for r in rows if r["year"] == y]; xs = [r["net"] for r in rs]; losses = sorted([x for x in xs if x <= 0])
    print(f"YEAR {y} n={len(rs)} n_loss={len(losses)} share_loss={len(losses)/len(rs):.4f} avg_loss={fmt(statistics.mean(losses),6)} "
          f"med_loss={fmt(statistics.median(losses),6)} p10_loss={fmt(q(losses,.10),6)} le-10%_of_all={sum(x<=-0.10 for x in xs)/len(xs):.4f}")

print("\n-- SYMMETRIC PROPORTION TRIM (drop worst ceil(p*n_loss) in each period) --")
for p in (0.05, 0.10):
    vals = {}
    for lab, rs in periods[:2]:
        losses = sorted([r["net"] for r in rs if r["net"] <= 0])
        k = math.ceil(p * len(losses)); vals[lab] = (k, statistics.mean(losses[k:]))
    print(f"TRIM worst{p:.0%} 2021-25 k={vals['2021-25'][0]} avg_loss={fmt(vals['2021-25'][1],6)} "
          f"2026 k={vals['2026'][0]} avg_loss={fmt(vals['2026'][1],6)} gap={fmt(vals['2026'][1]-vals['2021-25'][1],6)}")
top4 = sorted(bym.values(), key=sum)[:4]
print(f"MONTH_TOP4_LOSS_SUM share_of_2026_loss_sum={sum(sum(v) for v in top4)/tot_loss_sum:.4f} (months sorted above: 2026-06/03/09/05)")

print("\n-- P2_REF along 5023/5017, NOT recomputed here --")
print("P2_REF sample=913closed+3open entry_weeks262 entry_days614 unique_codes557 span_entry2021-03-31..2026-11-16 exit_to2026-11-30 window2021-01-04..2026-11-30")
print("P2_REF cost_terminal_median_0.25/0.5/1pct=3.5975/2.7307/1.5725 p10p90_0.5pct=2.1614/3.7849 maxdd_30seed_med=-0.2797 seed0=-0.3266 (5017)")
print("P2_REF seg2021-23 n457 net_mean+0.72% win49.5% week_t+0.69 seg2024-26 n456 net_mean+1.18% win50.2% week_t+1.30 (5023 entry-year)")
print("P2_REF yearly_net_mean/win/week_t 2021:+1.41%/52.3%/+1.89 2022:+0.38%/47.3%/-0.48 2023:+0.53%/49.4%/-0.05 2024:+0.71%/48.0%/+0.06 2025:+3.03%/59.8%/+2.95 2026:-0.96%/38.9%/-1.29 (5023)")
print("\nformal_pass=0")
