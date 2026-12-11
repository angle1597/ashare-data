#!/usr/bin/env python3
"""413 W4+cold-pool 50/50 correlation & combo drawdown. Frozen:
Window 2021-01-04..2026-11-30 (Dec partial excluded), 30 seed pairs, costs .25/.5/1%.
Cold headline=CLEAN executable (348: gate above[s], signal s=t-1 r20pct>.6 & amt20pct<=.2
& off60pct<=.2 in elig[s], buy t close, 8 slots hold10 sell close defer limit-down/susp).
Anchor (gate above[t], same-day misalignment) diagnostic only, NOT headline.
W4: LU[t-1]&~LU[t-2], main PIT nonST[t-1] price>=3 rp60[t-1]<=.5, buy t open in
[.96,.97]*prevclose, sell en+1 close (defer), single 10k lot, sequential free=exit+1. T+1 exec.
Combo 50/50 only, daily-rebal primary (friction unverified), bh sensitivity. No weight search.
57 old 3-sleeve combo mutually exclusive with single-ticket decision (see NOTE). Paper only."""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for fp in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT {fp} sha256={hashlib.sha256(open(fp,'rb').read()).hexdigest()} bytes={os.path.getsize(fp)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} latest={days[-1]}")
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
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# W4 signals (345 verbatim)
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_sig, w4_pre = {}, {}
for t in range(2, T):
    cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand):
        w4_pre[t] = cand
        op = O[t, cand]/Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(s, e, seed, sig):
    rng = np.random.default_rng(seed); tl = []; free = s
    for en in sorted(sig):
        if en < s or en >= e or en < free: continue
        idx = [i for i in sig[en] if np.isfinite(O[en, i]) and O[en, i] > 0]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = s
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1)))
        free2 = x+1
    return taken
def w4_curve(trades, s, e, cost):
    eq = np.ones(e-s+1); cur = 1.0; ti = 0
    trades = [t for t in trades if s <= t["en"] < e]
    for t in range(s, e+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-s] = cur; ti += 1
            else:
                eq[t-s] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-s] = cur
    return eq

S = days.index(next(x for x in days if x >= "2021-01-01")); E = days.index("2026-11-30")
dts = days[S:E+1]
print(f"WINDOW base={days[S-1]} {dts[0]}..{dts[-1]} ndays={len(dts)} main={int(main.sum())}/{N}")
print(f"FUNNEL elig_mean/day={elig[S:E].sum(1).mean():.1f} mask_mean/day={mask[S:E].sum(1).mean():.2f} "
      f"W4_preopen={sum(len(v) for t,v in w4_pre.items() if S<=t<E)} W4_signals={sum(len(v) for t,v in w4_sig.items() if S<=t<E)} "
      f"W4_sigdays={sum(1 for t in w4_sig if S<=t<E)} gate_clean_days={int(above[S-1:E-1].sum())}/{E-S} gate_anchor_days={int(above[S:E].sum())}/{E-S}")
def cold_cands(calibre):
    cands=[None]*T
    for t in range(S,E):
        if calibre=="anchor":
            if not above[t]: continue
            mm=mask[t-1]&traded[t]&elig[t]&~luS[t]
        elif calibre=="clean":
            if not above[t-1]: continue
            mm=mask[t-1]&traded[t]&~luS[t]
        else:
            if not above[t-1]: continue
            mm=elig[t-1]&traded[t]&~luS[t]
        idx=np.where(mm)[0]
        if len(idx): cands[t]=idx
    return cands
COSTS=(0.0025,0.005,0.01)
def cold_run(cands,K=8,Hd=10,nsim=30):
    nc=len(COSTS); curves=[]; ntr=np.zeros(nsim); occ=np.zeros((nsim,E-S+1))
    for k in range(nsim):
        rng=np.random.default_rng(k); cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((E-S+1,nc)); ntl=0
        for t in range(S,E+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==E):
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1; ntl+=1
            if t<E and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    if cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                        for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            occ[k,t-S]=sum(1 for h in hold if h>=0); v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-S]=v.sum(0)
        curves.append(eq); ntr[k]=ntl
    return dict(curves=np.array(curves),ntr=ntr,occ=occ)
legs={}
for cal in ("clean","anchor","random62"):
    cd=cold_cands(cal); legs[cal]=cold_run(cd)
    print(f"FUNNEL62 {cal} cand_total={sum(len(c) for c in cd if c is not None)} cand_days={sum(1 for c in cd if c is not None)} ntr_med={int(np.median(legs[cal]['ntr']))} occ_mean={legs[cal]['occ'].mean():.2f}/8")
w4tr=[w4_trades(S,E,k,w4_sig) for k in range(30)]
rand_sig={}
for t in w4_sig:
    if S<=t<E:
        U=np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&traded[t])[0]; rand_sig[t]=[int(i) for i in U]
rw4tr=[w4_trades(S,E,k,rand_sig) for k in range(30)]
print(f"W4 trades_med={int(np.median([len(t) for t in w4tr]))} range={min(len(t) for t in w4tr)}..{max(len(t) for t in w4tr)} randomW4_med={int(np.median([len(t) for t in rw4tr]))}")
def st(curves):
    fin=curves[:,-1]; ext=np.column_stack([np.ones(len(curves)),curves]); pk=np.maximum.accumulate(ext,1)
    mdd=(ext/pk-1).min(1)
    return dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()))
def fmt(x): return " ".join(f"{k}={v:.4f}" for k,v in x.items())
def rets(curves):
    r=np.empty_like(curves); r[:,0]=curves[:,0]-1; r[:,1:]=curves[:,1:]/curves[:,:-1]-1; return r
def combo(cc,wc,mode):
    if mode=="bh": return 0.5*cc+0.5*wc
    return np.cumprod(1+0.5*rets(cc)+0.5*rets(wc),axis=1)
ew=lvl[S:E+1]/lvl[S-1]; ewb=np.concatenate([[1.0],ew])
print(f"BENCH mainEW term={ew[-1]:.4f} mdd={(ewb/np.maximum.accumulate(ewb)-1).min():.4f} (no cost)")
res={}
for ci,cost in enumerate(COSTS):
    wc=np.array([w4_curve(w4tr[k],S,E,cost) for k in range(30)])
    rwc=np.array([w4_curve(rw4tr[k],S,E,cost) for k in range(30)])
    for cal in ("clean","anchor"):
        print(f"LEG cost={cost} cold-{cal} {fmt(st(legs[cal]['curves'][:,:,ci]))}")
    print(f"LEG cost={cost} W4 {fmt(st(wc))}")
    print(f"LEG cost={cost} random62clean {fmt(st(legs['random62']['curves'][:,:,ci]))} randomW4 {fmt(st(rwc))}")
    for cal in ("clean","anchor"):
        for mode in ("rebal","bh"):
            cur=combo(legs[cal]['curves'][:,:,ci],wc,mode); res[(cost,cal,mode)]=cur
            print(f"COMBO50 cost={cost} {cal}+W4 {mode} {fmt(st(cur))}")
    cur=combo(legs['random62']['curves'][:,:,ci],rwc,"rebal"); res[(cost,"random","rebal")]=cur
    print(f"COMBO50 cost={cost} RANDOM rebal {fmt(st(cur))}")
# detail 0.5% clean headline + anchor diagnostic
wc=np.array([w4_curve(w4tr[k],S,E,0.005) for k in range(30)])
def seg_factor(curves,d0,d1):
    idx=[i for i,x in enumerate(dts) if d0<=x<=d1]
    base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
    seg=np.column_stack([base,curves[:,idx]]); pk=np.maximum.accumulate(seg,1)
    return curves[:,idx[-1]]/base,(seg/pk-1).min(1)
for cal in ("clean","anchor"):
    cc=legs[cal]['curves'][:,:,1]; cur=res[(0.005,cal,"rebal")]
    for lab,d0,d1 in [("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-11-30")]+[(y,y+"-01-01",y+"-12-31") for y in map(str,range(2021,2027))]:
        f,m=seg_factor(cur,d0,d1); fc,_=seg_factor(cc,d0,d1); fw,_=seg_factor(wc,d0,d1)
        print(f"SEG {cal} {lab} combo_factor_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} mdd_med={np.median(m):.4f} cold_factor_med={np.median(fc):.4f} W4_factor_med={np.median(fw):.4f}")
    navprev=np.column_stack([np.ones(30),cur[:,:-1]])
    con_c=(navprev*0.5*rets(cc)).sum(1); con_w=(navprev*0.5*rets(wc)).sum(1)
    assert np.allclose(con_c+con_w,cur[:,-1]-1,atol=1e-9)
    print(f"CONTRIB {cal} rebal005 NAVpts med cold={np.median(con_c):.4f} W4={np.median(con_w):.4f} total_med={np.median(cur[:,-1]-1):.4f}")
    med_k=int(np.argsort(cur[:,-1])[15]); curve=np.concatenate([[1.0],cur[med_k]])
    ddv=curve/np.maximum.accumulate(curve)-1; tr=int(np.argmin(ddv)); pk=int(np.argmax(curve[:tr+1])); alld=[days[S-1]]+dts
    print(f"MDDSPAN {cal} median_seed{med_k} mdd={ddv[tr]:.4f} peak={alld[pk]}({curve[pk]:.4f}) trough={alld[tr]}({curve[tr]:.4f}) term={curve[-1]:.4f}")
    print(f"VOL {cal} combo_annvol_med={np.median(rets(cur).std(1,ddof=1)*np.sqrt(252)):.4f} cold={np.median(rets(cc).std(1,ddof=1)*np.sqrt(252)):.4f} W4={np.median(rets(wc).std(1,ddof=1)*np.sqrt(252)):.4f}")
    rc,rw=rets(cc),rets(wc)
    pear=np.array([np.corrcoef(rc[k],rw[k])[0,1] for k in range(30)])
    spear=np.array([stats.spearmanr(rc[k],rw[k]).statistic for k in range(30)])
    print(f"CORR {cal} daily n={rc.shape[1]} pearson_med={np.median(pear):.4f} p10={np.percentile(pear,10):.4f} p90={np.percentile(pear,90):.4f} spearman_med={np.median(spear):.4f}")
    for name,sel in [("both_nonzero",lambda k:(rc[k]!=0)&(rw[k]!=0)),("w4_nonzero",lambda k:rw[k]!=0),("cold_nonzero",lambda k:rc[k]!=0),("bench_down",lambda k:mret[S:E+1]<0),("bench_down2pct",lambda k:mret[S:E+1]<=-0.02)]:
        vals=[];ns=[]
        for k in range(30):
            mm=sel(k); ns.append(int(mm.sum())); vals.append(np.corrcoef(rc[k][mm],rw[k][mm])[0,1] if mm.sum()>10 else np.nan)
        print(f"CORR {cal} {name} n_med={int(np.median(ns))} med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} p90={np.nanpercentile(vals,90):.4f}")
    def agg(r,keys):
        lr=np.log1p(r); out={}
        for j,kk in enumerate(keys): out[kk]=out.get(kk,0.0)+lr[j]
        return np.array([out[kk] for kk in sorted(out)])
    for name,keys in [("weekly_log",[dt.date.fromisoformat(x).isocalendar()[:2] for x in dts]),("monthly_log",[x[:7] for x in dts])]:
        vals=np.array([np.corrcoef(agg(rc[k],keys),agg(rw[k],keys))[0,1] for k in range(30)])
        print(f"CORR {cal} {name} n={len(set(keys))} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
    # yearly corr
    for y in range(2021,2027):
        idx=np.array([i for i,x in enumerate(dts) if x[:4]==str(y)])
        vals=np.array([np.corrcoef(rc[k][idx],rw[k][idx])[0,1] for k in range(30)])
        print(f"CORR {cal} daily_{y} n={len(idx)} med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} p90={np.percentile(vals,90):.4f}")
    print(f"LEGDAYS {cal} cold_nonzero_med={int(np.median((rc!=0).sum(1)))} W4_nonzero_med={int(np.median((rw!=0).sum(1)))} both_med={int(np.median(((rc!=0)&(rw!=0)).sum(1)))} of {rc.shape[1]}")
    # diversification: combo mdd vs weighted leg mdd, vol ratio
    def mdds(c):
        ext=np.column_stack([np.ones(len(c)),c]); return (ext/np.maximum.accumulate(ext,1)-1).min(1)
    print(f"DIVERS {cal} mdd_combo_med={np.median(mdds(cur)):.4f} mdd_cold_med={np.median(mdds(cc)):.4f} mdd_W4_med={np.median(mdds(wc)):.4f} avg_leg_mdd={0.5*(np.median(mdds(cc))+np.median(mdds(wc))):.4f} vol_combo/avg_leg_vol={np.median(rets(cur).std(1))/ (0.5*(np.median(rets(cc).std(1))+np.median(rets(wc).std(1)))):.4f}")
def weekly_nav(nav):
    lr=np.diff(np.log(np.concatenate([[1.0],nav]))); out={}
    for j,x in enumerate(dts):
        kk=dt.date.fromisoformat(x).isocalendar()[:2]; out[kk]=out.get(kk,0.0)+lr[j]
    return np.array([out[kk] for kk in sorted(out)])
web=weekly_nav(ew)
for cal in ("clean","anchor"):
    cur=res[(0.005,cal,"rebal")]; w=weekly_nav(np.median(cur,0))
    wr=weekly_nav(np.median(res[(0.005,"random","rebal")],0))
    for nm,base in [("vsEW",web),("vsRANDOM",wr),("vs0",np.zeros_like(w))]:
        t,p=stats.ttest_1samp(w-base,0); print(f"WEEKLYT {cal} {nm} weeks={len(w)} mean_diff={np.mean(w-base):.6f} t={t:.2f} p={p:.4f}")
    fin=cur[:,-1]; rfin=res[(0.005,"random","rebal")][:,-1]
    print(f"PAIRED {cal} term>random_med_share={np.mean(fin>np.median(rfin)):.3f} term>EW_share={np.mean(fin>ew[-1]):.3f} term>2_share={np.mean(fin>2):.3f}")
print("TRIALS 413: 1 weight(50/50 frozen) x 2 calibres(clean headline/anchor diagnostic) x 2 constructions(rebal/bh) x 3 costs = 12 combo sets + legs + random combo; correlation cuts are diagnostics not search. No weight search.")
print("NOTE 57 old combo (62+W4+41 equal 4.1775 mdd-18.99%, risk-parity 4.3166/-16.82%) was post-hoc sleeve picking, random weights 4.0110 no increment, rolling lost to EW, and is mutually exclusive with single-ticket decision; this 50/50 two-leg is research only, does not override single-ticket rule.")
print("DONE 413")
