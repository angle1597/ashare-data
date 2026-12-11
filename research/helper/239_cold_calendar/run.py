#!/usr/bin/env python3
"""Item 239: cold pool (62 = D+gate lag1) calendar stratification.
Question: is the return concentrated in a few months / around Spring Festival / annual-report season?
Method (no new picking rule; pure attribution of the frozen 62 rule):
  1) Reproduce 62 baseline exactly (8 slots, hold 10d, T+1 close entry, cold 3 conditions
     r20p>0.6 & amtp<=0.2 & offp<=0.2, 20d-MA gate on entry day, main-board non-ST >=3, incl delisted).
  2) Portfolio layer: median equity curve (30 seeds, 0.5% cost) daily log returns grouped by
     calendar month-of-year and by year-month instance; contribution share of total log return;
     counterfactual terminal if a month-of-year's daily returns are zeroed (diagnostic only).
  3) Event layer: every gate-passing candidate entry (deterministic, overlapping, NOT portfolio):
     net return = P[exit]/P[entry]-1-0.5%, exit=entry+10 deferred past limit-down-sealed/suspended.
     Stratified by entry month, season bucket, Spring-Festival window.
  4) Spring Festival: INFERRED from trading-calendar gaps (longest Jan-Feb gap each year,
     8-11 calendar days); official holiday dates NOT verified from an external source here.
     Buckets by entry trading-day distance to the gap: pre[-10,-1], post[0,+9] (0=first day after gap),
     near = pre or post, far = rest. Only Jan-Mar entries can be near; far includes all other months,
     so also report Jan-Mar-only near vs far.
  5) Seasons (convention, not per-stock disclosure dates): Jan-Feb业绩预告期, Mar-Apr年报季,
     May, Jun, Jul-Aug中报季, Sep, Oct三季报, Nov-Dec.
Multiple-testing note: 12 months + 8 seasons + SF windows are many in-sample cuts; best-month
  results are descriptive, not a tradable rule without out-of-sample confirmation.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

def run(K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01), start="2021-01-04", end="2026-11-30",
        nsim=30, curve=False, mask_=None, allowed_entry=None):
    mask_ = mask if mask_ is None else mask_
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        if allowed_entry is not None and not allowed_entry(t): continue
        idx = np.where(mask_[t-lag] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim); curves=[]
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t,i] and not dnS[t,i] or t == e):
                    cap[j] *= (1 + P[t,i]/P[ent[j],i]-1 - np.array(costs)); hold[j]=-1; ntl+=1
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}; cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s]=v.sum(0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        if curve: curves.append(eq)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,yrs=(e-s)/243,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci=1):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

o = run(curve=True)
print("\n== BASELINE 62 D+gate lag1 (reproduction) ==")
for ci,c in enumerate((0.0025,0.005,0.01)): print(f"cost {c:.2%}: {summ(o,ci)}")
s,e = o["s"],o["e"]; cur=o["curves"][:,:,1]; dd=np.array(days[s:e+1])
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]; i0=max(idx[0]-1,0)
    rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
    print(f"year {y}: med={np.median(rr):+.3f} p10={np.percentile(rr,10):+.3f}")
print("seg 2021-23:", summ(run(end="2023-12-29")))
print("seg 2024-26:", summ(run(start="2024-01-02")))
# weekly t vs main-board EQW
lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[s+1:e+1]; wk={}
for i,x in enumerate(dd[1:]):
    k=dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(k,[0.,0.]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
tt,pp=stats.ttest_rel(a,b); print(f"weekly paired t vs EQW: n={len(a)} mean_excess={np.mean(a-b):+.4f} t={tt:.2f} p={pp:.4f}")
o_rc=run(mask_=elig); print("random control gated 0.5%:", summ(o_rc))
print(f"EQW benchmark terminal={np.prod(1+br):.3f}")
# rolling OOS: params frozen, each test year standalone (definition differs from 62 A+gate version)
cum=1.0; parts=[]
for y in range(2023,2027):
    oy=run(start=f"{y}-01-01", end=f"{y}-12-31"); med=float(np.median(oy["fin"][:,1])); cum*=med; parts.append(f"{y} {med:.3f}")
print("rolling fixed-param yearly (2023-26):", " ".join(parts), f"cum={cum:.3f}")

# ---------- Spring Festival gaps inferred from calendar ----------
print("\n== SPRING FESTIVAL GAPS (inferred: longest Jan-Feb calendar gap each year; official dates 未核实) ==")
sf=[]  # (last_day_idx_before, first_day_idx_after)
for y in range(2021,2027):
    best=None
    for t in range(1,T):
        if days[t][:4]==str(y) and days[t][5:7] in ("01","02"):
            g=(dt.date.fromisoformat(days[t])-dt.date.fromisoformat(days[t-1])).days
            if best is None or g>best[0]: best=(g,t)
    sf.append((best[1]-1,best[1])); print(f"{y}: {days[best[1]-1]} -> {days[best[1]]} gap={best[0]} calendar days")
def sf_dist(t):
    """signed trading-day distance to nearest SF gap: -1=last day before, 0=first day after."""
    ds=[]
    for pre,post in sf:
        ds.append(t-post if t>=post else t-pre-1)  # pre day -> -1
    return min(ds, key=abs)

# ---------- event layer ----------
print("\n== EVENT LAYER (all gate-passing candidates, overlapping; net of 0.5%) ==")
ev=[]
for t in range(s,e):
    if not above[t]: continue
    idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    for i in idx:
        ex=t+10
        while ex<e and not (traded[ex,i] and not dnS[ex,i]): ex+=1
        ev.append((t, int(days[t][5:7]), int(days[t][:4]), sf_dist(t), P[ex,i]/P[t,i]-1-0.005))
ev=np.array(ev, dtype=float); print(f"events n={len(ev)} entry-days={len(set(ev[:,0].astype(int)))} overall mean={ev[:,4].mean():+.4f} median={np.median(ev[:,4]):+.4f} win={(ev[:,4]>0).mean():.3f}")
def strat(name, keys, labels):
    print(f"-- {name} --")
    for k,lab in zip(keys,labels):
        r=ev[keys==k,4] if False else None
    # keys is array aligned with ev
    for k in sorted(set(keys.tolist())):
        r=ev[keys==k,4]; lab=labels.get(k,k)
        tstat=r.mean()/(r.std(ddof=1)/np.sqrt(len(r))) if len(r)>1 and r.std(ddof=1)>0 else np.nan
        print(f"{lab}: n={len(r)} share_n={len(r)/len(ev):.3f} mean={r.mean():+.4f} median={np.median(r):+.4f} win={(r>0).mean():.3f} t_naive={tstat:.2f} sum={r.sum():+.3f} share_sum={r.sum()/ev[:,4].sum():.3f}")
month=ev[:,1].astype(int)
strat("by entry month", month, {i:f"month {i:02d}" for i in range(1,13)})
season=np.array([{1:0,2:0,3:1,4:1,5:2,6:3,7:4,8:4,9:5,10:6,11:7,12:7}[x] for x in month])
strat("by season", season, {0:"Jan-Feb预告期",1:"Mar-Apr年报季",2:"May",3:"Jun",4:"Jul-Aug中报季",5:"Sep",6:"Oct三季报",7:"Nov-Dec"})
dist=ev[:,3].astype(int)
sfb=np.where((dist>=-10)&(dist<=-1),0,np.where((dist>=0)&(dist<=9),1,2))
strat("by SF window (all months)", sfb, {0:"SF前10交易日",1:"SF后10交易日",2:"其余"})
janmar = month<=3
print("-- SF window, Jan-Mar entries only --")
for k,lab in [(0,"SF前10"),(1,"SF后10"),(2,"Jan-Mar其余")]:
    r=ev[janmar & (sfb==k),4]
    if len(r): print(f"{lab}: n={len(r)} mean={r.mean():+.4f} median={np.median(r):+.4f} win={(r>0).mean():.3f} sum={r.sum():+.3f}")
for lo,hi,lab in [(-5,-1,"SF前5"),(0,4,"SF后5"),(-20,-11,"SF前11-20"),(10,19,"SF后11-20")]:
    r=ev[(dist>=lo)&(dist<=hi),4]
    if len(r): print(f"{lab}: n={len(r)} mean={r.mean():+.4f} median={np.median(r):+.4f} win={(r>0).mean():.3f}")
# Kruskal across months (event layer, overlapping -> indicative only)
groups=[ev[month==i,4] for i in range(1,13) if (month==i).sum()>0]
kw=stats.kruskal(*groups); print(f"Kruskal-Wallis across 12 entry months: H={kw.statistic:.2f} p={kw.pvalue:.4f} (overlapping events, indicative)")

# candidate supply + gate by month
print("\n-- supply by month (window days) --")
for mo in range(1,13):
    ts=[t for t in range(s,e) if int(days[t][5:7])==mo]
    cand=[int((mask[t-1]&traded[t]&~luS[t]&elig[t]).sum()) for t in ts]
    gate=[bool(above[t]) for t in ts]
    print(f"month {mo:02d}: days={len(ts)} gate_open_rate={np.mean(gate):.3f} cand_per_day_med={np.median(cand):.1f} cand_total={sum(cand)}")

# ---------- portfolio monthly attribution ----------
print("\n== PORTFOLIO LAYER (median curve, 0.5%) monthly log-return attribution ==")
med=np.median(cur,axis=0); dlr=np.diff(np.log(med)); ddates=dd[1:]
total=dlr.sum(); print(f"total log return={total:.4f} terminal_med_curve={np.exp(total):.3f}")
rows=[]
for mo in range(1,13):
    sel=np.array([int(x[5:7])==mo for x in ddates]); inst={}
    for x,v in zip(ddates[sel],dlr[sel]): inst[x[:7]]=inst.get(x[:7],0)+v
    vals=np.array(list(inst.values()))
    rows.append((mo,sel.sum(),len(vals),dlr[sel].sum(),dlr[sel].sum()/total,vals.mean(),np.median(vals),(vals>0).mean(),np.exp(total-dlr[sel].sum())))
    print(f"month {mo:02d}: days={sel.sum()} instances={len(vals)} logsum={dlr[sel].sum():+.4f} share={dlr[sel].sum()/total:.3f} "
          f"per_instance_mean={vals.mean():+.4f} median={np.median(vals):+.4f} pos_rate={(vals>0).mean():.2f} terminal_if_zeroed={np.exp(total-dlr[sel].sum()):.3f}")
shares=np.array([r[4] for r in rows]); order=np.argsort(-shares)
print("months ranked by log share:", [(int(rows[i][0]),round(float(shares[i]),3)) for i in order])
print(f"top2 share={shares[order[:2]].sum():.3f} top3 share={shares[order[:3]].sum():.3f} negative months={int((shares<0).sum())}")
# year-month instances concentration
inst={}
for x,v in zip(ddates,dlr): inst[x[:7]]=inst.get(x[:7],0)+v
iv=sorted(inst.items(), key=lambda kv:-kv[1])
print(f"year-month instances n={len(iv)} top5={[(k,round(v,4)) for k,v in iv[:5]]} top5_share={sum(v for _,v in iv[:5])/total:.3f} "
      f"bottom5={[(k,round(v,4)) for k,v in iv[-5:]]} positive_instances={sum(1 for _,v in iv if v>0)}/{len(iv)}")
print(f"terminal if best instance zeroed={np.exp(total-iv[0][1]):.3f}; if top3 instances zeroed={np.exp(total-sum(v for _,v in iv[:3])):.3f}; "
      f"if top5 zeroed={np.exp(total-sum(v for _,v in iv[:5])):.3f}")
# SF / season portfolio attribution (daily returns by date)
def port_bucket(name, lab_of):
    print(f"-- portfolio {name} --"); agg={}
    for x,v in zip(ddates,dlr):
        t=days.index(x); lab=lab_of(t,x); agg.setdefault(lab,[]).append(v)
    for lab in sorted(agg):
        v=np.array(agg[lab]); print(f"{lab}: days={len(v)} logsum={v.sum():+.4f} share={v.sum()/total:.3f} mean_daily={v.mean():+.5f}")
port_bucket("SF window", lambda t,x: "SF前10" if -10<=sf_dist(t)<=-1 else ("SF后10" if 0<=sf_dist(t)<=9 else "其余"))
port_bucket("season", lambda t,x: {1:"Jan-Feb预告期",2:"Jan-Feb预告期",3:"Mar-Apr年报季",4:"Mar-Apr年报季",5:"May",6:"Jun",7:"Jul-Aug中报季",8:"Jul-Aug中报季",9:"Sep",10:"Oct三季报",11:"Nov-Dec",12:"Nov-Dec"}[int(x[5:7])])

# counterfactual: entry only in / excluding selected months (in-sample, diagnostic; trials counted)
print("\n== COUNTERFACTUAL entry-month filters (in-sample diagnostic, NOT a new rule) ==")
best2=[int(rows[i][0]) for i in order[:2]]; worst2=[int(rows[i][0]) for i in order[-2:]]
print(f"best2 months by portfolio share={best2} worst2={worst2}")
for lab,allow in [("only best2",lambda t: int(days[t][5:7]) in best2),
                  ("exclude worst2",lambda t: int(days[t][5:7]) not in worst2),
                  ("only Mar-Apr年报季",lambda t: int(days[t][5:7]) in (3,4)),
                  ("exclude Mar-Apr",lambda t: int(days[t][5:7]) not in (3,4)),
                  ("only SF near(前10+后10)",lambda t: -10<=sf_dist(t)<=9),
                  ("exclude SF near",lambda t: not (-10<=sf_dist(t)<=9))]:
    print(f"{lab}: {summ(run(allowed_entry=allow))}")

print("\n-- event mean by year for extreme entry months (sanity: single-year driven?) --")
for mo in (1,3,4,10,11):
    parts=[]
    for y in range(2021,2027):
        r=ev[(month==mo)&(ev[:,2]==y),4]
        parts.append(f"{y}:n={len(r)},mean={r.mean():+.3f}" if len(r) else f"{y}:n=0")
    print(f"month {mo:02d}: "+" | ".join(parts))
print("-- portfolio log return by year-month for Nov/Jan/Apr --")
for mo in (11,1,4):
    parts=[f"{k}:{v:+.3f}" for k,v in sorted(inst.items()) if int(k[5:7])==mo]
    print(f"month {mo:02d}: "+" ".join(parts))
print("\nTRIALS this item: 12 months + 8 seasons + 3 SF buckets + 4 SF sub-windows + 6 counterfactual filters = 33 in-sample cuts; no parameter search.")
print("DONE")
