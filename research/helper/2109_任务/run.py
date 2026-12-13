"""2109: same-turnover random-stock control expanded to 20000 replicates/leg (2089 was 1000) for frozen
three-leg main line (62/W4/PANIC) + EW combo. Engines verbatim from 2086
run.py (2019/1856 caliber; anchors must match or stop); only schedule
recording + random redraw accounting below is new. Each replicate preserves
entry day / trade count / realized exit day / slot rule and redraws only
stock identity from the entry-day eligible main-board pool (fixed seeds 208901/208902/208903, so first 1000 replicates reproduce 2089
exactly; expansion is continuation of same RNG streams, not independent).
Headline flat 0.5% cost, appendix 0.25/1% on same draws. Empirical p=(k+1)/(n+1),
k=#(random terminal>=main 30-seed median). Multiple-testing: Bonferroni m=482
(implied by 2097 requirement n>=9639=482/0.05-1; exact 2097 text not in local
workspace, marked unverified in report), corrected p=min(1,482*p); also m=4
(four lines here) shown. Descriptive control only, trials_param=0, no rule
change, no threshold scan, no split-half, no pass claim (292).
"""
from numpy.lib.stride_tricks import sliding_window_view as sw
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
# ---------- 2109: same-turnover random-stock control, 20000 replicates per leg (2089 design) ----------
# Frozen engines above verbatim from 2086 (anchors checked, STOP on mismatch).
# Random control definition (single fixed caliber, no scan, trials_param=0):
#  - Schedule preserved exactly: entry day, trade count, realized exit day
#    (hence holding days), slot/position rule of the original trade.
#    62/W4 replicate b uses original seed b%30 schedule; PANIC schedule is
#    deterministic; random COMBO b = daily-rebalanced EW of random legs b.
#  - Only stock identity is redrawn, uniformly from the leg's entry-day
#    eligible main-board pool (point-in-time isST, see pools below).
#    Independent across trades, except PANIC same-entry-day slots drawn
#    without replacement (original picks are distinct that day).
#  - Prices/cost mirror each leg: 62 close->close on P=cumprod(1+Rc),
#    full capital, flat cost on exit; W4 open->close Cf[ex]/O[en]-1
#    (Cf = forward-filled close; original C[ex] finite by exit_defer, so
#    identical on original stocks), 1w lot fraction recomputed from the
#    drawn stock's open, factor 1+f*(r-cost); PANIC close->close per
#    1/3 slot, flat cost on closed exits, trades still open at window end
#    marked at Cf[e0] with no cost (as original).
#  - Fixed RNG seeds: 62=208901, W4=208902, PANIC=208903 (default_rng).
#  - Percentile of main terminal x in random sample R (n=20000):
#    100*(#(R<x)+0.5*#(R==x))/20000. Empirical p=(#(R>=x)+1)/20001. Headline x = main 30-seed median
#    (PANIC deterministic value); per-seed percentiles also reported.
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2109_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2109 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("DEF2109 random20000_per_leg schedule=entry_day+trade_count+realized_exit_day+slot_rule preserved, stock redrawn uniform from entry-day eligible pool; "
      "62pool=elig_b&~luS W4pool=main&traded&finiteO>0&O<=100&~isST&Cf[t-1]>=3&openr<0.095 PANICpool=main&valid&~isST&Cf>=3&R<0.095&finite(r20,vr); "
      "seeds 62=208901 W4=208902 PANIC=208903; trials_param=0")

# ----- record original schedules (selection logic copied from engines) -----
def rec62(k, cost):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); trades=[]
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost)
            trades.append((ent,t,int(hold),True)); hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+10; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+10
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq, trades

def rec_w4():
    out=[]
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
            taken.append((en,x,int(i),True)); free2=x+1
        out.append(taken)
    return out

def rec_panic(cost,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); trades=[[] for _ in range(K)]; pset=set(panic_days)
    for t in range(s0,e0+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                # original: t==e0 does NOT force exit unless valid & R>-0.095
                if valid[t,i] and R[t,i]>-0.095:
                    r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                    cap[j]*=(1+r-cost); trades[j].append((ent[j],t,int(i),True)); hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum()
    for j in range(K):
        if hold_i[j]>=0: trades[j].append((ent[j],e0,int(hold_i[j]),False))
    return eq, trades

SCH62=[]; _md62=0.0
for k in range(30):
    _eq,_tr=rec62(k,0.005); SCH62.append(_tr)
    _md62=max(_md62,float(np.abs(_eq-LINES[0.005]["62"][k]).max()))
SCHW4=rec_w4()
_eqp,SCHPAN=rec_panic(0.005)
_mdp=float(np.abs(_eqp-LINES[0.005]["PANIC"][0]).max())
print(f"SCHED2109 62_trades_per_seed={sorted(set(len(x) for x in SCH62))} 62_hold_days_med={np.median([sum(x[1]-x[0] for x in tr) for tr in SCH62]):.0f} "
      f"W4_trades_per_seed={sorted(set(len(x) for x in SCHW4))} W4_hold_days_med={np.median([sum(x[1]-x[0] for x in tr) for tr in SCHW4]):.0f} "
      f"PANIC_trades={sum(len(x) for x in SCHPAN)} PANIC_closed={sum(x[3] for tr in SCHPAN for x in tr)} PANIC_open_at_end={sum(not x[3] for tr in SCHPAN for x in tr)} "
      f"PANIC_hold_days={sum(x[1]-x[0] for tr in SCHPAN for x in tr)} repro_maxdiff62={_md62:.3e} repro_maxdiffPANIC={_mdp:.3e}")

# ----- eligible pools per entry day -----
prevCf=np.vstack([Cf[:1],Cf[:-1]]); openr=O/prevCf-1
def pool62(t): return np.where(elig_b[t] & ~luS[t])[0]
def poolw4(t): return np.where(main & traded[t] & np.isfinite(O[t]) & (O[t]>0) & (O[t]<=100) & ~ISST[t] & (prevCf[t]>=3) & (openr[t]<0.095))[0]
def poolpan(t): return np.where(main & valid[t] & ~ISST[t] & (Cf[t]>=3) & (R[t]<0.095) & np.isfinite(r20[t]) & np.isfinite(vr[t]))[0]
POOLS={}
for nm,schs,pf in [("62",SCH62,pool62),("W4",SCHW4,poolw4),("PANIC",[ [x for tr in SCHPAN for x in tr] ],poolpan)]:
    days_used=sorted(set(x[0] for tr in schs for x in tr))
    POOLS[nm]={t:pf(t) for t in days_used}
    sz=np.array([len(POOLS[nm][t]) for t in days_used])
    print(f"POOL2109 {nm} entry_days={len(days_used)} pool_med={np.median(sz):.0f} pool_min={sz.min()} pool_max={sz.max()}")

# ----- curve builders from (schedule, drawn stocks, cost) -----
L=e0-s0+1
def curve62(sched,draw,cost):
    cur=np.ones(L); cash=1.0; cursor=0
    for (en,ex,i0,closed),i in zip(sched,draw):
        a,b=en-s0,ex-s0
        cur[cursor:a]=cash
        cur[a:b]=cash*P[en:ex,i]/P[en,i]
        cash*=(1+(P[ex,i]/P[en,i]-1)-cost); cur[b]=cash; cursor=b
    cur[cursor:]=cash; return cur
def curvew4(sched,draw,cost):
    cur=np.ones(L); base=1.0; cursor=0
    for (en,ex,i0,closed),i in zip(sched,draw):
        a,b=en-s0,ex-s0; f=lot_fraction(O[en,i]); r=Cf[ex,i]/O[en,i]-1
        cur[cursor:a]=base
        cur[a:b]=base*(1+f*(Cf[en:ex,i]/O[en,i]-1))
        base*=(1+f*(r-cost)); cur[b]=base; cursor=b
    cur[cursor:]=base; return cur
def curvepan(slots,draws,cost):
    total=np.zeros(L)
    for sched,draw in zip(slots,draws):
        cur=np.full(L,1.0/3); cap=1.0/3; cursor=0
        for (en,ex,i0,closed),i in zip(sched,draw):
            a,b=en-s0,ex-s0
            cur[cursor:a]=cap
            if closed:
                cur[a:b]=cap*Cf[en:ex,i]/C[en,i]
                cap*=(1+(Cf[ex,i]/C[en,i]-1)-cost); cur[b]=cap; cursor=b
            else:
                cur[a:b+1]=cap*Cf[en:ex+1,i]/C[en,i]; cursor=b+1
        cur[cursor:]=cap; total+=cur
    return total

# identity: original stocks through builders == original engine curves
_md_w4=0.0
for k in range(30):
    _md_w4=max(_md_w4,float(np.abs(curvew4(SCHW4[k],[x[2] for x in SCHW4[k]],0.005)-LINES[0.005]["W4"][k]).max()))
    _md62=max(_md62,float(np.abs(curve62(SCH62[k],[x[2] for x in SCH62[k]],0.005)-LINES[0.005]["62"][k]).max()))
_mdp=max(_mdp,float(np.abs(curvepan(SCHPAN,[[x[2] for x in tr] for tr in SCHPAN],0.005)-LINES[0.005]["PANIC"][0]).max()))
print(f"IDENTITY2109 builder_vs_engine_maxdiff 62={_md62:.3e} W4={_md_w4:.3e} PANIC={_mdp:.3e}")

# ----- main combo (2086 caliber) + ISO-week groups for weekly t -----
_iso=pd.to_datetime(dts).isocalendar(); _key=[f"{y}-{w:02d}" for y,w in zip(_iso.year,_iso.week)]
GROUPS=[]; _cur=[0]
for _i in range(1,len(dts)):
    if _key[_i]==_key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur=[_i]
GROUPS.append(_cur)
def drets(curve):
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
MAIN={}; 
for cost in [0.0025,0.005,0.01]:
    MAIN[cost]={nm:LINES[cost][nm] for nm in ["62","W4","PANIC"]}
    MAIN[cost]["COMBO"]=np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in ["62","W4","PANIC"]],axis=0)) for k in range(30)])
eqw=np.cumprod(1+mret[s0:e0+1]); we=weekly(eqw[None,:])[0]
print(f"BENCH2109 mainboard_EW_term={eqw[-1]:.4f} ISO_weeks={len(GROUPS)} combo05_med={np.median(MAIN[0.005]['COMBO'][:,-1]):.4f}")

def summ_main(name,curves):
    fin=curves[:,-1]; ext=np.hstack([np.ones((len(curves),1)),curves])
    mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1); w=weekly(curves)
    t0=np.median([stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))])
    te=np.median([stats.ttest_rel(w[k],we).statistic for k in range(len(curves))])
    segs=[]; yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves)); segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves)); yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    print(f"MAIN2109 {name} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} "
          f"yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+f" wk_t0_med={t0:.3f} wk_tEW_med={te:.3f}")
for nm in ["62","W4","PANIC","COMBO"]: summ_main(f"{nm}_flat0.005",MAIN[0.005][nm])

# ----- 20000 random replicates per leg (vectorized curves, chunked) -----
# Draw order/sequence identical to 2089 loop: 62/W4 use rng.integers(0, highs)
# array form (verified equal to scalar loop for same highs order; first-1000
# subset check below against 2089 counts guards this), PANIC keeps the exact
# 2089 scalar loop with same-day without-replacement rejection.
NB=20000
rng62=np.random.default_rng(208901); rngw4=np.random.default_rng(208902); rngpan=np.random.default_rng(208903)

def draw_matrix(schs, pools, rng):
    # returns (NB, ntrades) drawn stock indices; replicate b uses schs[b%30]
    ntr=len(schs[0]); assert all(len(x)==ntr for x in schs)
    highs=np.empty((NB,ntr),dtype=np.int64)
    for b in range(NB):
        highs[b]=[len(pools[en]) for en,ex,i0,closed in schs[b%30]]
    idx=rng.integers(0,highs)  # same stream order as scalar loop over b,j
    drawn=np.empty((NB,ntr),dtype=np.int64)
    for s_ in range(30):
        rows=np.arange(s_,NB,30)
        for j,(en,ex,i0,closed) in enumerate(schs[s_]):
            drawn[rows,j]=pools[en][idx[rows,j]]
    orig=np.array([[x[2] for x in schs[b%30]] for b in range(NB)])
    return drawn, int((drawn==orig).sum()), NB*ntr

draws62,same62,tot62=draw_matrix(SCH62,POOLS["62"],rng62)
drawsW4,sameW4,totW4=draw_matrix(SCHW4,POOLS["W4"],rngw4)
drawsPAN=[]; samePAN=totPAN=0
for b in range(NB):
    flat=[(j,idx,x) for j,tr in enumerate(SCHPAN) for idx,x in enumerate(tr)]
    byday={}
    for j,idx,(en,ex,i0,closed) in flat: byday.setdefault(en,[]).append((j,idx,i0))
    drpan=[[None]*len(tr) for tr in SCHPAN]
    for en in sorted(byday):
        pool=POOLS["PANIC"][en]; chosen=set()
        for j,idx,i0 in byday[en]:
            while True:
                i=int(pool[rngpan.integers(len(pool))])
                if i not in chosen: break
            chosen.add(i); drpan[j][idx]=i; samePAN+=int(i==i0); totPAN+=1
    drawsPAN.append(drpan)
drawsPAN=[ [np.array(tr,dtype=np.int64) for tr in d] for d in drawsPAN ]
print(f"DRAW2109 nrep={NB} draws62={tot62} drawsW4={totW4} drawsPANIC={totPAN} "
      f"same_as_original_share62={same62/tot62:.6f} W4={sameW4/totW4:.6f} PANIC={samePAN/totPAN:.6f} "
      f"distinct62_med={np.median([len(set(draws62[b])) for b in range(0,NB,20)]):.0f} "
      f"distinctW4_med={np.median([len(set(drawsW4[b])) for b in range(0,NB,20)]):.0f} "
      f"distinctPANIC_med={np.median([len(set(i for tr in drawsPAN[b] for i in tr)) for b in range(0,NB,20)]):.0f} "
      f"distinct_note=median_over_every_20th_replicate")

# vectorized curve builders; validated against 2089 scalar builders below
def curves62_vec(rows,cost):
    cur=np.ones((len(rows),L))
    for s_ in range(30):
        loc=np.where(rows%30==s_)[0]
        if len(loc)==0: continue
        sch=SCH62[s_]; dr=draws62[rows[loc]]  # (R,98)
        en=np.array([x[0] for x in sch]); ex=np.array([x[1] for x in sch])
        ret=P[ex[None,:],dr]/P[en[None,:],dr]-1
        fac=1+ret-cost
        before=np.ones_like(fac); before[:,1:]=np.cumprod(fac[:,:-1],axis=1)
        after=before*fac; cursor=0
        sub=np.ones((len(loc),L))
        for j in range(len(sch)):
            a,b=en[j]-s0,ex[j]-s0
            sub[:,cursor:a]=before[:,j:j+1]
            sub[:,a:b]=before[:,j:j+1]*(P[en[j]:ex[j]][:,dr[:,j]].T/P[en[j],dr[:,j]][:,None])
            sub[:,b]=after[:,j]; cursor=b
        sub[:,cursor:]=after[:,-1:]
        cur[loc]=sub
    return cur

def curvesw4_vec(rows,cost):
    cur=np.ones((len(rows),L))
    for s_ in range(30):
        loc=np.where(rows%30==s_)[0]
        if len(loc)==0: continue
        sch=SCHW4[s_]; dr=drawsW4[rows[loc]]
        en=np.array([x[0] for x in sch]); ex=np.array([x[1] for x in sch])
        op=O[en[None,:],dr]
        sh=(10000//(op*100))*100; f=np.where(sh>0,sh*op/10000,0.0)
        r=Cf[ex[None,:],dr]/op-1
        fac=1+f*(r-cost)
        before=np.ones_like(fac); before[:,1:]=np.cumprod(fac[:,:-1],axis=1)
        after=before*fac; cursor=0
        sub=np.ones((len(loc),L))
        for j in range(len(sch)):
            a,b=en[j]-s0,ex[j]-s0
            sub[:,cursor:a]=before[:,j:j+1]
            sub[:,a:b]=before[:,j:j+1]*(1+f[:,j:j+1]*(Cf[en[j]:ex[j]][:,dr[:,j]].T/op[:,j:j+1]-1))
            sub[:,b]=after[:,j]; cursor=b
        sub[:,cursor:]=after[:,-1:]
        cur[loc]=sub
    return cur

def curvespan_vec(rows,cost):
    total=np.zeros((len(rows),L))
    for slot in range(3):
        sch=SCHPAN[slot]
        dr=np.array([drawsPAN[b][slot] for b in rows])  # (R,nslot)
        en=np.array([x[0] for x in sch]); ex=np.array([x[1] for x in sch])
        closed=np.array([x[3] for x in sch])
        ratio=Cf[ex[None,:],dr]/C[en[None,:],dr]
        fac=np.where(closed[None,:],1+(ratio-1)-cost,ratio)
        before=np.full_like(fac,1.0/3); 
        if fac.shape[1]>1: before[:,1:]=(1.0/3)*np.cumprod(fac[:,:-1],axis=1)
        after=before*fac; cursor=0
        sub=np.full((len(rows),L),1.0/3)
        for j in range(len(sch)):
            a,b=en[j]-s0,ex[j]-s0
            sub[:,cursor:a]=before[:,j:j+1]
            if closed[j]:
                sub[:,a:b]=before[:,j:j+1]*(Cf[en[j]:ex[j]][:,dr[:,j]].T/C[en[j],dr[:,j]][:,None])
                sub[:,b]=after[:,j]; cursor=b
            else:
                sub[:,a:b+1]=before[:,j:j+1]*(Cf[en[j]:ex[j]+1][:,dr[:,j]].T/C[en[j],dr[:,j]][:,None])
                cursor=b+1
        sub[:,cursor:]=after[:,-1:]
        total+=sub
    return total

# identity: vectorized vs 2089 scalar builders, first 90 replicates, 0.5%
_rows=np.arange(90); _mdv=0.0
_v62=curves62_vec(_rows,0.005); _vw4=curvesw4_vec(_rows,0.005); _vpan=curvespan_vec(_rows,0.005)
for b in range(90):
    _mdv=max(_mdv,float(np.abs(_v62[b]-curve62(SCH62[b%30],list(draws62[b]),0.005)).max()))
    _mdv=max(_mdv,float(np.abs(_vw4[b]-curvew4(SCHW4[b%30],list(drawsW4[b]),0.005)).max()))
    _mdv=max(_mdv,float(np.abs(_vpan[b]-curvepan(SCHPAN,[list(tr) for tr in drawsPAN[b]],0.005)).max()))
print(f"VECIDENTITY2109 vec_vs_scalar_builder_maxdiff_first90={_mdv:.3e}")

def pctile(rand,x):
    rand=np.asarray(rand); return 100.0*((rand<x).sum()+0.5*(rand==x).sum())/len(rand)

COSTS=[0.0025,0.005,0.01]
RANDTERM={c:{nm:np.empty(NB) for nm in ["62","W4","PANIC","COMBO"]} for c in COSTS}
RANDMDD={c:{nm:np.empty(NB) for nm in ["62","W4","PANIC","COMBO"]} for c in COSTS}
CH=1000
for lo in range(0,NB,CH):
    rows=np.arange(lo,min(lo+CH,NB))
    for cost in COSTS:
        c62=curves62_vec(rows,cost); cw4=curvesw4_vec(rows,cost); cpan=curvespan_vec(rows,cost)
        exts=[np.hstack([np.ones((len(rows),1)),c]) for c in (c62,cw4,cpan)]
        drs=[e[:,1:]/e[:,:-1]-1 for e in exts]
        ccombo=np.cumprod(1+np.mean(drs,axis=0),axis=1)
        for nm,cur in [("62",c62),("W4",cw4),("PANIC",cpan),("COMBO",ccombo)]:
            RANDTERM[cost][nm][rows]=cur[:,-1]
            ext=np.hstack([np.ones((len(rows),1)),cur])
            RANDMDD[cost][nm][rows]=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    print(f"CHUNK2109 done_replicates={rows[-1]+1}/{NB}")

M_BONF=482  # implied by 2097 n>=9639=482/0.05-1; 2097 text not local, unverified
for cost in COSTS:
    for nm in ["62","W4","PANIC","COMBO"]:
        rt=RANDTERM[cost][nm]; main_fin=MAIN[cost][nm][:,-1]; x=float(np.median(main_fin))
        k=int((rt>=x).sum()); p_plus=(k+1)/(NB+1)
        # Clopper-Pearson 95% CI for true P(random>=x)
        lo_ci=0.0 if k==0 else float(stats.beta.ppf(0.025,k,NB-k+1))
        hi_ci=1.0 if k==NB else float(stats.beta.ppf(0.975,k+1,NB-k))
        perseed=np.array([pctile(rt,v) for v in main_fin])
        print(f"RAND2109 cost={cost} leg={nm} n={NB} rand_med={np.median(rt):.4f} rand_p10={np.percentile(rt,10):.4f} "
              f"rand_p25={np.percentile(rt,25):.4f} rand_p75={np.percentile(rt,75):.4f} rand_p90={np.percentile(rt,90):.4f} "
              f"rand_p95={np.percentile(rt,95):.4f} rand_p99={np.percentile(rt,99):.4f} rand_p999={np.percentile(rt,99.9):.4f} "
              f"rand_min={rt.min():.4f} rand_max={rt.max():.4f} "
              f"rand_ge1={float((rt>=1).mean()):.4f} rand_ge2={float((rt>=2).mean()):.4f} rand_mdd_med={np.median(RANDMDD[cost][nm]):.4f} "
              f"main_med={x:.4f} main_med_pctile={pctile(rt,x):.4f} k_ge_main_med={k} rand_ge_main_med={k/NB:.6f} "
              f"p_plus1={p_plus:.6g} p_ci95_lo={lo_ci:.6g} p_ci95_hi={hi_ci:.6g} "
              f"bonf482_p={min(1.0,M_BONF*p_plus):.6g} bonf482_ci95_hi={min(1.0,M_BONF*hi_ci):.6g} "
              f"bonf4_p={min(1.0,4*p_plus):.6g} sidak482_p={1-(1-p_plus)**M_BONF:.6g} "
              f"main_p10_pctile={pctile(rt,float(np.percentile(main_fin,10))):.4f} main_p90_pctile={pctile(rt,float(np.percentile(main_fin,90))):.4f} "
              f"perseed_pctile_med={np.median(perseed):.4f} perseed_pctile_min={perseed.min():.4f} perseed_pctile_max={perseed.max():.4f}")

# first-1000 subset must reproduce 2089 (same seeds/streams): k at 0.5%
_k1000={nm:int((RANDTERM[0.005][nm][:1000]>=float(np.median(MAIN[0.005][nm][:,-1]))).sum()) for nm in ["62","W4","PANIC","COMBO"]}
_med1000={nm:float(np.median(RANDTERM[0.005][nm][:1000])) for nm in ["62","W4","PANIC","COMBO"]}
print(f"SUBSET1000_2109 k_ge_main_med_62={_k1000['62']} W4={_k1000['W4']} PANIC={_k1000['PANIC']} COMBO={_k1000['COMBO']} "
      f"must_2089=74/0/97/0 rand_med_62={_med1000['62']:.4f} W4={_med1000['W4']:.4f} PANIC={_med1000['PANIC']:.4f} COMBO={_med1000['COMBO']:.4f} "
      f"must_2089=0.7947/0.6076/1.3252/0.9731")
print(f"RESOLUTION2109 n={NB} p_plus1_floor={1/(NB+1):.6g} bonf482_floor={M_BONF/(NB+1):.6g} "
      f"k_max_for_bonf482_lt_0.05={int(np.floor(0.05*(NB+1)/M_BONF-1))} "
      f"n_required_2097=9639 implied_m={0.05*(9639+1):.1f} m_used={M_BONF}")

checks=[]
checks.append(("anchor_engine_2109", bool(ok)))
checks.append(("combo05_med_3.0055_2109", bool(abs(np.median(MAIN[0.005]["COMBO"][:,-1])-3.0055)<5e-5)))
checks.append(("builder_identity_2109", bool(max(_md62,_md_w4,_mdp)<1e-12)))
checks.append(("vec_builder_identity_2109", bool(_mdv<1e-12)))
checks.append(("sched_counts_2109", bool(all(len(x)==98 for x in SCH62) and all(len(x)==150 for x in SCHW4)
                                          and sum(len(x) for x in SCHPAN)==120 and sum(x[3] for tr in SCHPAN for x in tr)==117)))
checks.append(("draw_counts_2109", bool(tot62==NB*98 and totW4==NB*150 and totPAN==NB*120
                                         and draws62.shape==(NB,98) and drawsW4.shape==(NB,150) and len(drawsPAN)==NB)))
checks.append(("pools_nonempty_2109", bool(all(len(p)>300 for nm in POOLS for p in POOLS[nm].values()))))
checks.append(("rand_finite_2109", bool(all(np.isfinite(RANDTERM[c][nm]).all() and np.isfinite(RANDMDD[c][nm]).all()
                                             for c in RANDTERM for nm in RANDTERM[c]))))
checks.append(("subset1000_matches_2089", bool(_k1000=={"62":74,"W4":0,"PANIC":97,"COMBO":0}
                                                and abs(_med1000["62"]-0.7947)<5e-5 and abs(_med1000["W4"]-0.6076)<5e-5
                                                and abs(_med1000["PANIC"]-1.3252)<5e-5 and abs(_med1000["COMBO"]-0.9731)<5e-5)))
checks.append(("n_ge_9639_2109", bool(NB>=9639 and NB==20000)))
for nm,okc in checks: print(f"CHECK {nm} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials_param=0 random_replicates_per_leg={NB} "
      f"random_leg_curves={3*NB} random_combo_curves={NB} costs_same_draws=3 bonf_m={M_BONF}")
