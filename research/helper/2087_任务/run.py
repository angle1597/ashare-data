"""2087: near-60-trading-day health check of in-service three legs (descriptive).
Legs/costs/seeds frozen verbatim from 2081/2076 (62 cold single-stock hold10,
W4 first-board next-day open in [0.96,0.97] next-close sell 1w lot, PANIC
LD>=50 t+1 close buy into 3 slots hold10; flat cost 0.25/0.5/1%, 30 seeds,
panic deterministic). Only change: window end extended from 2026-11-30 to the
latest panel day (data cutoff printed); engines instrumented with event logs
(entries/exits/attempts/defers) without altering logic or RNG consumption.
Anchor: original window (<=2026-11-30) rerun must reproduce 2081 anchors
(62 med 2.9899/2.3442/1.4380; W4 0.5% 3.7996, 1% 1.9034; PANIC 0.5% 2.0441;
band=247) or stop.
Recent60: last 60 daily returns ending at cutoff (base = close 60 days prior).
Hist60: all rolling 60-return windows ending <= recent base day (no return
overlap with recent60; hist windows overlap each other, daily step), plus
non-overlapping 60d blocks as appendix. Percentile of recent (seed-median)
within hist distribution of per-window seed-medians:
pct=100*(#hist<recent+0.5*#hist==recent)/#hist.
Turnover60 (gross, units of leg NAV, approx): 62 entries+exits (full position);
W4 sum lot-fraction over entries+exits; PANIC (entries+exits)/3 slots.
Fill rate60: 62 entries/entry-attempt-days (initial attempts + pend retry
days); W4 taken/first-pass attempts (signal days while flat; also taken/
signal-days); PANIC entries/free-slot opportunities on trigger+1 days.
Exit defer days reported separately. trials=0, no scan, no pass claim (292).
Note: only days after 2026-11-30 are beyond the 2081 window; the rest of
recent60 was inside the historical sample, so this is a health check, not
true out-of-sample evidence."""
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
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04")
e_orig = max(i for i, x in enumerate(days) if x <= "2026-11-30")
e0 = T - 1  # latest panel day
dts = days[s0:e0+1]; ND = len(dts); L60 = ND - 1
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={ND} "
      f"data_cutoff={days[-1]} orig_window_end={days[e_orig]} new_days_beyond_2081={e0-e_orig}")
print(f"RECENT60_DEF base_day={dts[L60-60]} first_return_day={dts[L60-59]} end_day={dts[L60]} n_returns=60 "
      f"hist_windows_end<={dts[L60-60]} hist_n={L60-119}")
print("DEF2087 legs frozen 2081/2076; combo=per-seed daily-rebalanced EW of 3 legs; bench=main-board EW mret; "
      "turnover gross entries+exits weighted (62 full/W4 lot/PANIC 1/3 slot); fill per leg def in docstring.")

m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])

# ---------- shared signal ingredients (2081 verbatim) ----------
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
valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60a=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60a[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60a)/(H60-L60a)
LD=valid&(R<=-0.095); nDN=(LD&~ISST&valid).sum(1)
csV=np.cumsum(np.where(valid,V,0.),axis=0); cnA=np.cumsum(valid.astype(float),axis=0)
V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1); V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
vr=V5/V60
def qrank_day(X,mask_):
    out=np.full(N,np.nan); idx=np.where(mask_&np.isfinite(X))[0]
    if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
    return out

def build_signals(e):
    cands=[None]*T
    for t in range(s0,e):
        if not above[t-1]: continue
        idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): cands[t]=idx
    sig_band={}; n_cand=0
    for t in range(s0+1,e):
        cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        if len(cand)==0: continue
        n_cand+=len(cand); op=O[t,cand]/Cf[t-1,cand]
        kb=cand[(op>=0.96)&(op<=0.97)]
        if len(kb): sig_band[t]=[int(i) for i in kb]
    panic_days=sorted(t for t in range(s0-1,e) if nDN[t]>=50)
    panic_pick={}
    for t in panic_days:
        if t<s0: continue
        U=main&valid[t]&~ISST[t]&(Cf[t]>=3)&np.isfinite(r20[t])&np.isfinite(vr[t])
        score=np.where(U,qrank_day(r20[t],U)+qrank_day(vr[t],U),np.inf)
        panic_pick[t]=[int(i) for i in np.argsort(score) if np.isfinite(score[i])]
    return cands, sig_band, n_cand, panic_days, panic_pick

# ---------- instrumented engines (logic/RNG identical to 2081) ----------
def run62(k,cost,e,cands,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e-s0+1); ntr=0; expo=np.zeros(e-s0+1)
    ev=dict(entry=np.zeros(e-s0+1),exit=np.zeros(e-s0+1),attempt=np.zeros(e-s0+1),
            pend_attempt=np.zeros(e-s0+1),pend_fail=np.zeros(e-s0+1),init_lu_block=np.zeros(e-s0+1),
            pend_set=np.zeros(e-s0+1),exit_defer=np.zeros(e-s0+1),entry_w=np.zeros(e-s0+1),exit_w=np.zeros(e-s0+1))
    trades=[]
    for t in range(s0,e+1):
        expo[t-s0]=1.0 if (hold>=0 and ent<t) else 0.0
        if hold>=0 and t>=exd and not (traded[t,hold] and not dnS[t,hold] or t==e):
            ev['exit_defer'][t-s0]+=1
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1
            ev['exit'][t-s0]+=1; ev['exit_w'][t-s0]+=1.0; trades.append((ent,t,int(hold),float(r-cost)))
            hold=-1
        if t<e:
            if pend>=0:
                ev['attempt'][t-s0]+=1; ev['pend_attempt'][t-s0]+=1
                if traded[t,pend] and not luS[t,pend]:
                    hold=pend; ent=t; exd=t+Hd; pend=-1
                    ev['entry'][t-s0]+=1; ev['entry_w'][t-s0]+=1.0
                else:
                    ev['pend_fail'][t-s0]+=1
            if cands[t] is not None and hold<0 and pend<0:
                ev['attempt'][t-s0]+=1
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    ev['init_lu_block'][t-s0]+=1
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; ev['pend_set'][t-s0]+=1
                else:
                    hold=i; ent=t; exd=t+Hd
                    ev['entry'][t-s0]+=1; ev['entry_w'][t-s0]+=1.0
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,ntr,expo,ev,trades,hold

def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op<=0: return 0.0
    sh=int(10000//(op*100))*100
    return sh*op/10000 if sh>0 else 0.0
def run_w4(cost,e,sig_band):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        ev=dict(entry=np.zeros(e-s0+1),exit=np.zeros(e-s0+1),attempt=np.zeros(e-s0+1),
                signal_day=np.zeros(e-s0+1),busy_skip=np.zeros(e-s0+1),lot_skip=np.zeros(e-s0+1),
                exit_defer=np.zeros(e-s0+1),entry_w=np.zeros(e-s0+1),exit_w=np.zeros(e-s0+1))
        for en in sorted(sig_band):
            if en>=e: continue
            ev['signal_day'][en-s0]+=1
            if en<free:
                ev['busy_skip'][en-s0]+=1; continue
            ev['attempt'][en-s0]+=1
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
            if f<=0:
                ev['lot_skip'][en-s0]+=1; continue
            taken.append(dict(en=en,ex=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f))); free2=x+1
            ev['entry'][en-s0]+=1; ev['entry_w'][en-s0]+=f
            if x<=e:
                ev['exit'][x-s0]+=1; ev['exit_w'][x-s0]+=f
            ev['exit_defer'][en-s0]+=max(0,x-(en+1))
        curve=np.ones(e-s0+1); base=1.0; ti=0; expo=np.zeros(e-s0+1)
        for t in range(s0,e+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]; expo[t-s0]=tr['f']
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken),expo,ev,taken))
    return runs

def run_panic(cost,e,panic_days,panic_pick,K=3,hold=10):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e-s0+1); ntr=0; occ=0; expo=np.zeros(e-s0+1)
    ev=dict(entry=np.zeros(e-s0+1),exit=np.zeros(e-s0+1),attempt=np.zeros(e-s0+1),
            trigger=np.zeros(e-s0+1),exit_defer=np.zeros(e-s0+1),
            entry_w=np.zeros(e-s0+1),exit_w=np.zeros(e-s0+1))
    trades=[]; pset=set(panic_days)
    for t in range(s0,e+1):
        if t>s0:
            inv=sum(cap[j]*Cf[t-1,hold_i[j]]/entp[j] for j in range(K) if hold_i[j]>=0 and ent[j]<t)
            expo[t-s0]=inv/eq[t-s0-1] if eq[t-s0-1]>0 else 0.0
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and not ((valid[t,i] and R[t,i]>-0.095) or t==e):
                ev['exit_defer'][t-s0]+=1
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+r-cost); ntr+=1; hold_i[j]=-1
                ev['exit'][t-s0]+=1; ev['exit_w'][t-s0]+=1.0/K
                trades.append((ent[j],t,int(i),float(r-cost)))
        if (t-1) in pset:
            ev['trigger'][t-s0]+=1
            free=[j for j in range(K) if hold_i[j]<0]
            ev['attempt'][t-s0]+=len(free)
            if free:
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
                    ev['entry'][t-s0]+=1; ev['entry_w'][t-s0]+=1.0/K
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq),expo,ev,trades,[h for h in hold_i]

def build(e):
    cands,sig_band,n_cand,panic_days,panic_pick=build_signals(e)
    nb=sum(len(v) for v in sig_band.values())
    print(f"FUNNEL e={days[e]} gate_days={int(above[s0:e].sum())}/{e-s0} cand62_days={sum(1 for c in cands[s0:e] if c is not None)} "
          f"cand62_pool={sum(len(c) for c in cands[s0:e] if c is not None)} w4_cand={n_cand} w4_band={nb} w4_band_days={len(sig_band)} "
          f"panic_days={sum(1 for t in panic_days if s0<=t<e)}")
    LINES={}; EXPO={}; EV={}; TR={}; HD={}
    for cost in [0.0025,0.005,0.01]:
        c62=[];x62=[];ev62=[];tr62=[];hd62=[]
        for k in range(30):
            eq,n,xp,ev,tr,hd=run62(k,cost,e,cands); c62.append(eq);x62.append(xp);ev62.append(ev);tr62.append(tr);hd62.append(hd)
        w4=run_w4(cost,e,sig_band)
        ep,npan,occ,xpan,evpan,trpan,hdpan=run_panic(cost,e,panic_days,panic_pick)
        LINES[cost]={"62":np.array(c62),"W4":np.array([r[0] for r in w4]),"PANIC":np.tile(ep,(30,1))}
        EXPO[cost]={"62":np.array(x62),"W4":np.array([r[2] for r in w4]),"PANIC":np.tile(xpan,(30,1))}
        if cost==0.005:
            EV={"62":ev62,"W4":[r[3] for r in w4],"PANIC":[evpan]*30}
            TR={"62":tr62,"W4":[r[4] for r in w4],"PANIC":[trpan]*30}
            HD={"62":[1 if h>=0 else 0 for h in hd62],"W4":[sum(1 for tr in r[4] if tr['en']<=e<=tr['ex']) for r in w4],
                "PANIC":[sum(1 for h in hdpan if h>=0)]*30}
            print(f"TRADES005 e={days[e]} 62_med_exits={np.median([len(x) for x in tr62]):.0f} "
                  f"W4_med_taken={np.median([r[1] for r in w4]):.0f} PANIC_exits={npan} panic_occ={occ:.4f}")
    return LINES,EXPO,EV,TR,HD,nb,(cands,sig_band,panic_days)

# anchor rerun on original window
LO,_,_,_,_,nb_o,_=build(e_orig)
ok=(abs(np.median(LO[0.0025]["62"][:,-1])-2.9899)<5e-5 and abs(np.median(LO[0.005]["62"][:,-1])-2.3442)<5e-5
    and abs(np.median(LO[0.01]["62"][:,-1])-1.4380)<5e-5
    and abs(np.median(LO[0.005]["W4"][:,-1])-3.7996)<5e-5 and abs(np.median(LO[0.01]["W4"][:,-1])-1.9034)<5e-5
    and nb_o==247 and abs(LO[0.005]["PANIC"][0,-1]-2.0441)<5e-5)
print(f"ANCHOR orig_end={days[e_orig]} 62meds={[round(float(np.median(LO[c]['62'][:,-1])),4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] "
      f"W4_05={np.median(LO[0.005]['W4'][:,-1]):.4f} must=3.7996 W4_1={np.median(LO[0.01]['W4'][:,-1]):.4f} must=1.9034 "
      f"PANIC_05={LO[0.005]['PANIC'][0,-1]:.4f} must=2.0441 band={nb_o} match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)
checks=[("anchor_2081_orig_window",bool(ok))]

# extended window to cutoff
LINES,EXPO,EV,TR,HD,nb,(cands,sig_band,panic_days)=build(e0)
names=["62","W4","PANIC"]
def drets(curve):
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
COMBO={}; EXPO_C={}
for cost in [0.0025,0.005,0.01]:
    COMBO[cost]=np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names],axis=0)) for k in range(30)])
    EXPO_C[cost]=np.mean([EXPO[cost][nm] for nm in names],axis=0)
bench_eq=np.cumprod(1+mret[s0:e0+1])

# ISO weeks for P2 weekly t
_iso=pd.to_datetime(dts).isocalendar(); _key=[f"{y}-{w:02d}" for y,w in zip(_iso.year,_iso.week)]
GROUPS=[];_cur=[0]
for _i in range(1,ND):
    if _key[_i]==_key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur);_cur=[_i]
GROUPS.append(_cur)
def weekly(curves):
    ext=np.hstack([np.ones((len(curves),1)),curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def cell(name,curves):
    fin=curves[:,-1]; ext=np.hstack([np.ones((len(curves),1)),curves])
    mdd=(ext/np.maximum.accumulate(ext,1)-1).min(1)
    we=weekly(bench_eq[None,:])[0]; w=weekly(curves)
    t0=[stats.ttest_1samp(w[k],0).statistic for k in range(len(curves))]
    te=[stats.ttest_rel(w[k],we).statistic for k in range(len(curves))]
    segs=[];yrs=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:,idx[-1]]/base)))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=curves[:,idx[0]-1] if idx[0]>0 else np.ones(len(curves))
        yrs.append(float(np.median(curves[:,idx[-1]]/base)))
    print(f"CELL {name} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} "
          +" ".join(f"y{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={np.median(t0):.3f} wk_tEW_med={np.median(te):.3f} bench_term={bench_eq[-1]:.4f} nweeks={len(GROUPS)}")
for cost in [0.0025,0.005,0.01]:
    for nm in names: cell(f"{nm}_flat{cost}",LINES[cost][nm])
    cell(f"COMBO_flat{cost}",COMBO[cost])

# ---------- rolling 60d metrics ----------
def roll_sum(x,w=60):
    """x (...,ND) daily, window = 60 return-days ending j: sum x[j-59..j], j>=59 -> align j"""
    cs=np.cumsum(x,axis=-1); out=np.full_like(x,np.nan,dtype=float)
    out[...,59:]=cs[...,59:]-np.concatenate([np.zeros(x.shape[:-1]+(1,)),cs[...,:-60]],axis=-1) if False else cs[...,59:]
    # subtract cs[j-60]
    sub=np.zeros_like(cs); sub[...,60:]=cs[...,:-60]
    out=np.full(x.shape,np.nan); out[...,59:]=cs[...,59:]-sub[...,59:]
    return out
def pct_rank(hist,recent):
    hist=np.array([h for h in hist if np.isfinite(h)],dtype=float)
    if len(hist)==0 or not np.isfinite(recent): return float('nan'),len(hist)
    return 100.0*((hist<recent).sum()+0.5*(hist==recent).sum())/len(hist),len(hist)
def qstr(a):
    a=np.array([x for x in a if np.isfinite(x)],dtype=float)
    if len(a)==0: return "NA"
    return (f"p5={np.percentile(a,5):.4f} p25={np.percentile(a,25):.4f} p50={np.percentile(a,50):.4f} "
            f"p75={np.percentile(a,75):.4f} p95={np.percentile(a,95):.4f} mean={a.mean():.4f} sd={a.std(ddof=1):.4f} "
            f"share_pos={np.mean(a>0):.4f}")
hist_ends=np.arange(60,L60-59)  # j<=L60-60
nonov_ends=np.arange(60,L60-59,60)
print(f"HIST60 n_windows={len(hist_ends)} first_end={dts[hist_ends[0]]} last_end={dts[hist_ends[-1]]} "
      f"nonoverlap_n={len(nonov_ends)} nonoverlap_last_end={dts[nonov_ends[-1]]}")

def ret60(curves):
    """curves (30,ND) -> per-seed window ret aligned to end j (j>=60)"""
    out=np.full(curves.shape,np.nan); out[:,60:]=curves[:,60:]/curves[:,:-60]-1; return out
def mdd60(curves):
    out=np.full(curves.shape,np.nan)
    for j in range(60,ND):
        seg=np.hstack([curves[:,j-60:j],curves[:,j:j+1]])  # base..end, 61 pts
        out[:,j]=(seg/np.maximum.accumulate(seg,1)-1).min(1)
    return out

recent={}
for cost in [0.0025,0.005,0.01]:
    for nm in names+["COMBO"]:
        curves=COMBO[cost] if nm=="COMBO" else LINES[cost][nm]
        r=ret60(curves); rmed=np.median(r,axis=0)
        rec=float(rmed[L60]); hist=rmed[hist_ends]; hist_no=rmed[nonov_ends]
        pr,nh=pct_rank(hist,rec); pr_no,_=pct_rank(hist_no,rec)
        expo=(EXPO_C[cost] if nm=="COMBO" else EXPO[cost][nm])
        ex60=np.median(roll_sum(expo)/60,axis=0) if expo.ndim==2 else roll_sum(expo[None,:])[0]/60
        ex_rec=float(ex60[L60]); ex_pr,_=pct_rank(ex60[hist_ends],ex_rec)
        print(f"RET60 cost={cost} leg={nm} recent_med={rec:.4f} recent_p10={np.percentile(r[:,L60],10):.4f} "
              f"recent_p90={np.percentile(r[:,L60],90):.4f} recent_min={r[:,L60].min():.4f} recent_max={r[:,L60].max():.4f} "
              f"hist_pct={pr:.1f} hist_n={nh} hist_nonov_pct={pr_no:.1f} hist {qstr(hist)} "
              f"expo60_med={ex_rec:.4f} expo_hist_pct={ex_pr:.1f} expo_hist_p50={np.nanmedian(ex60[hist_ends]):.4f}")
        if cost==0.005:
            md=mdd60(curves); mdmed=np.median(md,axis=0)
            md_pr,_=pct_rank(mdmed[hist_ends],float(mdmed[L60]))
            print(f"MDD60 leg={nm} recent_med={mdmed[L60]:.4f} recent_worst_seed={md[:,L60].min():.4f} "
                  f"hist_pct={md_pr:.1f} hist {qstr(mdmed[hist_ends])}")
            recent[nm]=dict(ret=rec,pct=pr,expo=ex_rec,expo_pct=ex_pr,mdd=float(mdmed[L60]),mdd_pct=md_pr)
# bench
rb=np.full(ND,np.nan); rb[60:]=bench_eq[60:]/bench_eq[:-60]-1
b_pr,_=pct_rank(rb[hist_ends],float(rb[L60]))
print(f"RET60 leg=BENCH_EW recent={rb[L60]:.4f} hist_pct={b_pr:.1f} hist {qstr(rb[hist_ends])}")
for nm in names+["COMBO"]:
    print(f"EXCESS60 leg={nm} recent_excess_vs_bench={recent[nm]['ret']-rb[L60]:+.4f}")

# turnover / fill / events (cost-independent)
for nm in names:
    evs=EV[nm]
    def stack(key): return np.array([ev[key] for ev in evs])
    entry,exit_,attempt=stack('entry'),stack('exit'),stack('attempt')
    entry_w,exit_w=stack('entry_w'),stack('exit_w')
    defer=stack('exit_defer')
    turn=roll_sum(entry_w+exit_w)          # per seed aligned end j (window j-59..j)
    # note: ret window returns are days j-59..j; events on those days counted
    turn_med=np.median(turn,axis=0)
    att60=roll_sum(attempt); ent60=roll_sum(entry); ex60c=roll_sum(exit_)
    with np.errstate(invalid='ignore',divide='ignore'):
        fill=np.where(att60>0,ent60/np.maximum(att60,1),np.nan)
    fill_med=np.nanmedian(fill,axis=0)
    t_rec=float(turn_med[L60]); t_pr,_=pct_rank(turn_med[hist_ends],t_rec)
    f_rec=float(fill_med[L60]) if np.isfinite(fill_med[L60]) else float('nan')
    f_pr,f_nh=pct_rank(fill_med[hist_ends],f_rec)
    print(f"TURN60 leg={nm} recent_turnover_med={t_rec:.4f} recent_p10={np.percentile(turn[:,L60],10):.4f} "
          f"recent_p90={np.percentile(turn[:,L60],90):.4f} hist_pct={t_pr:.1f} hist {qstr(turn_med[hist_ends])}")
    print(f"FILL60 leg={nm} recent_fill_med={f_rec:.4f} hist_pct={f_pr:.1f} hist_n_valid={f_nh}/{len(hist_ends)} "
          f"hist_zero_attempt_share={np.mean(~np.isfinite(fill_med[hist_ends])):.4f} hist {qstr(fill_med[hist_ends])}")
    print(f"EVENTS60 leg={nm} entries_med={np.median(ent60[:,L60]):.1f} exits_med={np.median(ex60c[:,L60]):.1f} "
          f"attempts_med={np.median(att60[:,L60]):.1f} exit_defer_days_med={np.median(roll_sum(defer)[:,L60]):.1f} "
          f"entries_hist_p50={np.nanmedian(np.median(ent60,axis=0)[hist_ends]):.1f} "
          f"attempts_hist_p50={np.nanmedian(np.median(att60,axis=0)[hist_ends]):.1f}")
    extra={}
    for key in evs[0]:
        if key in ('entry','exit','attempt','entry_w','exit_w','exit_defer'): continue
        v=np.median(roll_sum(stack(key)),axis=0)
        extra[key]=float(v[L60])
    if extra:
        print(f"EVENTS60_EXTRA leg={nm} "+" ".join(f"{k}_med={v:.1f}" for k,v in extra.items()))
    recent[nm].update(turn=t_rec,turn_pct=t_pr,fill=f_rec,fill_pct=f_pr)

# signal supply recent60 vs hist
sig={}
cand_day=np.array([len(cands[s0+i]) if cands[s0+i] is not None else 0 for i in range(ND)],dtype=float)
band_day=np.zeros(ND); 
for t,v in sig_band.items(): band_day[t-s0]=len(v)
panic_trig=np.zeros(ND)
for t in panic_days:
    if s0<=t<=e0: panic_trig[t-s0]=1
gate_open=np.array([bool(above[s0+i-1]) for i in range(ND)],dtype=float)
for lab,arr in [("cand62_pool",cand_day),("w4_band_stocks",band_day),("panic_trigger_days",panic_trig),
                ("gate_open_days",gate_open),("nDN",nDN[s0:e0+1].astype(float))]:
    s60=roll_sum(arr[None,:])[0]
    if lab=="nDN":
        print(f"SIGNAL60 {lab} recent_mean={arr[L60-59:L60+1].mean():.2f} recent_max={arr[L60-59:L60+1].max():.0f} "
              f"hist60_mean_p50={np.nanmedian(s60[hist_ends]/60):.2f}")
    else:
        pr,_=pct_rank(s60[hist_ends],float(s60[L60]))
        print(f"SIGNAL60 {lab} recent_sum={s60[L60]:.0f} hist_pct={pr:.1f} hist {qstr(s60[hist_ends])}")
# open positions at cutoff / trades touching recent60 (0.5%)
for nm in names:
    print(f"OPEN_CUTOFF leg={nm} seeds_holding={sum(1 for h in HD[nm] if h>0)}/30 "
          f"holding_count_med={np.median(HD[nm]):.0f}")
    evs=EV[nm]
    tot={key:float(np.median([ev[key].sum() for ev in evs])) for key in evs[0]}
    print(f"EVENTS_FULL leg={nm} "+" ".join(f"{k}_med={v:.0f}" for k,v in tot.items()))
tt=[tr for tr in TR["PANIC"][0] if tr[1]-s0>L60-60]
print(f"TRADES_RECENT leg=PANIC exits_in_recent={len(tt)} "
      f"{[(dts[tr[0]-s0],dts[tr[1]-s0],round(tr[3]*100,2)) for tr in tt]}")
tt62=[tr for k in range(30) for tr in TR["62"][k] if tr[1]-s0>L60-60]
print(f"TRADES_RECENT leg=62 exits_in_recent_allseeds={len(tt62)} "
      f"net_ret_pct_med={np.median([tr[3]*100 for tr in tt62]) if tt62 else float('nan'):.2f}")
ttw=[tr for k in range(30) for tr in TR["W4"][k] if L60-59<=tr['en']-s0<=L60]
print(f"TRADES_RECENT leg=W4 taken_entry_in_recent_allseeds={len(ttw)} per_seed={len(ttw)/30:.1f} "
      f"net_ret_pct_med={np.median([(tr['r']-0.005)*100 for tr in ttw]):.2f} "
      f"win_share={np.mean([(tr['r']-0.005)>0 for tr in ttw]):.4f}")
# NAV path snapshots recent (seed-median, 0.5%): base, every 10d, end; min/max day
for nm in names+["COMBO"]:
    curves=COMBO[0.005] if nm=="COMBO" else LINES[0.005][nm]
    med=np.median(curves,axis=0); seg=med[L60-60:L60+1]/med[L60-60]
    print(f"NAV60 leg={nm} base={dts[L60-60]} rel_nav "+" ".join(
        f"{dts[L60-60+i]}={seg[i]:.4f}" for i in [0,10,20,30,40,50,60])+
        f" min={seg.min():.4f}@{dts[L60-60+int(seg.argmin())]} max={seg.max():.4f}@{dts[L60-60+int(seg.argmax())]}")
checks.append(("recent60_is_last60",bool(dts[L60]==days[-1] and L60-59>=0)))
checks.append(("hist_no_overlap_recent",bool(hist_ends[-1]==L60-60)))
checks.append(("expo_in_[0,1]",bool(all(EXPO[0.005][nm].min()>=-1e-9 and EXPO[0.005][nm].max()<=1+1e-6 for nm in names))))
checks.append(("turn_fill_finite_or_na",bool(all(np.isfinite(recent[nm]['turn']) for nm in names))))
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2087 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("TRIALS2087 trials=0 frozen 2081/2076 legs/costs/seeds; fixed recent60 vs hist60; no threshold scan; "
      "no rule change; no split-half; no passing verdict (292)")
print("NOTE2087 recent60 only days after 2026-11-30 are beyond 2081 window (count in PANEL line); rest was in "
      "historical sample -> health check not true OOS; hist windows overlap daily (percentile descriptive, "
      "non-overlap appendix printed); turnover approx gross weighted entries+exits ignoring price drift/lot "
      "revaluation; fill defs per leg differ; bench EW no cost; delisting coverage per leg unverified; "
      "daily-rebalance cost unverified; open position at cutoff marked at close, exit cost not yet deducted "
      "for legs still holding (62/PANIC) vs orig-window forced exit.")
for nm,okc in checks: print(f"CHECK {nm} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(v for _,v in checks)} n={len(checks)}")
