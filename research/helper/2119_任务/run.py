"""2119 stop-weight three-way adjudication (stop_w=0/0.5/1) on 2116 replay framework. Engine head verbatim from 2116 run.py (itself 2112/2091/2086); only STOP-state weight varies, state path/discriminant unchanged, no threshold scan. Original 2112 doc:  2026 decay attribution decision version. Engines/caliber verbatim from 2091/2086 (frozen 62/W4/PANIC, 2021-01-04..2026-11-30, 30 seeds, flat 0.25/0.5/1%, headline 0.5%). Only addition: exact daily 3-way decomposition of 2026 (Jan-Nov, 219d) per leg+combo: r_t = b_t [benchmark full exposure] + (e_t-1)*b_t [exposure] + (r_t-e_t*b_t) [selection/timing residual incl costs]; multiplicative counterfactuals f_bench=prod(1+b), f_expo=prod(1+e*b), f_act=prod(1+r); exposure effect=f_expo/f_bench, selection=f_act/f_expo. Historical Jan-Nov 2021-25 same decomposition; trailing fixed 60/126/252d windows ending 2026-11-30. Decision lines are ONE pre-declared round-number set for future paper checks (no threshold scan, trials=0); applying them to 2026-11-30 is a landing check, not evidence. No pass claim (292, no split-half). 2105 local dir absent, not used (unverified)."""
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

# ---------- 2119: stop-weight three-way adjudication on the 2116 replay ----------
# Task-specified comparison ONLY (no discriminant/threshold scan, trials=0 for thresholds;
# the three stop weights 0/0.5/1 are the task's pre-declared arms, not a scanned grid):
#  Arm STOP0   (retain)      : STOP-state months weight 0   (=2116 gated, anchor)
#  Arm STOP05  (half instead): STOP-state months weight 0.5
#  Arm STOP1   (no stop)     : STOP-state months weight 1
# Everything else identical to 2116: discriminant (STOP sel126<0.94 or sel252<0.96;
# HALVE sel126<0.98 or sel252<1.00 or f_act126<0.85 -> 0.5; else CONTINUE 1; recovery
# from STOP sel126>=0.98 -> RECOVER 0.5 one month), monthly first-trading-day checks,
# indicators through prior day from the SHADOW (ungated) leg, 252d warmup weight 1,
# gated daily return w*r_leg (rest cash 0), no switching cost (2112 unspecified,
# unverified, optimistic), combo = daily-rebalanced EW of gated leg returns.
# Because indicators come from the shadow leg, the state path is identical across arms;
# only the weight applied in STOP months differs. STOP1 is therefore NOT fully ungated
# (HALVE/RECOVER months stay 0.5); fully-ungated terminals are printed as anchors only.
# False-kill readout (2116 definition, pre-declared): a STOP episode (contiguous STOP
# months) with shadow factor seed-median >1 = MISSED_GAIN (false kill), <1 = AVOIDED_LOSS.
# Episode set/counts are thus identical across arms by construction; what changes is the
# forgone factor over STOP days = shadow factor / applied factor (per seed, median).
# Rule proposed 2026-12 after seeing 2026: in-sample diagnostic, NOT out-of-sample.
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2116_任务", "run.py")]:
    if os.path.exists(_p):
        _h = hashlib.sha256()
        with open(_p, "rb") as _f:
            for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
        print(f"MANIFEST2119 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={os.path.normpath(_p)}")
    else:
        print(f"MANIFEST2119 missing_unverified path={os.path.normpath(_p)}")

names = ["62", "W4", "PANIC"]
STOP_WS = [0.0, 0.5, 1.0]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
COMBO = {}
for cost in [0.0025, 0.005, 0.01]:
    COMBO[cost] = np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names], axis=0))
                            for k in range(30)])
    curve_stats(f"COMBO_EW_RB_flat{cost}_UNGATED", COMBO[cost])
bench_d = mret[s0:e0+1]
ND = len(dts)
SEL126_STOP, SEL252_STOP, SEL126_HALVE, SEL252_HALVE, FACT126_HALVE = 0.94, 0.96, 0.98, 1.00, 0.85
REENTRY_SEL126 = 0.98
print(f"RULE2119 arms_stop_w={STOP_WS} discriminant_unchanged_from_2116 STOP_if sel126<{SEL126_STOP} or sel252<{SEL252_STOP}; "
      f"HALVE_if sel126<{SEL126_HALVE} or sel252<{SEL252_HALVE} or f_act126<{FACT126_HALVE} w=0.5; CONTINUE w=1; "
      f"recovery_from_STOP sel126>={REENTRY_SEL126} then RECOVER w=0.5_one_month; warmup252d_weight1; "
      f"switch_cost=0_unverified; thresholds_scanned=0")

checks_idx = []
seen_month = set()
for i, x in enumerate(dts):
    if x[:7] not in seen_month:
        seen_month.add(x[:7])
        if i >= 252: checks_idx.append(i)
print(f"CHECKS2119 n_monthly_checks={len(checks_idx)} first={dts[checks_idx[0]]} last={dts[checks_idx[-1]]} "
      f"warmup_days_ungated={checks_idx[0]} window={dts[0]}..{dts[-1]} ndays={ND}")

def leg_daily(cost, nm):
    curves = LINES[cost][nm]; expos = EXPO[cost][nm]
    Rr = np.array([drets(curves[k]) for k in range(30)])
    Ee = np.clip(expos, 0.0, 1.0)
    log_act = np.hstack([np.zeros((30,1)), np.cumsum(np.log1p(Rr), axis=1)])
    log_expo = np.hstack([np.zeros((30,1)), np.cumsum(np.log1p(Ee*bench_d[None,:]), axis=1)])
    return Rr, log_act, log_expo

def indicators(log_act, log_expo, end):
    out = []
    for Wd in (126, 252):
        la = log_act[:, end+1] - log_act[:, end+1-Wd]
        le = log_expo[:, end+1] - log_expo[:, end+1-Wd]
        out.append((float(np.median(np.exp(la-le))), float(np.median(np.exp(la)))))
    return out[0][0], out[1][0], out[0][1]

def normal_tier(sel126, sel252, f126):
    if sel126 < SEL126_STOP or sel252 < SEL252_STOP: return "STOP"
    if sel126 < SEL126_HALVE or sel252 < SEL252_HALVE or f126 < FACT126_HALVE: return "HALVE"
    return "CONTINUE"

def mdd_of(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return (ext/np.maximum.accumulate(ext,1)-1).min(1)

def replay(cost, nm, stop_w):
    Rr, log_act, log_expo = leg_daily(cost, nm)
    W_OF = {"CONTINUE": 1.0, "HALVE": 0.5, "STOP": stop_w, "RECOVER": 0.5}
    w_day = np.ones(ND); state = "CONTINUE"; state_day = ["CONTINUE"]*ND
    ledger = []; bounds = checks_idx + [ND]
    for ci, cidx in enumerate(checks_idx):
        sel126, sel252, f126 = indicators(log_act, log_expo, cidx-1)
        prev = state
        if state == "STOP":
            state = "RECOVER" if sel126 >= REENTRY_SEL126 else "STOP"
        else:
            state = normal_tier(sel126, sel252, f126)
        ledger.append((cidx, sel126, sel252, f126, prev, state))
        w_day[cidx:bounds[ci+1]] = W_OF[state]
        for t in range(cidx, bounds[ci+1]): state_day[t] = state
    gated_R = w_day[None,:] * Rr
    gated = np.cumprod(1+gated_R, axis=1)
    ungated = LINES[cost][nm]
    stop_mask = np.array([s == "STOP" for s in state_day])
    # STOP episodes: contiguous STOP-state runs (same definition all arms)
    episodes = []; i = 0
    while i < ND:
        if stop_mask[i]:
            j = i
            while j+1 < ND and stop_mask[j+1]: j += 1
            sh = np.exp(log_act[:, j+1]-log_act[:, i])
            sh_sel = np.exp((log_act[:, j+1]-log_act[:, i])-(log_expo[:, j+1]-log_expo[:, i]))
            applied = np.prod(1+stop_w*Rr[:, i:j+1], axis=1)
            episodes.append(dict(i0=i, i1=j, days=j-i+1, shadow_med=float(np.median(sh)),
                                 shadow_p10=float(np.percentile(sh,10)), shadow_p90=float(np.percentile(sh,90)),
                                 sel_med=float(np.median(sh_sel)), applied_med=float(np.median(applied)),
                                 censored=bool(j == ND-1)))
            i = j+1
        else: i += 1
    sh_stop = np.exp(np.sum(np.log1p(Rr[:, stop_mask]), axis=1)) if stop_mask.any() else np.ones(30)
    ap_stop = np.prod(1+stop_w*Rr[:, stop_mask], axis=1) if stop_mask.any() else np.ones(30)
    ratio = gated[:, -1]/ungated[:, -1]
    months = {s: sum(1 for l in ledger if l[5] == s) for s in W_OF}
    res = dict(w_day=w_day, state_day=state_day, gated=gated, gated_R=gated_R, ledger=ledger,
               episodes=episodes, months=months, stop_days=int(stop_mask.sum()),
               n_stop=sum(1 for l in ledger if l[5] == "STOP" and l[4] != "STOP"),
               missed=sum(1 for ep in episodes if ep["shadow_med"] > 1),
               avoided=sum(1 for ep in episodes if ep["shadow_med"] <= 1),
               missed_censored=sum(1 for ep in episodes if ep["shadow_med"] > 1 and ep["censored"]),
               avoided_censored=sum(1 for ep in episodes if ep["shadow_med"] <= 1 and ep["censored"]),
               shadow_stop_med=float(np.median(sh_stop)), applied_stop_med=float(np.median(ap_stop)),
               forgone_med=float(np.median(sh_stop/ap_stop)),
               ratio_med=float(np.median(ratio)), ratio_p10=float(np.percentile(ratio,10)),
               ratio_p90=float(np.percentile(ratio,90)), gated_gt=float((ratio > 1).mean()),
               term_med=float(np.median(gated[:, -1])),
               mdd_med=float(np.median(mdd_of(gated))), mdd_worst=float(mdd_of(gated).min()), Rr=Rr)
    print(f"SUMMARY2119 cost={cost} {nm} stop_w={stop_w} checks={len(ledger)} months_CONT={months['CONTINUE']} "
          f"HALVE={months['HALVE']} STOP={months['STOP']} RECOVER={months['RECOVER']} stop_entries={res['n_stop']} "
          f"episodes={len(episodes)} missed_gain_eps={res['missed']} avoided_loss_eps={res['avoided']} "
          f"missed_censored={res['missed_censored']} avoided_censored={res['avoided_censored']} stop_days={res['stop_days']} "
          f"shadow_stop_factor_med={res['shadow_stop_med']:.4f} applied_stop_factor_med={res['applied_stop_med']:.4f} "
          f"forgone_shadow_over_applied_med={res['forgone_med']:.4f} term_med={res['term_med']:.4f} "
          f"mdd_med={res['mdd_med']:.4f} mdd_worst={res['mdd_worst']:.4f} "
          f"over_ungated_med={res['ratio_med']:.4f} p10={res['ratio_p10']:.4f} p90={res['ratio_p90']:.4f} "
          f"gt_ungated_seed_share={res['gated_gt']:.4f}")
    return res

RESULTS = {}
for cost in [0.0025, 0.005, 0.01]:
    for stop_w in STOP_WS:
        for nm in names:
            RESULTS[(cost, stop_w, nm)] = replay(cost, nm, stop_w)
        gcombo_R = np.mean([RESULTS[(cost, stop_w, nm)]["gated_R"] for nm in names], axis=0)
        gcombo = np.cumprod(1+gcombo_R, axis=1)
        ratio = gcombo[:, -1]/COMBO[cost][:, -1]
        RESULTS[(cost, stop_w, "COMBO")] = dict(
            gated=gcombo, gated_R=gcombo_R, term_med=float(np.median(gcombo[:, -1])),
            mdd_med=float(np.median(mdd_of(gcombo))), mdd_worst=float(mdd_of(gcombo).min()),
            ratio_med=float(np.median(ratio)), ratio_p10=float(np.percentile(ratio,10)),
            ratio_p90=float(np.percentile(ratio,90)), gated_gt=float((ratio > 1).mean()),
            missed=sum(RESULTS[(cost, stop_w, nm)]["missed"] for nm in names),
            episodes=sum(len(RESULTS[(cost, stop_w, nm)]["episodes"]) for nm in names))
        print(f"SUMMARY2119 cost={cost} COMBO stop_w={stop_w} episodes_3legs={RESULTS[(cost, stop_w, 'COMBO')]['episodes']} "
              f"missed_gain_eps_3legs={RESULTS[(cost, stop_w, 'COMBO')]['missed']} "
              f"term_med={RESULTS[(cost, stop_w, 'COMBO')]['term_med']:.4f} "
              f"mdd_med={RESULTS[(cost, stop_w, 'COMBO')]['mdd_med']:.4f} mdd_worst={RESULTS[(cost, stop_w, 'COMBO')]['mdd_worst']:.4f} "
              f"over_ungated_med={RESULTS[(cost, stop_w, 'COMBO')]['ratio_med']:.4f} "
              f"p10={RESULTS[(cost, stop_w, 'COMBO')]['ratio_p10']:.4f} p90={RESULTS[(cost, stop_w, 'COMBO')]['ratio_p90']:.4f} "
              f"gt_ungated_seed_share={RESULTS[(cost, stop_w, 'COMBO')]['gated_gt']:.4f}")
        for nm in names + ["COMBO"]:
            curve_stats(f"STOPW{stop_w}_{nm}_flat{cost}", RESULTS[(cost, stop_w, nm)]["gated"])

# episodes at headline cost, applied factor under each arm (segments identical)
for nm in names:
    base = RESULTS[(0.005, 0.0, nm)]
    for k, ep in enumerate(base["episodes"]):
        aps = [RESULTS[(0.005, w, nm)]["episodes"][k]["applied_med"] for w in STOP_WS]
        print(f"EPISODE2119 cost=0.005 {nm} stop {dts[ep['i0']]}..{dts[ep['i1']]} days={ep['days']} "
              f"shadow_med={ep['shadow_med']:.4f} shadow_p10={ep['shadow_p10']:.4f} shadow_p90={ep['shadow_p90']:.4f} "
              f"shadow_sel_med={ep['sel_med']:.4f} applied_med_w0={aps[0]:.4f} w05={aps[1]:.4f} w1={aps[2]:.4f} "
              f"censored_at_window_end={int(ep['censored'])} "
              f"verdict={'MISSED_GAIN' if ep['shadow_med']>1 else 'AVOIDED_LOSS'}")

# tradeoff readout per cost/leg+combo: how much of STOP1-vs-STOP0 log-terminal gap the
# half arm recovers, and how much of STOP0-vs-STOP1 median-MDD improvement it retains.
for cost in [0.0025, 0.005, 0.01]:
    for nm in names + ["COMBO"]:
        r0, r5, r1 = (RESULTS[(cost, w, nm)] for w in STOP_WS)
        dlog = np.log(r1["term_med"]) - np.log(r0["term_med"])
        rec = (np.log(r5["term_med"]) - np.log(r0["term_med"]))/dlog if abs(dlog) > 1e-12 else float("nan")
        dmdd = r0["mdd_med"] - r1["mdd_med"]   # >0 means stopping improved (less negative) MDD
        ret = (r5["mdd_med"] - r1["mdd_med"])/dmdd if abs(dmdd) > 1e-12 else float("nan")
        print(f"TRADEOFF2119 cost={cost} {nm} term_med_w0={r0['term_med']:.4f} w05={r5['term_med']:.4f} w1={r1['term_med']:.4f} "
              f"mdd_med_w0={r0['mdd_med']:.4f} w05={r5['mdd_med']:.4f} w1={r1['mdd_med']:.4f} "
              f"half_logterm_recovery_share={rec:.4f} half_mdd_improvement_retained_share={ret:.4f}")

print("LANDING2119 indicators ending 2026-11-30 (for Dec check, not applied inside window):")
landing = {}
for nm in names:
    _, la, le = leg_daily(0.005, nm)
    landing[nm] = indicators(la, le, ND-1)
    print(f"LANDING2119 {nm} sel126={landing[nm][0]:.4f} sel252={landing[nm][1]:.4f} f_act126={landing[nm][2]:.4f} "
          f"tier={normal_tier(*landing[nm])}")

checks = []
checks.append(("anchor_2112_ungated", bool(
    abs(np.median(LINES[0.005]["62"][:,-1])-2.3442) < 5e-5 and
    abs(np.median(LINES[0.005]["W4"][:,-1])-3.7996) < 5e-5 and
    abs(LINES[0.005]["PANIC"][0,-1]-2.0441) < 5e-5 and
    abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5 and nb == 247)))
checks.append(("stopw0_replicates_2116_gated_0.5pct", bool(
    abs(RESULTS[(0.005,0.0,"62")]["term_med"]-1.6023) < 5e-5 and
    abs(RESULTS[(0.005,0.0,"W4")]["term_med"]-3.2780) < 5e-5 and
    abs(RESULTS[(0.005,0.0,"PANIC")]["term_med"]-1.6972) < 5e-5 and
    abs(RESULTS[(0.005,0.0,"COMBO")]["term_med"]-2.2409) < 5e-5)))
checks.append(("landing_matches_2112", bool(
    abs(landing["62"][0]-0.9678) < 5e-5 and abs(landing["62"][1]-0.8752) < 5e-5 and
    abs(landing["W4"][0]-0.7738) < 5e-5 and abs(landing["W4"][1]-0.9483) < 5e-5 and
    abs(landing["PANIC"][0]-0.8818) < 5e-5 and abs(landing["PANIC"][1]-0.8780) < 5e-5)))
checks.append(("state_path_identical_across_arms", bool(all(
    RESULTS[(c,w,nm)]["state_day"] == RESULTS[(c,0.0,nm)]["state_day"] and
    [l[5] for l in RESULTS[(c,w,nm)]["ledger"]] == [l[5] for l in RESULTS[(c,0.0,nm)]["ledger"]]
    for c in [0.0025,0.005,0.01] for w in STOP_WS for nm in names))))
checks.append(("weights_differ_only_on_stop_days", bool(all(
    np.allclose(RESULTS[(c,w,nm)]["w_day"][np.array(RESULTS[(c,w,nm)]["state_day"]) != "STOP"],
                RESULTS[(c,0.0,nm)]["w_day"][np.array(RESULTS[(c,0.0,nm)]["state_day"]) != "STOP"]) and
    np.allclose(RESULTS[(c,w,nm)]["w_day"][np.array(RESULTS[(c,w,nm)]["state_day"]) == "STOP"], w)
    for c in [0.0025,0.005,0.01] for w in STOP_WS for nm in names))))
checks.append(("months_episodes_accounting", bool(all(
    sum(RESULTS[(c,w,nm)]["months"].values()) == len(checks_idx) and
    sum(ep["days"] for ep in RESULTS[(c,w,nm)]["episodes"]) == RESULTS[(c,w,nm)]["stop_days"] and
    RESULTS[(c,w,nm)]["n_stop"] == len(RESULTS[(c,w,nm)]["episodes"]) and
    RESULTS[(c,w,nm)]["missed"] + RESULTS[(c,w,nm)]["avoided"] == len(RESULTS[(c,w,nm)]["episodes"])
    for c in [0.0025,0.005,0.01] for w in STOP_WS for nm in names))))
checks.append(("missed_counts_identical_across_arms", bool(all(
    RESULTS[(c,w,nm)]["missed"] == RESULTS[(c,0.0,nm)]["missed"]
    for c in [0.0025,0.005,0.01] for w in STOP_WS for nm in names))))
_id = 0.0
for w in STOP_WS:
    for nm in names:
        res = RESULTS[(0.005, w, nm)]
        lhs = np.log(res["gated"][:, -1]/LINES[0.005][nm][:, -1])
        rhs = np.sum(np.log1p(res["w_day"][None,:]*res["Rr"]) - np.log1p(res["Rr"]), axis=1)
        _id = max(_id, float(np.abs(lhs-rhs).max()))
checks.append(("gated_log_identity_all_arms", bool(_id < 1e-10)))
print(f"IDENTITY2119 gated_log_max_err={_id:.3e}")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} thresholds_scanned=0 stop_w_arms={STOP_WS}")
