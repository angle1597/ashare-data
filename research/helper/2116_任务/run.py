"""2116 shadow-ledger replay of 2112 stop-leg rule. Engine verbatim from 2112 (itself 2091/2086). Original 2112 doc:  2026 decay attribution decision version. Engines/caliber verbatim from 2091/2086 (frozen 62/W4/PANIC, 2021-01-04..2026-11-30, 30 seeds, flat 0.25/0.5/1%, headline 0.5%). Only addition: exact daily 3-way decomposition of 2026 (Jan-Nov, 219d) per leg+combo: r_t = b_t [benchmark full exposure] + (e_t-1)*b_t [exposure] + (r_t-e_t*b_t) [selection/timing residual incl costs]; multiplicative counterfactuals f_bench=prod(1+b), f_expo=prod(1+e*b), f_act=prod(1+r); exposure effect=f_expo/f_bench, selection=f_act/f_expo. Historical Jan-Nov 2021-25 same decomposition; trailing fixed 60/126/252d windows ending 2026-11-30. Decision lines are ONE pre-declared round-number set for future paper checks (no threshold scan, trials=0); applying them to 2026-11-30 is a landing check, not evidence. No pass claim (292, no split-half). 2105 local dir absent, not used (unverified)."""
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

# ---------- 2116: shadow ledger replay of the 2112 stop-leg rule ----------
# Rule verbatim from 2112 (no parameter change, no threshold scan, trials=0):
#  Monthly check on first trading day; indicators = trailing 126/252 trading days ending the
#  PRIOR trading day (no lookahead; 2112 landing used window ending 2026-11-30 for the Dec check).
#  selW = median across 30 seeds of f_act/f_expo over window (0.5% headline; replay repeated per cost).
#  STOP   : sel126<0.94 or sel252<0.96            -> weight 0, shadow (ungated leg) keeps recording
#  HALVE  : sel126<0.98 or sel252<1.00 or f_act126<0.85 -> weight 0.5
#  CONTINUE: otherwise                            -> weight 1
#  RECOVERY from STOP: monthly check sel126>=0.98 -> weight 0.5 for one month (RECOVER state),
#  next monthly check re-evaluated by the normal tiers (interpretation of 2112 text, stated in report).
#  Before first check (252d warmup unavailable) weight=1 ungated. Gated daily return = w*r_leg
#  (rest cash, 0 return); no extra switching cost is specified in 2112 -> none charged (unverified, optimistic).
#  Combo gated = daily-rebalanced EW of gated leg returns. False-kill readout: shadow factor over
#  STOP days/episodes >1 = gain missed by stopping; <1 = loss avoided. Rule was proposed 2026-12
#  after seeing 2026, so this historical replay is in-sample diagnostic, NOT out-of-sample evidence.
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2112_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2116 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
COMBO = {}; CEXPO = {}
for cost in [0.0025, 0.005, 0.01]:
    COMBO[cost] = np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names], axis=0))
                            for k in range(30)])
    CEXPO[cost] = np.mean([EXPO[cost][nm] for nm in names], axis=0)
    curve_stats(f"COMBO_EW_RB_flat{cost}_UNGATED", COMBO[cost])
bench_d = mret[s0:e0+1]
ND = len(dts)
SEL126_STOP, SEL252_STOP, SEL126_HALVE, SEL252_HALVE, FACT126_HALVE = 0.94, 0.96, 0.98, 1.00, 0.85
REENTRY_SEL126 = 0.98
print(f"RULE2116 monthly_first_trading_day indicators_through_prior_day STOP_if sel126<{SEL126_STOP} or sel252<{SEL252_STOP}; "
      f"HALVE_if sel126<{SEL126_HALVE} or sel252<{SEL252_HALVE} or f_act126<{FACT126_HALVE}; "
      f"recovery_from_STOP sel126>={REENTRY_SEL126} then half_one_month; warmup252d_weight1; switch_cost=0_unverified; thresholds_scanned=0")

# monthly check indices: first trading day of month, need 252 trailing days ending prior day
checks_idx = []
seen_month = set()
for i, x in enumerate(dts):
    if x[:7] not in seen_month:
        seen_month.add(x[:7])
        if i >= 252: checks_idx.append(i)
print(f"CHECKS2116 n_monthly_checks={len(checks_idx)} first={dts[checks_idx[0]]} last={dts[checks_idx[-1]]} "
      f"warmup_days_ungated={checks_idx[0]} window={dts[0]}..{dts[-1]} ndays={ND}")

def leg_daily(cost, nm):
    curves = LINES[cost][nm]; expos = EXPO[cost][nm]
    Rr = np.array([drets(curves[k]) for k in range(30)])          # 30 x ND
    Ee = np.clip(expos, 0.0, 1.0)
    log_act = np.hstack([np.zeros((30,1)), np.cumsum(np.log1p(Rr), axis=1)])
    log_expo = np.hstack([np.zeros((30,1)), np.cumsum(np.log1p(Ee*bench_d[None,:]), axis=1)])
    return Rr, log_act, log_expo

def indicators(log_act, log_expo, end):
    """end = last index included. Returns seed-median sel126, sel252, f_act126."""
    out = []
    for Wd in (126, 252):
        la = log_act[:, end+1] - log_act[:, end+1-Wd]
        le = log_expo[:, end+1] - log_expo[:, end+1-Wd]
        out.append((float(np.median(np.exp(la-le))), float(np.median(np.exp(la)))))
    return out[0][0], out[1][0], out[0][1]   # sel126, sel252, f_act126

def normal_tier(sel126, sel252, f126):
    if sel126 < SEL126_STOP or sel252 < SEL252_STOP: return "STOP"
    if sel126 < SEL126_HALVE or sel252 < SEL252_HALVE or f126 < FACT126_HALVE: return "HALVE"
    return "CONTINUE"
W_OF = {"CONTINUE": 1.0, "HALVE": 0.5, "STOP": 0.0, "RECOVER": 0.5}

def replay(cost, nm, verbose=False):
    Rr, log_act, log_expo = leg_daily(cost, nm)
    w_day = np.ones(ND); state = "CONTINUE"
    ledger = []          # (check_idx, sel126, sel252, f126, prev_state, new_state)
    bounds = checks_idx + [ND]
    for ci, cidx in enumerate(checks_idx):
        sel126, sel252, f126 = indicators(log_act, log_expo, cidx-1)
        prev = state
        if state == "STOP":
            state = "RECOVER" if sel126 >= REENTRY_SEL126 else "STOP"
        else:  # CONTINUE / HALVE / RECOVER(one half month done) -> normal tiers
            state = normal_tier(sel126, sel252, f126)
        ledger.append((cidx, sel126, sel252, f126, prev, state))
        w_day[cidx:bounds[ci+1]] = W_OF[state]
        if verbose:
            print(f"LEDGER2116 {nm} check={dts[cidx]} ind_through={dts[cidx-1]} sel126={sel126:.4f} sel252={sel252:.4f} "
                  f"f_act126={f126:.4f} {prev}->{state} w={W_OF[state]:.1f}")
    gated_R = w_day[None,:] * Rr
    gated = np.cumprod(1+gated_R, axis=1)
    ungated = LINES[cost][nm]
    # episodes of STOP (contiguous w==0 runs after warmup)
    episodes = []
    i = 0
    while i < ND:
        if w_day[i] == 0.0:
            j = i
            while j+1 < ND and w_day[j+1] == 0.0: j += 1
            sh = np.exp(log_act[:, j+1]-log_act[:, i])                    # shadow factor per seed
            sh_sel = np.exp((log_act[:, j+1]-log_act[:, i])-(log_expo[:, j+1]-log_expo[:, i]))
            episodes.append(dict(i0=i, i1=j, days=j-i+1, shadow_med=float(np.median(sh)),
                                 shadow_p10=float(np.percentile(sh,10)), shadow_p90=float(np.percentile(sh,90)),
                                 sel_med=float(np.median(sh_sel)), censored=bool(j == ND-1)))
            i = j+1
        else: i += 1
    def shadow_over(mask):
        if mask.sum() == 0: return float("nan"), float("nan")
        sh = np.exp(np.sum(np.log1p(Rr[:, mask]), axis=1))
        return float(np.median(sh)), float((sh > 1).mean())
    stop_mask = w_day == 0.0; halve_mask = (w_day == 0.5)
    # distinguish HALVE vs RECOVER days via ledger states
    rec_mask = np.zeros(ND, bool); halve_only = np.zeros(ND, bool)
    for ci, (cidx, *_r, st) in enumerate([(l[0], l[5]) for l in ledger]):
        seg = slice(cidx, bounds[ci+1])
        if st == "RECOVER": rec_mask[seg] = True
        elif st == "HALVE": halve_only[seg] = True
    n_stop_entries = sum(1 for l in ledger if l[5] == "STOP" and l[4] != "STOP")
    n_halve_entries = sum(1 for l in ledger if l[5] == "HALVE" and l[4] != "HALVE")
    n_recoveries = sum(1 for l in ledger if l[5] == "RECOVER")
    n_restop_after_recover = sum(1 for l in ledger if l[4] == "RECOVER" and l[5] == "STOP")
    months = {s: sum(1 for l in ledger if l[5] == s) for s in W_OF}
    sh_stop, sh_stop_gt1 = shadow_over(stop_mask)
    sh_halve, _ = shadow_over(halve_only); sh_rec, _ = shadow_over(rec_mask)
    ratio = gated[:, -1]/ungated[:, -1]
    res = dict(w_day=w_day, gated=gated, gated_R=gated_R, ledger=ledger, episodes=episodes,
               months=months, n_stop=n_stop_entries, n_halve=n_halve_entries, n_rec=n_recoveries,
               n_restop=n_restop_after_recover, stop_days=int(stop_mask.sum()),
               halve_days=int(halve_only.sum()), rec_days=int(rec_mask.sum()),
               shadow_stop=sh_stop, shadow_stop_gt1=sh_stop_gt1, shadow_halve=sh_halve, shadow_rec=sh_rec,
               ratio_med=float(np.median(ratio)), ratio_p10=float(np.percentile(ratio,10)),
               ratio_p90=float(np.percentile(ratio,90)), gated_gt=float((ratio > 1).mean()),
               final_state=ledger[-1][5], Rr=Rr)
    print(f"SUMMARY2116 cost={cost} {nm} checks={len(ledger)} months_CONT={months['CONTINUE']} HALVE={months['HALVE']} "
          f"STOP={months['STOP']} RECOVER={months['RECOVER']} stop_entries={n_stop_entries} halve_entries={n_halve_entries} "
          f"recoveries={n_recoveries} restop_after_recover={n_restop_after_recover} stop_days={res['stop_days']} "
          f"halve_days={res['halve_days']} rec_days={res['rec_days']} final_state_at_last_check={res['final_state']} "
          f"shadow_factor_stop_days_med={sh_stop:.4f} shadow_stop_seed_gt1_share={sh_stop_gt1:.4f} "
          f"shadow_halve_days_med={sh_halve:.4f} shadow_recover_days_med={sh_rec:.4f} "
          f"gated_over_ungated_med={res['ratio_med']:.4f} p10={res['ratio_p10']:.4f} p90={res['ratio_p90']:.4f} "
          f"gated_gt_ungated_seed_share={res['gated_gt']:.4f}")
    for ep in episodes:
        print(f"EPISODE2116 cost={cost} {nm} stop {dts[ep['i0']]}..{dts[ep['i1']]} days={ep['days']} "
              f"shadow_med={ep['shadow_med']:.4f} shadow_p10={ep['shadow_p10']:.4f} shadow_p90={ep['shadow_p90']:.4f} "
              f"shadow_sel_med={ep['sel_med']:.4f} censored_at_window_end={int(ep['censored'])} "
              f"verdict={'MISSED_GAIN' if ep['shadow_med']>1 else 'AVOIDED_LOSS'}")
    return res

RESULTS = {}
for cost in [0.0025, 0.005, 0.01]:
    for nm in names:
        RESULTS[(cost, nm)] = replay(cost, nm, verbose=(cost == 0.005))
    # gated combo: EW of gated leg returns
    gcombo_R = np.mean([RESULTS[(cost, nm)]["gated_R"] for nm in names], axis=0)
    gcombo = np.cumprod(1+gcombo_R, axis=1)
    RESULTS[(cost, "COMBO")] = dict(gated=gcombo, gated_R=gcombo_R)
    ratio = gcombo[:, -1]/COMBO[cost][:, -1]
    print(f"SUMMARY2116 cost={cost} COMBO gated_over_ungated_med={float(np.median(ratio)):.4f} "
          f"p10={float(np.percentile(ratio,10)):.4f} p90={float(np.percentile(ratio,90)):.4f} "
          f"gated_gt_ungated_seed_share={float((ratio>1).mean()):.4f}")
    for nm in names + ["COMBO"]:
        curve_stats(f"GATED_{nm}_flat{cost}", RESULTS[(cost, nm)]["gated"])

# landing anchor: indicators ending 2026-11-30 must match 2112 LANDING2112 (0.5%)
print("LANDING2116 indicators ending 2026-11-30 (for Dec check, not applied inside window):")
landing = {}
for nm in names:
    _, la, le = leg_daily(0.005, nm)
    landing[nm] = indicators(la, le, ND-1)
    print(f"LANDING2116 {nm} sel126={landing[nm][0]:.4f} sel252={landing[nm][1]:.4f} f_act126={landing[nm][2]:.4f} "
          f"tier={normal_tier(*landing[nm])}")

checks = []
checks.append(("anchor_2112_ungated", bool(
    abs(np.median(LINES[0.005]["62"][:,-1])-2.3442) < 5e-5 and
    abs(np.median(LINES[0.005]["W4"][:,-1])-3.7996) < 5e-5 and
    abs(LINES[0.005]["PANIC"][0,-1]-2.0441) < 5e-5 and
    abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5 and nb == 247)))
checks.append(("landing_matches_2112", bool(
    abs(landing["62"][0]-0.9678) < 5e-5 and abs(landing["62"][1]-0.8752) < 5e-5 and
    abs(landing["W4"][0]-0.7738) < 5e-5 and abs(landing["W4"][1]-0.9483) < 5e-5 and
    abs(landing["PANIC"][0]-0.8818) < 5e-5 and abs(landing["PANIC"][1]-0.8780) < 5e-5)))
checks.append(("weights_in_0_half_1", bool(all(
    set(np.unique(RESULTS[(c, nm)]["w_day"])) <= {0.0, 0.5, 1.0} for c in [0.0025,0.005,0.01] for nm in names))))
checks.append(("months_sum_to_checks", bool(all(
    sum(RESULTS[(c, nm)]["months"].values()) == len(checks_idx) for c in [0.0025,0.005,0.01] for nm in names))))
checks.append(("episode_days_sum_to_stop_days", bool(all(
    sum(ep["days"] for ep in RESULTS[(c, nm)]["episodes"]) == RESULTS[(c, nm)]["stop_days"]
    for c in [0.0025,0.005,0.01] for nm in names))))
checks.append(("stop_entries_eq_episodes", bool(all(
    RESULTS[(c, nm)]["n_stop"] == len(RESULTS[(c, nm)]["episodes"]) for c in [0.0025,0.005,0.01] for nm in names))))
# identity: log(gated/ungated) == sum log((1+w r)/(1+r)) per seed
_id = 0.0
for nm in names:
    res = RESULTS[(0.005, nm)]
    lhs = np.log(res["gated"][:, -1]/LINES[0.005][nm][:, -1])
    rhs = np.sum(np.log1p(res["w_day"][None,:]*res["Rr"]) - np.log1p(res["Rr"]), axis=1)
    _id = max(_id, float(np.abs(lhs-rhs).max()))
checks.append(("gated_log_identity", bool(_id < 1e-10)))
print(f"IDENTITY2116 gated_log_max_err={_id:.3e}")
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0 thresholds_scanned=0")
