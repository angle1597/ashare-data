"""2105: portfolio combination of frozen three legs. Mapping note: the TODO
names R1/R2/W4; in this engine (2086_task/run.py, verbatim below) R1 is
represented by the 62 cold-stock leg and R2 by the PANIC (panic_only) leg,
W4 is W4 -- there are no separate R1/R2 engines in 2086, so no other mapping
is claimed. Anchors @0.5%: 62 med 2.3442, W4 3.7996, PANIC 2.0441, triple
EW daily-rebalanced combo 3.0055. New accounting only: daily/weekly return
correlations of pointwise seed-median equity curves (plus per-seed paired
correlations as robustness), pairwise + triple equal-weight daily-rebalanced
combos vs single legs, volatility/drawdown diversification ratios, co-down
and 2026-segment diagnostics. Descriptive, trials=0, no rule/weight search,
no split-half, no pass claim (292).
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


# ---------- 2105: combination / correlation / diversification ----------
import hashlib, itertools
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2086_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2105 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("MAPPING2105 TODO_R1=62_cold_leg TODO_R2=PANIC_panic_only_leg TODO_W4=W4 (2086 engine has no separate R1/R2 engines; mapping stated, not verified beyond engine naming)")

# ISO year+week chronological groups (2086 caliber) -- redefine before any 2105 stats
_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
print(f"GROUPING2105 ISO-year-week chronological ngroups={len(GROUPS)} ndays={len(dts)}")

names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
def drets2(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves]); return ext[:,1:]/ext[:,:-1]-1
def combo_curves(cost, members):
    return np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in members], axis=0))
                     for k in range(30)])
SETS = {"62": ["62"], "W4": ["W4"], "PANIC": ["PANIC"],
        "62+W4": ["62","W4"], "62+PANIC": ["62","PANIC"], "W4+PANIC": ["W4","PANIC"],
        "TRIPLE": names}
CUR = {}   # CUR[cost][set] = 30 x ndays
for cost in [0.0025, 0.005, 0.01]:
    CUR[cost] = {}
    for sname, mem in SETS.items():
        CUR[cost][sname] = LINES[cost][mem[0]] if len(mem) == 1 else combo_curves(cost, mem)
        curve_stats(f"{sname}_flat{cost}", CUR[cost][sname])

C5 = CUR[0.005]
eqw = np.cumprod(1+mret[s0:e0+1])
# delisted census (2086 caliber, for P2 universe column)
_tw = traded[s0:e0+1]
last_w = np.where(_tw.any(0), s0 + (e0-s0) - np.argmax(_tw[::-1], axis=0), -1)
_nov = days.index("2026-11-02")
print(f"DELIST2105 main_syms={int(main.sum())} traded_in_2026-11={int((last_w>=_nov).sum())} "
      f"ceased_before_2026-11={int(((last_w>=s0)&(last_w<_nov)).sum())} never_traded_in_window={int((last_w<0).sum())}")

def mdd_arr(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return (ext/np.maximum.accumulate(ext,1)-1).min(1)
def seg_factor(curves, d0, d1):
    idx = [i for i, x in enumerate(dts) if d0 <= x <= d1]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
    return curves[:, idx[-1]]/base

# --- seed-median curves and their returns (headline correlation caliber) ---
med_curve = {nm: np.median(LINES[0.005][nm], axis=0) for nm in names}
med_dret = {nm: drets(med_curve[nm]) for nm in names}          # len = ndays, ret on dts[i]
med_wret = {nm: weekly(med_curve[nm][None,:])[0] for nm in names}
print("MEDCURVE2105 " + " ".join(
    f"{nm}_medcurve_term={med_curve[nm][-1]:.4f} {nm}_med_of_terms={np.median(LINES[0.005][nm][:,-1]):.4f} "
    f"{nm}_zero_dret_share={float((med_dret[nm]==0).mean()):.4f} {nm}_neg_dret_share={float((med_dret[nm]<0).mean()):.4f} "
    f"{nm}_pos_dret_share={float((med_dret[nm]>0).mean()):.4f}" for nm in names))

def corr_mat(rets, label, mask=None):
    idx = np.arange(len(next(iter(rets.values())))) if mask is None else np.where(mask)[0]
    M = np.corrcoef(np.array([rets[nm][idx] for nm in names]))
    for i, a in enumerate(names):
        print(f"CORR2105 {label} row={a} n={len(idx)} " +
              " ".join(f"{b}={M[i,j]:+.4f}" for j, b in enumerate(names)))
    return M
day_year = np.array([int(x[:4]) for x in dts])
wk_last_year = np.array([int(dts[g[-1]][:4]) for g in GROUPS])
Md = corr_mat(med_dret, "daily_medcurve_full")
Mw = corr_mat(med_wret, "weekly_medcurve_full")
Md_pre = corr_mat(med_dret, "daily_medcurve_2021_2025", day_year <= 2025)
Md_26 = corr_mat(med_dret, "daily_medcurve_2026JanNov", day_year == 2026)
Mw_pre = corr_mat(med_wret, "weekly_medcurve_2021_2025", wk_last_year <= 2025)
Mw_26 = corr_mat(med_wret, "weekly_medcurve_2026JanNov", wk_last_year == 2026)
# Spearman (rank) on median-curve daily/weekly
for lab, rets in [("daily", med_dret), ("weekly", med_wret)]:
    for a, b in itertools.combinations(names, 2):
        print(f"SPEARMAN2105 {lab}_medcurve {a}-{b} rho={stats.spearmanr(rets[a], rets[b]).statistic:+.4f} n={len(rets[a])}")
# conditional: both legs actually moved that day (cash days dilute raw corr)
for a, b in itertools.combinations(names, 2):
    msk = (med_dret[a] != 0) & (med_dret[b] != 0)
    msk26 = msk & (day_year == 2026)
    print(f"CONDCORR2105 daily_medcurve {a}-{b} both_nonzero_n={int(msk.sum())} share={float(msk.mean()):.4f} "
          f"corr_both_nonzero={np.corrcoef(med_dret[a][msk], med_dret[b][msk])[0,1]:+.4f} "
          f"2026_both_nonzero_n={int(msk26.sum())} "
          f"corr2026_both_nonzero={(np.corrcoef(med_dret[a][msk26], med_dret[b][msk26])[0,1] if msk26.sum()>2 else float('nan')):+.4f} "
          f"either_zero_share={float(((med_dret[a]==0)|(med_dret[b]==0)).mean()):.4f}")
# per-seed paired correlations (robustness vs pointwise-median artifact)
seed_dret = {nm: drets2(LINES[0.005][nm]) for nm in names}
seed_wret = {nm: weekly(LINES[0.005][nm]) for nm in names}
for lab, sr in [("daily", seed_dret), ("weekly", seed_wret)]:
    for a, b in itertools.combinations(names, 2):
        cs = np.array([np.corrcoef(sr[a][k], sr[b][k])[0,1] for k in range(30)])
        cs26 = np.array([np.corrcoef(sr[a][k][day_year==2026], sr[b][k][day_year==2026])[0,1]
                         for k in range(30)]) if lab == "daily" else np.array([np.nan]*30)
        print(f"SEEDCORR2105 {lab}_perseed_paired {a}-{b} med={np.median(cs):+.4f} p10={np.percentile(cs,10):+.4f} "
              f"p90={np.percentile(cs,90):+.4f} min={cs.min():+.4f} max={cs.max():+.4f}"
              + (f" daily2026_med={np.median(cs26):+.4f} daily2026_p10={np.percentile(cs26,10):+.4f} daily2026_p90={np.percentile(cs26,90):+.4f}" if lab=="daily" else ""))
# rolling 252d daily corr on median curves
for a, b in itertools.combinations(names, 2):
    rc = pd.Series(med_dret[a]).rolling(252).corr(pd.Series(med_dret[b])).dropna().values
    print(f"ROLLCORR2105 daily252_medcurve {a}-{b} n={len(rc)} med={np.median(rc):+.4f} p10={np.percentile(rc,10):+.4f} "
          f"p90={np.percentile(rc,90):+.4f} min={rc.min():+.4f} max={rc.max():+.4f} last={rc[-1]:+.4f}")

# --- volatility / diversification (per-seed actual paths + median curve) ---
for sname in SETS:
    dr = drets2(C5[sname]); wr = weekly(C5[sname])
    dvol = dr.std(1, ddof=1); wvol = wr.std(1, ddof=1)
    ddown = np.sqrt(np.mean(np.minimum(dr,0)**2, axis=1))
    sharpe_w = wr.mean(1)/wr.std(1, ddof=1)*np.sqrt(52)
    print(f"VOL2105 {sname} daily_vol_med_pct={np.median(dvol)*100:.4f} daily_vol_p10_pct={np.percentile(dvol,10)*100:.4f} "
          f"daily_vol_p90_pct={np.percentile(dvol,90)*100:.4f} ann_vol_from_daily_med_pct={np.median(dvol)*np.sqrt(252)*100:.2f} "
          f"weekly_vol_med_pct={np.median(wvol)*100:.4f} downside_dev_daily_med_pct={np.median(ddown)*100:.4f} "
          f"weekly_sharpe_ann_med={np.median(sharpe_w):.4f} zero_dret_share_med={float(np.median((dr==0).mean(1))):.4f}")
leg_dvol_seed = {nm: seed_dret[nm].std(1, ddof=1) for nm in names}
leg_mdd_seed = {nm: mdd_arr(LINES[0.005][nm]) for nm in names}
for sname, mem in SETS.items():
    if len(mem) < 2: continue
    cvol = drets2(C5[sname]).std(1, ddof=1)
    avg_vol = np.mean([leg_dvol_seed[nm] for nm in mem], axis=0)
    cmdd = mdd_arr(C5[sname]); avg_mdd = np.mean([leg_mdd_seed[nm] for nm in mem], axis=0)
    shallow_mdd = np.max([leg_mdd_seed[nm] for nm in mem], axis=0)  # least negative
    term = C5[sname][:,-1]
    print(f"DIVERS2105 {sname} vol_ratio_combo_over_avgleg_med={np.median(cvol/avg_vol):.4f} "
          f"diversification_ratio_avgleg_over_combo_med={np.median(avg_vol/cvol):.4f} "
          f"mdd_med_pct={np.median(cmdd)*100:.2f} avg_leg_mdd_med_pct={np.median(avg_mdd)*100:.2f} "
          f"mdd_ratio_combo_over_avgleg_med={np.median(cmdd/avg_mdd):.4f} "
          f"combo_mdd_shallower_than_all_legs_share={float((cmdd>shallow_mdd).mean()):.4f} "
          f"term_med={np.median(term):.4f} avg_leg_term_med={np.median(np.mean([LINES[0.005][nm][:,-1] for nm in mem],axis=0)):.4f} "
          f"max_leg_term_med={np.median(np.max([LINES[0.005][nm][:,-1] for nm in mem],axis=0)):.4f} "
          f"combo_term_above_avgleg_share={float((term>np.mean([LINES[0.005][nm][:,-1] for nm in mem],axis=0)).mean()):.4f} "
          f"combo_term_above_bestleg_share={float((term>np.max([LINES[0.005][nm][:,-1] for nm in mem],axis=0)).mean()):.4f}")
# covariance / risk contribution on median-curve daily returns, equal weight
X = np.array([med_dret[nm] for nm in names]); cov = np.cov(X); w = np.ones(3)/3
port_var = float(w @ cov @ w); mrc = cov @ w; rc = w*mrc/port_var
print("COV2105 daily_medcurve_cov_x1e4 " + " ".join(
    f"{a}-{b}={cov[i,j]*1e4:+.4f}" for i, a in enumerate(names) for j, b in enumerate(names)))
print(f"RISKCONTRIB2105 medcurve_EW port_daily_vol_pct={np.sqrt(port_var)*100:.4f} "
      f"avg_leg_daily_vol_pct={np.mean([med_dret[nm].std(ddof=1) for nm in names])*100:.4f} "
      f"vol_ratio={np.sqrt(port_var)/np.mean([med_dret[nm].std(ddof=1) for nm in names]):.4f} " +
      " ".join(f"{nm}_risk_share={rc[i]:.4f} {nm}_daily_vol_pct={med_dret[nm].std(ddof=1)*100:.4f}" for i, nm in enumerate(names)))

# --- co-down / tail co-movement (median curves) ---
neg = {nm: med_dret[nm] < 0 for nm in names}
for lab, msk in [("full", np.ones(len(dts), bool)), ("2026", day_year == 2026),
                 ("2021_2025", day_year <= 2025)]:
    n = int(msk.sum()); cnt = sum(neg[nm][msk].astype(int) for nm in names)
    print(f"CODOWN2105 {lab} n={n} all3_neg_share={float((cnt==3).mean()):.4f} ge2_neg_share={float((cnt>=2).mean()):.4f} "
          f"exactly1_neg_share={float((cnt==1).mean()):.4f} none_neg_share={float((cnt==0).mean()):.4f} " +
          " ".join(f"{nm}_neg_share={float(neg[nm][msk].mean()):.4f}" for nm in names) + " " +
          " ".join(f"P({b}_neg_given_{a}_neg)={float((neg[a][msk]&neg[b][msk]).sum()/max(neg[a][msk].sum(),1)):.4f}"
                   for a, b in itertools.permutations(names, 2)))
# worst days of synthetic EW of median-curve legs (decomposition exact by construction)
syn = np.mean([med_dret[nm] for nm in names], axis=0)
for lab, msk in [("full", np.ones(len(dts), bool)), ("2026", day_year == 2026)]:
    idx = np.where(msk)[0]; worst = idx[np.argsort(syn[idx])[:20]]
    print(f"WORST2105 {lab}_worst20_synEWmed_days syn_mean_pct={syn[worst].mean()*100:+.4f} " +
          " ".join(f"{nm}_mean_pct={med_dret[nm][worst].mean()*100:+.4f} {nm}_neg_of20={int(neg[nm][worst].sum())}" for nm in names) +
          f" dates={','.join(dts[i] for i in worst[:5])}...")
    best = idx[np.argsort(syn[idx])[-20:]]
    print(f"BEST2105 {lab}_best20_synEWmed_days syn_mean_pct={syn[best].mean()*100:+.4f} " +
          " ".join(f"{nm}_mean_pct={med_dret[nm][best].mean()*100:+.4f} {nm}_pos_of20={int((med_dret[nm][best]>0).sum())}" for nm in names))
# benchmark worst decile days
bench_dret = drets(eqw)
thr = np.percentile(bench_dret, 10); bmsk = bench_dret <= thr
print(f"BENCHTAIL2105 bench_worst_decile_thr_pct={thr*100:+.4f} n={int(bmsk.sum())} bench_mean_pct={bench_dret[bmsk].mean()*100:+.4f} " +
      " ".join(f"{nm}_mean_pct={med_dret[nm][bmsk].mean()*100:+.4f} {nm}_neg_share={float(neg[nm][bmsk].mean()):.4f} "
               f"{nm}_corr_bench_daily={np.corrcoef(med_dret[nm], bench_dret)[0,1]:+.4f}" for nm in names) +
      f" synEW_mean_pct={syn[bmsk].mean()*100:+.4f} synEW_corr_bench={np.corrcoef(syn, bench_dret)[0,1]:+.4f}")

# --- exposure overlap (why cash dilutes correlation) ---
for nm in names:
    ex = EXPO[0.005][nm]
    print(f"EXPO2105 {nm} invested_day_share_med={float(np.median((ex>0).mean(1))):.4f} mean_expo_med={float(np.median(ex.mean(1))):.4f}")
for a, b in itertools.combinations(names, 2):
    both = np.median(((EXPO[0.005][a]>0)&(EXPO[0.005][b]>0)).mean(1))
    print(f"EXPO2105 both_invested_share_med {a}&{b}={float(both):.4f}")
print(f"EXPO2105 all3_invested_share_med={float(np.median(((EXPO[0.005]['62']>0)&(EXPO[0.005]['W4']>0)&(EXPO[0.005]['PANIC']>0)).mean(1))):.4f} "
      f"none_invested_share_med={float(np.median(((EXPO[0.005]['62']==0)&(EXPO[0.005]['W4']==0)&(EXPO[0.005]['PANIC']==0)).mean(1))):.4f}")

# --- 2026 segment + year factors for every set ---
for sname in SETS:
    fac26 = seg_factor(C5[sname], "2026-01-01", "2026-11-30")
    facpre = seg_factor(C5[sname], "2021-01-01", "2025-12-31")
    # within-2026 drawdown: equity rebased at 2025 year-end, peak-to-trough inside 2026
    i26 = [i for i, x in enumerate(dts) if x[:4] == "2026"]
    reb = C5[sname][:, i26]/C5[sname][:, i26[0]-1][:, None]
    dd26 = (reb/np.maximum.accumulate(np.hstack([np.ones((30,1)), reb]),1)[:,1:]-1).min(1)
    print(f"SEG2026_2105 {sname} fac2021_2025_med={np.median(facpre):.4f} fac2026JanNov_med={np.median(fac26):.4f} "
          f"fac2026_p10={np.percentile(fac26,10):.4f} fac2026_p90={np.percentile(fac26,90):.4f} "
          f"mdd_within2026_med_pct={np.median(dd26)*100:.2f} mdd_within2026_worst_pct={dd26.min()*100:.2f} "
          f"term_med={np.median(C5[sname][:,-1]):.4f} mdd_full_med_pct={np.median(mdd_arr(C5[sname]))*100:.2f}")
print(f"SEG2026_2105 BENCH_EW fac2021_2025={float(seg_factor(eqw[None,:],'2021-01-01','2025-12-31')[0]):.4f} "
      f"fac2026JanNov={float(seg_factor(eqw[None,:],'2026-01-01','2026-11-30')[0]):.4f} term={eqw[-1]:.4f}")

checks = []
checks.append(("anchor_62_2.3442", bool(abs(np.median(LINES[0.005]["62"][:,-1])-2.3442) < 5e-5)))
checks.append(("anchor_W4_3.7996", bool(abs(np.median(LINES[0.005]["W4"][:,-1])-3.7996) < 5e-5)))
checks.append(("anchor_PANIC_2.0441", bool(abs(LINES[0.005]["PANIC"][0,-1]-2.0441) < 5e-5)))
checks.append(("anchor_TRIPLE_3.0055", bool(abs(np.median(C5["TRIPLE"][:,-1])-3.0055) < 5e-5)))
checks.append(("anchor_engine_ok", bool(ok)))
_id = 0.0
for sname, mem in SETS.items():
    if len(mem) < 2: continue
    _id = max(_id, float(np.abs(drets2(C5[sname]) -
              np.mean([seed_dret[nm] for nm in mem], axis=0)).max()))
checks.append(("combo_daily_ret_eq_mean_legs", bool(_id < 1e-12)))
checks.append(("corr_diag1_symmetric", bool(np.allclose(np.diag(Md),1) and np.allclose(Md,Md.T)
                                             and np.allclose(np.diag(Mw),1) and np.allclose(Mw,Mw.T))))
checks.append(("risk_shares_sum1", bool(abs(rc.sum()-1) < 1e-12)))
checks.append(("weeks_303_days_1431", bool(len(GROUPS) == 303 and len(dts) == 1431)))
print(f"IDENTITY2105 combo_ret_max_abs_err={_id:.3e} risk_share_sum={rc.sum():.12f}")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
