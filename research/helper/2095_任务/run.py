"""2095 signal decay + 1-day entry delay, frozen 62/W4/PANIC legs.
Engine/signal definitions verbatim from ~/workspace/2086_task/run.py lines
18-219 (data load, 62/W4/PANIC engines); only the 2095 accounting below is new.
Anchors at flat 0.5% cost must match or stop: 62 med 2.3442, W4 med 3.7996,
PANIC 2.0441 (30 seeds, window 2021-01-04..2026-11-30).
Event study: signal events deduped to entry-day x stock. 62 = all cands[t]
(entry close t, return via capped cumprod P as in engine); W4 = all sig_band[t]
(entry open t, exit Cf[t+h]); PANIC = top-3 ranked picks passing the t+1 entry
filter per panic day t (entry close t+1, exit Cf[e+h]; slots ignored).
Horizon h = exit close e+h, h in 1/2/3/5/10, e+h<=e0 required.
Bench = main-board equal weight same window: close-entry legs prod(1+mret
[e+1..e+h]); W4 open-entry: EW open-to-close day e times prod(1+mret[e+1..e+h]).
Weekly t: events grouped by ISO week of entry day, weekly mean, t over weeks
(equal weight weeks); overlapping events are NOT treated as independent, but
h>=5 windows still overlap across weeks so t is descriptive only.
Delay version: engines rerun with entry shifted +1 trading day, holding length
unchanged, selection/sequencing knock-ons included (see run*_delay below).
Descriptive only, trials=0, no rule change, no pass claim.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF2019 (engines frozen verbatim from 1856) 62/W4 engines verbatim 1844 current arms; PANIC=item11 panic_only verbatim (K3 slots 1/3, LD>=50 count over all valid nonST, t+1 close buy r20+vr rank-sum top picks into free slots if R<9.5%, hold10 close LD-defer, cash else, deterministic). Corr main=daily ret of seed-median equity curve. Combo main=per-seed daily-rebalanced EW; BH=mean equity no rebalance.")

wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
def curve_stats(name, curves):
    fin = curves[:,-1]; ext = np.hstack([np.ones((len(curves),1)), curves])
    mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    eqw = np.cumprod(1+mret[s0:e0+1]); we = weekly(eqw[None,:])[0]; w = weekly(curves)
    t0 = [stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))]
    te = [stats.ttest_rel(w[k],we).statistic for k in range(len(curves))]
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    o=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
           mn=float(fin.min()),mx=float(fin.max()),below1=float((fin<1).mean()),ge2=float((fin>=2).mean()),
           mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs,
           eqw=float(eqw[-1]),t0=float(np.median(t0)),te=float(np.median(te)),te_p10=float(np.percentile(te,10)))
    print(f"CELL {name} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} min={o['mn']:.4f} max={o['mx']:.4f} "
          f"below1={o['below1']:.4f} ge2={o['ge2']:.4f} mdd_med={o['mdd_med']:.4f} mdd_worst={o['mdd_worst']:.4f} "
          f"seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={o['t0']:.3f} wk_tEW_med={o['te']:.3f} wk_tEW_p10={o['te_p10']:.3f} eqw_term={o['eqw']:.4f} nweeks={len(GROUPS)}")
    return o

# ---------- 62 (1844 verbatim) ----------
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60 = rsum(bad,61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS>0), AMTBS/100.0, 0.0),20)/20
r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C,np.nan); hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded,0)
base_elig = traded & (nhist>=120) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0)
def pct_within(x,elig):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc,axis=0)
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask = elig_b & (pct_within(r20,elig_b)>0.6) & (pct_within(amt_raw,elig_b)<=0.2) & (pct_within(off60,elig_b)<=0.2)
cands=[None]*T
for t in range(s0,e0):
    if not above[t-1]: continue
    idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t]=idx
print(f"FUNNEL62 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands[s0:e0] if c is not None)} cand_pool={sum(len(c) for c in cands[s0:e0] if c is not None)}")
def run62(k,cost,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0; expo=np.zeros(e0-s0+1)
    for t in range(s0,e0+1):
        expo[t-s0]=1.0 if (hold>=0 and ent<t) else 0.0  # invested during day t (close t-1->t)
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,ntr,expo

# ---------- W4 (1844 verbatim) ----------
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op<=0: return 0.0
    sh=int(10000//(op*100))*100
    return sh*op/10000 if sh>0 else 0.0
sig_band={}; n_cand=0
for t in range(s0+1,e0):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand)==0: continue
    n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
    kb=cand[(op>=0.96)&(op<=0.97)]
    if len(kb): sig_band[t]=[int(i) for i in kb]
nb=sum(len(v) for v in sig_band.values())
print(f"FUNNELW4 n_cand={n_cand} band_n={nb} band_days={len(sig_band)}")
def run_w4(cost):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in sorted(sig_band):
            if en<free or en>=e0: continue
            idx=[i for i in sig_band[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append(dict(en=en,ex=x,i=i)); free=x+1
        taken=[]; free2=s0
        for tr in tl:
            en,x,i=tr['en'],tr['ex'],tr['i']
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f))); free2=x+1
        curve=np.ones(e0-s0+1); base=1.0; ti=0; expo=np.zeros(e0-s0+1)
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]; expo[t-s0]=tr['f']  # lot fraction invested during day t (open entry)
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken),expo))
    return runs

# ---------- PANIC (item11 panic_only verbatim) ----------
# item11 R had NaN where Cf ratio nan; here R zero-filled: LD/LU/R<0.095 checks equivalent on valid cells.
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)
csA=np.cumsum(np.where(valid,AMTBS,0.),axis=0); cnA=np.cumsum(valid.astype(float),axis=0)
csV=np.cumsum(np.where(valid,V,0.),axis=0)
V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1); V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
vr=V5/V60
def qrank_day(X,mask_):
    out=np.full(N,np.nan); idx=np.where(mask_&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out
panic_days=sorted(t for t in range(s0-1,e0) if nDN[t]>=50)
panic_pick={}
for t in panic_days:
    if t<s0: continue
    U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
    score=np.where(U,qrank_day(r20[t],U)+qrank_day(vr[t],U),np.inf)
    panic_pick[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]
print(f"FUNNELPANIC panic_days_in_window={sum(1 for t in panic_days if s0<=t<e0)} by_year="+
      " ".join(f"{y}={sum(1 for t in panic_days if s0<=t<e0 and int(days[t][:4])==y)}" for y in range(2021,2027)))
def run_panic(cost,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; occ=0; expo=np.zeros(e0-s0+1)
    pset=set(panic_days)
    for t in range(s0,e0+1):
        if t>s0:  # invested value at prev close / prev equity
            inv=sum(cap[j]*Cf[t-1,hold_i[j]]/entp[j] for j in range(K) if hold_i[j]>=0 and ent[j]<t)
            expo[t-s0]=inv/eq[t-s0-1] if eq[t-s0-1]>0 else 0.0
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); ntr+=1; hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq),expo

# ---------- 2095: baseline anchors at 0.5% ----------
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2086_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2095 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

COST = 0.005
base62 = [run62(k, COST) for k in range(30)]
baseW4 = run_w4(COST)
basePAN = run_panic(COST)
BASE = {"62": np.array([r[0] for r in base62]),
        "W4": np.array([r[0] for r in baseW4]),
        "PANIC": np.tile(basePAN[0], (30, 1))}
BASE_N = {"62": [r[1] for r in base62], "W4": [r[1] for r in baseW4], "PANIC": [basePAN[1]]}
anch = {nm: float(np.median(BASE[nm][:, -1])) for nm in BASE}
ok_anchor = (abs(anch["62"] - 2.3442) < 5e-5 and abs(anch["W4"] - 3.7996) < 5e-5
             and abs(anch["PANIC"] - 2.0441) < 5e-5 and nb == 247)
print(f"ANCHOR2095 62={anch['62']:.4f} must=2.3442 W4={anch['W4']:.4f} must=3.7996 "
      f"PANIC={anch['PANIC']:.4f} must=2.0441 band={nb} match={ok_anchor}")
if not ok_anchor:
    print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- 2095: signal events ----------
ev62 = [(t, int(i)) for t in range(s0, e0) if cands[t] is not None for i in cands[t]]
evW4 = [(t, int(i)) for t in sorted(sig_band) for i in sig_band[t]]
evPAN = []
for t in panic_days:
    if not (s0 <= t < e0):
        continue
    pool = [i for i in panic_pick.get(t, []) if np.isfinite(C[t + 1, i]) and R[t + 1, i] < 0.095]
    evPAN += [(t + 1, int(i)) for i in pool[:3]]
EVENTS = {"62": ev62, "W4": evW4, "PANIC": evPAN}
for nm, ev in EVENTS.items():
    yrs = [int(days[e][:4]) for e, _ in ev]
    print(f"EVENTS2095 {nm} n={len(ev)} days={len(set(e for e, _ in ev))} "
          f"max_per_day={max(pd.Series([e for e, _ in ev]).value_counts())} "
          f"seg21_23={sum(y <= 2023 for y in yrs)} seg24_26={sum(y >= 2024 for y in yrs)} "
          f"first={days[min(e for e, _ in ev)]} last={days[max(e for e, _ in ev)]}")

# bench: main EW close-close (mret) + EW open-to-close for W4 entry day
oc_mask = main & traded & ~bad & np.isfinite(O) & (O > 0)
oc_ret = np.array([np.nanmean((C[t, oc_mask[t]] / O[t, oc_mask[t]] - 1)) if oc_mask[t].any() else 0.0
                   for t in range(T)])
benchP = np.cumprod(1 + mret)  # benchP[t]/benchP[e]-1 = prod(1+mret[e+1..t])-1

def ev_ret(nm, e, i, h):
    if nm == "62":
        return P[e + h, i] / P[e, i] - 1, benchP[e + h] / benchP[e] - 1
    if nm == "W4":
        return Cf[e + h, i] / O[e, i] - 1, (1 + oc_ret[e]) * benchP[e + h] / benchP[e] - 1
    return Cf[e + h, i] / C[e, i] - 1, benchP[e + h] / benchP[e] - 1

iso = pd.to_datetime(days).isocalendar()
wk_key = [f"{y}-{w:02d}" for y, w in zip(iso.year, iso.week)]

def wk_t(vals, keys):
    s = pd.Series(vals).groupby(pd.Series(keys)).mean()
    if len(s) < 3 or s.std(ddof=1) == 0:
        return float("nan"), len(s), float(s.mean()) if len(s) else float("nan")
    return float(s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))), len(s), float(s.mean())

HORIZONS = [1, 2, 3, 5, 10]
SEGS_EV = [("ALL", lambda y: True), ("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]
cell = {}
for nm, ev in EVENTS.items():
    for seg, keep in SEGS_EV:
        sub = [(e, i) for e, i in ev if keep(int(days[e][:4]))]
        prev_exc_mean = None
        for h in HORIZONS:
            rows = [(e, *ev_ret(nm, e, i, h)) for e, i in sub if e + h <= e0]
            raw = np.array([r[1] for r in rows]); ben = np.array([r[2] for r in rows])
            exc = raw - ben; keys = [wk_key[r[0]] for r in rows]
            t_raw, nw, wk_raw = wk_t(raw, keys); t_exc, _, wk_exc = wk_t(exc, keys)
            cell[(nm, seg, h)] = dict(n=len(rows), nw=nw)
            incr = float("nan") if prev_exc_mean is None else float(exc.mean() - prev_exc_mean)
            prev_exc_mean = float(exc.mean())
            print(f"EVENT2095 {nm} seg={seg} h={h} n={len(rows)} nweeks={nw} "
                  f"raw_mean_pct={raw.mean()*100:+.3f} raw_med_pct={np.median(raw)*100:+.3f} "
                  f"raw_win={float((raw > 0).mean()):.4f} raw_wkmean_pct={wk_raw*100:+.3f} raw_wkt={t_raw:+.3f} "
                  f"bench_mean_pct={ben.mean()*100:+.3f} "
                  f"exc_mean_pct={exc.mean()*100:+.3f} exc_med_pct={np.median(exc)*100:+.3f} "
                  f"exc_win={float((exc > 0).mean()):.4f} exc_wkmean_pct={wk_exc*100:+.3f} exc_wkt={t_exc:+.3f} "
                  f"exc_incr_vs_prev_h_pct={incr*100:+.3f}")

# ---------- 2095: delayed-entry engines (entry +1 trading day, hold unchanged) ----------
def run62_delay(k, cost, Hd=10):
    # Same selection at day t as run62 (incl. lu-at-t -> rest[0] intended pick,
    # whose original entry is t+1); intended entry date +1. Pend persists past
    # target date if suspended/sealed limit-up, blocking new picks (as run62).
    cash = 1.0; hold = -1; ent = 0; exd = 0; pend = -1; pend_date = 10**9
    eq = np.zeros(e0 - s0 + 1); ntr = 0; extra = 0
    for t in range(s0, e0 + 1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold] / P[ent, hold] - 1; cash *= (1 + r - cost); ntr += 1; hold = -1
        if t < e0:
            if pend >= 0 and t >= pend_date and traded[t, pend] and not luS[t, pend]:
                if t > pend_date: extra += 1
                hold = pend; ent = t; exd = t + Hd; pend = -1
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl); i = cl[0]
                if luS[t, i]:
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]; pend_date = t + 2
                else:
                    pend = i; pend_date = t + 1
        eq[t - s0] = cash * P[t, hold] / P[ent, hold] if hold >= 0 else cash
    return eq, ntr, extra

def run_w4_delay(cost):
    # Same band signal day en and rng choice among band names; entry open en+1
    # (band not rechecked), exit close en+2 with same limit-down defer, lot
    # fraction at delayed open. Sequencing/knock-ons as in run_w4.
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free_entry = s0; skipped = 0
        for en in sorted(sig_band):
            en_d = en + 1
            if en_d < free_entry or en_d >= e0: continue
            idx = [i for i in sig_band[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx))
            if not (np.isfinite(O[en_d, i]) and O[en_d, i] > 0):
                skipped += 1; continue
            x = exit_defer(en_d, i, en_d + 1)
            if x is None or x <= en_d: continue
            tl.append(dict(en=en_d, ex=x, i=i)); free_entry = x + 1
        taken = []; free2 = s0
        for tr in tl:
            en, x, i = tr['en'], tr['ex'], tr['i']
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i] / O[en, i] - 1), f=float(f))); free2 = x + 1
        curve = np.ones(e0 - s0 + 1); base = 1.0; ti = 0
        for t in range(s0, e0 + 1):
            while ti < len(taken) and taken[ti]['ex'] < t: ti += 1
            if ti < len(taken) and taken[ti]['en'] <= t <= taken[ti]['ex']:
                tr = taken[ti]
                if t < tr['ex']: curve[t - s0] = base * (1 + tr['f'] * (Cf[t, tr['i']] / O[tr['en'], tr['i']] - 1))
                else: base *= (1 + tr['f'] * (tr['r'] - cost)); curve[t - s0] = base
            else: curve[t - s0] = base
        runs.append((curve, len(taken), skipped))
    return runs

def run_panic_delay(cost, K=3, hold=10):
    # Panic-day ranking unchanged; entry close panic+2 (entry filter R<9.5%
    # applied at delayed entry day), hold 10, same exit defer. Slots as run_panic.
    cap = np.full(K, 1.0 / K); hold_i = [-1] * K; ent = [0] * K; exd = [0] * K; entp = np.zeros(K)
    eq = np.zeros(e0 - s0 + 1); ntr = 0
    pset = set(panic_days)
    for t in range(s0, e0 + 1):
        for j in range(K):
            i = hold_i[j]
            if i >= 0 and t >= exd[j] and ((valid[t, i] and R[t, i] > -0.095) or t == e0):
                r = (C[t, i] if np.isfinite(C[t, i]) else Cf[t, i]) / entp[j] - 1
                cap[j] *= (1 + r - cost); ntr += 1; hold_i[j] = -1
        if (t - 2) in pset:
            free = [j for j in range(K) if hold_i[j] < 0]
            if free:
                pool = [i for i in panic_pick.get(t - 2, []) if np.isfinite(C[t, i]) and R[t, i] < 0.095]
                for j, i in zip(free, pool[:len(free)]):
                    hold_i[j] = int(i); ent[j] = t; exd[j] = t + hold; entp[j] = C[t, i]
        v = cap.copy()
        for j in range(K):
            if hold_i[j] >= 0: v[j] = cap[j] * Cf[t, hold_i[j]] / entp[j]
        eq[t - s0] = v.sum()
    return eq, ntr

del62 = [run62_delay(k, COST) for k in range(30)]
delW4 = run_w4_delay(COST)
delPAN = run_panic_delay(COST)
DELAY = {"62": np.array([r[0] for r in del62]),
         "W4": np.array([r[0] for r in delW4]),
         "PANIC": np.tile(delPAN[0], (30, 1))}
DELAY_N = {"62": [r[1] for r in del62], "W4": [r[1] for r in delW4], "PANIC": [delPAN[1]]}
print(f"DELAY2095 extra_defer62_med={np.median([r[2] for r in del62]):.0f} "
      f"w4_skipped_no_open_med={np.median([r[2] for r in delW4]):.0f}")

def seg_fac(curves, y0, y1):
    idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
    base = curves[:, idx[0] - 1] if idx[0] > 0 else np.ones(len(curves))
    return curves[:, idx[-1]] / base

for nm in ["62", "W4", "PANIC"]:
    b, dly = BASE[nm][:, -1], DELAY[nm][:, -1]
    ratio = dly / b
    parts = []
    for lab, y0, y1 in [("2021-23", 2021, 2023), ("2024-26", 2024, 2026)]:
        bf, df = seg_fac(BASE[nm], y0, y1), seg_fac(DELAY[nm], y0, y1)
        parts.append(f"seg{lab}_base_med={np.median(bf):.4f} seg{lab}_delay_med={np.median(df):.4f} "
                     f"seg{lab}_ratio_med={np.median(df / bf):.4f}")
    print(f"DELAY2095 {nm} base_med={np.median(b):.4f} base_p10={np.percentile(b,10):.4f} "
          f"base_p90={np.percentile(b,90):.4f} delay_med={np.median(dly):.4f} "
          f"delay_p10={np.percentile(dly,10):.4f} delay_p90={np.percentile(dly,90):.4f} "
          f"delay_min={dly.min():.4f} delay_max={dly.max():.4f} "
          f"ratio_med={np.median(ratio):.4f} ratio_p10={np.percentile(ratio,10):.4f} "
          f"ratio_p90={np.percentile(ratio,90):.4f} ratio_of_meds={np.median(dly)/np.median(b):.4f} "
          f"base_trades_med={np.median(BASE_N[nm]):.0f} delay_trades_med={np.median(DELAY_N[nm]):.0f} "
          + " ".join(parts))

checks = []
checks.append(("anchor_2095", bool(ok_anchor)))
checks.append(("events_dedup_2095", all(len(set(ev)) == len(ev) for ev in EVENTS.values())))
checks.append(("horizon_n_nonincreasing_2095", all(
    cell[(nm, seg, HORIZONS[j])]["n"] >= cell[(nm, seg, HORIZONS[j + 1])]["n"]
    for nm in EVENTS for seg, _ in SEGS_EV for j in range(len(HORIZONS) - 1))))
checks.append(("segment_n_sum_2095", all(
    cell[(nm, "ALL", h)]["n"] == cell[(nm, "2021-23", h)]["n"] + cell[(nm, "2024-26", h)]["n"]
    for nm in EVENTS for h in HORIZONS)))
# independent weekly-t recompute for one cell (W4 ALL h=1 excess) via pandas
_rows = [(e, *ev_ret("W4", e, i, 1)) for e, i in evW4 if e + 1 <= e0]
_exc = pd.Series([r[1] - r[2] for r in _rows])
_wm = _exc.groupby(pd.Series([wk_key[r[0]] for r in _rows])).mean()
_t_ind = float(_wm.mean() / (_wm.std(ddof=1) / np.sqrt(len(_wm))))
_t_main, _, _ = wk_t(_exc.values, [wk_key[r[0]] for r in _rows])
checks.append(("weekly_t_recompute_2095", bool(abs(_t_ind - _t_main) < 1e-12)))
checks.append(("delay_finite_positive_2095", bool(all(
    np.isfinite(DELAY[nm]).all() and (DELAY[nm][:, -1] > 0).all() and np.median(DELAY_N[nm]) > 0
    for nm in DELAY))))
checks.append(("bench_eqw_terminal_2095", bool(abs(benchP[e0] / benchP[s0 - 1] - 1.3631) < 5e-4)))
print(f"BENCH2095 eqw_term_from_pre_window={benchP[e0]/benchP[s0-1]:.4f} must~1.3631")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
