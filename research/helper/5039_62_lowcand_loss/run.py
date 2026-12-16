#!/usr/bin/env python3
"""5039: 62 2026 low-crowding box (cand 1-5) loss decomposition (续5034). Audit only.
Splits 2026 cand1-5 losses by entry month / hold-defer / code repeat, vs 2021-25 same box.
Loss net_r_05<=0. Ledger fields hold_days/defer_days present."""
import csv, statistics, collections, math, os, sys
from datetime import date
CANDS=[os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"),
 os.path.join(os.path.dirname(os.path.abspath(__file__)),"ledger_62_seed0.csv")]
src=next((p for p in CANDS if os.path.exists(p)),None)
if not src: print("HOLD ledger_62_seed0.csv not found"); sys.exit(1)
rows_all=list(csv.DictReader(open(src))); rows=[]
print(f"LEDGER_SRC {src} bytes {os.path.getsize(src)}")
print(f"FIELDS {','.join(rows_all[0].keys())}")
for r in rows_all:
    if r["status"]!="closed": continue
    r=dict(r); r["net"]=float(r["net_r_05"]); r["cand"]=int(r["cand_prev_day"])
    r["hold"]=int(r["hold_days"]); r["defer"]=int(r["defer_days"])
    r["entry"]=date.fromisoformat(r["entry_date"]); r["exit"]=date.fromisoformat(r["exit_date"])
    r["year"]=r["entry"].year; r["ym"]=r["entry_date"][:7]; r["mon"]=r["entry"].month
    rows.append(r)
rows.sort(key=lambda r:int(r["seq"]))
# prior appearances in closed ledger (chronological by seq)
seen=collections.Counter()
for r in rows:
    r["prior_n"]=seen[r["code"]]; seen[r["code"]]+=1
code_total=collections.Counter(r["code"] for r in rows)
for r in rows: r["code_total_n"]=code_total[r["code"]]
def fmt(x,nd=6): return "nan" if x!=x else f"{x:+.{nd}f}"
def q(xs,p):
    xs=sorted(xs)
    if not xs: return float('nan')
    if len(xs)==1: return xs[0]
    h=(len(xs)-1)*p; lo=int(math.floor(h)); hi=min(lo+1,len(xs)-1); return xs[lo]+(h-lo)*(xs[hi]-xs[lo])
def week_t(rs):
    by=collections.defaultdict(list)
    for r in rs:
        iso=r["entry"].isocalendar(); by[(iso[0],iso[1])].append(r["net"])
    wm=[statistics.mean(v) for v in by.values()]
    return len(wm), statistics.mean(wm)/(statistics.stdev(wm)/math.sqrt(len(wm)))
print(f"ROWS total={len(rows_all)} closed={len(rows)} open_excluded={len(rows_all)-len(rows)} unique_codes={len(code_total)}")

box=[r for r in rows if 1<=r["cand"]<=5]
periods=[("2021-25",[r for r in box if r["year"]<=2025]),("2026",[r for r in box if r["year"]==2026])]
print("\n-- RECONCILE 5034 cand1-5 box --")
for lab,rs in periods:
    xs=[r["net"] for r in rs]; l=[x for x in xs if x<=0]; w=[x for x in xs if x>0]
    allp=[r for r in rows if (r["year"]<=2025 if lab=="2021-25" else r["year"]==2026)]
    all_loss=sum(r["net"]<=0 for r in allp)
    print(f"BOX {lab} n={len(rs)} net_mean={fmt(statistics.mean(xs))} net_sum={fmt(sum(xs),4)} win={len(w)/len(xs):.4f} n_loss={len(l)} share_of_period_losses={len(l)/all_loss:.4f} avg_loss={fmt(statistics.mean(l))} med_loss={fmt(statistics.median(l))} p25_loss={fmt(q(l,.25))} avg_win={fmt(statistics.mean(w))}")
print("5034_REF 2021-25 box n=447 net_mean=+0.014890 win=0.5481 avg_loss=-0.052852 n_loss=202 | 2026 box n=74 net_mean=-0.010149 win=0.3919 avg_loss=-0.069683 n_loss=45 share2026losses=0.5844 | closed913")
# also whole period reconcile
for lab,cond in [("2021-25",lambda r:r["year"]<=2025),("2026",lambda r:r["year"]==2026)]:
    rs=[r for r in rows if cond(r)]; nw,wt=week_t(rs)
    print(f"PERIOD_ALL {lab} n={len(rs)} net_mean={fmt(statistics.mean([r['net'] for r in rs]))} weeks={nw} week_t={wt:+.3f}")

loss={lab:[r for r in rs if r["net"]<=0] for lab,rs in periods}

print("\n-- ENTRY MONTH: 2026 box (all + loss) by ym --")
tot26=sum(r["net"] for r in loss["2026"])
for ym in sorted(set(r["ym"] for r in periods[1][1])):
    rs=[r for r in periods[1][1] if r["ym"]==ym]; l=[r for r in rs if r["net"]<=0]
    print(f"YM2026 {ym} box_n={len(rs)} box_net_mean={fmt(statistics.mean([r['net'] for r in rs]))} box_net_sum={fmt(sum(r['net'] for r in rs),4)} win={sum(r['net']>0 for r in rs)/len(rs):.4f} loss_n={len(l)} loss_share_n={len(l)/len(loss['2026']):.4f} avg_loss={fmt(statistics.mean([r['net'] for r in l])) if l else 'nan'} med_loss={fmt(statistics.median([r['net'] for r in l])) if l else 'nan'} loss_sum={fmt(sum(r['net'] for r in l),4)} loss_sum_share={sum(r['net'] for r in l)/tot26:.4f} cand_mean_loss={statistics.mean([r['cand'] for r in l]):.2f}" if l else f"YM2026 {ym} box_n={len(rs)} loss_n=0")
# ex worst month: by loss_sum (most negative) and by avg_loss among months loss_n>=3
bym=collections.defaultdict(list)
for r in loss["2026"]: bym[r["ym"]].append(r)
worst_sum=min(bym,key=lambda k:sum(r["net"] for r in bym[k]))
cand_avg=[k for k,v in bym.items() if len(v)>=3]
worst_avg=min(cand_avg,key=lambda k:statistics.mean([r["net"] for r in bym[k]]))
for tag,wm in [("worst_loss_sum_month",worst_sum),("worst_avg_loss_month_n>=3",worst_avg)]:
    rest=[r for r in loss["2026"] if r["ym"]!=wm]
    restbox=[r for r in periods[1][1] if r["ym"]!=wm]
    print(f"EXMONTH2026 {tag}={wm} removed_loss_n={len(bym[wm])} rest_loss_n={len(rest)} rest_avg_loss={fmt(statistics.mean([r['net'] for r in rest]))} rest_med_loss={fmt(statistics.median([r['net'] for r in rest]))} rest_box_n={len(restbox)} rest_box_net_mean={fmt(statistics.mean([r['net'] for r in restbox]))} rest_box_win={sum(r['net']>0 for r in restbox)/len(restbox):.4f}")
# top months concentration
ms=sorted(bym.items(),key=lambda kv:sum(r["net"] for r in kv[1]))
for k in (1,2,3):
    s=sum(sum(r["net"] for r in v) for _,v in ms[:k]); n=sum(len(v) for _,v in ms[:k])
    print(f"CONC2026 top{k}_loss_sum_months={[x for x,_ in ms[:k]]} loss_n={n} loss_n_share={n/len(loss['2026']):.4f} loss_sum_share={s/tot26:.4f}")
hhi=sum((sum(r["net"] for r in v)/tot26)**2 for v in bym.values())
print(f"CONC2026 month_loss_sum_HHI={hhi:.4f} months_with_loss={len(bym)}")

print("\n-- ENTRY MONTH对照: 2021-25 box loss by calendar month (aggregated 5y) + by ym worst --")
tot21=sum(r["net"] for r in loss["2021-25"])
for m in range(1,13):
    rs=[r for r in periods[0][1] if r["mon"]==m]; l=[r for r in rs if r["net"]<=0]
    if not rs: continue
    print(f"CALMON2125 m={m:02d} box_n={len(rs)} box_net_mean={fmt(statistics.mean([r['net'] for r in rs]))} loss_n={len(l)} loss_share_n={len(l)/len(loss['2021-25']):.4f} avg_loss={fmt(statistics.mean([r['net'] for r in l])) if l else 'nan'} loss_sum_share={sum(r['net'] for r in l)/tot21:.4f}")
bym21=collections.defaultdict(list)
for r in loss["2021-25"]: bym21[r["ym"]].append(r)
ms21=sorted(bym21.items(),key=lambda kv:sum(r["net"] for r in kv[1]))
print(f"YM2125 months_with_loss={len(bym21)} month_loss_sum_HHI={sum((sum(r['net'] for r in v)/tot21)**2 for v in bym21.values()):.4f}")
for k in (1,3,6,12):
    s=sum(sum(r["net"] for r in v) for _,v in ms21[:k]); n=sum(len(v) for _,v in ms21[:k])
    print(f"CONC2125 top{k}_loss_sum_months={[x for x,_ in ms21[:k]]} loss_n={n} loss_n_share={n/len(loss['2021-25']):.4f} loss_sum_share={s/tot21:.4f}")
wm21=ms21[0][0]; rest=[r for r in loss["2021-25"] if r["ym"]!=wm21]
print(f"EXMONTH2125 worst_loss_sum_month={wm21} removed_loss_n={len(bym21[wm21])} rest_avg_loss={fmt(statistics.mean([r['net'] for r in rest]))}")
print("-- 2021-25 box by year --")
for y in range(2021,2026):
    rs=[r for r in periods[0][1] if r["year"]==y]; l=[r for r in rs if r["net"]<=0]
    print(f"YEARBOX {y} n={len(rs)} net_mean={fmt(statistics.mean([r['net'] for r in rs]))} win={sum(r['net']>0 for r in rs)/len(rs):.4f} loss_n={len(l)} avg_loss={fmt(statistics.mean([r['net'] for r in l]))}")

print("\n-- HOLD / DEFER (fields hold_days, defer_days) --")
for lab,rs in periods:
    for glab,gr in [("box_all",rs),("box_loss",loss[lab]),("box_win",[r for r in rs if r["net"]>0])]:
        hd=collections.Counter(r["hold"] for r in gr); dd=collections.Counter(r["defer"] for r in gr)
        print(f"HOLD {lab}_{glab} n={len(gr)} hold_mean={statistics.mean([r['hold'] for r in gr]):.4f} hold_dist={dict(sorted(hd.items()))} defer_mean={statistics.mean([r['defer'] for r in gr]):.4f} defer_gt0_n={sum(r['defer']>0 for r in gr)} defer_gt0_share={sum(r['defer']>0 for r in gr)/len(gr):.4f} defer_dist={dict(sorted(dd.items()))}")
    for dlab,cond in [("defer0",lambda r:r["defer"]==0),("defer_gt0",lambda r:r["defer"]>0)]:
        gr=[r for r in rs if cond(r)]; l=[r for r in gr if r["net"]<=0]
        if gr: print(f"DEFERGRP {lab}_{dlab} box_n={len(gr)} net_mean={fmt(statistics.mean([r['net'] for r in gr]))} win={sum(r['net']>0 for r in gr)/len(gr):.4f} loss_n={len(l)} avg_loss={fmt(statistics.mean([r['net'] for r in l])) if l else 'nan'} loss_sum_share_of_boxloss={(sum(r['net'] for r in l)/sum(r['net'] for r in loss[lab])) if l else 0:.4f}")
    # hold buckets
    for hlab,cond in [("hold10",lambda r:r["hold"]==10),("hold11",lambda r:r["hold"]==11),("hold_ge12",lambda r:r["hold"]>=12)]:
        gr=[r for r in rs if cond(r)]; l=[r for r in gr if r["net"]<=0]
        if gr: print(f"HOLDGRP {lab}_{hlab} box_n={len(gr)} net_mean={fmt(statistics.mean([r['net'] for r in gr]))} loss_n={len(l)} avg_loss={fmt(statistics.mean([r['net'] for r in l])) if l else 'nan'}")
    # defer>0 losses detail 2026
    if lab=="2026":
        dl=[r for r in loss[lab] if r["defer"]>0]
        print("DEFER2026_LOSS_DETAIL "+" ; ".join(f"{r['code']} {r['entry_date']}->{r['exit_date']} hold={r['hold']} defer={r['defer']} net={r['net']:+.4f}" for r in sorted(dl,key=lambda r:r["net"])) if dl else "DEFER2026_LOSS_DETAIL none")
    # ex defer>0
    rest=[r for r in loss[lab] if r["defer"]==0]
    print(f"EXDEFER {lab} rest_loss_n={len(rest)} rest_avg_loss={fmt(statistics.mean([r['net'] for r in rest]))}")

print("\n-- CODE REPEAT --")
for lab,rs in periods:
    l=loss[lab]
    # within period-box counts
    boxcnt=collections.Counter(r["code"] for r in rs)
    losscnt=collections.Counter(r["code"] for r in l)
    rep_loss_trades=sum(v for v in losscnt.values() if v>=2)
    print(f"CODE {lab}_box n={len(rs)} unique_codes={len(boxcnt)} codes_ge2_in_box={sum(v>=2 for v in boxcnt.values())} trades_in_repeated_codes={sum(v for v in boxcnt.values() if v>=2)} share={sum(v for v in boxcnt.values() if v>=2)/len(rs):.4f} max_code_n={max(boxcnt.values())}")
    print(f"CODE {lab}_loss n={len(l)} unique_codes={len(losscnt)} codes_ge2_in_loss={sum(v>=2 for v in losscnt.values())} loss_trades_in_repeated_loss_codes={rep_loss_trades} share={rep_loss_trades/len(l):.4f} max_code_loss_n={max(losscnt.values())}")
    print(f"CODE {lab}_loss ledger_total_n_dist={dict(sorted(collections.Counter(r['code_total_n'] for r in l).items()))} prior_n_dist={dict(sorted(collections.Counter(r['prior_n'] for r in l).items()))} prior_ge1_share={sum(r['prior_n']>=1 for r in l)/len(l):.4f} prior_ge2_share={sum(r['prior_n']>=2 for r in l)/len(l):.4f}")
    for plab,cond in [("prior0",lambda r:r["prior_n"]==0),("prior_ge1",lambda r:r["prior_n"]>=1)]:
        gr=[r for r in l if cond(r)]
        if gr: print(f"CODEGRP {lab}_loss_{plab} n={len(gr)} share={len(gr)/len(l):.4f} avg_loss={fmt(statistics.mean([r['net'] for r in gr]))} loss_sum_share={sum(r['net'] for r in gr)/sum(r['net'] for r in l):.4f}")
    # repeated codes in loss detail (2026) / top (2021-25)
    reps=sorted([(c,v) for c,v in losscnt.items() if v>=2],key=lambda x:-x[1])
    print(f"CODE {lab}_loss repeated_codes={reps[:15]}")
    if lab=="2026" and reps:
        for c,v in reps:
            det=[r for r in l if r["code"]==c]
            print(f"CODE2026_REP {c} loss_n={v} "+" ; ".join(f"{r['entry_date']} net={r['net']:+.4f} cand={r['cand']} prior_n={r['prior_n']} ledger_total={r['code_total_n']}" for r in det))
            allc=[r for r in rows if r["code"]==c]
            print(f"CODE2026_REP_ALLLEDGER {c} n={len(allc)} "+" ; ".join(f"{r['entry_date']} net={r['net']:+.4f} cand={r['cand']}" for r in allc))

print("\n-- DEPTH / TAIL within box loss --")
for lab in ["2021-25","2026"]:
    l=sorted(loss[lab],key=lambda r:r["net"]); tot=sum(r["net"] for r in l)
    for thr in (-0.05,-0.10,-0.15):
        gr=[r for r in l if r["net"]<=thr]
        print(f"DEEP {lab} thr<={thr} n={len(gr)} share_loss_n={len(gr)/len(l):.4f} loss_sum_share={sum(r['net'] for r in gr)/tot:.4f}")
    for k in (5,10):
        print(f"TAIL {lab} worst{k} loss_sum_share={sum(r['net'] for r in l[:k])/tot:.4f} worst{k}_avg={fmt(statistics.mean([r['net'] for r in l[:k]]))}")
    print(f"WORST {lab} "+" ; ".join(f"{r['code']} {r['entry_date']} net={r['net']:+.4f} cand={r['cand']} hold={r['hold']} defer={r['defer']} prior={r['prior_n']}" for r in l[:10]))

print("\n-- P2_REF along 5034/5027/5017, NOT recomputed here --")
print("P2_REF sample=913closed+3open entry_weeks262 entry_days614closed unique_codes557 span_entry2021-03-31..2026-11-16 exit_to2026-11-30 window2021-01-04..2026-11-30")
print("P2_REF cost_terminal_median_0.25/0.5/1pct=3.5975/2.7307/1.5725 p10p90_0.5pct=2.1614/3.7849 maxdd_30seed_med=-0.2797 seed0=-0.3266 (5017)")
print("P2_REF seg2021-23 n457 net_mean+0.72% win49.5% week_t+0.69 seg2024-26 n456 net_mean+1.18% win50.2% week_t+1.30 (5023)")
print("P2_REF yearly_net_mean/win/week_t 2021:+1.41%/52.3%/+1.89 2022:+0.38%/47.3%/-0.48 2023:+0.53%/49.4%/-0.05 2024:+0.71%/48.0%/+0.06 2025:+3.03%/59.8%/+2.95 2026:-0.96%/38.9%/-1.29 (5023)")
print("\nformal_pass=0")
