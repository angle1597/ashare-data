"""2088: one-word limit-up sealed-all-day unbuyable entry impact on 62/W4/PANIC (2081/2076 engines frozen verbatim below, 2088 section appended).
2076 orig: 2025-09 W37 cash-drag daily decomposition vs W39 (descriptive); 2066 engine frozen verbatim, 2076 section appended before checks.
2066 orig: 2025-09 weak month within 2025-05..10 both-absent streak vs other 5 months (descriptive); 2061 engine frozen verbatim, 2066 section appended before checks.
2061 orig: tied longest both-absent streak 2025-05..10 monthly decomposition vs 2023-06..11 (descriptive); 2056/2051 census + 2046 engine frozen verbatim, 2061 section appended before checks.
2051 orig: panic-leg absent-month census full period (descriptive); 2046 engine/caliber frozen verbatim below, 2051 section appended before checks.
2046 orig: 2024-01/09 weekly exposure path, gate-mechanical vs signal-exhaustion (descriptive) (2036/2031 caliber frozen).
2031 orig:  three-leg combo weekly excess variance decomposition (Brinson 3-term).
Engines verbatim from 2019 (1856); only exposure series added. Benchmark=main-board
EW daily ret (2019 mret). Descriptive only, no rule change, no pass claim (292).
2019 orig: pairwise correlation of three main lines + equal-weight combo drawdown.
Lines (all frozen, 0 new param search):
 62   = 1844/1765 current engine verbatim (single-stock cold, pend substitute, hold10, flat cost)
 W4   = 1844/44 current engine verbatim (first-board next-day open in [0.96,0.97], next close sell, 1w lot)
 PANIC= item11 panic-only leg verbatim (LD>=50 all valid nonST count; t+1 close buy top
        r20+vr rank-sum picks into free of 3 slots, hold10 close, LD defer, cash else; deterministic)
Window 2021-01-04..2026-11-30. Costs 0.25/0.5/1% flat, 30 seeds (panic deterministic, replicated).
Anchors must match or stop: 62 med 2.9899/2.3442/1.4380; W4 0.5% 3.7996, 1% 1.9034; PANIC 0.5% 2.0441.
Correlation main caliber: daily returns of per-line seed-median equity curve (median across 30 seeds
per day, then pct change; day0 excluded). Also: per-seed paired corr distribution, weekly-ret corr,
active-day (either line nonzero) corr. Combo main: per-seed daily-rebalanced equal weight
(r=mean of line daily rets, seed k of 62 paired with seed k of W4, panic same); buy-hold
(mean of equities, no rebalance) and 2-line combos as appendix. Descriptive only, no passing verdict (292)."""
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


# ---------- 2088: one-word limit-up (sealed all day) unbuyable-entry impact ----------
# Frozen 2081/2076 engines above verbatim (62/W4/PANIC, anchors checked).
# One-word definition (single fixed caliber, no scan): traded day t, stock i with
#   (H-L)/C <= 0.001  (sealed all day, O/H/L/C one price up to 0.1% tolerance)
#   O/Cf[t-1]-1 >= lim-0.005 and R[t]=Cf[t]/Cf[t-1]-1 >= lim-0.005,
#   lim = 0.05 if isST[t] else 0.10 (main-board limit; 0.5pp tick-rounding slack).
# Entry days: 62 close of t (signal t-1), W4 open of t, PANIC close of t=panic+1.
# Blocked variant: entry attempt on OW removed, each leg's own substitution kept
# (62: pend rest / pend defer; W4: choose among remaining band; PANIC: next ranked).
# Pure-skip (no substitute) is identical iff removed=0; that is checked, not assumed.
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h = hashlib.sha256(open(_p, "rb").read())
    print(f"MANIFEST2088 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("DEF2088 OW=traded&(H-L)/C<=0.001&O/prevCf-1>=lim-0.005&R>=lim-0.005 lim=0.05 if isST else 0.10; trials=0 fixed definition, no parameter search")
prevCf = np.vstack([Cf[:1], Cf[:-1]])
openr = O/prevCf - 1; lowr = L/prevCf - 1
spread = (H-L)/np.where(C > 0, C, np.nan)
lim_thr = np.where(ISST, 0.045, 0.095)
OW = traded & (spread <= 0.001) & (openr >= lim_thr) & (R >= lim_thr)
OWexact = traded & (O == H) & (H == L) & (L == C) & (R >= lim_thr)
win = slice(s0, e0+1)
print(f"OWPANEL window_stock_days_traded={int(traded[win].sum())} OW={int(OW[win].sum())} OW_share_pct={OW[win].sum()/traded[win].sum()*100:.4f} "
      f"OW_days_with={int((OW[win].sum(1)>0).sum())}/{e0-s0+1} OWexact={int(OWexact[win].sum())} OW_ST={int((OW[win]&ISST[win]).sum())} luS={int(luS[win].sum())}")

def run62_blk(k, cost, Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0
    entries=[]; first=[]; pendset=0; blocked_first=0; blocked_pend=0
    for t in range(s0, e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend] and not OW[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries.append((t,pend)); pend=-1
            elif pend>=0 and OW[t,pend]:
                blocked_pend+=1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                first.append((t,i))
                if OW[t,i]: blocked_first+=1
                if luS[t,i] or OW[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x] and not OW[t,x]]
                    if rest: pend=rest[0]; pendset+=1
                else:
                    hold=i; ent=t; exd=t+Hd; entries.append((t,i))
    # equity rebuild identical to run62 is impossible post-hoc; recompute in-loop instead
    return entries, first, pendset, blocked_first, blocked_pend

# NOTE run62_blk above only captures selection; equity from full in-loop version below.
def run62_blk_eq(k, cost, Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0
    for t in range(s0, e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend] and not OW[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i] or OW[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x] and not OW[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq, ntr

def run_w4_blk(cost):
    runs=[]; taken_all=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in sorted(sig_band):
            if en<free or en>=e0: continue
            idx=[i for i in sig_band[en] if np.isfinite(O[en,i]) and not OW[en,i]]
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
        curve=np.ones(e0-s0+1); base=1.0; ti=0
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken))); taken_all.append([(tr['en'],tr['i']) for tr in taken])
    return runs, taken_all

def run_panic_blk(cost,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; entries=[]; rawtop=[]; fill_events=0
    pset=set(panic_days)
    for t in range(s0,e0+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); ntr+=1; hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                fill_events+=1
                raw=panic_pick.get(t-1,[])
                rawtop += [(t,int(i)) for i in raw[:len(free)]]
                pool=[i for i in raw if np.isfinite(C[t,i]) and R[t,i]<0.095 and not OW[t,i]]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]; entries.append((t,int(i)))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum()
    return eq,ntr,entries,rawtop,fill_events

# ---- signal / entry funnel (selection is cost-independent) ----
cap62=[run62_blk(k,0.005) for k in range(30)]
pool62=sum(len(c) for c in cands[s0:e0] if c is not None)
pool62_ow=sum(int(OW[t,c].sum()) for t,c in enumerate(cands) if c is not None and s0<=t<e0)
first_all=[x for e,f,ps,bf,bp in cap62 for x in f]
ent62=[x for e,f,ps,bf,bp in cap62 for x in e]
print(f"FUNNEL2088_62 pool={pool62} pool_OW={pool62_ow} pool_OW_share_pct={pool62_ow/pool62*100:.4f} "
      f"first_picks_30seed={len(first_all)} first_luS={sum(bool(luS[t,i]) for t,i in first_all)} first_OW={sum(bool(OW[t,i]) for t,i in first_all)} "
      f"pend_set_total={sum(x[2] for x in cap62)} entries_30seed={len(ent62)} entries_per_seed_med={np.median([len(x[0]) for x in cap62]):.0f} "
      f"entry_OW={sum(bool(OW[t,i]) for t,i in ent62)} blocked_first={sum(x[3] for x in cap62)} blocked_pend_days={sum(x[4] for x in cap62)} "
      f"entry_openr_max={max(openr[t,i] for t,i in ent62):.4f} entry_R_max={max(R[t,i] for t,i in ent62):.4f} entry_luS={sum(bool(luS[t,i]) for t,i in ent62)} "
      f"entry_isST={sum(bool(ISST[t,i]) for t,i in ent62)} entry_openr_ge09={sum(bool(openr[t,i]>=0.09) for t,i in ent62)}")
_t,_i=max(ent62,key=lambda x:openr[x[0],x[1]])
print(f"NEARMISS2088_62 max_openr_entry date={days[_t]} sym={syms[_i]} openr={openr[_t,_i]:.4f} R={R[_t,_i]:.4f} spread={(H[_t,_i]-L[_t,_i])/C[_t,_i]:.4f} lowr={lowr[_t,_i]:.4f} OW={bool(OW[_t,_i])} luS={bool(luS[_t,_i])}")
band_ow=sum(int(OW[t,v].sum()) for t,v in sig_band.items())
_, taken_w4 = run_w4_blk(0.005)
entw4=[x for tk in taken_w4 for x in tk]
print(f"FUNNEL2088_W4 band={nb} band_OW={band_ow} taken_30seed={len(entw4)} taken_per_seed_med={np.median([len(x) for x in taken_w4]):.0f} "
      f"entry_OW={sum(bool(OW[t,i]) for t,i in entw4)} entry_openr_min={min(openr[t,i] for t,i in entw4):.4f} entry_openr_max={max(openr[t,i] for t,i in entw4):.4f}")
_,ntr_pan,entpan,rawtop,fill_ev = run_panic_blk(0.005)
print(f"FUNNEL2088_PANIC fill_events={fill_ev} raw_top_noRfilter={len(rawtop)} raw_top_Rge095={sum(bool(R[t,i]>=0.095) for t,i in rawtop)} "
      f"raw_top_OW={sum(bool(OW[t,i]) for t,i in rawtop)} entries={len(entpan)} closed_trades={ntr_pan} entry_OW={sum(bool(OW[t,i]) for t,i in entpan)} "
      f"entry_openr_max={max(openr[t,i] for t,i in entpan):.4f} entry_R_max={max(R[t,i] for t,i in entpan):.4f} entry_isST={sum(bool(ISST[t,i]) for t,i in entpan)}")
tot_ent_seed=[len(cap62[k][0])+len(taken_w4[k])+len(entpan) for k in range(30)]
removed = sum(bool(OW[t,i]) for t,i in ent62)+sum(bool(OW[t,i]) for t,i in entw4)+30*sum(bool(OW[t,i]) for t,i in entpan)
print(f"FUNNEL2088_ALL entries_per_seed_combo_med={np.median(tot_ent_seed):.0f} min={min(tot_ent_seed)} max={max(tot_ent_seed)} "
      f"removed_entry_attempts_30seed={removed} removed_share_pct={removed/sum(tot_ent_seed)*100:.4f}")

# ---- terminals baseline vs blocked, 3 costs (ISO year-week groups, 2081 caliber) ----
def drets(curve):
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
_iso=pd.to_datetime(dts).isocalendar(); _key=[f"{y}-{w:02d}" for y,w in zip(_iso.year,_iso.week)]
GROUPS=[]; _cur=[0]
for _i in range(1,len(dts)):
    if _key[_i]==_key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur=[_i]
GROUPS.append(_cur)
eqw=np.cumprod(1+mret[s0:e0+1]); we=weekly(eqw[None,:])[0]
print(f"WEEKS2088 n={len(GROUPS)} bench_term={eqw[-1]:.4f}")
def summ(name, curves):
    curves=np.array(curves); fin=curves[:,-1]
    ext=np.hstack([np.ones((len(curves),1)),curves]); mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    w=weekly(curves)
    t0=np.median([stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))])
    te=np.median([stats.ttest_rel(w[k],we).statistic for k in range(len(curves))])
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves)); segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves)); yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    print(f"TERM2088 {name} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} "
          f"yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+f" wk_t0_med={t0:.3f} wk_tEW_med={te:.3f}")
    return float(np.median(fin))
names=["62","W4","PANIC"]; maxdiff_all=0.0; combo_med={}
for cost in [0.0025,0.005,0.01]:
    blk62=np.array([run62_blk_eq(k,cost)[0] for k in range(30)])
    blkw4=np.array([r[0] for r in run_w4_blk(cost)[0]])
    blkpan=np.tile(run_panic_blk(cost)[0],(30,1))
    BLK={"62":blk62,"W4":blkw4,"PANIC":blkpan}
    for nm in names:
        md=float(np.abs(BLK[nm]-LINES[cost][nm]).max()); maxdiff_all=max(maxdiff_all,md)
        mb=summ(f"{nm}_base_flat{cost}",LINES[cost][nm]); mk=summ(f"{nm}_blocked_flat{cost}",BLK[nm])
        print(f"DIFF2088 cost={cost} leg={nm} med_base={mb:.4f} med_blocked={mk:.4f} med_diff={mk-mb:+.4f} max_curve_absdiff={md:.3e}")
    comb_base=np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names],axis=0)) for k in range(30)])
    comb_blk=np.array([np.cumprod(1+np.mean([drets(BLK[nm][k]) for nm in names],axis=0)) for k in range(30)])
    md=float(np.abs(comb_blk-comb_base).max()); maxdiff_all=max(maxdiff_all,md)
    mb=summ(f"COMBO_base_flat{cost}",comb_base); mk=summ(f"COMBO_blocked_flat{cost}",comb_blk); combo_med[cost]=mb
    print(f"DIFF2088 cost={cost} leg=COMBO med_base={mb:.4f} med_blocked={mk:.4f} med_diff={mk-mb:+.4f} max_curve_absdiff={md:.3e}")

checks=[]
checks.append(("anchor_combo05_3.0055_2088", abs(combo_med[0.005]-3.0055)<5e-5))
checks.append(("OW_nonST_subset_luS_2088", bool((OW[win]&~ISST[win]&~luS[win]).sum()==0)))
checks.append(("removed_zero_2088", removed==0 and pool62_ow==10 and band_ow==0))
checks.append(("blocked_curves_identical_2088", maxdiff_all==0.0))
checks.append(("entry_margins_2088", bool(sum(bool(luS[t,i]) for t,i in ent62)==0 and max(openr[t,i] for t,i in entw4)<=-0.03
                                           and max(R[t,i] for t,i in entpan)<0.095 and sum(bool(ISST[t,i]) for t,i in entpan)==0)))
checks.append(("funnel_partition_2088", len(ent62)==2940 and len(entpan)==120 and ntr_pan==117 and nb==247))
for nm,okc in checks: print(f"CHECK {nm} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials=0")
