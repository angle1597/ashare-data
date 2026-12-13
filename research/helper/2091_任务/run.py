"""2091: 2026-only dissection of frozen three-leg main line (62/W4/PANIC)+EW combo.
Engines/caliber verbatim from 2086 run.py (window 2021-01-04..2026-11-30, 30 seeds,
flat costs 0.25/0.5/1%, headline 0.5%); only additions: trade-exit recording
(no rule change, anchors must match 2086) and 2026 accounting below.
2026 = Jan-Nov only (11 complete months, data cutoff 2026-11-30; panel runs to
2026-12-08 but Dec excluded by frozen window; 2026 is an incomplete year).
Monthly ret per seed = month-end/prev month-end-1. Win rate = positive months
(med-ret count, seed-median count, seed-month share) + trade-exit win share
(net of 0.5% cost, exits dated in period). 2026 MDD = peak-to-trough within
2026 on equity rebased at last 2025 close. Historical same-window对照:
calendar Jan-Nov 2021-2025 (n=5) and all rolling 11-calendar-month windows
ending <=2025-12 (seed-median per window; percentile rank of 2026 among them).
Descriptive only, trials=0, no rule/threshold change, no split-half, no pass
claim (292). Anchors: 62 med 2.9899/2.3442/1.4380; W4 0.5% 3.7996, 1% 1.9034;
PANIC 0.5% 2.0441; combo 0.5% 3.0055; 2026 factors 62/W4/PANIC/COMBO/BENCH
0.9520/0.9424/0.8594/0.9274/0.8438 (2086)."""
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
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0; expo=np.zeros(e0-s0+1); trades=[]
    for t in range(s0,e0+1):
        expo[t-s0]=1.0 if (hold>=0 and ent<t) else 0.0  # invested during day t (close t-1->t)
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trades.append((ent,t,r-cost)); hold=-1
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
    return eq,ntr,expo,trades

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
        runs.append((curve,len(taken),expo,[(tr['en'],tr['ex'],tr['r']-cost) for tr in taken]))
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
    eq=np.zeros(e0-s0+1); ntr=0; occ=0; expo=np.zeros(e0-s0+1); trades=[]
    pset=set(panic_days)
    for t in range(s0,e0+1):
        if t>s0:  # invested value at prev close / prev equity
            inv=sum(cap[j]*Cf[t-1,hold_i[j]]/entp[j] for j in range(K) if hold_i[j]>=0 and ent[j]<t)
            expo[t-s0]=inv/eq[t-s0-1] if eq[t-s0-1]>0 else 0.0
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); ntr+=1; trades.append((ent[j],t,r-cost)); hold_i[j]=-1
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
    return eq,ntr,occ/len(eq),expo,trades

# ---------- build lines per cost ----------
LINES={}; EXPO={}; TRADES={}; NTR={}
for cost in [0.0025,0.005,0.01]:
    c62=[]; n62=[]; x62=[]; t62=[]
    for k in range(30):
        eq,n,xp,tr62=run62(k,cost); c62.append(eq); n62.append(n); x62.append(xp); t62.append(tr62)
    w4=run_w4(cost); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]; xw4=np.array([r[2] for r in w4]); tw4=[r[3] for r in w4]
    ep,npan,occ,xpan,tpan=run_panic(cost)
    LINES[cost]=dict(**{"62":np.array(c62),"W4":cw4,"PANIC":np.tile(ep,(30,1))})
    EXPO[cost]=dict(**{"62":np.array(x62),"W4":xw4,"PANIC":np.tile(xpan,(30,1))})
    TRADES[cost]=dict(**{"62":t62,"W4":tw4,"PANIC":[tpan]*30})
    NTR[cost]=dict(**{"62":n62,"W4":nw4,"PANIC":[npan]*30})
    print(f"TRADES cost={cost} 62_med={np.median(n62):.0f} W4_med={np.median(nw4):.0f} PANIC={npan} panic_occ={occ:.4f} panic_term={ep[-1]:.4f}")
    for nm in ["62","W4","PANIC"]:
        curve_stats(f"{nm}_flat{cost}",LINES[cost][nm])
ok=(abs(np.median(LINES[0.0025]["62"][:,-1])-2.9899)<5e-5 and abs(np.median(LINES[0.005]["62"][:,-1])-2.3442)<5e-5
    and abs(np.median(LINES[0.01]["62"][:,-1])-1.4380)<5e-5
    and abs(np.median(LINES[0.005]["W4"][:,-1])-3.7996)<5e-5 and abs(np.median(LINES[0.01]["W4"][:,-1])-1.9034)<5e-5
    and nb==247 and abs(LINES[0.005]["PANIC"][0,-1]-2.0441)<5e-5)
print(f"ANCHOR 62meds={[round(float(np.median(LINES[c]['62'][:,-1])),4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] "
      f"W4_05={np.median(LINES[0.005]['W4'][:,-1]):.4f} must=3.7996 W4_1={np.median(LINES[0.01]['W4'][:,-1]):.4f} must=1.9034 "
      f"PANIC_05={LINES[0.005]['PANIC'][0,-1]:.4f} must=2.0441 band={nb} match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- 2091: 2026-only dissection vs historical same-window ----------
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2091_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2091 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print(f"CUTOFF2091 window={days[s0]}..{days[e0]} panel={days[0]}..{days[-1]} "
      f"y2026=2026-01..2026-11 complete_months=11 incomplete_year=1 dec_excluded_by_frozen_window=1")

_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)

names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
COMBO = {}
for cost in [0.0025, 0.005, 0.01]:
    COMBO[cost] = np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names], axis=0))
                            for k in range(30)])
    curve_stats(f"COMBO_EW_RB_flat{cost}", COMBO[cost])
CURVES = {nm: LINES[0.005][nm] for nm in names}; CURVES["COMBO"] = COMBO[0.005]
ALL = ["62", "W4", "PANIC", "COMBO"]
eqw = np.cumprod(1+mret[s0:e0+1])

months = sorted(set(x[:7] for x in dts))
m_end = [max(i for i, x in enumerate(dts) if x[:7] == mo) for mo in months]
def monthly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    bounds = [0] + [i+1 for i in m_end]
    return np.array([[ext[k][bounds[j+1]]/ext[k][bounds[j]]-1 for j in range(len(months))]
                     for k in range(len(curves))])
MON = {nm: monthly(CURVES[nm]) for nm in ALL}
mon_bench = monthly(eqw[None, :])[0]
c26 = [j for j, mo in enumerate(months) if mo.startswith("2026")]
assert len(c26) == 11 and months[c26[0]] == "2026-01" and months[c26[-1]] == "2026-11"

# 2026 monthly table + cumulative
for j in c26:
    print(f"MONTH2091 {months[j]} " + " ".join(
        f"{nm}_med_pct={np.median(MON[nm][:,j])*100:+.2f} {nm}_p10_pct={np.percentile(MON[nm][:,j],10)*100:+.2f} "
        f"{nm}_p90_pct={np.percentile(MON[nm][:,j],90)*100:+.2f} {nm}_pos_seed_share={float((MON[nm][:,j]>0).mean()):.4f} "
        f"{nm}_cum26_med_pct={(np.median(np.prod(1+MON[nm][:,c26[0]:j+1],axis=1))-1)*100:+.2f}" for nm in ALL)
        + f" BENCH_EW_pct={mon_bench[j]*100:+.2f} BENCH_cum26_pct={(np.prod(1+mon_bench[c26[0]:j+1])-1)*100:+.2f}")

def seg_factor(curves, d0, d1):
    idx = [i for i, x in enumerate(dts) if d0 <= x <= d1]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
    return curves[:, idx[-1]]/base
def mdd_slice(curves, i0, i1):
    """MDD within dts[i0..i1], rebased at close before i0 (or 1.0). Per seed."""
    out = []
    for k in range(len(curves)):
        base = curves[k][i0-1] if i0 > 0 else 1.0
        ext = np.concatenate([[1.0], curves[k][i0:i1+1]/base])
        dd = ext/np.maximum.accumulate(ext)-1
        tr = int(np.argmin(dd)); pk = int(np.argmax(ext[:tr+1]))
        lab = lambda i: ("pre" if i == 0 else dts[i0+i-1])
        out.append(dict(mdd=float(dd[tr]), peak=lab(pk), trough=lab(tr),
                        end_dd_from_peak=float(ext[-1]/ext.max()-1),
                        recovered=bool(ext[-1] >= ext[pk])))
    return out
i26 = [i for i, x in enumerate(dts) if x.startswith("2026")]
bench26 = float(seg_factor(eqw[None, :], "2026-01-01", "2026-11-30")[0])

# 2026 headline per line: factor at 3 costs, win rates, MDD, excess, subperiods
for nm in ALL:
    fac = {c: (seg_factor(COMBO[c], "2026-01-01", "2026-11-30") if nm == "COMBO"
               else seg_factor(LINES[c][nm], "2026-01-01", "2026-11-30")) for c in [0.0025, 0.005, 0.01]}
    f = fac[0.005]; med_m = np.median(MON[nm][:, c26], axis=0)
    infos = mdd_slice(CURVES[nm], i26[0], i26[-1]); mdds = np.array([x["mdd"] for x in infos])
    rep = infos[int(np.argsort(mdds)[len(mdds)//2])]
    full_ext = np.hstack([np.ones((30, 1)), CURVES[nm]])
    end_dd_full = CURVES[nm][:, -1]/full_ext.max(1)-1
    dpos = []
    for k in range(30):
        dr = drets(CURVES[nm][k])[i26]; dpos.append(float((dr > 0).mean()))
    subs = {}
    for lab, a, b in [("JanMay","2026-01-01","2026-05-31"), ("JunNov","2026-06-01","2026-11-30"),
                      ("SepNov","2026-09-01","2026-11-30"), ("JunOct","2026-06-01","2026-10-31")]:
        subs[lab] = float(np.median(seg_factor(CURVES[nm], a, b)))
    print(f"Y2026 {nm} fac025_med={np.median(fac[0.0025]):.4f} fac05_med={np.median(f):.4f} "
          f"fac05_p10={np.percentile(f,10):.4f} fac05_p90={np.percentile(f,90):.4f} fac1_med={np.median(fac[0.01]):.4f} "
          f"ret05_med_pct={(np.median(f)-1)*100:+.2f} seed_pos_share={float((f>1).mean()):.4f} "
          f"posmo_medret={int((med_m>0).sum())}/11 zeromo_medret={int((med_m==0).sum())}/11 "
          f"posmo_seedmed={np.median((MON[nm][:,c26]>0).sum(1)):.0f} seedmonth_pos_share={float((MON[nm][:,c26]>0).mean()):.4f} "
          f"daily_pos_share_med={np.median(dpos):.4f} bestmo={months[c26[int(np.argmax(med_m))]]}:{med_m.max()*100:+.2f} "
          f"worstmo={months[c26[int(np.argmin(med_m))]]}:{med_m.min()*100:+.2f} "
          f"beat_bench_mo_medret={int((med_m>mon_bench[c26]).sum())}/11 fac_over_bench_med={np.median(f)/bench26:.4f} "
          f"mdd26_med_pct={np.median(mdds)*100:.2f} mdd26_p10_pct={np.percentile(mdds,10)*100:.2f} mdd26_worst_pct={mdds.min()*100:.2f} "
          f"rep_peak={rep['peak']} rep_trough={rep['trough']} rep_mdd_pct={rep['mdd']*100:.2f} "
          f"end_dd_from_2026peak_med_pct={np.median([x['end_dd_from_peak'] for x in infos])*100:.2f} "
          f"end_dd_from_alltime_peak_med_pct={np.median(end_dd_full)*100:.2f} "
          + " ".join(f"{lab}_fac_med={v:.4f}" for lab, v in subs.items()))
print(f"Y2026 BENCH_EW fac={bench26:.4f} ret_pct={(bench26-1)*100:+.2f} "
      f"posmo={int((mon_bench[c26]>0).sum())}/11 bestmo={months[c26[int(np.argmax(mon_bench[c26]))]]}:{mon_bench[c26].max()*100:+.2f} "
      f"worstmo={months[c26[int(np.argmin(mon_bench[c26]))]]}:{mon_bench[c26].min()*100:+.2f} "
      f"mdd26_pct={mdd_slice(eqw[None,:],i26[0],i26[-1])[0]['mdd']*100:.2f} "
      f"peak={mdd_slice(eqw[None,:],i26[0],i26[-1])[0]['peak']} trough={mdd_slice(eqw[None,:],i26[0],i26[-1])[0]['trough']}")

# historical calendar Jan-Nov per year + distribution; rolling 11m windows
for nm in ALL:
    fac26 = float(np.median(seg_factor(CURVES[nm], "2026-01-01", "2026-11-30")))
    mdd26 = float(np.median([x["mdd"] for x in mdd_slice(CURVES[nm], i26[0], i26[-1])]))
    pos26 = int((np.median(MON[nm][:, c26], axis=0) > 0).sum())
    hy = []
    for y in range(2021, 2026):
        cols = [j for j, mo in enumerate(months) if mo.startswith(str(y)) and int(mo[5:]) <= 11]
        fy = np.prod(1+MON[nm][:, cols], axis=1)
        iy = [i for i, x in enumerate(dts) if x.startswith(str(y)) and int(x[5:7]) <= 11]
        my = float(np.median([x["mdd"] for x in mdd_slice(CURVES[nm], iy[0], iy[-1])]))
        by = float(np.prod(1+mon_bench[cols]))
        hy.append((y, float(np.median(fy)), my, int((np.median(MON[nm][:, cols], axis=0) > 0).sum()), by))
        print(f"HISTJANOV {nm} {y} fac_med={np.median(fy):.4f} fac_p10={np.percentile(fy,10):.4f} fac_p90={np.percentile(fy,90):.4f} "
              f"posmo_medret={hy[-1][3]}/11 mdd_med_pct={my*100:.2f} bench_fac={by:.4f} fac_over_bench={np.median(fy)/by:.4f}")
    hf = np.array([h[1] for h in hy]); hm = np.array([h[2] for h in hy]); hp = np.array([h[3] for h in hy], float)
    hb = np.array([h[4] for h in hy])
    # rolling 11-calendar-month windows ending <=2025-12
    rf, rm, rp = [], [], []
    for a in range(0, len(months)-11):
        cols = list(range(a, a+11))
        if months[cols[-1]] > "2025-12": break
        rf.append(float(np.median(np.prod(1+MON[nm][:, cols], axis=1))))
        i0 = 0 if a == 0 else m_end[a-1]+1
        rm.append(float(np.median([x["mdd"] for x in mdd_slice(CURVES[nm], i0, m_end[cols[-1]])])))
        rp.append(int((np.median(MON[nm][:, cols], axis=0) > 0).sum()))
    rf, rm, rp = np.array(rf), np.array(rm), np.array(rp, float)
    rank = lambda arr, v: float((arr <= v).mean())
    print(f"HISTDIST {nm} calJanNov_n=5 fac_med_of_years={np.median(hf):.4f} fac_min={hf.min():.4f} fac_max={hf.max():.4f} "
          f"fac26={fac26:.4f} fac26_rank_le={rank(hf,fac26):.4f} benchJanNov_med={np.median(hb):.4f} bench26={bench26:.4f} "
          f"bench26_rank_le={rank(hb,bench26):.4f} mddJanNov_med_pct={np.median(hm)*100:.2f} mddJanNov_worst_pct={hm.min()*100:.2f} "
          f"mdd26_med_pct={mdd26*100:.2f} posmoJanNov_med={np.median(hp):.0f} posmoJanNov_min={hp.min():.0f} posmo26={pos26} "
          f"roll11_n={len(rf)} roll11_fac_p10={np.percentile(rf,10):.4f} roll11_fac_med={np.median(rf):.4f} roll11_fac_p90={np.percentile(rf,90):.4f} "
          f"roll11_fac_min={rf.min():.4f} fac26_roll_rank_le={rank(rf,fac26):.4f} roll11_neg_share={float((rf<1).mean()):.4f} "
          f"roll11_mdd_med_pct={np.median(rm)*100:.2f} roll11_mdd_p10_pct={np.percentile(rm,10)*100:.2f} mdd26_roll_rank_le={rank(rm,mdd26):.4f} "
          f"roll11_posmo_med={np.median(rp):.0f} roll11_posmo_p10={np.percentile(rp,10):.0f} pos26_roll_rank_le={rank(rp,pos26):.4f}")
    # pooled monthly distribution: hist Jan-Nov months 2021-25 vs 2026
    hc = [j for j, mo in enumerate(months) if int(mo[:4]) <= 2025 and int(mo[5:]) <= 11]
    hmed = np.median(MON[nm][:, hc], axis=0); m26 = np.median(MON[nm][:, c26], axis=0)
    print(f"MONDIST {nm} histJanNov_months={len(hc)} hist_medmo_pct={np.median(hmed)*100:+.2f} hist_pos_share={float((hmed>0).mean()):.4f} "
          f"hist_p10_pct={np.percentile(hmed,10)*100:+.2f} hist_p90_pct={np.percentile(hmed,90)*100:+.2f} hist_worst_pct={hmed.min()*100:+.2f} "
          f"y26_medmo_pct={np.median(m26)*100:+.2f} y26_pos_share={float((m26>0).mean()):.4f} "
          f"y26_p10_pct={np.percentile(m26,10)*100:+.2f} y26_p90_pct={np.percentile(m26,90)*100:+.2f} y26_worst_pct={m26.min()*100:+.2f}")

# trade exits by year (0.5% net), exposure by year, activity 2026
for nm in names:
    for y in list(range(2021, 2027)):
        cnt, win, mean, med = [], [], [], []
        for k in range(30):
            tr = [t for t in TRADES[0.005][nm][k] if int(days[t[1]][:4]) == y]
            cnt.append(len(tr))
            if tr:
                nets = np.array([t[2] for t in tr]); win.append(float((nets > 0).mean()))
                mean.append(float(nets.mean())); med.append(float(np.median(nets)))
        lab = f"{y}" + ("Jan-Nov" if y == 2026 else "")
        print(f"TRADES2091 {nm} {lab} exits_med={np.median(cnt):.0f} exits_p10={np.percentile(cnt,10):.0f} exits_p90={np.percentile(cnt,90):.0f} "
              f"win_share_med={np.median(win) if win else float('nan'):.4f} mean_net_med_pct={np.median(mean)*100 if mean else float('nan'):+.2f} "
              f"median_net_med_pct={np.median(med)*100 if med else float('nan'):+.2f}")
    ent26 = [sum(1 for t in TRADES[0.005][nm][k] if days[t[0]].startswith("2026")) for k in range(30)]
    print(f"TRADES2091 {nm} entries2026_med={np.median(ent26):.0f} total_exits_med={np.median(NTR[0.005][nm]):.0f}")
for nm in names:
    parts = []
    for y in range(2021, 2027):
        iy = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        parts.append(f"{y}={float(np.median(EXPO[0.005][nm][:, iy].mean(1))):.4f}")
    print(f"EXPO2091 {nm} mean_exposure_med_by_year " + " ".join(parts))
_c26d = [t for t in range(s0, e0) if days[t].startswith("2026")]
print(f"ACTIVITY2091 y2026 ndays={len(i26)} gate_days62={int(above[i26[0]:i26[-1]].sum())}/{len(i26)-1} "
      f"cand_days62={sum(1 for t in _c26d if cands[t] is not None)} cand_pool62={sum(len(cands[t]) for t in _c26d if cands[t] is not None)} "
      f"w4_band_signals={sum(len(v) for t,v in sig_band.items() if days[t].startswith('2026'))} "
      f"w4_band_days={sum(1 for t in sig_band if days[t].startswith('2026'))} "
      f"panic_days={sum(1 for t in panic_days if days[t].startswith('2026'))} "
      f"panic_days_hist_by_year=" + " ".join(f"{y}={sum(1 for t in panic_days if s0<=t<e0 and int(days[t][:4])==y)}" for y in range(2021,2026)))

checks = []
checks.append(("anchor_2086", bool(ok)))
checks.append(("combo_med_3.0055", bool(abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5)))
_f26 = {nm: float(np.median(seg_factor(CURVES[nm], "2026-01-01", "2026-11-30"))) for nm in ALL}
checks.append(("y2026_factors_match_2086", bool(
    abs(_f26["62"]-0.9520) < 5e-5 and abs(_f26["W4"]-0.9424) < 5e-5 and
    abs(_f26["PANIC"]-0.8594) < 5e-5 and abs(_f26["COMBO"]-0.9274) < 5e-5 and abs(bench26-0.8438) < 5e-5)))
_mp = max(float(np.abs(np.prod(1+MON[nm][:, c26], axis=1)/seg_factor(CURVES[nm], "2026-01-01", "2026-11-30")-1).max()) for nm in ALL)
checks.append(("y2026_monthly_product_eq_factor", bool(_mp < 1e-9)))
_tc = all(len(TRADES[0.005][nm][k]) == NTR[0.005][nm][k] for nm in names for k in range(30))
checks.append(("trade_records_eq_ntr", bool(_tc)))
checks.append(("months_71_y2026_11", bool(len(months) == 71 and len(c26) == 11)))
print(f"IDENTITY2091 y2026_monthly_product_max_rel_err={_mp:.3e} y2026_factors=" +
      " ".join(f"{nm}={_f26[nm]:.4f}" for nm in ALL) + f" BENCH={bench26:.4f}")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
