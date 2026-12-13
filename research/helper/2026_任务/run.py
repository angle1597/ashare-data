#!/usr/bin/env python3
"""2026: why L5 weekly t (vs main-board EW) is stuck below 2 in both code-parity halves.
Engine/legs/combo/split reused verbatim from 2022 run.py (itself frozen from 2019):
62 cold single / W4 / PANIC, per-seed daily-rebalanced EW combo, code last-digit parity
per leg (candidate/pick identity only), window 2021-01-04..2026-11-30, costs
0.25/0.5/1%, 30 seeds. FULL anchor must match 2022 (combo 0.5% med 3.0055, mdd -0.2045,
CODE_EVEN tEW 1.364 / CODE_ODD 1.323). No rule change, no re-split, no threshold scan.
Diagnosis at 0.5% only, per seed then median across 30 seeds (seeds share the same 302
weeks; N is weeks, never seeds x weeks):
 d_w = combo weekly simple return - EW weekly simple return (2019/2022 L5 caliber).
 autocorr rho_k = Pearson corr(d[:-k], d[k:]), k=1..4 (also combo w and bench we).
 Effective weeks (Bartlett/Newey-West, K=4): IF = 1 + 2*sum_{k=1..4} (1-k/5)*rho_k,
 Neff = N/IF, t_HAC = t_naive/sqrt(IF). Cross-check AR(1): Neff1 = N*(1-rho1)/(1+rho1).
 Decomposition: t = (mean_d/sd_d)*sqrt(N); N_req(t=2) = (2*sd_d/mean_d)^2;
 mean_req = 2*sd_d/sqrt(N) (naive) or 2*sd_d/sqrt(Neff) (HAC).
 Holding overlap from actual trades (ent..ex inclusive, window offsets): active/zero
 weeks, adjacent-week pairs sharing >=1 same trade, carryover weeks, leg-day overlap,
 trade span in ISO weeks. Daily-rebalance cost not charged (as 2019/2022, unverified).
"""
import os, warnings, datetime as dt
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
parity = np.array([int(s[-1]) % 2 for s in syms])  # 0 even 1 odd
dom_par = np.array([int(x[8:10]) % 2 for x in days])  # signal-day caliber: day-of-month parity
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} main_even={int((main&(parity==0)).sum())} main_odd={int((main&(parity==1)).sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
print("DEF2026 legs frozen 2019 verbatim; combo=per-seed daily-rebalanced EW of 62/W4/PANIC; caliberA=code last-digit parity per leg; caliberB=signal-day day-of-month parity per leg; diagnosis only, no pass claim")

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
    # 2015-style weekly t appendix: seed-median curve log daily diff -> ISO week vs bench daily sum
    med_curve = np.median(curves, axis=0)
    lr = np.diff(np.log(np.maximum(med_curve,1e-12))); br = mret[s0+1:e0+1]; wkd={}
    for i,x in enumerate(dts[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; wkd.setdefault(k,[0.,0.]); wkd[k][0]+=lr[i]; wkd[k][1]+=br[i]
    a=np.array([wkd[k][0] for k in sorted(wkd)]); b=np.array([wkd[k][1] for k in sorted(wkd)])
    t2015 = float(stats.ttest_rel(a,b).statistic)
    o=dict(med=float(np.median(fin)),p10=float(np.percentile(fin,10)),p90=float(np.percentile(fin,90)),
           mn=float(fin.min()),mx=float(fin.max()),below1=float((fin<1).mean()),ge2=float((fin>=2).mean()),
           mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs,
           eqw=float(eqw[-1]),t0=float(np.median(t0)),te=float(np.median(te)),te_p10=float(np.percentile(te,10)),
           t2015=t2015, nweeks=len(GROUPS))
    print(f"CELL {name} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} min={o['mn']:.4f} max={o['mx']:.4f} "
          f"below1={o['below1']:.4f} ge2={o['ge2']:.4f} mdd_med={o['mdd_med']:.4f} mdd_worst={o['mdd_worst']:.4f} "
          f"seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={o['t0']:.3f} wk_tEW_med={o['te']:.3f} wk_tEW_p10={o['te_p10']:.3f} wk_t2015style={t2015:.3f} eqw_term={o['eqw']:.4f} nweeks={len(GROUPS)}")
    return o

# ---------- 62 (2019 verbatim prep) ----------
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
cands_full=[None]*T
for t in range(s0,e0):
    if not above[t-1]: continue
    idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands_full[t]=idx
print(f"FUNNEL62 gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={sum(1 for c in cands_full[s0:e0] if c is not None)} cand_pool={sum(len(c) for c in cands_full[s0:e0] if c is not None)} "
      f"pool_even={sum(int((parity[c]==0).sum()) for c in cands_full[s0:e0] if c is not None)} pool_odd={sum(int((parity[c]==1).sum()) for c in cands_full[s0:e0] if c is not None)}")
def run62(k,cost,cands,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0; trades=[]; hold_day=np.zeros(e0-s0+1,bool)
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trades.append((ent-s0,t-s0)); hold=-1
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
        hold_day[t-s0]=hold>=0
    if hold>=0: trades.append((ent-s0,e0-s0))
    return eq,ntr,hold_day,trades

# ---------- W4 (2019 verbatim prep) ----------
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
sig_band_full={}; n_cand=0
for t in range(s0+1,e0):
    cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
    if len(cand)==0: continue
    n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
    kb=cand[(op>=0.96)&(op<=0.97)]
    if len(kb): sig_band_full[t]=[int(i) for i in kb]
nb=sum(len(v) for v in sig_band_full.values())
print(f"FUNNELW4 n_cand={n_cand} band_n={nb} band_days={len(sig_band_full)} band_even={sum(1 for v in sig_band_full.values() for i in v if parity[i]==0)} band_odd={sum(1 for v in sig_band_full.values() for i in v if parity[i]==1)}")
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
        hd=np.zeros(e0-s0+1,bool); ex_day=np.zeros(e0-s0+1)
        for tr in taken:
            a,b=max(tr['en'],s0)-s0,min(tr['ex'],e0)-s0; hd[a:b+1]=True; ex_day[a:b+1]=tr['f']
        runs.append((curve,len(taken),hd,[(max(tr['en'],s0)-s0,min(tr['ex'],e0)-s0) for tr in taken],ex_day))
    return runs

# ---------- PANIC (2019 verbatim prep) ----------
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
panic_days_full=sorted(t for t in range(s0-1,e0) if nDN[t]>=50)
panic_pick_full={}
for t in panic_days_full:
    if t<s0: continue
    U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
    score=np.where(U,qrank_day(r20[t],U)+qrank_day(vr[t],U),np.inf)
    panic_pick_full[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]
print(f"FUNNELPANIC panic_days_in_window={sum(1 for t in panic_days_full if s0<=t<e0)} by_year="+
      " ".join(f"{y}={sum(1 for t in panic_days_full if s0<=t<e0 and int(days[t][:4])==y)}" for y in range(2021,2027))+
      f" sig_even_days={sum(1 for t in panic_days_full if s0<=t<e0 and dom_par[t]==0)} sig_odd_days={sum(1 for t in panic_days_full if s0<=t<e0 and dom_par[t]==1)}")
def run_panic(cost,pick,pset,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; occ=0; trades=[]; occ_day=np.zeros(e0-s0+1)
    for t in range(s0,e0+1):
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); ntr+=1; trades.append((ent[j]-s0,t-s0)); hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                pool=[i for i in pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K; occ_day[t-s0]=sum(1 for h in hold_i if h>=0)/K
    for j in range(K):
        if hold_i[j]>=0: trades.append((ent[j]-s0,e0-s0))
    return eq,ntr,occ/len(eq),occ_day,trades

# ---------- variants ----------
def variant_inputs(kind,p):
    if kind=="FULL":
        return cands_full, sig_band_full, panic_pick_full, set(panic_days_full)
    if kind=="CODE":
        cands=[None]*T
        for t in range(T):
            if cands_full[t] is not None:
                idx=np.array([int(i) for i in cands_full[t] if parity[i]==p])
                if len(idx): cands[t]=idx
        band={t:[i for i in v if parity[i]==p] for t,v in sig_band_full.items()}
        band={t:v for t,v in band.items() if v}
        pick={t:[i for i in v if parity[i]==p] for t,v in panic_pick_full.items()}
        return cands, band, pick, set(panic_days_full)
    if kind=="SIG":
        cands=[cands_full[t] if (cands_full[t] is not None and dom_par[t-1]==p) else None for t in range(T)]
        band={t:v for t,v in sig_band_full.items() if dom_par[t-1]==p}
        pdays=[t for t in panic_days_full if dom_par[t]==p]
        return cands, band, panic_pick_full, set(pdays)
    raise ValueError(kind)

def drets(curve):
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1

VARIANTS=[("FULL",None),("CODE",0),("CODE",1)]
NAMES={("FULL",None):"FULL",("CODE",0):"CODE_EVEN",("CODE",1):"CODE_ODD",("SIG",0):"SIG_EVEN",("SIG",1):"SIG_ODD"}
RESULTS={}; DIAG_IN={}
for kind,p in VARIANTS:
    nm=NAMES[(kind,p)]
    cands,band,pick,pset=variant_inputs(kind,p)
    print(f"FUNNELVAR {nm} cand62_days={sum(1 for c in cands[s0:e0] if c is not None)} pool62={sum(len(c) for c in cands[s0:e0] if c is not None)} "
          f"w4_band_n={sum(len(v) for v in band.values())} w4_band_days={len(band)} panic_sig_days={len([t for t in pset if s0<=t<e0])}")
    for cost in [0.0025,0.005,0.01]:
        c62=[]; n62=[]; h62=[]; tr62=[]
        for k in range(30):
            eq,n,hd,tr=run62(k,cost,cands); c62.append(eq); n62.append(n); h62.append(hd); tr62.append(tr)
        w4=run_w4(cost,band); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]
        ep,npan,occ,occ_day,tr_pan=run_panic(cost,pick,pset)
        legs={"62":np.array(c62),"W4":cw4,"PANIC":np.tile(ep,(30,1))}
        rets={ln:np.array([drets(legs[ln][k]) for k in range(30)]) for ln in legs}
        comb=np.array([np.cumprod(1+np.mean([rets[ln][k] for ln in ["62","W4","PANIC"]],axis=0)) for k in range(30)])
        print(f"TRADES {nm} cost={cost} 62_med={np.median(n62):.0f} W4_med={np.median(nw4):.0f} PANIC={npan} panic_occ={occ:.4f}")
        if cost==0.005:
            for ln in ["62","W4","PANIC"]:
                curve_stats(f"{nm}_{ln}_flat{cost}",legs[ln])
        RESULTS[(nm,cost)]=curve_stats(f"{nm}_COMBO_EW_RB_flat{cost}",comb)
        if cost==0.005:
            DIAG_IN[nm]=dict(comb=comb,h62=h62,tr62=tr62,
                             hw4=[r[2] for r in w4],trw4=[r[3] for r in w4],exw4=[r[4] for r in w4],
                             occ_day=occ_day,tr_pan=tr_pan)
        if nm=="FULL":
            RESULTS[("FULL_LEG62",cost)]=float(np.median(legs["62"][:,-1]))
            RESULTS[("FULL_LEGW4",cost)]=float(np.median(legs["W4"][:,-1]))
            RESULTS[("FULL_LEGPANIC",cost)]=float(legs["PANIC"][0,-1])

ok=(abs(RESULTS[("FULL_LEG62",0.0025)]-2.9899)<5e-5 and abs(RESULTS[("FULL_LEG62",0.005)]-2.3442)<5e-5
    and abs(RESULTS[("FULL_LEG62",0.01)]-1.4380)<5e-5
    and abs(RESULTS[("FULL_LEGW4",0.005)]-3.7996)<5e-5 and abs(RESULTS[("FULL_LEGW4",0.01)]-1.9034)<5e-5
    and nb==247 and abs(RESULTS[("FULL_LEGPANIC",0.005)]-2.0441)<5e-5
    and abs(RESULTS[("FULL",0.005)]["med"]-3.0055)<5e-4 and abs(RESULTS[("FULL",0.005)]["mdd_med"]-(-0.2045))<5e-4)
print(f"ANCHOR FULL combo05 med={RESULTS[('FULL',0.005)]['med']:.4f} must=3.0055 mdd_med={RESULTS[('FULL',0.005)]['mdd_med']:.4f} must=-0.2045 "
      f"62meds={[round(RESULTS[('FULL_LEG62',c)],4) for c in [0.0025,0.005,0.01]]} W4_05={RESULTS[('FULL_LEGW4',0.005)]:.4f} PANIC_05={RESULTS[('FULL_LEGPANIC',0.005)]:.4f} band={nb} match={ok}")
if not ok:
    print("STOP anchor mismatch"); raise SystemExit(1)

for nm in ["CODE_EVEN","CODE_ODD"]:
    o=RESULTS[(nm,0.005)]
    lines=dict(L1_med_ge2=o["med"]>=2,L2_p10_ge1=o["p10"]>=1,
               L3_seg_both_gt1=(o["segs"][0]>1 and o["segs"][1]>1),
               L4_mdd_ge_m30=o["mdd_med"]>=-0.30,L5_wtEW_ge2=o["te"]>=2)
    print(f"FIVELINE {nm} "+" ".join(f"{k}={int(v)}" for k,v in lines.items())+
          f" npass={sum(lines.values())}/5 med={o['med']:.4f} p10={o['p10']:.4f} seg21_23={o['segs'][0]:.4f} seg24_26={o['segs'][1]:.4f} mdd_med={o['mdd_med']:.4f} wk_tEW_med={o['te']:.3f}")
for cal,a,b in [("CODE","CODE_EVEN","CODE_ODD")]:
    oa,ob=RESULTS[(a,0.005)],RESULTS[(b,0.005)]
    na=sum([oa["med"]>=2,oa["p10"]>=1,oa["segs"][0]>1 and oa["segs"][1]>1,oa["mdd_med"]>=-0.30,oa["te"]>=2])
    nb_=sum([ob["med"]>=2,ob["p10"]>=1,ob["segs"][0]>1 and ob["segs"][1]>1,ob["mdd_med"]>=-0.30,ob["te"]>=2])
    print(f"VERDICT2026 {cal} even_pass={na}/5 odd_pass={nb_}/5 both_all5={na==5 and nb_==5}")
print("TRIALS2026 legs=3 frozen x variants(FULL+CODE even/odd) x costs(0.25/0.5/1%) x 30 seeds; new_param_search=0; no re-split, no threshold scan")
print("NOTE2026 daily-rebalance cost not charged (as 2019, unverified); seed pairing 62_k/W4_k arbitrary, panic deterministic; trade counts in TRADESPAN include positions still open at window end (PANIC 120 = 117 closed + 3 open); segment=curve-ratio median (2019 caliber), thresholds 2015; L5=2019 per-seed wk tEW median, 2015-style t appendix in CELL lines.")


# ---------- 2026 diagnosis (0.5% only) ----------
def acf(x,K=4):
    x=np.asarray(x,float)
    return [float(np.corrcoef(x[:-k],x[k:])[0,1]) if np.std(x[:-k])>0 and np.std(x[k:])>0 else 0.0 for k in range(1,K+1)]
def med_iqr(v):
    v=np.array(v,float); return float(np.median(v)),float(np.percentile(v,10)),float(np.percentile(v,90))
eqw_curve=np.cumprod(1+mret[s0:e0+1]); WE=weekly(eqw_curve[None,:])[0]
print("BENCH_WK mean_bps=%.2f sd_bps=%.2f rho=%s nweeks=%d"%(WE.mean()*1e4,WE.std(ddof=1)*1e4,
      " ".join("%.4f"%r for r in acf(WE)),len(WE)))
wk_year=np.array([int(dts[idx[-1]][:4]) for idx in GROUPS])
for nm in ["FULL","CODE_EVEN","CODE_ODD"]:
    D=DIAG_IN[nm]; W=weekly(D["comb"]); NW=len(GROUPS)
    rows=[]
    for k in range(30):
        w=W[k]; d=w-WE; rho=acf(d); rho_w=acf(w)
        IF=1+2*sum((1-(j+1)/5)*rho[j] for j in range(4))
        neff=NW/IF if IF>0 else np.nan
        neff1=NW*(1-rho[0])/(1+rho[0]) if rho[0]>-1 else np.nan
        mean,sd=d.mean(),d.std(ddof=1); t=mean/(sd/np.sqrt(NW))
        # Ljung-Box Q(4), variance ratios VR2/VR4 on d
        Q=NW*(NW+2)*sum(rho[j]**2/(NW-j-1) for j in range(4))
        vr={q:float(np.var(np.convolve(d,np.ones(q),"valid"),ddof=1)/(q*np.var(d,ddof=1))) for q in (2,4)}
        # holding / overlap
        trades=[("62",a,b) for a,b in D["tr62"][k]]+[("W4",a,b) for a,b in D["trw4"][k]]+[("PANIC",a,b) for a,b in D["tr_pan"]]
        wk_sets=[set() for _ in range(NW)]; spans=[]; hold_days=[]
        for ti,(leg,a,b) in enumerate(trades):
            wa=[wi for wi,idx in enumerate(GROUPS) if idx[0]<=b and idx[-1]>=a]
            for wi in wa: wk_sets[wi].add(ti)
            spans.append(len(wa)); hold_days.append(b-a+1)
        adj_share=np.mean([len(wk_sets[i]&wk_sets[i+1])>0 for i in range(NW-1)])
        jac=np.mean([len(wk_sets[i]&wk_sets[i+1])/len(wk_sets[i]|wk_sets[i+1]) if wk_sets[i]|wk_sets[i+1] else 0.0 for i in range(NW-1)])
        carry=np.mean([any(a<idx[0] and b>=idx[0] for _,a,b in trades) for idx in GROUPS])
        entry_wk=np.mean([any(idx[0]<=a<=idx[-1] for _,a,b in trades) for idx in GROUPS])
        leg_day=np.vstack([D["h62"][k],D["hw4"][k],D["occ_day"]>0])
        nleg=leg_day.sum(0)
        expo=(D["h62"][k].astype(float)+D["exw4"][k]+D["occ_day"])/3
        seg={lab:(float(d[(wk_year>=y0)&(wk_year<=y1)].mean()*1e4),
                  float(stats.ttest_1samp(d[(wk_year>=y0)&(wk_year<=y1)],0).statistic),
                  int(((wk_year>=y0)&(wk_year<=y1)).sum())) for lab,y0,y1 in [("21_23",2021,2023),("24_26",2024,2026)]}
        rows.append(dict(mean=mean,sd=sd,t=t,rho=rho,rho_w=rho_w,IF=IF,neff=neff,neff1=neff1,
            t_hac=t/np.sqrt(IF) if IF>0 else np.nan,Q=Q,vr2=vr[2],vr4=vr[4],
            sr_w=mean/sd,n_req=(2*sd/mean)**2 if mean>0 else np.inf,
            mean_req=2*sd/np.sqrt(NW),mean_req_hac=2*sd/np.sqrt(neff) if neff>0 else np.nan,
            w_mean=w.mean(),w_sd=w.std(ddof=1),corr_bench=float(np.corrcoef(w,WE)[0,1]),pos_d=float(np.mean(d>0)),zero_wk=float(np.mean(np.abs(w)<1e-12)),
            active_wk=float(np.mean([len(x)>0 for x in wk_sets])),adj_share=float(adj_share),jac=float(jac),
            carry=float(carry),entry_wk=float(entry_wk),
            day0=float(np.mean(nleg==0)),day_ge2=float(np.mean(nleg>=2)),day3=float(np.mean(nleg==3)),
            leg62=float(leg_day[0].mean()),legw4=float(leg_day[1].mean()),legpan=float(leg_day[2].mean()),
            expo=float(expo.mean()),ntr=len(trades),
            n62=len(D["tr62"][k]),nw4=len(D["trw4"][k]),npan=len(D["tr_pan"]),
            span_med=float(np.median(spans)),span_ge2=float(np.mean(np.array(spans)>=2)),
            span_ge3=float(np.mean(np.array(spans)>=3)),hd_med=float(np.median(hold_days)),
            seg=seg))
    def M(key): return med_iqr([r[key] for r in rows])
    print(f"DIAG {nm} Nweeks={NW} mean_d_bps={M('mean')[0]*1e4:.2f} sd_d_bps={M('sd')[0]*1e4:.2f} "
          f"sr_wk={M('sr_w')[0]:.4f} sr_ann={M('sr_w')[0]*np.sqrt(52):.3f} t_naive_med={M('t')[0]:.3f} "
          f"t_naive_p10={M('t')[1]:.3f} t_naive_p90={M('t')[2]:.3f} w_mean_bps={M('w_mean')[0]*1e4:.2f} w_sd_bps={M('w_sd')[0]*1e4:.2f} corr_bench_med={M('corr_bench')[0]:.4f} pos_d_share={M('pos_d')[0]:.4f}")
    print(f"ACF {nm} d_rho_med="+" ".join(f"lag{j+1}={np.median([r['rho'][j] for r in rows]):.4f}" for j in range(4))+
          " d_rho1_p10=%.4f d_rho1_p90=%.4f"%(med_iqr([r['rho'][0] for r in rows])[1],med_iqr([r['rho'][0] for r in rows])[2])+
          " w_rho_med="+" ".join(f"lag{j+1}={np.median([r['rho_w'][j] for r in rows]):.4f}" for j in range(4))+
          f" LB_Q4_med={M('Q')[0]:.3f} VR2_med={M('vr2')[0]:.4f} VR4_med={M('vr4')[0]:.4f}")
    print(f"NEFF {nm} IF_bartlett4_med={M('IF')[0]:.4f} Neff_med={M('neff')[0]:.1f} Neff_p10={M('neff')[1]:.1f} Neff_p90={M('neff')[2]:.1f} "
          f"Neff_AR1_med={M('neff1')[0]:.1f} t_HAC_med={M('t_hac')[0]:.3f} t_HAC_p10={M('t_hac')[1]:.3f} "
          f"N_req_t2_med={M('n_req')[0]:.0f} N_req_years={M('n_req')[0]/52:.1f} "
          f"mean_req_naive_bps={M('mean_req')[0]*1e4:.2f} mean_req_HAC_bps={M('mean_req_hac')[0]*1e4:.2f} mean_d_bps={M('mean')[0]*1e4:.2f}")
    print(f"HOLD {nm} active_wk={M('active_wk')[0]:.4f} zero_ret_wk={M('zero_wk')[0]:.4f} adj_wk_share_trade={M('adj_share')[0]:.4f} "
          f"adj_jaccard={M('jac')[0]:.4f} carryover_wk={M('carry')[0]:.4f} entry_wk={M('entry_wk')[0]:.4f} "
          f"day_no_leg={M('day0')[0]:.4f} day_ge2_legs={M('day_ge2')[0]:.4f} day_3_legs={M('day3')[0]:.4f} "
          f"leg_day_62={M('leg62')[0]:.4f} leg_day_W4={M('legw4')[0]:.4f} leg_day_PANIC={M('legpan')[0]:.4f} combo_expo={M('expo')[0]:.4f}")
    print(f"TRADESPAN {nm} ntr_med={M('ntr')[0]:.0f} (62={M('n62')[0]:.0f} W4={M('nw4')[0]:.0f} PANIC={M('npan')[0]:.0f}) "
          f"span_wk_med={M('span_med')[0]:.1f} span_ge2wk={M('span_ge2')[0]:.4f} span_ge3wk={M('span_ge3')[0]:.4f} hold_days_med={M('hd_med')[0]:.1f}")
    for lab in ["21_23","24_26"]:
        print(f"SEGDIAG {nm} {lab} nweeks={rows[0]['seg'][lab][2]} mean_d_bps_med={np.median([r['seg'][lab][0] for r in rows]):.2f} "
              f"t_med={np.median([r['seg'][lab][1] for r in rows]):.3f}")
    # appendix: seed-median weekly diff series (single series, not primary)
    dmed=np.median(W,axis=0)-WE; rho=acf(dmed)
    IF=1+2*sum((1-(j+1)/5)*rho[j] for j in range(4))
    print(f"APPENDIX_SEEDMED {nm} mean_d_bps={dmed.mean()*1e4:.2f} sd_d_bps={dmed.std(ddof=1)*1e4:.2f} "
          f"t={dmed.mean()/(dmed.std(ddof=1)/np.sqrt(NW)):.3f} rho="+" ".join("%.4f"%r for r in rho)+
          f" IF={IF:.4f} Neff={NW/IF:.1f} t_HAC={dmed.mean()/(dmed.std(ddof=1)/np.sqrt(NW))/np.sqrt(IF):.3f}")
print("FORMULA2026 rho_k=corr(d[:-k],d[k:]); IF=1+2*sum_{k=1..4}(1-k/5)rho_k; Neff=N/IF; t_HAC=t_naive/sqrt(IF); Neff_AR1=N(1-rho1)/(1+rho1); N_req=(2sd/mean)^2; all per-seed then median over 30 seeds, N=302 weeks (seeds share weeks, not independent)")
