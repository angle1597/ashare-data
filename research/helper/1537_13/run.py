#!/usr/bin/env python3
"""HELPER_TODO 1537: pre/post 2024-09 regime split of cold-pool rule.
Shared calibre with 1534 base cell (cap=inf, hold10): main board, price>=3,
point-in-time isST excluded, no |daily ret|>25% in 60d, >=60 traded days warmup;
candidate = r20 cross-section top40% & amt20 (close*volume proxy) lowest20%
& drawdown-from-60d-high deepest20%; 8 slots equal weight, signal T close,
buy T+1 close, sell +10 trading days close, defer if limit-down/suspended,
market gate = entry-day main-board equal-weight level > 20d MA.
Split boundary 2024-09-30 (Sep-2024 rally segment; also report 2024-09 month).
Continuous single run split at boundary (holdings may cross it; labelled).
No new parameters scanned. Costs 0.25/0.5/1%, 30 seeds. Controls: main-board
equal weight (gross) + random-elig same-shape. W4/panic: no local series in
this task -> unverified, not computed.
Data: local 3y daily 2023-12-12..2026-12-11, unadjusted.
"""
import os, json
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date","symbol","open","high","low","close","volume","isST"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d:i for i,d in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
def mat(col):
    m = np.full((T,N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O,H,L,C,V = mat("open"),mat("high"),mat("low"),mat("close"),mat("volume")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

main = np.array([s[2:5] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs = np.cumsum(x,0,dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT,20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
elig = main & traded & (nhist>=60) & (Cf>=3) & (ISST==0) & (bad60==0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
def pct(x):
    P = np.full_like(x,np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t,idx])); P[t,idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p>0.6) & (amtp<=0.2) & (offp<=0.2)
P = np.cumprod(1+Rc,axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None]>0) & (ISST==0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl>ma

COSTS = np.array([0.0025,0.005,0.01]); Hd = 10
S = 61; E = T-1
def idx_le(d): return max(i for i,x in enumerate(days) if x <= d)
B = idx_le("2024-09-30")          # boundary trading day
SEP0 = idx_le("2024-08-31")       # last trading day before Sep
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) boundary={days[B]} sep_start_base={days[SEP0]}")
print(f"FUNNEL elig/day median={np.median(elig[S-1:E].sum(1)):.0f}")

# segments as (name, base_idx, end_idx) on curve; base = day before segment
# pre: base S-1(=capital 1) .. B ; sep: SEP0..B ; post: B..E ; full S-1..E
SEGS = [("pre_20240315_20240930", S-1, B),
        ("sep2024", SEP0, B),
        ("post_20241001_20261211", B, E),
        ("full", S-1, E),
        ("y2024_partial", S-1, idx_le("2024-12-31")),
        ("y2025", idx_le("2024-12-31"), idx_le("2025-12-31")),
        ("y2026", idx_le("2025-12-31"), E)]

def run(mask_, nsim=30, seed0=0):
    cands = [None]*T
    for t in range(S,E):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc=len(COSTS); curves=np.zeros((nsim,E-S+1,nc)); ntr=np.zeros(nsim)
    entries=np.zeros((nsim,T)); occ=np.zeros((nsim,E-S+1))
    for k in range(nsim):
        rng=np.random.default_rng(seed0+k)
        cap=np.full((8,nc),1.0/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8; ntl=0
        for t in range(S,E+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==E):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-COSTS); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    held={h for h in hold if h>=0}
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; entries[k,t]+=1
            eq=cap.sum(0).copy()
            for j in range(8):
                if hold[j]>=0: eq+=cap[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1)
            curves[k,t-S]=eq; occ[k,t-S]=sum(1 for h in hold if h>=0)
        ntr[k]=ntl
    return curves,ntr,entries,occ

def seg_stats(curves, occ, entries):
    out={}
    for name,b,e in SEGS:
        # curve indices: day t -> t-S ; base b may be S-1 -> capital 1
        seg={}
        for ci,c in enumerate(COSTS):
            base = np.ones(curves.shape[0]) if b<S else curves[:,b-S,ci]
            v = curves[:,e-S,ci]/base
            seg[str(c)]=dict(med=round(float(np.median(v)),4),
                             p10=round(float(np.percentile(v,10)),4),
                             p90=round(float(np.percentile(v,90)),4))
        # MDD within segment per seed (0.5%), incl base point
        mdds=[]
        for k in range(curves.shape[0]):
            base = 1.0 if b<S else curves[k,b-S,1]
            cv = np.concatenate([[base], curves[k,max(b+1,S)-S:e-S+1,1]])/base
            mdds.append((cv/np.maximum.accumulate(cv)-1).min())
        seg["mdd_seedmed_05"]=round(float(np.median(mdds)),4)
        # weekly t: median curve vs EW, weeks inside (b,e]
        lo=max(b,S-1)
        med=np.median(curves[:,:,1],axis=0)
        idx=list(range(lo,e+1))
        wk_vals=[1.0 if t<S else med[t-S] for t in idx]
        ew_vals=[lvl[t]/lvl[lo] for t in idx]
        dates=pd.to_datetime([days[t] for t in idx])
        wk=pd.Series(wk_vals,index=dates).resample("W-FRI").last().dropna()
        ew=pd.Series(ew_vals,index=dates).resample("W-FRI").last().dropna()
        d=(wk.pct_change()-ew.pct_change()).dropna()
        seg["weekly_t_vs_ew"]=round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))),3) if len(d)>2 and d.std(ddof=1)>0 else None
        seg["weeks"]=int(len(d)); seg["wk_excess_mean"]=round(float(d.mean()),5) if len(d) else None
        seg["ew_fin"]=round(float(lvl[e]/lvl[lo]),4)
        ewcv=lvl[lo:e+1]/lvl[lo]
        seg["ew_mdd"]=round(float((ewcv/np.maximum.accumulate(ewcv)-1).min()),4)
        seg["days"]=int(e-lo)
        # density/gate over entry days t in (b, e] intersect [S,E)
        et=[t for t in range(max(b+1,S),min(e,E-1)+1)]
        if et:
            cand=np.array([base_mask[t-1].sum() for t in et],dtype=float)
            seg["gate_open"]=f"{int(above[et].sum())}/{len(et)}"
            seg["gate_open_frac"]=round(float(above[et].mean()),4)
            seg["cand_per_signalday_mean"]=round(float(cand.mean()),2)
            seg["cand_per_signalday_median"]=float(np.median(cand))
            seg["cand_zero_days"]=int((cand==0).sum())
            seg["elig_per_day_median"]=float(np.median(elig[[t-1 for t in et]].sum(1)))
            seg["entries_med"]=float(np.median(entries[:,et].sum(1)))
            seg["occ_slots_mean_med"]=round(float(np.median(occ[:,[t-S for t in et]].mean(1))),2)
        out[name]=seg
        print(f"SEG {name} days={seg['days']} fin_med 0.25/0.5/1%={seg['0.0025']['med']}/{seg['0.005']['med']}/{seg['0.01']['med']} "
              f"p10_05={seg['0.005']['p10']} p90_05={seg['0.005']['p90']} mdd05={seg['mdd_seedmed_05']} "
              f"wk_t={seg['weekly_t_vs_ew']} weeks={seg['weeks']} wk_excess={seg['wk_excess_mean']} "
              f"EW={seg['ew_fin']} ew_mdd={seg['ew_mdd']} gate={seg.get('gate_open')}({seg.get('gate_open_frac')}) "
              f"cand/day mean={seg.get('cand_per_signalday_mean')} med={seg.get('cand_per_signalday_median')} "
              f"zero={seg.get('cand_zero_days')} entries_med={seg.get('entries_med')} occ={seg.get('occ_slots_mean_med')}")
    return out

print("\nCOLD (base, hold10):")
curves,ntr,entries,occ = run(base_mask)
print(f"ntr_med={np.median(ntr):.0f} range={int(ntr.min())}-{int(ntr.max())}")
cold = seg_stats(curves,occ,entries)

print("\nCONTROL random_elig same-shape:")
cr,ntrr,entr,occr = run(elig.copy())
print(f"ntr_med={np.median(ntrr):.0f} range={int(ntrr.min())}-{int(ntrr.max())}")
rand = seg_stats(cr,occr,entr)

# cross-check: pre*post approx full (median of products vs product of medians)
print(f"\nCHECK pre_med05*post_med05={cold['pre_20240315_20240930']['0.005']['med']*cold['post_20241001_20261211']['0.005']['med']:.4f} "
      f"vs full_med05={cold['full']['0.005']['med']} (medians need not multiply exactly)")
print(f"CHECK sep within pre: pre_ex_sep approx={cold['pre_20240315_20240930']['0.005']['med']/cold['sep2024']['0.005']['med']:.4f} (ratio of medians, descriptive)")
print("W4/panic: no local series supplied in this task -> unverified, not computed")
print("\nJSON "+json.dumps({"cold":cold,"random":rand,"boundary":days[B]},ensure_ascii=False))
print("TRIALS 1 rule x 3 costs x 30 seeds + 1 random control; segments are descriptive splits, no new parameter scan; base rule prior ~15000 sets")
