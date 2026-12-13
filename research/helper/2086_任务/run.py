"""2086: frozen three-leg main line (62/W4/PANIC) + EW combo, full-history monthly
returns and max-drawdown intervals at flat 0.5% cost, by year; judge whether
2024-25 alone carries the result. Descriptive only, trials=0, no rule change,
no threshold scan, no split-half, no pass claim (292).
Engines verbatim from 2081/2076 run.py lines 23-246 (2019/1856 caliber; 62/W4
1844 current arms, PANIC item11 panic_only verbatim); only the 2086 monthly/
drawdown/segment accounting below is new. Combo = per-seed daily-rebalanced
equal weight of the three legs (seed k of 62 paired with seed k of W4, panic
deterministic replicated), as in 2019/2031. Window 2021-01-04..2026-11-30,
30 seeds, costs 0.25/0.5/1% flat (headline 0.5%). Calendar months (71):
monthly ret per seed = eq[month-end]/eq[prev month-end]-1 (first month base
1.0). Segment contribution = log factor share of log terminal, per seed.
MDD interval per seed on equity with base 1.0 prepended: peak->trough->
first recovery to peak value (or unrecovered at window end).
Anchors must match or stop: 62 med 2.9899/2.3442/1.4380; W4 0.5% 3.7996,
1% 1.9034; PANIC 0.5% 2.0441; combo 0.5% med 3.0055.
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

# ---------- build lines per cost ----------
LINES={}; EXPO={}
for cost in [0.0025,0.005,0.01]:
    c62=[]; n62=[]; x62=[]
    for k in range(30):
        eq,n,xp=run62(k,cost); c62.append(eq); n62.append(n); x62.append(xp)
    w4=run_w4(cost); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]; xw4=np.array([r[2] for r in w4])
    ep,npan,occ,xpan=run_panic(cost)
    LINES[cost]=dict(**{"62":np.array(c62),"W4":cw4,"PANIC":np.tile(ep,(30,1))})
    EXPO[cost]=dict(**{"62":np.array(x62),"W4":xw4,"PANIC":np.tile(xpan,(30,1))})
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

# ---------- 2086: monthly returns / MDD intervals / 2024-25 contribution ----------
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2086_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2086 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

# ISO year+week chronological groups (2031 caliber) for combo curve_stats
_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
print(f"GROUPING2086 ISO-year-week chronological ngroups={len(GROUPS)}")

names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
COMBO = {}
for cost in [0.0025, 0.005, 0.01]:
    COMBO[cost] = np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names], axis=0))
                            for k in range(30)])
    curve_stats(f"COMBO_EW_RB_flat{cost}", COMBO[cost])

CURVES = {nm: LINES[0.005][nm] for nm in names}; CURVES["COMBO"] = COMBO[0.005]
eqw = np.cumprod(1+mret[s0:e0+1])

# delisted / listing census on the panel actually used (main-board syms, window-truncated)
_tw = traded[s0:e0+1]
last_w = np.where(_tw.any(0), s0 + (e0-s0) - np.argmax(_tw[::-1], axis=0), -1)
first_w = np.where(_tw.any(0), s0 + np.argmax(_tw, axis=0), -1)
_nov = days.index("2026-11-02")
print(f"DELIST2086 main_syms={int(main.sum())} traded_in_2026-11={int((last_w>=_nov).sum())} "
      f"ceased_before_2026-11={int(((last_w>=s0)&(last_w<_nov)).sum())} "
      f"never_traded_in_window={int((last_w<0).sum())} first_traded_after_window_start={int((first_w>s0).sum())} "
      f"window={days[s0]}..{days[e0]}")
_by_last_year = {y: int(((last_w>=s0)&(last_w<_nov)&(np.array([int(days[min(max(t,0),T-1)][:4]) for t in last_w])==y)).sum())
                 for y in range(2021, 2027)}
print("DELIST2086 ceased_last_traded_year_counts " + " ".join(f"{y}={v}" for y, v in _by_last_year.items()))

# calendar months
months = sorted(set(x[:7] for x in dts))
m_end = [max(i for i, x in enumerate(dts) if x[:7] == mo) for mo in months]
def monthly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])  # ext[:,i+1]=eq at dts[i]
    bounds = [0] + [i+1 for i in m_end]
    return np.array([[ext[k][bounds[j+1]]/ext[k][bounds[j]]-1 for j in range(len(months))]
                     for k in range(len(curves))])
MON = {nm: monthly(CURVES[nm]) for nm in CURVES}
mon_bench = monthly(eqw[None, :])[0]
print(f"MONTHS2086 n={len(months)} first={months[0]} last={months[-1]} "
      f"ndays_first={m_end[0]+1} ndays_last={m_end[-1]-m_end[-2]}")
for j, mo in enumerate(months):
    print(f"MONTH2086 {mo} " + " ".join(
        f"{nm}_med_pct={np.median(MON[nm][:,j])*100:+.2f} {nm}_p10_pct={np.percentile(MON[nm][:,j],10)*100:+.2f} "
        f"{nm}_p90_pct={np.percentile(MON[nm][:,j],90)*100:+.2f}" for nm in ["62","W4","PANIC","COMBO"])
        + f" BENCH_EW_pct={mon_bench[j]*100:+.2f}")

def seg_factor(curves, d0, d1):
    idx = [i for i, x in enumerate(dts) if d0 <= x <= d1]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
    return curves[:, idx[-1]]/base
SEGS = [("2021-23","2021-01-01","2023-12-31"), ("2024","2024-01-01","2024-12-31"),
        ("2025","2025-01-01","2025-12-31"), ("2024-25","2024-01-01","2025-12-31"),
        ("2026Jan-Nov","2026-01-01","2026-11-30")]
for nm in ["62","W4","PANIC","COMBO"]:
    cur = CURVES[nm]; term = cur[:, -1]; logterm = np.log(term)
    fac = {lab: seg_factor(cur, a, b) for lab, a, b in SEGS}
    ex = term/fac["2024-25"]
    print(f"SEG2086 {nm} term_med={np.median(term):.4f} term_p10={np.percentile(term,10):.4f} term_p90={np.percentile(term,90):.4f} " +
          " ".join(f"{lab}_fac_med={np.median(fac[lab]):.4f} {lab}_logshare_med_pct={np.median(np.log(fac[lab])/logterm)*100:.1f} "
                   f"{lab}_logshare_p10_pct={np.percentile(np.log(fac[lab])/logterm,10)*100:.1f} "
                   f"{lab}_logshare_p90_pct={np.percentile(np.log(fac[lab])/logterm,90)*100:.1f}" for lab,_,_ in SEGS) +
          f" ex2024-25_fac_med={np.median(ex):.4f} ex2024-25_fac_p10={np.percentile(ex,10):.4f} ex2024-25_fac_p90={np.percentile(ex,90):.4f} "
          f"ex2024-25_ge1_share={float((ex>=1).mean()):.4f} ex2024-25_ge2_share={float((ex>=2).mean()):.4f}")
print(f"SEG2086 BENCH_EW term={eqw[-1]:.4f} " + " ".join(
    f"{lab}_fac={float(seg_factor(eqw[None,:],a,b)[0]):.4f} {lab}_logshare_pct={float(np.log(seg_factor(eqw[None,:],a,b)[0])/np.log(eqw[-1])*100):.1f}"
    for lab,a,b in SEGS))

for y in range(2021, 2027):
    cols = [j for j, mo in enumerate(months) if int(mo[:4]) == y]
    lab = f"{y}" + ("Jan-Nov" if y == 2026 else "")
    parts = []
    for nm in ["62","W4","PANIC","COMBO"]:
        ann = np.prod(1+MON[nm][:, cols], axis=1)
        med_m = np.median(MON[nm][:, cols], axis=0)
        pos_seed = (MON[nm][:, cols] > 0).sum(1)
        parts.append(f"{nm}_ann_med_pct={(np.median(ann)-1)*100:+.2f} {nm}_ann_p10_pct={(np.percentile(ann,10)-1)*100:+.2f} "
                     f"{nm}_ann_p90_pct={(np.percentile(ann,90)-1)*100:+.2f} {nm}_posmo_medret={int((med_m>0).sum())}/{len(cols)} "
                     f"{nm}_posmo_seedmed={np.median(pos_seed):.0f} {nm}_bestmo={months[cols[int(np.argmax(med_m))]]}:{med_m.max()*100:+.2f} "
                     f"{nm}_worstmo={months[cols[int(np.argmin(med_m))]]}:{med_m.min()*100:+.2f}")
    print(f"YEAR2086 {lab} nmo={len(cols)} " + " ".join(parts) +
          f" BENCH_EW_ann_pct={(np.prod(1+mon_bench[cols])-1)*100:+.2f} BENCH_posmo={int((mon_bench[cols]>0).sum())}/{len(cols)}")

def mdd_info(curves):
    out = []
    for k in range(len(curves)):
        ext = np.concatenate([[1.0], curves[k]])  # ext[i+1] at dts[i]; ext[0]=base
        dd = ext/np.maximum.accumulate(ext)-1
        tr = int(np.argmin(dd)); pk = int(np.argmax(ext[:tr+1]))
        rec = next((i for i in range(tr+1, len(ext)) if ext[i] >= ext[pk]), None)
        lab = lambda i: "base(pre-2021-01-04)" if i == 0 else dts[i-1]
        out.append(dict(mdd=float(dd[tr]), peak=lab(pk), trough=lab(tr),
                        recovery=(lab(rec) if rec is not None else "unrecovered"),
                        peak_i=pk, trough_i=tr, rec_i=rec,
                        peak_val=float(ext[pk]), trough_val=float(ext[tr])))
    return out
for nm in ["62","W4","PANIC","COMBO"]:
    infos = mdd_info(CURVES[nm]); mdds = np.array([x["mdd"] for x in infos])
    rep = infos[int(np.argsort(mdds)[len(mdds)//2])]; worst = infos[int(np.argmin(mdds))]
    rec_days = [x["rec_i"]-x["trough_i"] for x in infos if x["rec_i"] is not None]
    print(f"MDD2086 {nm} mdd_med_pct={np.median(mdds)*100:.2f} mdd_p10_pct={np.percentile(mdds,10)*100:.2f} "
          f"mdd_worst_pct={mdds.min()*100:.2f} rep_seed_peak={rep['peak']} rep_peak_val={rep['peak_val']:.4f} "
          f"rep_trough={rep['trough']} rep_trough_val={rep['trough_val']:.4f} rep_mdd_pct={rep['mdd']*100:.2f} "
          f"rep_recovery={rep['recovery']} worst_peak={worst['peak']} worst_trough={worst['trough']} "
          f"worst_recovery={worst['recovery']} peak_range={min(x['peak'] for x in infos)}..{max(x['peak'] for x in infos)} "
          f"trough_range={min(x['trough'] for x in infos)}..{max(x['trough'] for x in infos)} "
          f"recovered_share={len(rec_days)/len(infos):.4f} "
          f"recovery_trading_days_med={np.median(rec_days) if rec_days else float('nan'):.0f}")
_bi = mdd_info(eqw[None, :])[0]
print(f"MDD2086 BENCH_EW mdd_pct={_bi['mdd']*100:.2f} peak={_bi['peak']} peak_val={_bi['peak_val']:.4f} "
      f"trough={_bi['trough']} trough_val={_bi['trough_val']:.4f} recovery={_bi['recovery']}")

for nm in ["62","W4","PANIC","COMBO"]:
    med_m = np.median(MON[nm], axis=0)
    print(f"SUMMARY2086 {nm} posmo_medret={int((med_m>0).sum())}/{len(months)} "
          f"posmo_seedmed={np.median((MON[nm]>0).sum(1)):.0f} bestmo={months[int(np.argmax(med_m))]}:{med_m.max()*100:+.2f} "
          f"worstmo={months[int(np.argmin(med_m))]}:{med_m.min()*100:+.2f} "
          f"med_mo_pct={np.median(med_m)*100:+.2f} mo_sd_medret_pct={med_m.std(ddof=1)*100:.2f}")

checks = []
checks.append(("anchor_2019_2086", bool(ok)))
checks.append(("combo_med_3.0055_2086", bool(abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5)))
checks.append(("months_71_2086", bool(len(months) == 71 and months[0] == "2021-01" and months[-1] == "2026-11")))
_mp = max(float(np.abs(np.prod(1+MON[nm], axis=1)/CURVES[nm][:,-1]-1).max()) for nm in CURVES)
checks.append(("monthly_product_eq_terminal_2086", bool(_mp < 1e-9)))
_ls = 0.0
for nm in CURVES:
    _f = [seg_factor(CURVES[nm], a, b) for lab, a, b in SEGS if lab in ("2021-23","2024","2025","2026Jan-Nov")]
    _ls = max(_ls, float(np.abs(sum(np.log(x) for x in _f)-np.log(CURVES[nm][:,-1])).max()))
checks.append(("segment_log_sum_2086", bool(_ls < 1e-9)))
print(f"IDENTITY2086 monthly_product_max_rel_err={_mp:.3e} segment_log_max_abs_err={_ls:.3e}")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
