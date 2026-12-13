"""2092: bear / high-vol segment check of frozen three legs (62/W4/PANIC)+combo.
Engines/costs/seeds/window verbatim from 2086 run.py (itself 2081/2076/1844/
item11 caliber); only segment accounting below is new. Descriptive, trials=0,
no rule/threshold scan, no split-half, no pass claim (292). Segments defined
from benchmark (main-board EW) only: calendar 2022, bench-negative years,
bench peak-to-trough drawdown episodes >=10%, bench 20d-vol top-quintile days,
bench down / worst-decile days. Worst continuous 20 trading days per line
(per-seed rolling eq[t]/eq[t-20]-1, window dts[t-19]..dts[t]) overall and in
2022, plus legs in bench-worst-20d window. 2018: 2086 panel starts 2020-09-28
and bs_aligned_v2 (isST/amt/RAW) same span, so same-caliber 2018 unverified.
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
           os.path.expanduser("~/workspace/2092_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2092 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

# ISO year+week chronological groups (2031 caliber) for combo curve_stats
_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
print(f"GROUPING2092 ISO-year-week chronological ngroups={len(GROUPS)}")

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

# ---------- 2092: bear / high-vol segments + worst 20d ----------
ALL = ["62", "W4", "PANIC", "COMBO"]
EXPO_ALL = {nm: EXPO[0.005][nm] for nm in names}
EXPO_ALL["COMBO"] = np.mean([EXPO[0.005][nm] for nm in names], axis=0)
br = mret[s0:e0+1]  # bench daily ret, eqw=cumprod(1+br)
print(f"COVER2092 panel={days[0]}..{days[-1]} window={dts[0]}..{dts[-1]} ndays={len(dts)} "
      f"has_2018={any(x.startswith('2018') for x in days)} bs_days={len(bs['days'])} bs_first={str(bs['days'][0])[:10]}")
for y in range(2021, 2027):
    idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
    fac_b = float(eqw[idx[-1]]/(eqw[idx[0]-1] if idx[0] > 0 else 1.0))
    print(f"YEARVOL2092 {y} ndays={len(idx)} bench_fac={fac_b:.4f} bench_annvol_pct={br[idx].std(ddof=1)*np.sqrt(252)*100:.2f} "
          f"bench_worstday_pct={br[idx].min()*100:.2f} worstday={dts[idx[int(np.argmin(br[idx]))]]} "
          f"down_share={float((br[idx]<0).mean()):.4f} panic_days={sum(1 for t in panic_days if s0<=t<e0 and int(days[t][:4])==y)}")

def seg_stats(lab, a, b):
    """a..b inclusive indices into dts; factor vs close before a (base 1 if a=0)."""
    base_b = eqw[a-1] if a > 0 else 1.0
    out = [f"SEG2092 {lab} {dts[a]}..{dts[b]} ndays={b-a+1} bench_fac={eqw[b]/base_b:.4f} "
           f"bench_pct={(eqw[b]/base_b-1)*100:+.2f} bench_annvol_pct={br[a:b+1].std(ddof=1)*np.sqrt(252)*100:.2f} "
           f"panic_days={sum(1 for t in panic_days if s0+a<=t<=s0+b)} "
           f"w4_band={sum(len(v) for t,v in sig_band.items() if s0+a<=t<=s0+b)} "
           f"cand62_days={sum(1 for t in range(s0+a,s0+b+1) if t<e0 and cands[t] is not None)}"]
    for nm in ALL:
        cur = CURVES[nm]
        base = cur[:, a-1] if a > 0 else np.ones(len(cur))
        fac = cur[:, b]/base
        seg = np.hstack([np.ones((len(cur),1)), cur[:, a:b+1]/base[:,None]])
        mdd = (seg/np.maximum.accumulate(seg,1)-1).min(1)
        out.append(f"{nm}_fac_med={np.median(fac):.4f} {nm}_pct_med={(np.median(fac)-1)*100:+.2f} "
                   f"{nm}_fac_p10={np.percentile(fac,10):.4f} {nm}_fac_p90={np.percentile(fac,90):.4f} "
                   f"{nm}_mdd_med_pct={np.median(mdd)*100:.2f} {nm}_expo_med={np.median(EXPO_ALL[nm][:,a:b+1].mean(1)):.4f}")
    print(" ".join(out))

def year_idx(y):
    idx=[i for i,x in enumerate(dts) if int(x[:4])==y]; return idx[0], idx[-1]
for y in [2022, 2021, 2023, 2024, 2025, 2026]:
    a,b = year_idx(y); seg_stats(f"YEAR{y}"+("Jan-Nov" if y==2026 else ""), a, b)

# bench drawdown episodes >=10%: peak -> trough -> first recovery to peak
ext = np.concatenate([[1.0], eqw])  # ext[i+1] at dts[i]
lab_i = lambda i: "base(pre-"+dts[0]+")" if i==0 else dts[i-1]
episodes=[]; peak=0; trough=0
for i in range(1, len(ext)):
    if ext[i] >= ext[peak]:
        if ext[trough]/ext[peak]-1 <= -0.10: episodes.append((peak,trough,i))
        peak=i; trough=i
    elif ext[i] < ext[trough]: trough=i
if ext[trough]/ext[peak]-1 <= -0.10: episodes.append((peak,trough,None))
print(f"DDEP2092 n_episodes_ge10pct={len(episodes)}")
for k,(pk,tr,rec) in enumerate(episodes,1):
    print(f"DDEP2092 ep{k} peak={lab_i(pk)} peak_val={ext[pk]:.4f} trough={lab_i(tr)} trough_val={ext[tr]:.4f} "
          f"depth_pct={(ext[tr]/ext[pk]-1)*100:.2f} recovery={lab_i(rec) if rec is not None else 'unrecovered'}")
    # segment = day after peak .. trough (if peak is base, from first day)
    seg_stats(f"DDEP{k}_peak2trough", max(pk,0) if pk==0 else pk, tr-1) if tr-1>=max(pk,0) else None

# worst continuous 20 trading days: rolling eq[t]/eq[t-20]-1, window dts[t-19]..dts[t]
def roll20(curves):
    extc = np.hstack([np.ones((len(curves),1)), curves])
    return extc[:,20:]/extc[:,:-20]-1  # col j -> t=j+19 in dts, base extc[j]
def worst20(lab, curves, t_lo=19, t_hi=None):
    t_hi = len(dts)-1 if t_hi is None else t_hi
    r = roll20(curves)[:, t_lo-19:t_hi-19+1]
    wi = np.argmin(r, axis=1); wv = r[np.arange(len(curves)), wi]
    rep = int(np.argsort(wv)[len(wv)//2]); t = t_lo+int(wi[rep])
    base_b = eqw[t-20] if t-20 >= 0 else 1.0
    print(f"WORST20_2092 {lab} worst_med_pct={np.median(wv)*100:.2f} worst_p10_pct={np.percentile(wv,10)*100:.2f} "
          f"worst_seed_pct={wv.min()*100:.2f} rep_seed={rep} rep_window={dts[t-19]}..{dts[t]} rep_pct={wv[rep]*100:.2f} "
          f"bench_same_pct={(eqw[t]/base_b-1)*100:+.2f} win_start_range={dts[t_lo+int(wi.min())-19]}..{dts[t_lo+int(wi.max())-19]}")
    return t, wv
rep_t={}
for nm in ALL:
    rep_t[nm], _ = worst20(nm+"_ALL", CURVES[nm])
a22,b22 = year_idx(2022)
for nm in ALL:
    worst20(nm+"_IN2022", CURVES[nm], t_lo=a22+19, t_hi=b22)  # window fully inside 2022
bt, bw = worst20("BENCH_ALL", eqw[None,:])
print(f"WORST20_2092 bench_window={dts[bt-19]}..{dts[bt]} bench_pct={bw[0]*100:.2f}")
for nm in ALL:
    cur=CURVES[nm]; base=cur[:,bt-20] if bt-20>=0 else np.ones(len(cur)); fac=cur[:,bt]/base
    print(f"INBENCHWORST20_2092 {nm} fac_med={np.median(fac):.4f} pct_med={(np.median(fac)-1)*100:+.2f} "
          f"fac_p10={np.percentile(fac,10):.4f} fac_p90={np.percentile(fac,90):.4f} expo_med={np.median(EXPO_ALL[nm][:,bt-19:bt+1].mean(1)):.4f}")
ct = rep_t["COMBO"]
for nm in ALL:
    cur=CURVES[nm]; base=cur[:,ct-20] if ct-20>=0 else np.ones(len(cur)); fac=cur[:,ct]/base
    print(f"INCOMBOWORST20_2092 {nm} window={dts[ct-19]}..{dts[ct]} fac_med={np.median(fac):.4f} pct_med={(np.median(fac)-1)*100:+.2f} "
          f"fac_p10={np.percentile(fac,10):.4f} fac_p90={np.percentile(fac,90):.4f}")

# high-vol / down-day subsets (non-contiguous day subsets, compounded daily rets)
vol20 = pd.Series(br).rolling(20).std().values
thr = np.nanpercentile(vol20, 80)
subsets = [("HVOL_topquintile_vol20", np.where(vol20>=thr)[0]),
           ("BENCH_DOWN_days", np.where(br<0)[0]),
           ("BENCH_WORSTDECILE_days", np.where(br<=np.percentile(br,10))[0])]
print(f"HVOL2092 vol20_p80_daily_pct={thr*100:.3f} vol20_med_daily_pct={np.nanmedian(vol20)*100:.3f} "
      f"worstdecile_thr_pct={np.percentile(br,10)*100:.2f}")
for lab, idx in subsets:
    parts=[f"SUBSET2092 {lab} ndays={len(idx)} span={dts[idx[0]]}..{dts[idx[-1]]} "
           f"bench_comp_pct={(np.prod(1+br[idx])-1)*100:+.2f} bench_meanday_pct={br[idx].mean()*100:+.3f}"]
    for nm in ALL:
        dr = np.array([drets(CURVES[nm][k]) for k in range(30)])
        comp = np.prod(1+dr[:,idx],axis=1)-1
        parts.append(f"{nm}_comp_med_pct={np.median(comp)*100:+.2f} {nm}_comp_p10_pct={np.percentile(comp,10)*100:+.2f} "
                     f"{nm}_comp_p90_pct={np.percentile(comp,90)*100:+.2f} {nm}_meanday_med_pct={np.median(dr[:,idx].mean(1))*100:+.3f} "
                     f"{nm}_expo_med={np.median(EXPO_ALL[nm][:,idx].mean(1)):.4f}")
    print(" ".join(parts))

checks=[("anchor_2086",bool(ok)),
        ("combo_med_3.0055",bool(abs(np.median(COMBO[0.005][:,-1])-3.0055)<5e-5)),
        ("no_2018_in_panel",bool(not any(x.startswith('2018') for x in days))),
        ("bench_2022_fac_0.9444",bool(abs(eqw[b22]/eqw[a22-1]-0.9444)<5e-4))]
for nm_,okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials=0")
