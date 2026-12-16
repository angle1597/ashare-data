#!/usr/bin/env python3
"""5034: 62 2026 loss cand_prev_day crowding audit (续5027/5024). Audit only.
cand_prev_day = candidates on signal day before entry (5024: cn_all[entry-1]; burst>20 skipped, so ledger truncated <=20).
Loss net_r_05<=0, win >0 (5027). Quantiles type-7."""
import csv, statistics, collections, math, os, sys
from datetime import date
CANDS=[os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"),
 os.path.join(os.path.dirname(os.path.abspath(__file__)),"ledger_62_seed0.csv")]
src=next((p for p in CANDS if os.path.exists(p)),None)
if not src: print("HOLD ledger_62_seed0.csv not found"); sys.exit(1)
rows_all=list(csv.DictReader(open(src))); rows=[]
for r in rows_all:
    if r["status"]!="closed": continue
    r=dict(r); r["net"]=float(r["net_r_05"]); r["cand"]=int(r["cand_prev_day"])
    r["entry"]=date.fromisoformat(r["entry_date"]); r["year"]=r["entry"].year; rows.append(r)
print(f"LEDGER_SRC {src} bytes {os.path.getsize(src)}")
print(f"ROWS total={len(rows_all)} closed={len(rows)} open_excluded={len(rows_all)-len(rows)}")
print(f"DEF loss=net<=0 win=net>0 cand=cand_prev_day(signal-day candidates, burst>20 skipped) cand_min={min(r['cand'] for r in rows)} cand_max={max(r['cand'] for r in rows)} cand_gt20={sum(r['cand']>20 for r in rows)} cand_eq0={sum(r['cand']==0 for r in rows)}")
# consistency cand per entry day
byday=collections.defaultdict(set)
for r in rows: byday[r["entry_date"]].add(r["cand"])
print(f"ENTRY_DAY days={len(byday)} days_multi_cand_values={sum(len(v)>1 for v in byday.values())}")
def q(xs,p):
    xs=sorted(xs)
    if not xs: return float('nan')
    if len(xs)==1: return xs[0]
    h=(len(xs)-1)*p; lo=int(math.floor(h)); hi=min(lo+1,len(xs)-1); return xs[lo]+(h-lo)*(xs[hi]-xs[lo])
def fmt(x,nd=4): return "nan" if x!=x else f"{x:+.{nd}f}"
def week_t(rs):
    by=collections.defaultdict(list)
    for r in rs:
        iso=r["entry"].isocalendar(); by[(iso[0],iso[1])].append(r["net"])
    wm=[statistics.mean(v) for v in by.values()]
    return len(wm), statistics.mean(wm)/(statistics.stdev(wm)/math.sqrt(len(wm)))
BINS=[("1-5",1,5),("6-10",6,10),("11-15",11,15),("16-20",16,20)]
def binlab(c):
    for lab,lo,hi in BINS:
        if lo<=c<=hi: return lab
    return f"out{c}"
periods=[("2021-25",[r for r in rows if r["year"]<=2025]),("2026",[r for r in rows if r["year"]==2026])]
print("\n-- RECONCILE 5027 --")
for lab,rs in periods:
    xs=[r["net"] for r in rs]; w=[x for x in xs if x>0]; l=[x for x in xs if x<=0]; nw,wt=week_t(rs)
    print(f"PERIOD {lab} n={len(rs)} net_mean={fmt(statistics.mean(xs),6)} win={len(w)/len(xs):.4f} avg_win={fmt(statistics.mean(w),6)} avg_loss={fmt(statistics.mean(l),6)} med_loss={fmt(statistics.median(l),6)} weeks={nw} week_t={wt:+.3f}")
print("5027_REF 2026 n=126 net_mean=-0.009595 win=0.3889 avg_loss=-0.060359 med_loss=-0.050175 | 2021-25 n=787 net_mean=+0.012578 win=0.5159 avg_loss=-0.049645 med_loss=-0.037309")

def dist(lab,rs):
    cs=[r["cand"] for r in rs]
    if not cs: print(f"DIST {lab} n=0"); return
    parts=[]
    for bl,lo,hi in BINS:
        c=sum(lo<=x<=hi for x in cs); parts.append(f"{bl}:{c}({c/len(cs):.4f})")
    print(f"DIST {lab} n={len(cs)} cand_mean={statistics.mean(cs):.4f} cand_med={statistics.median(cs):.1f} p25={q(cs,.25):.2f} p75={q(cs,.75):.2f} p90={q(cs,.90):.2f} max={max(cs)} share_ge11={sum(x>=11 for x in cs)/len(cs):.4f} share_ge16={sum(x>=16 for x in cs)/len(cs):.4f} share_le5={sum(x<=5 for x in cs)/len(cs):.4f} bins "+" ".join(parts))
print("\n-- CAND DIST: period x all/loss/win (trade-level; same entry day repeats cand) --")
stats={}
for lab,rs in periods:
    for glab,gr in [("all",rs),("loss",[r for r in rs if r["net"]<=0]),("win",[r for r in rs if r["net"]>0])]:
        dist(f"{lab}_{glab}",gr); stats[(lab,glab)]=gr
print("\n-- DIFFS cand_mean / share_ge11 / share_ge16 --")
for glab in ["all","loss","win"]:
    a=[r["cand"] for r in stats[("2021-25",glab)]]; b=[r["cand"] for r in stats[("2026",glab)]]
    print(f"DIFF_{glab} 2026minus2021-25 mean={statistics.mean(b)-statistics.mean(a):+.4f} med={statistics.median(b)-statistics.median(a):+.1f} ge11={sum(x>=11 for x in b)/len(b)-sum(x>=11 for x in a)/len(a):+.4f} ge16={sum(x>=16 for x in b)/len(b)-sum(x>=16 for x in a)/len(a):+.4f} le5={sum(x<=5 for x in b)/len(b)-sum(x<=5 for x in a)/len(a):+.4f}")
for lab,rs in periods:
    l=[r["cand"] for r in rs if r["net"]<=0]; w=[r["cand"] for r in rs if r["net"]>0]
    print(f"LOSSminusWIN {lab} mean={statistics.mean(l)-statistics.mean(w):+.4f} med={statistics.median(l)-statistics.median(w):+.1f} ge11={sum(x>=11 for x in l)/len(l)-sum(x>=11 for x in w)/len(w):+.4f} ge16={sum(x>=16 for x in l)/len(l)-sum(x>=16 for x in w)/len(w):+.4f}")

print("\n-- PER-YEAR cand (all/loss/win mean, loss ge11) --")
for y in range(2021,2027):
    rs=[r for r in rows if r["year"]==y]; l=[r for r in rs if r["net"]<=0]; w=[r for r in rs if r["net"]>0]
    print(f"YEAR {y} n={len(rs)} cand_all_mean={statistics.mean([r['cand'] for r in rs]):.4f} cand_loss_mean={statistics.mean([r['cand'] for r in l]):.4f} cand_win_mean={statistics.mean([r['cand'] for r in w]):.4f} loss_share_ge11={sum(r['cand']>=11 for r in l)/len(l):.4f} all_share_ge11={sum(r['cand']>=11 for r in rs)/len(rs):.4f} avg_loss={fmt(statistics.mean([r['net'] for r in l]),6)} share_loss={len(l)/len(rs):.4f}")

print("\n-- BY CAND BIN x PERIOD (within-bin outcome) --")
binstat={}
for lab,rs in periods:
    for bl,lo,hi in BINS:
        gr=[r for r in rs if lo<=r["cand"]<=hi]; xs=[r["net"] for r in gr]; l=[x for x in xs if x<=0]
        binstat[(lab,bl)]=(len(gr),len(l),statistics.mean(xs) if xs else float('nan'),statistics.mean(l) if l else float('nan'))
        print(f"BIN {lab} {bl} n={len(gr)} share_period={len(gr)/len(rs):.4f} net_mean={fmt(statistics.mean(xs),6) if xs else 'nan'} win={sum(x>0 for x in xs)/len(xs):.4f} n_loss={len(l)} share_of_period_losses={len(l)/sum(r['net']<=0 for r in rs):.4f} avg_loss={fmt(statistics.mean(l),6) if l else 'nan'} med_loss={fmt(statistics.median(l),6) if l else 'nan'}")
# pooled bins both periods
print("\n-- BY CAND BIN POOLED 2021-26 --")
for bl,lo,hi in BINS:
    gr=[r for r in rows if lo<=r["cand"]<=hi]; xs=[r["net"] for r in gr]; l=[x for x in xs if x<=0]
    print(f"BIN pooled {bl} n={len(gr)} net_mean={fmt(statistics.mean(xs),6)} win={sum(x>0 for x in xs)/len(xs):.4f} avg_loss={fmt(statistics.mean(l),6)}")

print("\n-- REWEIGHT DECOMPOSITION (bins 1-5/6-10/11-15/16-20) --")
# avg_loss: 2026 within-bin avg_loss at 2021-25 loss-bin shares; and 2021-25 within at 2026 shares
def reweight(target_lab,share_lab,kind):
    # kind loss: shares among losses, value avg_loss; kind all: shares among all, value net_mean
    tot=0.0; det=[]
    for bl,lo,hi in BINS:
        rs_s=[r for r in dict(periods)[share_lab] if lo<=r["cand"]<=hi]
        rs_t=[r for r in dict(periods)[target_lab] if lo<=r["cand"]<=hi]
        if kind=="loss":
            denom=sum(r["net"]<=0 for r in dict(periods)[share_lab]); share=sum(r["net"]<=0 for r in rs_s)/denom
            vals=[r["net"] for r in rs_t if r["net"]<=0]; v=statistics.mean(vals) if vals else float('nan')
        else:
            share=len(rs_s)/len(dict(periods)[share_lab]); v=statistics.mean([r["net"] for r in rs_t])
        tot+=share*v; det.append(f"{bl}:share{share:.4f}x{fmt(v,6)}")
    print(f"REWEIGHT {kind} values={target_lab} shares={share_lab} result={fmt(tot,6)} "+" ".join(det)); return tot
r1=reweight("2026","2021-25","loss"); r2=reweight("2021-25","2026","loss")
a_loss=statistics.mean([r["net"] for r in periods[0][1] if r["net"]<=0]); b_loss=statistics.mean([r["net"] for r in periods[1][1] if r["net"]<=0])
print(f"DECOMP avg_loss actual2021-25={fmt(a_loss,6)} actual2026={fmt(b_loss,6)} gap={fmt(b_loss-a_loss,6)} 2026atPriorLossBinShares={fmt(r1,6)} composition_part={fmt(b_loss-r1,6)} within_part={fmt(r1-a_loss,6)} | priorAt2026Shares={fmt(r2,6)} composition_alt={fmt(r2-a_loss,6)}")
r3=reweight("2026","2021-25","all"); r4=reweight("2021-25","2026","all")
a_all=statistics.mean([r["net"] for r in periods[0][1]]); b_all=statistics.mean([r["net"] for r in periods[1][1]])
print(f"DECOMP net_mean actual2021-25={fmt(a_all,6)} actual2026={fmt(b_all,6)} gap={fmt(b_all-a_all,6)} 2026atPriorBinShares={fmt(r3,6)} composition_part={fmt(b_all-r3,6)} within_part={fmt(r3-a_all,6)} | priorAt2026Shares={fmt(r4,6)}")

def spearman(rs):
    # rank with ties average
    def ranks(vals):
        order=sorted(range(len(vals)),key=lambda i:vals[i]); rk=[0]*len(vals); i=0
        while i<len(vals):
            j=i
            while j+1<len(vals) and vals[order[j+1]]==vals[order[i]]: j+=1
            avg=(i+j)/2+1
            for k in range(i,j+1): rk[order[k]]=avg
            i=j+1
        return rk
    x=ranks([r["cand"] for r in rs]); y=ranks([r["net"] for r in rs])
    mx,my=statistics.mean(x),statistics.mean(y)
    num=sum((a-mx)*(b-my) for a,b in zip(x,y)); den=math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
    return num/den if den else float('nan')
print("\n-- CORR cand vs net (descriptive, overlapping holds, no significance claim) --")
for lab,rs in periods+[("pooled",rows)]:
    for glab,gr in [("all",rs),("loss",[r for r in rs if r["net"]<=0])]:
        xs=[r["cand"] for r in gr]; ys=[r["net"] for r in gr]
        mx,my=statistics.mean(xs),statistics.mean(ys)
        pear=sum((a-mx)*(b-my) for a,b in zip(xs,ys))/math.sqrt(sum((a-mx)**2 for a in xs)*sum((b-my)**2 for b in ys))
        print(f"CORR {lab}_{glab} n={len(gr)} pearson={pear:+.4f} spearman={spearman(gr):+.4f}")

print("\n-- ENTRY-DAY LEVEL (distinct entry_date, cand once per day) --")
for lab,rs in periods:
    days={}
    for r in rs: days.setdefault(r["entry_date"],[]).append(r)
    cs=[v[0]["cand"] for v in days.values()]
    # days with >=1 loss / all-win days
    dl=[v[0]["cand"] for v in days.values() if any(r["net"]<=0 for r in v)]
    dw=[v[0]["cand"] for v in days.values() if all(r["net"]>0 for r in v)]
    print(f"DAY {lab} entry_days={len(days)} cand_mean={statistics.mean(cs):.4f} cand_med={statistics.median(cs):.1f} share_ge11={sum(x>=11 for x in cs)/len(cs):.4f} days_with_loss={len(dl)} cand_mean_days_with_loss={statistics.mean(dl):.4f} allwin_days={len(dw)} cand_mean_allwin_days={statistics.mean(dw) if dw else float('nan'):.4f} entries_per_day={len(rs)/len(days):.4f}")
print("\n-- 2026 LOSS WORST10 cand --")
wr=sorted([r for r in periods[1][1] if r["net"]<=0],key=lambda r:r["net"])[:10]
print("WORST10_2026 "+" ; ".join(f"{r['code']} {r['entry_date']} net={r['net']:+.4f} cand={r['cand']}" for r in wr))
print(f"WORST10_2026 cand_mean={statistics.mean([r['cand'] for r in wr]):.4f} vs all2026loss cand_mean={statistics.mean([r['cand'] for r in periods[1][1] if r['net']<=0]):.4f}")
print("\n-- P2_REF along 5027/5024/5017, NOT recomputed here --")
print("P2_REF sample=913closed+3open entry_weeks262 entry_days614closed unique_codes557 span_entry2021-03-31..2026-11-16 exit_to2026-11-30 window2021-01-04..2026-11-30")
print("P2_REF cost_terminal_median_0.25/0.5/1pct=3.5975/2.7307/1.5725 p10p90_0.5pct=2.1614/3.7849 maxdd_30seed_med=-0.2797 seed0=-0.3266 (5017)")
print("P2_REF seg2021-23 n457 net_mean+0.72% win49.5% week_t+0.69 seg2024-26 n456 net_mean+1.18% win50.2% week_t+1.30 (5023 entry-year)")
print("P2_REF yearly_net_mean/win/week_t 2021:+1.41%/52.3%/+1.89 2022:+0.38%/47.3%/-0.48 2023:+0.53%/49.4%/-0.05 2024:+0.71%/48.0%/+0.06 2025:+3.03%/59.8%/+2.95 2026:-0.96%/38.9%/-1.29 (5023)")
print("P2_REF burst>20 signal_days42/1430 cand_share_on_burst0.2415 burst_by_year2021=0,2022=1,2023=1,2024=36,2025=2,2026=2 ledger_cand_prev_max19 entries_cand16_20=41 (5024, incl open)")
print("\nformal_pass=0")
