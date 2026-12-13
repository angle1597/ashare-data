"""1861: 1856 three-line equal-weight combo, code-last-digit parity split-half
+ daily-rebalance cost sensitivity. Descriptive only, no new strategy claim,
no passing verdict (292). Lines frozen verbatim from 1856:
 62   = single-stock cold, pend substitute, hold10, flat cost
 W4   = first-board next-day open in [0.96,0.97], next close sell, 1w lot
 PANIC= LD>=50 trigger; t+1 close buy top r20+vr rank-sum picks into free of
        3 slots, hold10 close, LD defer, cash else; deterministic
Window 2021-01-04..2026-11-30. Internal flat costs 0.25/0.5/1%, 30 seeds.
Anchors (full sample) must match 1856 or stop.

PARITY SPLIT (pre-committed, not changed after seeing results):
 selection universe split by last digit of 6-digit code (odd/even).
 - 62: elig restricted to half; percentiles recomputed within half.
       Market gate (full main-board EW level > MA20) is a market-state
       variable, NOT split (shared by both halves) -- disclosed.
 - W4: signal candidates restricted to half; per-stock conditions unchanged.
 - PANIC: panic-day trigger (LD>=50 over all valid nonST) is a market-state
       variable, NOT split (shared); pick pool restricted to half and
       rank-sum recomputed within half.
 So all three selection legs are splittable; the two shared market-state
 triggers (62 gate, panic count) are not split. Combo per half = per-seed
 daily-rebalanced EW mean of the three half-leg daily rets (1856 caliber).

REBALANCE COST (frequency = daily, same as 1856 main caliber):
 each day starts at 1/3,1/3,1/3; after line rets r_i, drifted weights
 w_i'=(1/3)(1+r_i)/(1+r_combo); one-way turnover = 0.5*sum|w_i'-1/3|.
 Main convention: drag = c_rb * one_way_turnover (c_rb = cost per unit of
 capital shifted, both sides combined), c_rb in {0.1%,0.3%}, net ret
 =(1+r_combo)*(1-drag)-1. Appendix: per-side convention drag=2*c_rb*oneway
 (sell leg and buy leg each charged c_rb). Initial allocation and final
 liquidation not charged. Internal leg costs already deducted in r_i.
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
parity_odd = np.array([int(s[-1]) % 2 == 1 for s in syms])  # last digit of code
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print(f"PARITY main_odd={int((main&parity_odd).sum())} main_even={int((main&~parity_odd).sum())} "
      f"all_odd={int(parity_odd.sum())} all_even={int((~parity_odd).sum())}")
print("DEF1861 split=selection universe by code last digit odd/even; 62 gate + panic LD>=50 trigger are shared market-state, not split; "
      "62 percentiles and panic rank-sum recomputed within half; combo=daily-rebalanced EW per seed (1856); "
      "rebalance cost daily, main drag=c*oneway_turnover, appendix per-side drag=2*c*oneway; descriptive only")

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

# ---------- shared features (1856 verbatim) ----------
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

def build_cands62(pmask):
    elig = elig_b if pmask is None else elig_b & pmask[None,:]
    mask = elig & (pct_within(r20,elig)>0.6) & (pct_within(amt_raw,elig)<=0.2) & (pct_within(off60,elig)<=0.2)
    cands=[None]*T
    for t in range(s0,e0):
        if not above[t-1]: continue
        idx=np.where(mask[t-1] & traded[t] & elig[t])[0]
        if len(idx): cands[t]=idx
    elig_n = elig[s0:e0].sum(1)
    return cands, int(elig_n.min()), float(np.median(elig_n))
def run62(k,cost,cands,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0
    for t in range(s0,e0+1):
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
    return eq,ntr

# ---------- W4 ----------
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
def build_sig_w4(pmask):
    sig_band={}; n_cand=0
    pm = np.ones(N,bool) if pmask is None else pmask
    for t in range(s0+1,e0):
        cand=np.where(LU[t-1]&~LU[t-2]&main&pm&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        if len(cand)==0: continue
        n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
        kb=cand[(op>=0.96)&(op<=0.97)]
        if len(kb): sig_band[t]=[int(i) for i in kb]
    return sig_band, n_cand
def run_w4(cost,sig_band):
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
        curve=np.ones(e0-s0+1); base=1.0; ti=0
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken)))
    return runs

# ---------- PANIC ----------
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
panic_days=sorted(t for t in range(s0-1,e0) if nDN[t]>=50)  # shared trigger, not split
def build_panic_pick(pmask):
    pm = np.ones(N,bool) if pmask is None else pmask
    panic_pick={}
    for t in panic_days:
        if t<s0: continue
        U=main&pm&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
        score=np.where(U,qrank_day(r20[t],U)+qrank_day(vr[t],U),np.inf)
        panic_pick[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]
    return panic_pick
print(f"FUNNELPANIC_SHARED panic_days_in_window={sum(1 for t in panic_days if s0<=t<e0)} by_year="+
      " ".join(f"{y}={sum(1 for t in panic_days if s0<=t<e0 and int(days[t][:4])==y)}" for y in range(2021,2027)))
def run_panic(cost,panic_pick,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; occ=0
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
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq)

def drets(curve):
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
def combo_rb(lines):
    rets={nm:np.array([drets(lines[nm][k]) for k in range(30)]) for nm in lines}
    return np.array([np.cumprod(1+np.mean([rets[nm][k] for nm in lines],axis=0)) for k in range(30)]), rets
def mdd_arr(curves):
    ext=np.hstack([np.ones((len(curves),1)),curves]); return (ext/np.maximum.accumulate(ext,1)-1).min(1)

UNIV=[("FULL",None),("ODD",parity_odd),("EVEN",~parity_odd)]
STORE={}
for uname,pmask in UNIV:
    cands62,elig_min,elig_med=build_cands62(pmask)
    sig_w4,n_cand_w4=build_sig_w4(pmask)
    nb=sum(len(v) for v in sig_w4.values())
    picks=build_panic_pick(pmask)
    print(f"FUNNEL {uname} 62 gate_days_shared={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands62[s0:e0] if c is not None)} "
          f"cand_pool={sum(len(c) for c in cands62[s0:e0] if c is not None)} elig_min_day={elig_min} elig_med_day={elig_med:.0f} "
          f"W4 n_cand={n_cand_w4} band_n={nb} band_days={len(sig_w4)} PANIC pick_pool_day0={len(picks[panic_days[1]]) if len(panic_days)>1 and panic_days[1] in picks else -1}")
    STORE[uname]={}
    for cost in [0.0025,0.005,0.01]:
        c62=[]; n62=[]
        for k in range(30):
            eq,n=run62(k,cost,cands62); c62.append(eq); n62.append(n)
        w4=run_w4(cost,sig_w4); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]
        ep,npan,occ=run_panic(cost,picks)
        lines={"62":np.array(c62),"W4":cw4,"PANIC":np.tile(ep,(30,1))}
        comb,rets=combo_rb(lines)
        STORE[uname][cost]=dict(lines=lines,comb=comb,rets=rets,nb=nb)
        print(f"TRADES {uname} cost={cost} 62_med={np.median(n62):.0f} W4_med={np.median(nw4):.0f} PANIC={npan} panic_occ={occ:.4f} panic_term={ep[-1]:.4f}")
        for nm in ["62","W4","PANIC"]:
            curve_stats(f"{uname}_{nm}_flat{cost}",lines[nm])
        curve_stats(f"{uname}_COMBO_RB_flat{cost}",comb)

# anchors vs 1856 (full sample)
F=STORE["FULL"]
ok=(abs(np.median(F[0.0025]["lines"]["62"][:,-1])-2.9899)<5e-5 and abs(np.median(F[0.005]["lines"]["62"][:,-1])-2.3442)<5e-5
    and abs(np.median(F[0.01]["lines"]["62"][:,-1])-1.4380)<5e-5
    and abs(np.median(F[0.005]["lines"]["W4"][:,-1])-3.7996)<5e-5 and abs(np.median(F[0.01]["lines"]["W4"][:,-1])-1.9034)<5e-5
    and F[0.005]["nb"]==247 and abs(F[0.005]["lines"]["PANIC"][0,-1]-2.0441)<5e-5
    and abs(np.median(F[0.005]["comb"][:,-1])-3.0055)<5e-5
    and abs(np.median(mdd_arr(F[0.005]["comb"]))+0.2045)<5e-5)
print(f"ANCHOR FULL combo05_med={np.median(F[0.005]['comb'][:,-1]):.4f} must=3.0055 combo05_mdd_med={np.median(mdd_arr(F[0.005]['comb'])):.4f} must=-0.2045 "
      f"62meds={[round(float(np.median(F[c]['lines']['62'][:,-1])),4) for c in [0.0025,0.005,0.01]]} match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# split summary at 0.5
for nm in ["62","W4","PANIC"]:
    o=STORE["ODD"][0.005]["lines"][nm]; e=STORE["EVEN"][0.005]["lines"][nm]
    print(f"SPLIT05 {nm} odd_med={np.median(o[:,-1]):.4f} even_med={np.median(e[:,-1]):.4f} "
          f"odd_mdd_med={np.median(mdd_arr(o)):.4f} even_mdd_med={np.median(mdd_arr(e)):.4f}")
o=STORE["ODD"][0.005]["comb"]; e=STORE["EVEN"][0.005]["comb"]; f=F[0.005]["comb"]
print(f"SPLIT05 COMBO odd_med={np.median(o[:,-1]):.4f} even_med={np.median(e[:,-1]):.4f} full_med={np.median(f[:,-1]):.4f} "
      f"odd_mdd_med={np.median(mdd_arr(o)):.4f} even_mdd_med={np.median(mdd_arr(e)):.4f} full_mdd_med={np.median(mdd_arr(f)):.4f} "
      f"odd_p10={np.percentile(o[:,-1],10):.4f} even_p10={np.percentile(e[:,-1],10):.4f} "
      f"odd_mdd_worst={mdd_arr(o).min():.4f} even_mdd_worst={mdd_arr(e).min():.4f}")

# ---------- rebalance cost sensitivity (daily, internal flat 0.5% main) ----------
def rb_curves(uname,cost,c_rb,per_side=False):
    rets=STORE[uname][cost]["rets"]
    names=["62","W4","PANIC"]; out=[]; turns=[]
    for k in range(30):
        r=np.array([rets[nm][k] for nm in names])  # 3 x T
        rc=r.mean(0)
        wdrift=(1/3)*(1+r)/(1+rc)[None,:]
        oneway=0.5*np.abs(wdrift-1/3).sum(0)
        turns.append(oneway)
        drag=(2*c_rb if per_side else c_rb)*oneway
        out.append(np.cumprod((1+rc)*(1-drag)))
    return np.array(out), np.array(turns)
for uname in ["FULL","ODD","EVEN"]:
    _,turns=rb_curves(uname,0.005,0.0)
    print(f"TURNOVER {uname} internal0.5 daily_oneway mean={turns.mean():.6f} med={np.median(turns):.6f} "
          f"p90={np.percentile(turns,90):.6f} max={turns.max():.6f} frac_zero_days={(turns<=1e-12).mean():.4f} "
          f"cum_oneway_med_per_seed={np.median(turns.sum(1)):.4f} ann_oneway_mean={turns.mean()*252:.4f} ndays={turns.shape[1]}")
    for c_rb in [0.0,0.001,0.003]:
        curves,_=rb_curves(uname,0.005,c_rb,per_side=False)
        curve_stats(f"{uname}_COMBO_RBcost{c_rb}_oneway_internal0.005",curves)
    for c_rb in [0.001,0.003]:
        curves,_=rb_curves(uname,0.005,c_rb,per_side=True)
        curve_stats(f"{uname}_COMBO_RBcost{c_rb}_perside_internal0.005",curves)
# drag summary full
base=np.median(F[0.005]["comb"][:,-1])
for c_rb in [0.001,0.003]:
    for ps in [False,True]:
        curves,_=rb_curves("FULL",0.005,c_rb,per_side=ps)
        med=np.median(curves[:,-1])
        print(f"RBDRAG FULL c_rb={c_rb} per_side={ps} med={med:.4f} vs_nocost_med={base:.4f} diff={med-base:.4f} ratio={med/base:.4f} "
              f"mdd_med={np.median(mdd_arr(curves)):.4f}")

print("TRIALS1861 universes=3(FULL/ODD/EVEN) x lines=3 frozen + combo, internal costs 3 tiers; rebalance c_rb 2 pre-specified tiers x 2 conventions x 3 universes at internal 0.5%; "
      "new_param_search=0; parity split fixed by task, no re-split, no threshold scan; descriptive only, no five-line verdict, no passing claim, combo not claimed as new strategy (292)")
print("NOTE1861 shared triggers not split: 62 market gate and panic LD>=50 count use full market in both halves, so halves are not fully independent samples; "
      "selection legs (62 mask, W4 signals, panic picks) are split. Seed pairing 62_k/W4_k arbitrary as 1856; panic deterministic. "
      "Daily rebalance across legs is a return-level model: 62 is single-stock full position, W4 is 1w-lot, panic 3 slots; "
      "trimming/adding daily in practice faces lot/T+1/liquidity limits, executability unverified. "
      "Rebalance drag model charges turnover only, no spread/impact beyond c_rb; initial/final allocation not charged.")
