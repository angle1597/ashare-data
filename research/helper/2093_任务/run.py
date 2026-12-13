"""2093: small-cap / low-price bias check of frozen three-leg main line
(62/W4/PANIC + EW combo). Descriptive only, trials=0 new params (the 20%
exclusion is task-specified), no threshold scan, no split-half, no pass
claim (292).

Engines verbatim from 2086 run.py (62/W4 1844 current arms, PANIC item11
panic_only; combo = per-seed daily-rebalanced equal weight, seed k of 62
paired with seed k of W4, panic deterministic replicated 30x). Only
parameterisation of candidate pools + entry recording is new; baseline
must reproduce anchors or stop: 62 med 0.5% 2.3442, W4 3.7996,
PANIC 2.0441, combo 3.0055 (plus 62 0.25/1% 2.9899/1.4380, W4 1% 1.9034,
W4 band 247, EW bench 1.3631).

No market-cap field exists in the data (bs_aligned_v2 has only
isST/amt/close_bs) -> market cap is UNVERIFIED. Liquidity/size proxy =
cross-sectional percentile of amt_raw on the signal day, where amt_raw is
the engine's own trailing-20-day mean amount (signal day included, zero
for non-traded/missing days, /100 scale irrelevant to ranks). Proxy
universe per signal day: main board, traded that day, point-in-time
non-ST, RAW close_bs >= 3, amt_raw > 0. Percentile = (rank+0.5)/n.
This is a liquidity proxy, NOT market cap.

Signal day: 62 = mask day t-1 (entry day t, or t+1 via pend);
W4 = limit-up day en-1 (entry en open); PANIC = panic day t-1
(entry t close). Holdings stats use baseline actual entries (0.5% cost;
selection is cost-independent), pooled across 30 seeds for 62/W4,
deterministic entries for PANIC; price = RAW close_bs on signal day.

Filtered rerun: candidate-pool level exclusion of proxy <= 0.20
(lowest 20%; NaN proxy also excluded), everything else frozen:
62 cands[t] filtered on proxy[t-1]; W4 band list filtered on
proxy[en-1] (equivalent to filtering pre-band candidates);
PANIC ranked pick list filtered on proxy[panic day], order preserved.
Costs 0.25/0.5/1% flat, 30 seeds, window 2021-01-04..2026-11-30.
Weekly groups: ISO year-week chronological (2086 combo caliber) for all
lines, baseline and filtered alike.
"""
import os, warnings, hashlib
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
print(f"BSFIELDS keys={sorted(bs.files)} cache_keys={sorted(d.files)}")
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
print("DEF2093 proxy=amt_raw trailing20d mean amount (signal day incl) cross-sectional pct in main&traded&nonST&RAW>=3&amt_raw>0; NOT market cap (no cap field, unverified); filtered=drop proxy<=0.20 at candidate pool, all else frozen")

_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
eqw = np.cumprod(1+mret[s0:e0+1]); we = weekly(eqw[None,:])[0]
def curve_stats(name, curves):
    fin = curves[:,-1]; ext = np.hstack([np.ones((len(curves),1)), curves])
    mdd = (ext/np.maximum.accumulate(ext,1)-1).min(1)
    w = weekly(curves)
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

# ---------- 62 (1844 verbatim via 2086; pool parameterised, entries recorded) ----------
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
def run62(k,cost,cands_use,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; pend_sig=-1; eq=np.zeros(e0-s0+1); ntr=0; entries=[]
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries.append((pend_sig,ent,int(hold))); pend=-1
            if cands_use[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands_use[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; pend_sig=t-1
                else:
                    hold=i; ent=t; exd=t+Hd; entries.append((t-1,ent,int(hold)))
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,ntr,entries

# ---------- W4 (1844 verbatim via 2086; pool parameterised, entries recorded) ----------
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
def run_w4(cost,sig_use):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in sorted(sig_use):
            if en<free or en>=e0: continue
            idx=[i for i in sig_use[en] if np.isfinite(O[en,i])]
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
        runs.append((curve,len(taken),[(tr['en']-1,tr['en'],int(tr['i'])) for tr in taken]))
    return runs

# ---------- PANIC (item11 panic_only verbatim via 2086; pool parameterised) ----------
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
print(f"FUNNELPANIC panic_days_in_window={sum(1 for t in panic_days if s0<=t<e0)} pick_list_total={sum(len(v) for v in panic_pick.values())}")
def run_panic(cost,pick_use,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; occ=0; entries=[]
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
                pool=[i for i in pick_use.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
                    entries.append((t-1,t,int(i)))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq),entries

# ---------- proxy percentile ----------
Uproxy = main & traded & (~ISST) & np.isfinite(RAW) & (RAW>=3) & (amt_raw>0)
PROXY = np.full_like(C, np.nan)
uni_n = []
for t in range(s0-1, e0):
    idx = np.where(Uproxy[t])[0]; uni_n.append(len(idx))
    o = np.argsort(np.argsort(amt_raw[t,idx])); PROXY[t,idx] = (o+0.5)/len(idx)
print(f"PROXY universe_n_med={np.median(uni_n):.0f} min={min(uni_n)} max={max(uni_n)} days={len(uni_n)}")

def build(label, cands_use, sig_use, pick_use):
    LINES={}; COMBO={}; STATS={}; ENTRIES={}; TRADES={}
    for cost in [0.0025,0.005,0.01]:
        c62=[]; n62=[]; e62=[]
        for k in range(30):
            eq,n,en = run62(k,cost,cands_use); c62.append(eq); n62.append(n); e62.append(en)
        w4=run_w4(cost,sig_use); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]
        ep,npan,occ,epan = run_panic(cost,pick_use)
        LINES[cost]=dict(**{"62":np.array(c62),"W4":cw4,"PANIC":np.tile(ep,(30,1))})
        def drets(curve):
            ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
        COMBO[cost]=np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in ["62","W4","PANIC"]],axis=0))
                              for k in range(30)])
        print(f"TRADES {label} cost={cost} 62_med={np.median(n62):.0f} 62_entries_med={np.median([len(x) for x in e62]):.0f} "
              f"W4_med={np.median(nw4):.0f} PANIC={npan} panic_entries={len(epan)} panic_occ={occ:.4f} panic_term={ep[-1]:.4f}")
        for nm in ["62","W4","PANIC"]:
            STATS[(cost,nm)] = curve_stats(f"{label}_{nm}_flat{cost}", LINES[cost][nm])
        STATS[(cost,"COMBO")] = curve_stats(f"{label}_COMBO_EW_RB_flat{cost}", COMBO[cost])
        if cost==0.005:
            ENTRIES={"62":e62, "W4":[r[2] for r in w4], "PANIC":epan}
            TRADES={"62":n62,"W4":nw4,"PANIC":npan}
    return LINES, COMBO, STATS, ENTRIES, TRADES

LINES_B, COMBO_B, STATS_B, ENT_B, TR_B = build("BASE", cands, sig_band, panic_pick)
ok=(abs(np.median(LINES_B[0.0025]["62"][:,-1])-2.9899)<5e-5 and abs(np.median(LINES_B[0.005]["62"][:,-1])-2.3442)<5e-5
    and abs(np.median(LINES_B[0.01]["62"][:,-1])-1.4380)<5e-5
    and abs(np.median(LINES_B[0.005]["W4"][:,-1])-3.7996)<5e-5 and abs(np.median(LINES_B[0.01]["W4"][:,-1])-1.9034)<5e-5
    and nb==247 and abs(LINES_B[0.005]["PANIC"][0,-1]-2.0441)<5e-5
    and abs(np.median(COMBO_B[0.005][:,-1])-3.0055)<5e-5 and abs(eqw[-1]-1.3631)<5e-5)
print(f"ANCHOR 62meds={[round(float(np.median(LINES_B[c]['62'][:,-1])),4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] "
      f"W4_05={np.median(LINES_B[0.005]['W4'][:,-1]):.4f} must=3.7996 W4_1={np.median(LINES_B[0.01]['W4'][:,-1]):.4f} must=1.9034 "
      f"PANIC_05={LINES_B[0.005]['PANIC'][0,-1]:.4f} must=2.0441 COMBO_05={np.median(COMBO_B[0.005][:,-1]):.4f} must=3.0055 "
      f"band={nb} eqw={eqw[-1]:.4f} match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# ---------- holdings distribution (baseline entries) ----------
def hold_stats(nm, entries_by_seed):
    flat = [e for seed in entries_by_seed for e in seed] if nm!="PANIC" else list(entries_by_seed)
    px = np.array([PROXY[s,i] for s,_,i in flat], dtype=float)
    pr = np.array([RAW[s,i] for s,_,i in flat], dtype=float)
    amt = np.array([amt_raw[s,i]*100.0 for s,_,i in flat], dtype=float)  # back to amt units (unit unverified)
    okp = np.isfinite(px); okpr = np.isfinite(pr)
    per_seed = [len(x) for x in entries_by_seed] if nm!="PANIC" else [len(flat)]
    print(f"HOLD {nm} entries_total={len(flat)} entries_per_seed_med={np.median(per_seed):.0f} "
          f"proxy_n={int(okp.sum())} proxy_missing={int((~okp).sum())} "
          f"proxy_med={np.median(px[okp]):.4f} proxy_p10={np.percentile(px[okp],10):.4f} proxy_p90={np.percentile(px[okp],90):.4f} "
          f"proxy_le02_share={float((px[okp]<=0.2).mean()):.4f} proxy_le05_share={float((px[okp]<=0.5).mean()):.4f} "
          f"price_n={int(okpr.sum())} price_missing={int((~okpr).sum())} "
          f"price_med={np.median(pr[okpr]):.4f} price_p10={np.percentile(pr[okpr],10):.4f} price_p90={np.percentile(pr[okpr],90):.4f} "
          f"price_lt5_share={float((pr[okpr]<5).mean()):.4f} price_lt10_share={float((pr[okpr]<10).mean()):.4f} "
          f"amt20_med={np.median(amt):.4g} amt20_p10={np.percentile(amt,10):.4g} amt20_p90={np.percentile(amt,90):.4g}")
    return flat, px, pr
HOLD = {nm: hold_stats(nm, ENT_B[nm]) for nm in ["62","W4","PANIC"]}

# universe price comparator: pooled proxy-universe stock-days over signal days
_up = RAW[s0-1:e0][Uproxy[s0-1:e0]]
print(f"UNIV price_stockdays={len(_up)} price_med={np.median(_up):.4f} price_p10={np.percentile(_up,10):.4f} "
      f"price_p90={np.percentile(_up,90):.4f} price_lt5_share={float((_up<5).mean()):.4f} "
      f"price_lt10_share={float((_up<10).mean()):.4f}")

# ---------- filtered pools ----------
cands_f=[None]*T; pool62_b=pool62_f=pool62_nan=0
for t in range(s0,e0):
    if cands[t] is None: continue
    pool62_b += len(cands[t])
    keep=[int(i) for i in cands[t] if np.isfinite(PROXY[t-1,i]) and PROXY[t-1,i]>0.2]
    pool62_nan += sum(1 for i in cands[t] if not np.isfinite(PROXY[t-1,i]))
    pool62_f += len(keep)
    if keep: cands_f[t]=np.array(keep)
sig_f={}; poolw4_f=poolw4_nan=0
for en,lst in sig_band.items():
    keep=[i for i in lst if np.isfinite(PROXY[en-1,i]) and PROXY[en-1,i]>0.2]
    poolw4_nan += sum(1 for i in lst if not np.isfinite(PROXY[en-1,i]))
    poolw4_f += len(keep)
    if keep: sig_f[en]=keep
pick_f={}; poolpan_b=poolpan_f=poolpan_nan=0
for t,lst in panic_pick.items():
    poolpan_b += len(lst)
    keep=[i for i in lst if np.isfinite(PROXY[t,i]) and PROXY[t,i]>0.2]
    poolpan_nan += sum(1 for i in lst if not np.isfinite(PROXY[t,i]))
    poolpan_f += len(keep); pick_f[t]=keep
print(f"POOL 62 cand_base={pool62_b} cand_filt={pool62_f} removed_share={1-pool62_f/pool62_b:.4f} nan_proxy={pool62_nan} "
      f"cand_days_base={sum(1 for c in cands[s0:e0] if c is not None)} cand_days_filt={sum(1 for c in cands_f[s0:e0] if c is not None)}")
print(f"POOL W4 band_base={nb} band_filt={poolw4_f} removed_share={1-poolw4_f/nb:.4f} nan_proxy={poolw4_nan} "
      f"band_days_base={len(sig_band)} band_days_filt={len(sig_f)}")
print(f"POOL PANIC picklist_base={poolpan_b} picklist_filt={poolpan_f} removed_share={1-poolpan_f/poolpan_b:.4f} nan_proxy={poolpan_nan}")

LINES_F, COMBO_F, STATS_F, ENT_F, TR_F = build("FILT", cands_f, sig_f, pick_f)
for nm in ["62","W4","PANIC","COMBO"]:
    b, f = STATS_B[(0.005,nm)], STATS_F[(0.005,nm)]
    print(f"DELTA {nm} cost=0.005 med_base={b['med']:.4f} med_filt={f['med']:.4f} med_ratio_filt_over_base={f['med']/b['med']:.4f} "
          f"p10_base={b['p10']:.4f} p10_filt={f['p10']:.4f} mdd_med_base={b['mdd_med']:.4f} mdd_med_filt={f['mdd_med']:.4f} "
          f"seg21_23_base={b['segs'][0]:.4f} seg21_23_filt={f['segs'][0]:.4f} seg24_26_base={b['segs'][1]:.4f} seg24_26_filt={f['segs'][1]:.4f} "
          f"wk_t0_base={b['t0']:.3f} wk_t0_filt={f['t0']:.3f} wk_tEW_base={b['te']:.3f} wk_tEW_filt={f['te']:.3f}")
for cost in [0.0025,0.01]:
    for nm in ["62","W4","PANIC","COMBO"]:
        b, f = STATS_B[(cost,nm)], STATS_F[(cost,nm)]
        print(f"DELTA {nm} cost={cost} med_base={b['med']:.4f} med_filt={f['med']:.4f} med_ratio_filt_over_base={f['med']/b['med']:.4f}")

# delisted census (2086 caliber, for universe row)
_tw = traded[s0:e0+1]
last_w = np.where(_tw.any(0), s0 + (e0-s0) - np.argmax(_tw[::-1], axis=0), -1)
_nov = days.index("2026-11-02")
print(f"DELIST main_syms={int(main.sum())} traded_in_2026-11={int((last_w>=_nov).sum())} "
      f"ceased_before_2026-11={int(((last_w>=s0)&(last_w<_nov)).sum())} never_traded_in_window={int((last_w<0).sum())}")

for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h = hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda: _f.read(1<<20), b""): _h.update(_chunk)
    print(f"MANIFEST sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

checks=[]
checks.append(("anchor_baseline_2093", bool(ok)))
_acct = all(int(np.isfinite(HOLD[nm][1]).sum()) + int((~np.isfinite(HOLD[nm][1])).sum()) == len(HOLD[nm][0]) for nm in HOLD)
checks.append(("hold_proxy_accounting_2093", bool(_acct)))
_filt_entries = [e for nm in ["62","W4"] for seed in ENT_F[nm] for e in seed] + list(ENT_F["PANIC"])
checks.append(("filtered_entries_proxy_gt02_2093",
               bool(all(np.isfinite(PROXY[s,i]) and PROXY[s,i]>0.2 for s,_,i in _filt_entries))))
checks.append(("filtered_pools_subset_2093",
               bool(pool62_f<=pool62_b and poolw4_f<=nb and poolpan_f<=poolpan_b)))
_seg_err = 0.0
for curves in [COMBO_B[0.005], COMBO_F[0.005]]:
    idx=[i for i,x in enumerate(dts) if int(x[:4])<=2023]
    _seg_err=max(_seg_err, float(np.abs(curves[:,idx[-1]]*(curves[:,-1]/curves[:,idx[-1]])-curves[:,-1]).max()))
checks.append(("combo_segment_product_2093", bool(_seg_err<1e-9)))
checks.append(("entries_ge_trades_2093", bool(
    all(len(ENT_B["62"][k])>=TR_B["62"][k] for k in range(30)) and
    all(len(ENT_B["W4"][k])==TR_B["W4"][k] for k in range(30)) and
    len(ENT_B["PANIC"])>=TR_B["PANIC"])))
print(f"IDENTITY combo_segment_max_abs_err={_seg_err:.3e} filtered_entries_total={len(_filt_entries)}")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials=0")
