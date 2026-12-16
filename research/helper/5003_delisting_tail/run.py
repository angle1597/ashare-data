#!/usr/bin/env python3
"""5003 delisting tail: disappeared stocks in cache_full5_v2+bs_aligned_v2.
Disappeared = last finite close >60 trading days before sample end (delisting vs long
suspension unverified). Returns over own last 60/20/5 traded days."""
import csv, json, re
import numpy as np
from pathlib import Path
W=Path.home()/"workspace"
z=np.load(W/"18w-work/data/cache_full5_v2.npz"); b=np.load(W/"18w-work/bs_aligned_v2.npz")
C, days, syms = z['C'], list(z['days']), list(z['syms'])
isST, amt = b['isST'].astype(bool), b['amt']
assert list(b['days'])==days and list(b['syms'])==syms
T,N=C.shape; fin=np.isfinite(C)
print(f"panel days={T} {days[0]}..{days[-1]} syms={N} finite_cells={int(fin.sum())}")
first=np.where(fin.any(0), np.argmax(fin,0), -1)
last=np.where(fin.any(0), T-1-np.argmax(fin[::-1],0), -1)
ntrades=fin.sum(0)
never=int((first<0).sum()); present=int((last==T-1).sum())
recent=int(((last<T-1)&(T-1-last<=60)).sum())
gone=np.where((last>=0)&(T-1-last>60))[0]
# internal long gaps that resumed (suspension proxy)
resumed_gap=0
for j in range(N):
    idx=np.where(fin[:,j])[0]
    if len(idx)>1 and np.max(np.diff(idx))>60: resumed_gap+=1
print(f"FUNNEL syms={N} never_traded={never} present_at_end={present} absent_le60d={recent} disappeared_gt60d={len(gone)} resumed_after_gt60d_gap={resumed_gap}")
def stats(vals,label):
    v=np.array([x for x in vals if np.isfinite(x)])
    if len(v)==0: print(label,"n=0"); return
    q=np.percentile(v,[5,10,25,50,75,90,95])
    print(f"{label} n={len(v)} mean={v.mean():.4f} p5={q[0]:.4f} p10={q[1]:.4f} p25={q[2]:.4f} median={q[3]:.4f} p75={q[4]:.4f} p90={q[5]:.4f} p95={q[6]:.4f} frac_lt_-0.3={np.mean(v<-0.3):.4f} frac_lt_-0.5={np.mean(v<-0.5):.4f} frac_pos={np.mean(v>0):.4f}")
def tail_rets(idxs, anchor):
    out={60:[],20:[],5:[]}
    for j in idxs:
        a=anchor(j); idx=np.where(fin[:a+1,j])[0]
        for k in out:
            out[k].append(C[a,j]/C[idx[-1-k],j]-1 if len(idx)>k else np.nan)
    return out
g=tail_rets(gone, lambda j:int(last[j]))
for k in (60,20,5): stats(g[k], f"disappeared last{k}traded_ret")
lp=np.array([C[last[j],j] for j in gone]); la=np.array([amt[last[j],j] for j in gone],dtype=float)
lst=np.array([isST[last[j],j] for j in gone])
stats(lp,"disappeared last_price")
print(f"disappeared last_price_lt3_frac={np.mean(lp<3):.4f} lt1_frac={np.mean(lp<1):.4f} isST_at_last_frac={lst.mean():.4f} last_amt_median={np.nanmedian(la):.0f} trades_median={np.median(ntrades[gone]):.0f}")
from collections import Counter
print("disappeared by last_year", dict(sorted(Counter(days[last[j]][:4] for j in gone).items())))
print("disappeared examples", [(syms[j],days[last[j]],round(float(C[last[j],j]),2)) for j in gone[:10]])
# control: still present at end, tail to sample end
pres=np.where(last==T-1)[0]; p=tail_rets(pres, lambda j:T-1)
for k in (60,20,5): stats(p[k], f"present_control last{k}traded_ret")
# equal-weight terminal-zero bound: if each disappeared went to 0 the day after last close
# instead of vanishing from the equal-weight denominator
drag=1.0
for j in gone:
    n_day=int(fin[last[j]].sum()); drag*= (1-1.0/n_day)
print(f"equalweight_terminal_zero_bound_factor={drag:.4f} (product over {len(gone)} disappeared of 1-1/N_lastday; vanishing assumption overstates EW by at most ~{100*(1/drag-1):.2f}% cumulative, timing ignored)")
# basket inclusion check: 548 ledger vs disappeared; engine exit rule
rows=list(csv.DictReader(open(W/"18w-work/548b_qturn_events.csv")))
gone_set={syms[j] for j in gone}; day_idx={d:i for i,d in enumerate(days)}
hit=[r for r in rows if r['sym'] in gone_set]
cross=[]
for r in rows:
    j=syms.index(r['sym']) if r['sym'] in syms else None
    if j is not None and day_idx[r['date']]+4>last[j]: cross.append((r['date'],r['sym'],days[last[j]]))
print(f"548 ledger n={len(rows)} syms_in_disappeared={len(hit)} entries_with_hold5_crossing_last_trade={len(cross)} {cross[:5]}")
for name in ("548_qturn_lowcold","632_bidincseq_lowcold"):
    j=json.load(open(W/f"18w-work/{name}.json"))['grids']['A_hold5']
    print(f"{name} skips={j['skips']} (exit_void trades dropped entirely, not marked at last price)")
src=(W/"18w-work/548_qturn_lowcold.py").read_text()
print("engine_exit_rule:", [l.strip() for l in src.splitlines() if '_sell=' in l or 'ex+60' in l])
print("engine_price_fill: Cf forward-fills NaN closes (return 0 after disappearance) in signal/pos60 inputs; exit requires finite C and R>-0.095 within +60d else exit_void")
print("formal_pass=0 (data audit, no strategy claim)")
