#!/usr/bin/env python3
"""HELPER_TODO 22: hold grid 1/2/3/5/10/20/40 for items 7-18.
Event layer only. Entries reused from each item's trades/output (seed0 where pooled);
missing holds recomputed on v2 panel from same entry list & entry price type.
Exit = close at entry_idx+h, defer <=10d if close NaN or day ret<=-9.5% (limit-down proxy);
drop if beyond panel. Net = gross-0.005. Excess = gross - mainboard EW bench
(close-to-close entry_idx..exit_idx, non-ST, prev close>=3, |ret|<=25%, daily EW).
Weekly t: ISO-week means of excess, t=mean/(sd/sqrt(nweeks)).
Env: SRC=hidden_files root, V2DIR=dir with cache_full5_v2.npz+bs_aligned_v2.npz
"""
import os, csv, gzip, math, statistics
from collections import defaultdict
import numpy as np

SRC = os.environ.get("SRC", os.path.expanduser("~/workspace/goals/goal-4/hidden_files"))
V2 = os.environ.get("V2DIR", os.path.expanduser("~/workspace/18w-work"))
OUT = os.path.dirname(os.path.abspath(__file__))
HOLDS = [1,2,3,5,10,20,40]; COST = 0.005

z = np.load(os.path.join(V2,"data/cache_full5_v2.npz"), allow_pickle=True) \
    if os.path.exists(os.path.join(V2,"data/cache_full5_v2.npz")) else np.load(os.path.join(V2,"cache_full5_v2.npz"), allow_pickle=True)
O,C,days,syms = z["O"],z["C"],list(z["days"]),list(z["syms"])
bs = np.load(os.path.join(V2,"bs_aligned_v2.npz"), allow_pickle=True); isST = bs["isST"]
didx={d:i for i,d in enumerate(days)}; sidx={s:i for i,s in enumerate(syms)}
def sym_of(code):
    code=str(code).strip()
    if code in sidx: return code
    for p in ("sh","sz"):
        if p+code in sidx: return p+code
    return None

# benchmark daily EW
ret = np.full_like(C, np.nan); ret[1:] = C[1:]/C[:-1]-1
elig = np.zeros_like(C,bool); elig[1:] = (~isST[1:]) & (C[:-1]>=3) & np.isfinite(ret[1:]) & (np.abs(ret[1:])<=0.25)
bench_day = np.array([np.nanmean(ret[t][elig[t]]) if elig[t].any() else 0.0 for t in range(len(days))])
bench_cum = np.cumprod(1+bench_day)  # bench_cum[t]/bench_cum[en]-1 = close(en)..close(t)

def rows(path):
    fp=os.path.join(SRC,path)
    op=gzip.open if fp.endswith(".gz") else open
    with op(fp,"rt",errors="replace") as f: return list(csv.DictReader(f))

# (label, entry price type, [(code, entry_date)], validation (hold, orig gross mean or None, note))
def ent(rs, code_k, date_k, filt=lambda r: True):
    return [(r[code_k], r[date_k]) for r in rs if filt(r) and r[date_k]]
items=[]
r7=rows("helper-07/trades.csv"); items.append(("07_控股权变更","open",ent(r7,"code","entry_date",lambda r:r["group"]=="buyable")))
r8=rows("helper-08/trades.csv"); items.append(("08_业绩预增标题子集","open",ent(r8,"code","entry_date",lambda r:r["group"]=="buyable")))
r9=rows("helper-run-20261211-1427/09-r1/trades_s9a.csv"); items.append(("09_S9池t+1涨停t+2开盘","open",ent(r9,"sym","entry_date")))
r10=rows("helper-62deep/62_deep/trades.csv"); items.append(("10_冷门D+门lag1(seed0)","close",ent(r10,"sym","entry")))
r11=rows("helper-11-panic-cold/work/trades.csv")
items.append(("11_稳涨+恐慌(seed0全)","close",ent(r11,"sym","entry")))
items.append(("11a_恐慌腿(seed0)","close",ent(r11,"sym","entry",lambda r:r["kind"]=="panic")))
items.append(("11b_稳涨腿(seed0)","close",ent(r11,"sym","entry",lambda r:r["kind"]=="steady")))
# 12: B/C/D from stock trades; A = all eligible on panic entry days (events.csv A rows)
r12=rows("helper-12-panic/out/stock_trades_BCD_h5.csv")
ev=rows("helper-12-panic/out/events.csv")
panic_entries=sorted({r["entry"] for r in ev if r["kind"]=="A_all" and r["entry"] in didx})
a_entries=[]
for d in panic_entries:
    t=didx[d]
    ok=np.where((~isST[t])&(C[t-1]>=3)&np.isfinite(O[t])&(O[t]<C[t-1]*1.095))[0]
    a_entries += [(syms[j],d) for j in ok]
items.append(("12A_恐慌全主板","open",a_entries))
for k,lab in [("B_cold","12B_恐慌冷门池"),("C_oversold5_50","12C_恐慌超跌前50"),("D_lhb_inst","12D_恐慌龙虎榜机构")]:
    seen=set(); e=[]
    for r in r12:
        if r["kind"]==k and (r["sym"],r["entry"]) not in seen:
            seen.add((r["sym"],r["entry"])); e.append((r["sym"],r["entry"]))
    items.append((lab,"open",e))
r13=rows("helper-13b/trades.csv"); items.append(("13_冷门+竞价缺口过滤(seed0)","close",ent(r13,"code","entry_day")))
r14=rows("helper-14/trades_primary.csv"); items.append(("14_尾盘放量拉升","open",ent(r14,"code","entry_date")))
r15=rows("helper-15/trades_primary.csv"); items.append(("15_龙虎榜机构净买","open",ent(r15,"code","entry_date")))
r16=rows("helper-16/trades_h20.csv"); items.append(("16_股东户数双降+低位","open",ent(r16,"code","entry_date")))
items.append(("17_北向连续增持","open",[]))  # no data
r18=rows("helper-18/trades.csv.gz")
for g,lab in [("lo_暴跌组","18a_融资暴跌组"),("hi_激增组","18b_融资激增组")]:
    items.append((lab,"open",ent(r18,"code","entry_date",lambda r,g=g:r["group"]==g)))

def week_of(date):
    import datetime; d=datetime.date.fromisoformat(date); y,w,_=d.isocalendar(); return (y,w)

results=[]
for label,ptype,entries in items:
    # resolve entries once
    resolved=[]
    for code,d in entries:
        s=sym_of(code)
        if s is None or d not in didx: continue
        t,j=didx[d],sidx[s]; px=O[t,j] if ptype=="open" else C[t,j]
        if np.isfinite(px) and px>0: resolved.append((t,j,px,d))
    for h in HOLDS:
        gross=[]; excess=[]; wk=defaultdict(list)
        for t,j,px,d in resolved:
            ex=t+h; steps=0
            while ex<len(days) and steps<=10 and (not np.isfinite(C[ex,j]) or (np.isfinite(ret[ex,j]) and ret[ex,j]<=-0.095)):
                ex+=1; steps+=1
            if ex>=len(days) or not np.isfinite(C[ex,j]): continue
            g=C[ex,j]/px-1
            if not np.isfinite(g) or abs(g)>3: continue
            b=bench_cum[ex]/bench_cum[t-1 if ptype=="open" else t]-1
            gross.append(g); excess.append(g-b); wk[week_of(d)].append(g-b)
        if not gross:
            results.append(dict(item=label,hold=h,n=0,n_entries=len(entries),net_mean="",excess_mean="",weekly_t="",n_weeks=0,median_net="",win="",status="未核实(无数据)"))
            continue
        wm=[statistics.mean(v) for v in wk.values()]
        tstat = statistics.mean(wm)/(statistics.stdev(wm)/math.sqrt(len(wm))) if len(wm)>2 and statistics.stdev(wm)>0 else float("nan")
        results.append(dict(item=label,hold=h,n=len(gross),n_entries=len(entries),
            net_mean=round(statistics.mean(gross)-COST,6),excess_mean=round(statistics.mean(excess),6),
            weekly_t=round(tstat,3),n_weeks=len(wm),median_net=round(statistics.median(gross)-COST,6),
            win=round(sum(1 for g in gross if g>COST)/len(gross),4),status="ok"))

with open(os.path.join(OUT,"grid.csv"),"w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(results[0].keys())); w.writeheader(); w.writerows(results)
# curves: net_mean by hold per item (text curve source)
with open(os.path.join(OUT,"curves.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["item"]+[f"h{h}_net%" for h in HOLDS]+[f"h{h}_excess%" for h in HOLDS])
    for label,_,_ in items:
        rs=[r for r in results if r["item"]==label]
        w.writerow([label]+[("" if r["net_mean"]=="" else round(r["net_mean"]*100,3)) for r in rs]
                          +[("" if r["excess_mean"]=="" else round(r["excess_mean"]*100,3)) for r in rs])

lines=[]
lines.append(f"panel {C.shape} days {days[0]}..{days[-1]} bench_ew_close_to_close_note=see_docstring")
lines.append(f"rows={len(items)} holds={HOLDS} cells={len(items)*len(HOLDS)} computed={sum(1 for r in results if r['status']=='ok')} unverified={sum(1 for r in results if r['status']!='ok')}")
for label,ptype,entries in items:
    rs=[r for r in results if r["item"]==label]
    lines.append(f"\n{label} entry={ptype} n_entries={len(entries)}")
    for r in rs:
        if r["status"]!="ok": lines.append(f"  h{r['hold']:>2} 未核实(无数据)"); continue
        lines.append(f"  h{r['hold']:>2} n={r['n']:>6} net_mean={r['net_mean']*100:+.3f}% excess={r['excess_mean']*100:+.3f}% weekly_t_excess={r['weekly_t']:+.2f} weeks={r['n_weeks']} median_net={r['median_net']*100:+.3f}% win={r['win']:.3f}")
    # text curve
    vals=[(r["hold"],r["net_mean"]) for r in rs if r["status"]=="ok"]
    if vals:
        lo=min(v for _,v in vals); hi=max(v for _,v in vals); rng=(hi-lo) or 1
        curve=" ".join(f"h{h}:{'#'*int((v-lo)/rng*20)}({v*100:+.2f}%)" for h,v in vals)
        lines.append(f"  curve_net {curve}")
pos=[r for r in results if r["status"]=="ok" and r["net_mean"]>0 and r["excess_mean"]>0]
lines.append(f"\nPOSITIVE_CELLS net>0&excess>0: {len(pos)}/{sum(1 for r in results if r['status']=='ok')}")
for r in sorted(pos,key=lambda x:-x["excess_mean"]):
    lines.append(f"  {r['item']} h{r['hold']} n={r['n']} net={r['net_mean']*100:+.3f}% excess={r['excess_mean']*100:+.3f}% weekly_t={r['weekly_t']:+.2f}")
best=max((r for r in results if r["status"]=="ok"),key=lambda x:x["excess_mean"])
lines.append(f"BEST_EXCESS_CELL {best['item']} h{best['hold']} excess={best['excess_mean']*100:+.3f}% net={best['net_mean']*100:+.3f}% weekly_t={best['weekly_t']:+.2f} n={best['n']}")
# Bonferroni for computed cells
ncell=sum(1 for r in results if r["status"]=="ok")
lines.append(f"MULTIPLE_TESTING cells={ncell} bonferroni_alpha={0.05/ncell:.5f} approx_|z|_thresh=3.54 (for 126) / recompute in report")
open(os.path.join(OUT,"output.txt"),"w").write("\n".join(lines)+"\n")
print("\n".join(lines))
