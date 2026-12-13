"""2081: 2025-09 W40 second-peak daily decomposition vs W37 (descriptive); 2076 engine+section frozen verbatim, 2081 section appended before checks.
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

# ---------- 2031: weekly excess variance decomposition ----------
# Benchmark: main-board EW daily ret mret (2019 caliber), weekly Rb.
# Per leg l, seed k, week w: R_l=leg weekly ret, ebar=mean daily invested fraction
#   in week, sleeve=R_l/ebar (ebar=0 -> sleeve:=Rb, then A=-Rb,S=I=0).
# Brinson 3-term identity per leg: R_l-Rb = A+S+I with
#   A=(ebar-1)*Rb        exposure shortfall / cash drag
#   S=sleeve-Rb          selection deviation (full-exposure scale)
#   I=(ebar-1)*(sleeve-Rb) interaction
# Combo terms = mean over 3 legs (daily-rebalanced EW combo, 2019 main caliber).
# E_dec=A+S+I=mean(R_l)-Rb; E_act=combo_RB weekly-Rb; resid=E_act-E_dec
#   (daily-rebalance compounding vs mean of leg weekly rets).
# Var(E_act)=Var(A)+Var(S)+Var(I)+2Cov(A,S)+2Cov(A,I)+2Cov(S,I)
#             +Var(resid)+2Cov(E_dec,resid)   [ddof=1, identity must close]
def drets(curve):
    ext=np.concatenate([[1.0],curve]); return ext[1:]/ext[:-1]-1
# NOTE deviation from 2019 frozen grouping: calendar-year+ISO-week label merges
# Jan and Dec days of same ISO week number into one "week" (return ~ full year),
# breaking any variance identity. 2031 uses ISO year+week, chronological groups.
_iso=pd.to_datetime(dts).isocalendar(); _key=[f"{y}-{w:02d}" for y,w in zip(_iso.year,_iso.week)]
GROUPS=[]; _cur=[0]
for _i in range(1,len(dts)):
    if _key[_i]==_key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur=[_i]
GROUPS.append(_cur)
print(f"GROUPING2031 ISO-year-week chronological ngroups={len(GROUPS)} (2019 frozen label grouping had 302 merged Jan/Dec weeks; deviation noted)")
eqw=np.cumprod(1+mret[s0:e0+1]); Rb=weekly(eqw[None,:])[0]
wk_lab=[_key[g[0]] for g in GROUPS]
print(f"WEEKS n={len(GROUPS)} first={wk_lab[0]} last={wk_lab[-1]} bench_term={eqw[-1]:.4f} "
      f"bench_wk_mean_bps={Rb.mean()*1e4:.1f} bench_wk_sd_bps={Rb.std(ddof=1)*1e4:.1f}")
names=["62","W4","PANIC"]
def decomp(cost, wk_idx=None):
    """per-seed decomposition dict of arrays (30, nweeks_sel)"""
    idx=np.arange(len(GROUPS)) if wk_idx is None else np.array(wk_idx)
    rb=Rb[idx]; out={k:[] for k in ["A","S","I","Edec","Eact","resid","Ssc"]}
    expo_leg={nm:[] for nm in names}
    for k in range(30):
        A=np.zeros(len(idx)); S=np.zeros(len(idx)); I=np.zeros(len(idx)); Ssc=np.zeros(len(idx))
        leg_wk=[]
        for nm in names:
            Rl=weekly(LINES[cost][nm][k][None,:])[0][idx]
            eb=np.array([EXPO[cost][nm][k][g].mean() for g in GROUPS])[idx]
            expo_leg[nm].append(eb)
            sleeve=np.where(eb>1e-9, Rl/np.maximum(eb,1e-9), rb)
            A+=(eb-1)*rb/3; S+=(sleeve-rb)/3; I+=(eb-1)*(sleeve-rb)/3
            Ssc+=(Rl-eb*rb)/3; leg_wk.append(Rl)
        rets=[drets(LINES[cost][nm][k]) for nm in names]
        comb=np.cumprod(1+np.mean(rets,axis=0))
        eact=weekly(comb[None,:])[0][idx]-rb
        edec=np.mean(leg_wk,axis=0)-rb
        out["A"].append(A); out["S"].append(S); out["I"].append(I); out["Ssc"].append(Ssc)
        out["Edec"].append(edec); out["Eact"].append(eact); out["resid"].append(eact-edec)
    return {k:np.array(v) for k,v in out.items()}, {nm:np.array(v) for nm,v in expo_leg.items()}, rb
def var_parts(d):
    """per-seed variance shares (%) of Var(Eact) + sds/means; returns dict of (30,) arrays"""
    A,S,I,E,R=d["A"],d["S"],d["I"],d["Eact"],d["resid"]; Ed=d["Edec"]
    def var(x): return x.var(axis=1,ddof=1)
    def cov(x,y): return np.array([np.cov(x[k],y[k],ddof=1)[0,1] for k in range(len(x))])
    tot=var(E)
    parts=dict(varA=var(A),varS=var(S),varI=var(I),covAS2=2*cov(A,S),covAI2=2*cov(A,I),
               covSI2=2*cov(S,I),resid_blk=var(R)+2*cov(Ed,R),varE=tot,
               varSsc=var(d["Ssc"]),covA_Ssc2=2*cov(A,d["Ssc"]))
    parts["identity_resid"]=tot-(parts["varA"]+parts["varS"]+parts["varI"]+parts["covAS2"]
        +parts["covAI2"]+parts["covSI2"]+parts["resid_blk"])
    for k in list(parts):
        if k.startswith(("var","cov","resid_blk")) and k!="varE":
            parts[k+"_share"]=parts[k]/tot*100
    return parts
def med3(x): return f"{np.median(x):.2f}(p10 {np.percentile(x,10):.2f}/p90 {np.percentile(x,90):.2f})"
# ---------- 2036: yearly / gate-closed attribution of A (2031 caliber, descriptive) ----------
# A=(ebar-1)*Rb weekly combo (mean of 3 legs). Yearly: within-year Var(A)/Var(Eact)
# share + A mean/sd + combo expo + bench sd + share of pooled A sum-of-squares (SS).
# Pooled Var(A) split: within-year SS vs between-year-mean SS (per seed).
# Gate: 62 gate above[t-1] (lvl>MA20, known before day t; cands use above[t-1]).
# Week gate-closed share = fraction of its days with gate closed; classes:
# closed-majority (>0.5), open-majority (<=0.5); also fully-closed weeks count.
# Subset Var(A)/Var(Eact) is within-subset share (denominator changes; labelled).
checks=[]
d,expo_leg,rb=decomp(0.005); p=var_parts(d)
comb=np.array([np.cumprod(1+np.mean([drets(LINES[0.005][nm][k]) for nm in names],axis=0)) for k in range(30)])
curve_stats("COMBO_EW_RB_flat0.005",comb)
for cost in [0.0025,0.01]:
    dd,ee,rr=decomp(cost); pp=var_parts(dd)
    print(f"ALLCOST cost={cost} share_varA={med3(pp['varA_share'])} A_mean_bps_med={np.median(dd['A'].mean(1))*1e4:.1f} combo_expo={np.mean([ee[nm].mean() for nm in names]):.4f}")
print(f"ALL05 nwk={len(GROUPS)} share_varA={med3(p['varA_share'])} share_varSsc={med3(p['varSsc_share'])} "
      f"A_mean_bps_med={np.median(d['A'].mean(1))*1e4:.1f} A_sd_bps={med3(d['A'].std(1,ddof=1)*1e4)} "
      f"TE_sd_bps={med3(np.sqrt(p['varE'])*1e4)} bench_sd_bps={rb.std(ddof=1)*1e4:.1f} "
      f"combo_expo={np.mean([expo_leg[nm].mean() for nm in names]):.4f} "
      +" ".join(f"{nm}_expo={expo_leg[nm].mean():.4f}" for nm in names))
idmax=float(np.abs(d["Edec"]-(d["A"]+d["S"]+d["I"])).max())
print(f"IDENTITY05 max|Edec-(A+S+I)|={idmax:.3e} var_id_rel={np.abs(p['identity_resid']/p['varE']).max():.3e}")
checks.append(("anchor_2019",bool(ok))); checks.append(("identity_0.005",idmax<1e-12 and np.abs(p['identity_resid']/p['varE']).max()<1e-9))
wk_year=np.array([int(dts[g[0]][:4]) for g in GROUPS])
# pooled SS decomposition by year (per seed, A demeaned pooled)
A=d["A"]; SS_tot=((A-A.mean(1,keepdims=True))**2).sum(1)
ss_within=np.zeros(30); ss_between=np.zeros(30)
for y in range(2021,2027):
    idx=np.where(wk_year==y)[0]; Ay=A[:,idx]
    ss_within+=((Ay-Ay.mean(1,keepdims=True))**2).sum(1)
    ss_between+=len(idx)*(Ay.mean(1)-A.mean(1))**2
print(f"SS_SPLIT within_year_share%={med3(ss_within/SS_tot*100)} between_year_mean_share%={med3(ss_between/SS_tot*100)}")
checks.append(("ss_split_closes",bool(np.abs(ss_within+ss_between-SS_tot).max()/SS_tot.max()<1e-9)))
for y in range(2021,2027):
    idx=np.where(wk_year==y)[0]
    dd,ee,rr=decomp(0.005,idx); pp=var_parts(dd)
    ss_y=((dd["A"]-A.mean(1,keepdims=True))**2).sum(1)/SS_tot*100
    print(f"YEAR {y} nwk={len(idx)} combo_expo={np.mean([ee[nm].mean() for nm in names]):.4f} "
          +" ".join(f"{nm}_expo={ee[nm].mean():.4f}" for nm in names)+
          f" A_mean_bps_med={np.median(dd['A'].mean(1))*1e4:.1f} A_sd_bps={med3(dd['A'].std(1,ddof=1)*1e4)} "
          f"share_varA%={med3(pp['varA_share'])} share_varSsc%={med3(pp['varSsc_share'])} "
          f"TE_sd_bps_med={np.median(np.sqrt(pp['varE']))*1e4:.1f} bench_sd_bps={rr.std(ddof=1)*1e4:.1f} "
          f"bench_mean_bps={rr.mean()*1e4:.1f} SS_share_of_pooled_A%={med3(ss_y)} nwk_share%={len(idx)/len(GROUPS)*100:.2f}")
for lab,y0,y1 in [("2021-23",2021,2023),("2024-26",2024,2026)]:
    idx=np.where((wk_year>=y0)&(wk_year<=y1))[0]
    dd,ee,rr=decomp(0.005,idx); pp=var_parts(dd)
    print(f"SEG {lab} nwk={len(idx)} combo_expo={np.mean([ee[nm].mean() for nm in names]):.4f} "
          f"A_mean_bps_med={np.median(dd['A'].mean(1))*1e4:.1f} share_varA%={med3(pp['varA_share'])} "
          f"bench_sd_bps={rr.std(ddof=1)*1e4:.1f}")
# gate classes (weekly)
gate_day=np.array([bool(above[s0+i-1]) for i in range(e0-s0+1)])  # gate known before day
wk_closed_frac=np.array([1-gate_day[g].mean() for g in GROUPS])
print(f"GATE days_closed={int((~gate_day).sum())}/{len(gate_day)} share={np.mean(~gate_day):.4f} "
      f"wk_fully_closed={int((wk_closed_frac==1).sum())} wk_closed_majority={int((wk_closed_frac>0.5).sum())} "
      f"wk_open_majority={int((wk_closed_frac<=0.5).sum())} wk_fully_open={int((wk_closed_frac==0).sum())}")
for lab,idx in [("gate_closed_majority",np.where(wk_closed_frac>0.5)[0]),
                ("gate_open_majority",np.where(wk_closed_frac<=0.5)[0]),
                ("gate_fully_closed",np.where(wk_closed_frac==1)[0]),
                ("gate_fully_open",np.where(wk_closed_frac==0)[0])]:
    if len(idx)<3: print(f"GATECLASS {lab} nwk={len(idx)} too_few"); continue
    dd,ee,rr=decomp(0.005,idx); pp=var_parts(dd)
    ss_c=((dd["A"]-A.mean(1,keepdims=True))**2).sum(1)/SS_tot*100
    print(f"GATECLASS {lab} nwk={len(idx)} ({len(idx)/len(GROUPS)*100:.1f}%wk) combo_expo={np.mean([ee[nm].mean() for nm in names]):.4f} "
          +" ".join(f"{nm}_expo={ee[nm].mean():.4f}" for nm in names)+
          f" A_mean_bps_med={np.median(dd['A'].mean(1))*1e4:.1f} A_sd_bps={med3(dd['A'].std(1,ddof=1)*1e4)} "
          f"share_varA_within%={med3(pp['varA_share'])} share_varSsc_within%={med3(pp['varSsc_share'])} "
          f"TE_sd_bps_med={np.median(np.sqrt(pp['varE']))*1e4:.1f} bench_mean_bps={rr.mean()*1e4:.1f} bench_sd_bps={rr.std(ddof=1)*1e4:.1f} "
          f"SS_share_of_pooled_A%={med3(ss_c)}")
# yearly gate-closed day share + expo (daily, combo mean of legs at 0.5%)
expo_day=np.mean([EXPO[0.005][nm].mean(0) for nm in names],axis=0)
day_year=np.array([int(x[:4]) for x in dts])
for y in range(2021,2027):
    m=day_year==y
    print(f"GATEYEAR {y} ndays={int(m.sum())} gate_closed_day_share={np.mean(~gate_day[m]):.4f} "
          f"combo_expo_all={expo_day[m].mean():.4f} combo_expo_gateclosed={expo_day[m&~gate_day].mean() if (m&~gate_day).any() else float('nan'):.4f} "
          f"combo_expo_gateopen={expo_day[m&gate_day].mean() if (m&gate_day).any() else float('nan'):.4f}")
print(f"GATEALL combo_expo_gateclosed_days={expo_day[~gate_day].mean():.4f} combo_expo_gateopen_days={expo_day[gate_day].mean():.4f} "
      +" ".join(f"{nm}_expo_closed={EXPO[0.005][nm].mean(0)[~gate_day].mean():.4f}/{nm}_expo_open={EXPO[0.005][nm].mean(0)[gate_day].mean():.4f}" for nm in names))
expo_all=np.concatenate([EXPO[0.005][nm].ravel() for nm in names])
checks.append(("expo_in_[0,1]",bool(expo_all.min()>=-1e-9 and expo_all.max()<=1+1e-6)))
checks.append(("gate_classes_partition",bool((wk_closed_frac>0.5).sum()+(wk_closed_frac<=0.5).sum()==len(GROUPS))))


# ---------- 2046: 2024-01/09 weekly exposure path (descriptive, no rule change) ----------
# Week->month by first trading day (2041 convention). Leg expo = weekly mean of
# daily expo (seed-mean; 62 binary/W4 lot/PANIC prev-close weight, 2031 caliber).
# Gate: 62 above[t-1] known before day t. Signal counts per entry day t:
#   62 mask_pool = |mask[t-1] & traded[t] & elig_b[t]| regardless of gate
#      (raw signal supply); 62 cand = cands[t] (gate-open only, else 0)
#   W4 cand = first-board pool before open-band filter; W4 band = in [0.96,0.97]
#   PANIC nDN = limit-down count (all valid nonST); panic_day = nDN>=50
# Judgement: gate-closed + mask_pool normal => mechanical; gate-open + pools
# thin vs 2024/full baselines => signal exhaustion. No rule change, no pass (292).
wk_month=np.array([dts[g[0]][:7] for g in GROUPS])
combo_ebar=np.mean([expo_leg[nm] for nm in names],axis=0)  # (30,nwk)
leg_ebar={nm:expo_leg[nm].mean(0) for nm in names}          # seed-mean weekly
combo_wk=combo_ebar.mean(0)
idA=np.abs(A-(combo_ebar-1)*rb[None,:]).max()
print(f"IDENTITY2046 max|A-(ebar_combo-1)*Rb|={idA:.3e}")
checks.append(("A_expo_identity",bool(idA<1e-12)))
# anchors from 2041: Jan expo 0.3883, Sep 0.3517, 2024 cash 0.5864 (expo 0.4136)
for mo,must in [("2024-01",0.3883),("2024-09",0.3517)]:
    idx=np.where(wk_month==mo)[0]; val=float(combo_wk[idx].mean())
    print(f"ANCHOR2046 {mo} combo_expo={val:.4f} cash={1-val:.4f} must_expo={must} nwk={len(idx)}")
    checks.append((f"anchor_{mo}_expo",bool(abs(val-must)<5e-5)))
idx24=np.where(wk_year==2024)[0]; expo24=float(combo_wk[idx24].mean())
print(f"ANCHOR2046 2024 combo_expo={expo24:.4f} cash={1-expo24:.4f} must_cash=0.5864 nwk={len(idx24)}")
checks.append(("anchor_2024_cash_0.5864",bool(abs((1-expo24)-0.5864)<5e-5)))
# daily signal counts aligned to window index i (t=s0+i)
nd=len(dts)
mask_pool=np.zeros(nd); cand62=np.zeros(nd)
for i in range(nd):
    t=s0+i
    if t>s0: mask_pool[i]=int((mask[t-1]&traded[t]&elig_b[t]).sum())
    if t<e0 and cands[t] is not None: cand62[i]=len(cands[t])
w4_cand=np.zeros(nd); w4_band=np.zeros(nd)
for i in range(nd):
    t=s0+i
    if s0<t<e0:
        cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                      &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        w4_cand[i]=len(cand)
        if t in sig_band: w4_band[i]=len(sig_band[t])
ndn_day=nDN[s0:e0+1].astype(float); panic_day=(ndn_day>=50)
print(f"SIGNAL_FUNNEL mask_pool_total={int(mask_pool.sum())} cand62_total={int(cand62.sum())} "
      f"w4_cand_total={int(w4_cand.sum())} w4_band_total={int(w4_band.sum())} must_band=247 "
      f"panic_days={int(panic_day.sum())}")
checks.append(("w4_band_total_247",bool(int(w4_band.sum())==247)))
checks.append(("cand62_le_mask_pool",bool((cand62<=mask_pool+1e-9).all())))
def period_stats(lab,wk_idx):
    days_idx=np.concatenate([np.array(GROUPS[j]) for j in wk_idx])
    gate_open=gate_day[days_idx]
    st=dict(lab=lab,nwk=len(wk_idx),ndays=len(days_idx),
        combo=float(combo_wk[wk_idx].mean()),
        leg={nm:float(leg_ebar[nm][wk_idx].mean()) for nm in names},
        gate_open_share=float(gate_open.mean()),
        mask_pool_day=float(mask_pool[days_idx].mean()),
        mask_pool_gateopen=float(mask_pool[days_idx][gate_open].mean()) if gate_open.any() else float('nan'),
        mask_pool_gateclosed=float(mask_pool[days_idx][~gate_open].mean()) if (~gate_open).any() else float('nan'),
        cand62_day=float(cand62[days_idx].mean()), cand62_days=int((cand62[days_idx]>0).sum()),
        w4_cand_day=float(w4_cand[days_idx].mean()), w4_band_day=float(w4_band[days_idx].mean()),
        w4_band_days=int((w4_band[days_idx]>0).sum()),
        panic_days=int(panic_day[days_idx].sum()),
        ndn_mean=float(ndn_day[days_idx].mean()), ndn_max=float(ndn_day[days_idx].max()),
        bench_mean_bps=float(rb[wk_idx].mean()*1e4),
        A_mean_bps=float(np.median(A[:,wk_idx].mean(1))*1e4))
    print(f"PERIOD2046 {lab} nwk={st['nwk']} ndays={st['ndays']} combo_expo={st['combo']:.4f} cash={1-st['combo']:.4f} "
          +" ".join(f"{nm}_expo={st['leg'][nm]:.4f}" for nm in names)+
          f" gate_open_day_share={st['gate_open_share']:.4f} mask_pool_per_day={st['mask_pool_day']:.2f} "
          f"mask_pool_gateopen={st['mask_pool_gateopen']:.2f} mask_pool_gateclosed={st['mask_pool_gateclosed']:.2f} "
          f"cand62_per_day={st['cand62_day']:.2f} cand62_days={st['cand62_days']} "
          f"w4_cand_per_day={st['w4_cand_day']:.2f} w4_band_per_day={st['w4_band_day']:.3f} w4_band_days={st['w4_band_days']} "
          f"panic_days={st['panic_days']} nDN_mean={st['ndn_mean']:.1f} nDN_max={st['ndn_max']:.0f} "
          f"bench_mean_bps_wk={st['bench_mean_bps']:.1f} A_mean_bps_med={st['A_mean_bps']:.1f}")
    return st
stats={}
for lab,wk_idx in [("2024-01",np.where(wk_month=="2024-01")[0]),
                   ("2024-09",np.where(wk_month=="2024-09")[0]),
                   ("2024",idx24),("ALL",np.arange(len(GROUPS)))]:
    stats[lab]=period_stats(lab,wk_idx)
# cash-gap decomposition vs 2024 mean, by leg (combo cash diff = -mean leg diff)
for mo in ["2024-01","2024-09"]:
    gaps={nm:-(stats[mo]['leg'][nm]-stats["2024"]['leg'][nm])/3 for nm in names}
    tot=sum(gaps.values())
    print(f"CASHGAP2046 {mo} vs2024 cash_gap={tot:+.4f} "
          +" ".join(f"{nm}_contrib={gaps[nm]:+.4f}({gaps[nm]/tot*100:.1f}%of_gap)" if abs(tot)>1e-9 else f"{nm}_contrib={gaps[nm]:+.4f}" for nm in names))
    checks.append((f"cashgap_{mo}_closes",bool(abs(tot-((1-stats[mo]['combo'])-(1-stats['2024']['combo'])))<1e-9)))
# signal supply ratios vs 2024 and ALL baselines
for mo in ["2024-01","2024-09"]:
    for key in ["mask_pool_day","w4_cand_day","w4_band_day","cand62_day"]:
        print(f"SIGNALRATIO2046 {mo} {key}={stats[mo][key]:.3f} vs2024_x={stats[mo][key]/stats['2024'][key]:.3f} vsALL_x={stats[mo][key]/stats['ALL'][key]:.3f}")
    print(f"GATERATIO2046 {mo} gate_open_share={stats[mo]['gate_open_share']:.4f} 2024={stats['2024']['gate_open_share']:.4f} ALL={stats['ALL']['gate_open_share']:.4f} "
          f"panic_days_per_wk={stats[mo]['panic_days']/stats[mo]['nwk']:.3f} 2024={stats['2024']['panic_days']/stats['2024']['nwk']:.3f} ALL={stats['ALL']['panic_days']/stats['ALL']['nwk']:.3f}")
# weekly rows Jan + Sep
for mo in ["2024-01","2024-09"]:
    for j in np.where(wk_month==mo)[0]:
        g=np.array(GROUPS[j]); go=gate_day[g]
        print(f"WEEK2046 {mo} {wk_lab[j]} {dts[g[0]]}..{dts[g[-1]]} ndays={len(g)} "
              f"combo_expo={combo_wk[j]:.4f} cash={1-combo_wk[j]:.4f} "
              +" ".join(f"{nm}_expo={leg_ebar[nm][j]:.4f}" for nm in names)+
              f" gate_open={int(go.sum())}/{len(g)} mask_pool_day={mask_pool[g].mean():.2f} "
              f"cand62_sum={int(cand62[g].sum())} cand62_days={int((cand62[g]>0).sum())} "
              f"w4_cand_sum={int(w4_cand[g].sum())} w4_band_sum={int(w4_band[g].sum())} "
              f"panic_days={int(panic_day[g].sum())} nDN_max={ndn_day[g].max():.0f} "
              f"bench_bps={rb[j]*1e4:.1f} A_bps_med={np.median(A[:,j])*1e4:.1f}")
# 62 expo on gate-open vs gate-closed days within Jan/Sep (daily, seed-mean)
expo62_day=EXPO[0.005]["62"].mean(0)
for mo in ["2024-01","2024-09","2024"]:
    wk_idx=np.where(wk_month==mo)[0] if mo!="2024" else idx24
    days_idx=np.concatenate([np.array(GROUPS[j]) for j in wk_idx]); go=gate_day[days_idx]
    print(f"EXPO62_GATE2046 {mo} expo62_gateopen_days={expo62_day[days_idx][go].mean() if go.any() else float('nan'):.4f} "
          f"expo62_gateclosed_days={expo62_day[days_idx][~go].mean() if (~go).any() else float('nan'):.4f} "
          f"gateopen_days={int(go.sum())}/{len(days_idx)}")
checks.append(("jan_sep_weeks_5_5",bool(len(np.where(wk_month=='2024-01')[0])==5 and len(np.where(wk_month=='2024-09')[0])==5)))
# ---------- 2051: panic-leg absent-month census, full period (descriptive) ----------
# Same frozen legs/costs/expo caliber as 2046. Month = week->month by first
# trading day (2041/2046 convention); monthly expo = week-equal mean of weekly
# leg ebar (seed-mean); combo cash = 1-mean(3 leg expo). Panic trigger day =
# nDN>=50 counted over days of weeks assigned to the month.
# "2024-09-type" fixed a priori as BOTH panic_days==0 AND panic_expo==0
# (exact zero, no threshold scan). Cash-gap vs full-period week-equal mean
# decomposed by leg: contrib_l = -(expo_l,mo-expo_l,all)/3 (sums to cash gap).
# A leg components (seed-mean): A_l=(ebar_l-1)*Rb/3 weekly, sum = A seed-mean.
# No rule change, no counterfactual fill, no pass claim (292).
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2051 sha256={_h.hexdigest()} path={_p}")
months=sorted(set(wk_month.tolist()))
all_combo=float(combo_wk.mean()); all_leg={nm:float(leg_ebar[nm].mean()) for nm in names}
A_seedmean=A.mean(0)
A_leg_wk={nm:(leg_ebar[nm]-1)*rb/3 for nm in names}
idAleg=float(np.abs(A_seedmean-sum(A_leg_wk.values())).max())
print(f"IDENTITY2051 max|A_seedmean-sum(A_leg)|={idAleg:.3e} all_combo_expo={all_combo:.4f} "
      f"all_cash={1-all_combo:.4f} "+" ".join(f"all_{nm}_expo={all_leg[nm]:.4f}" for nm in names))
checks.append(("A_leg_identity_2051",bool(idAleg<1e-12)))
rows=[]
for mo in months:
    wi=np.where(wk_month==mo)[0]
    di=np.concatenate([np.array(GROUPS[j]) for j in wi])
    leg={nm:float(leg_ebar[nm][wi].mean()) for nm in names}
    combo=float(combo_wk[wi].mean()); cash=1-combo
    contrib={nm:-(leg[nm]-all_leg[nm])/3 for nm in names}
    r=dict(mo=mo,nwk=len(wi),ndays=len(di),panic_days=int(panic_day[di].sum()),
           ndn_mean=float(ndn_day[di].mean()),ndn_max=float(ndn_day[di].max()),
           leg=leg,combo=combo,cash=cash,contrib=contrib,
           cash_gap=cash-(1-all_combo),
           panic_cash_comp=(1-leg["PANIC"])/3,
           bench_bps=float(rb[wi].mean()*1e4),
           A_bps=float(np.median(A[:,wi].mean(1))*1e4),
           A_sm_bps=float(A_seedmean[wi].mean()*1e4),
           A_panic_bps=float(A_leg_wk["PANIC"][wi].mean()*1e4),
           wi=wi)
    r["zero_trig"]=r["panic_days"]==0
    r["zero_expo"]=leg["PANIC"]<1e-12
    r["both"]=r["zero_trig"] and r["zero_expo"]
    rows.append(r)
    print(f"MONTH2051 {mo} nwk={r['nwk']} ndays={r['ndays']} panic_days={r['panic_days']} "
          f"nDN_mean={r['ndn_mean']:.1f} nDN_max={r['ndn_max']:.0f} "
          +" ".join(f"{nm}_expo={leg[nm]:.4f}" for nm in names)+
          f" combo_expo={combo:.4f} cash={cash:.4f} cash_gap_vs_all={r['cash_gap']:+.4f} "
          +" ".join(f"{nm}_cashcontrib={contrib[nm]:+.4f}" for nm in names)+
          f" panic_cash_comp={r['panic_cash_comp']:.4f} bench_bps_wk={r['bench_bps']:.1f} "
          f"A_bps_med={r['A_bps']:.1f} A_panic_bps={r['A_panic_bps']:.1f} "
          f"zero_trig={int(r['zero_trig'])} zero_expo={int(r['zero_expo'])} both_absent={int(r['both'])}")
checks.append(("months_partition_2051",bool(sum(r['nwk'] for r in rows)==len(GROUPS)
    and sum(r['ndays'] for r in rows)==len(dts) and sum(r['panic_days'] for r in rows)==int(panic_day.sum()))))
checks.append(("cashgap_closes_2051",bool(max(abs(sum(r['contrib'].values())-r['cash_gap']) for r in rows)<1e-9)))
_sep=[r for r in rows if r['mo']=="2024-09"][0]
checks.append(("sep2024_anchor_2051",bool(_sep['panic_days']==0 and _sep['leg']["PANIC"]<1e-12
    and abs(_sep['cash']-0.6483)<5e-5)))
# calendar contiguity of month labels + streaks
def _mi(mo): return int(mo[:4])*12+int(mo[5:7])-1
cal=[f"{(_mi(months[0])+i)//12:04d}-{(_mi(months[0])+i)%12+1:02d}" for i in range(_mi(months[-1])-_mi(months[0])+1)]
print(f"CENSUS2051 months={len(rows)} span={months[0]}..{months[-1]} calendar_months_in_span={len(cal)} "
      f"missing_labels={[m for m in cal if m not in months]} total_weeks={sum(r['nwk'] for r in rows)} "
      f"total_days={sum(r['ndays'] for r in rows)} total_panic_days={sum(r['panic_days'] for r in rows)}")
for lab,key in [("zero_trigger","zero_trig"),("zero_expo","zero_expo"),("both_absent_2024-09type","both")]:
    sel=[r for r in rows if r[key]]
    # longest consecutive run in calendar order
    runs=[]; cur=[]
    for r in rows:
        if r[key]: cur.append(r['mo'])
        elif cur: runs.append(cur); cur=[]
    if cur: runs.append(cur)
    longest=max(runs,key=len) if runs else []
    print(f"CENSUS2051 {lab} n={len(sel)}/{len(rows)} share={len(sel)/len(rows):.4f} "
          f"weeks={sum(r['nwk'] for r in sel)}/{len(GROUPS)} week_share={sum(r['nwk'] for r in sel)/len(GROUPS):.4f} "
          f"months={[r['mo'] for r in sel]} n_runs={len(runs)} longest_run={len(longest)} {longest}")
    for y in range(2021,2027):
        yr=[r for r in rows if int(r['mo'][:4])==y]; ys=[r for r in yr if r[key]]
        print(f"CENSUS2051_YEAR {lab} {y} n={len(ys)}/{len(yr)} months={[r['mo'] for r in ys]}")
from collections import Counter
print(f"DIST2051 panic_days_per_month_counts={dict(sorted(Counter(r['panic_days'] for r in rows).items()))} "
      f"panic_days_mean={np.mean([r['panic_days'] for r in rows]):.3f} median={np.median([r['panic_days'] for r in rows]):.1f} "
      f"max={max(r['panic_days'] for r in rows)}")
_pe=np.array([r['leg']["PANIC"] for r in rows]); _cash=np.array([r['cash'] for r in rows])
print(f"DIST2051 panic_expo_month mean={_pe.mean():.4f} median={np.median(_pe):.4f} "
      f"p25={np.percentile(_pe,25):.4f} p75={np.percentile(_pe,75):.4f} min={_pe.min():.4f} max={_pe.max():.4f} "
      f"cash_month mean={_cash.mean():.4f} median={np.median(_cash):.4f} min={_cash.min():.4f} max={_cash.max():.4f}")
print("LOWEST2051 panic_expo_months "+" ".join(f"{r['mo']}:{r['leg']['PANIC']:.4f}/pd{r['panic_days']}/cash{r['cash']:.4f}"
      for r in sorted(rows,key=lambda r:(r['leg']["PANIC"],r['mo']))[:12]))
print("HIGHEST2051 cash_months "+" ".join(f"{r['mo']}:cash{r['cash']:.4f}/pe{r['leg']['PANIC']:.4f}/pd{r['panic_days']}"
      for r in sorted(rows,key=lambda r:-r['cash'])[:12]))
def group_stats(lab,sel):
    if not sel: print(f"GROUP2051 {lab} n=0"); return
    wi=np.concatenate([r['wi'] for r in sel])
    print(f"GROUP2051 {lab} n_months={len(sel)} share_months={len(sel)/len(rows):.4f} n_weeks={len(wi)} "
          f"week_share={len(wi)/len(GROUPS):.4f} "
          +" ".join(f"{nm}_expo_moEq={np.mean([r['leg'][nm] for r in sel]):.4f}" for nm in names)+
          f" cash_moEq={np.mean([r['cash'] for r in sel]):.4f} cash_wkEq={1-combo_wk[wi].mean():.4f} "
          f"cash_gap_vs_all_moEq={np.mean([r['cash_gap'] for r in sel]):+.4f} "
          +" ".join(f"{nm}_cashcontrib_moEq={np.mean([r['contrib'][nm] for r in sel]):+.4f}" for nm in names)+
          f" panic_cash_comp_moEq={np.mean([r['panic_cash_comp'] for r in sel]):.4f} "
          f"bench_bps_wkEq={rb[wi].mean()*1e4:.1f} A_bps_wkEq_seedmean={A_seedmean[wi].mean()*1e4:.1f} "
          f"A_panic_bps_wkEq={A_leg_wk['PANIC'][wi].mean()*1e4:.1f} "
          f"A_sum_bps={A_seedmean[wi].sum()*1e4:.1f} A_panic_sum_bps={A_leg_wk['PANIC'][wi].sum()*1e4:.1f} "
          f"bench_pos_months={sum(1 for r in sel if r['bench_bps']>0)}/{len(sel)}")
    return wi
group_stats("both_absent",[r for r in rows if r['both']])
group_stats("zero_trigger_only_expo_present",[r for r in rows if r['zero_trig'] and not r['zero_expo']])
group_stats("zero_expo_trigger_present",[r for r in rows if r['zero_expo'] and not r['zero_trig']])
group_stats("panic_present_trigger",[r for r in rows if not r['zero_trig']])
group_stats("all_months",rows)
# A variance allocation by leg (Cov(A_l,A)/Var(A), sums to 1), all weeks + absent weeks
for lab,wi in [("all_weeks",np.arange(len(GROUPS))),
               ("both_absent_weeks",np.concatenate([r['wi'] for r in rows if r['both']]) if any(r['both'] for r in rows) else np.array([],dtype=int)),
               ("zero_trigger_weeks",np.concatenate([r['wi'] for r in rows if r['zero_trig']]) if any(r['zero_trig'] for r in rows) else np.array([],dtype=int))]:
    if len(wi)<3: print(f"AVAR2051 {lab} nwk={len(wi)} too_few"); continue
    varA=np.var(A_seedmean[wi],ddof=1)
    alloc={nm:float(np.cov(A_leg_wk[nm][wi],A_seedmean[wi],ddof=1)[0,1]/varA*100) for nm in names}
    print(f"AVAR2051 {lab} nwk={len(wi)} A_sd_bps={np.sqrt(varA)*1e4:.1f} "
          +" ".join(f"{nm}_cov_alloc_share%={alloc[nm]:.2f}" for nm in names)+
          f" alloc_sum%={sum(alloc.values()):.2f} bench_sd_bps={rb[wi].std(ddof=1)*1e4:.1f}")
    if lab=="all_weeks":
        checks.append(("A_var_alloc_closes_2051",bool(abs(sum(alloc.values())-100)<1e-6)))
# both-absent detail + 2024-09 ranks
for r in [x for x in rows if x['both']]:
    print(f"ABSENT2051 {r['mo']} nwk={r['nwk']} ndays={r['ndays']} nDN_max={r['ndn_max']:.0f} "
          f"62_expo={r['leg']['62']:.4f} W4_expo={r['leg']['W4']:.4f} cash={r['cash']:.4f} "
          f"cash_gap_vs_all={r['cash_gap']:+.4f} PANIC_cashcontrib={r['contrib']['PANIC']:+.4f} "
          f"bench_bps_wk={r['bench_bps']:.1f} A_bps_med={r['A_bps']:.1f} A_panic_bps={r['A_panic_bps']:.1f}")
_cash_rank=sorted(rows,key=lambda r:-r['cash']).index(_sep)+1
_bench_rank=sorted(rows,key=lambda r:-r['bench_bps']).index(_sep)+1
print(f"SEP2024_RANK2051 cash={_sep['cash']:.4f} cash_rank_desc={_cash_rank}/{len(rows)} "
      f"bench_bps_wk={_sep['bench_bps']:.1f} bench_rank_desc={_bench_rank}/{len(rows)} "
      f"A_bps_med={_sep['A_bps']:.1f} A_panic_bps={_sep['A_panic_bps']:.1f} "
      f"PANIC_cashcontrib_vs_all={_sep['contrib']['PANIC']:+.4f} cash_gap_vs_all={_sep['cash_gap']:+.4f}")
# appendix: calendar-month convention (daily), not headline
cal_rows=[]
for mo in sorted(set(x[:7] for x in dts)):
    di=np.array([i for i,x in enumerate(dts) if x[:7]==mo])
    cal_rows.append((mo,len(di),int(panic_day[di].sum()),
                     float(EXPO[0.005]["PANIC"][0][di].mean()),float(1-expo_day[di].mean())))
print(f"CALAPPENDIX2051 calendar_months={len(cal_rows)} zero_trigger_n={sum(1 for c in cal_rows if c[2]==0)} "
      f"zero_trigger_months={[c[0] for c in cal_rows if c[2]==0]} "
      f"zero_expo_n={sum(1 for c in cal_rows if c[3]<1e-12)} zero_expo_months={[c[0] for c in cal_rows if c[3]<1e-12]}")
for mo in ["2024-01","2024-09"]:
    c=[x for x in cal_rows if x[0]==mo][0]
    print(f"CALAPPENDIX2051 {mo} ndays={c[1]} panic_days={c[2]} panic_expo_daily={c[3]:.4f} cash_daily={c[4]:.4f}")
print("TRIALS2051 trials=0 frozen 2046 legs/costs; monthly census fixed descriptive partition; "
      "both-absent=exact zero trigger+zero expo; no threshold scan; no rule change; "
      "no counterfactual fill; no split-half; no passing verdict (292)")
print("NOTE2051 month by first trading day of week (cross-month weeks whole, 2041/2046); "
      "monthly expo week-equal; panic expo prev-close weight vs 62 binary/W4 lot (2031); "
      "cash-gap contrib vs full-period week-equal mean; A leg components seed-mean; "
      "bench EW no cost; delisting coverage per leg unverified; 2026 is Jan-Nov.")
print("TRIALS2046 frozen 2036 legs/costs; Jan/Sep weekly split fixed descriptive partition; "
      "new_param_search=0; no threshold scan; no rule change; no split-half; no passing verdict (292)")
print("NOTE2046 week->month by first trading day (cross-month weeks whole); mask_pool is raw 62 signal "
      "supply before gate; cand62 gate-open only; W4 cand pre-band, band in [0.96,0.97]; panic nDN>=50; "
      "expo conventions differ by leg (62 binary/W4 lot/panic prev-close weight); bench EW no cost; "
      "delisting coverage per leg unverified; daily-rebalance cost unverified.")

# ---------- 2056: both-absent streak cash/A path vs 2024-09 (descriptive) ----------
# Frozen 2051 caliber. Streak fixed by task: 2023-06..2023-11 (both-absent,
# panic_days==0 and panic_expo==0). Comparator: single month 2024-09.
# Cash path: monthly cash/cash_gap vs full-period week-equal cash, leg contribs.
# A path: seed-mean A and A_panic=(ebar_panic-1)*Rb/3, weekly sums in bps
# (arithmetic sum of weekly bps, not compounded). Bench sum likewise; bench
# compounded over the selected weeks also printed. Concentration: gross
# negative vs positive monthly A_panic sums within streak. No rule change.
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2056 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("TRIALS2056 trials=0 frozen 2051 legs/costs/definitions; fixed streak vs fixed single month; no threshold scan; no rule change; no counterfactual fill; no split-half; no passing verdict (292)")
_row={r['mo']:r for r in rows}
streak_mos=["2023-06","2023-07","2023-08","2023-09","2023-10","2023-11"]
streak=[_row[m] for m in streak_mos]; sep=_row["2024-09"]
# all both-absent runs (tie check for "longest")
_runs=[]; _cur=[]
for r in rows:
    if r['both']: _cur.append(r['mo'])
    elif _cur: _runs.append(_cur); _cur=[]
if _cur: _runs.append(_cur)
_maxlen=max(len(x) for x in _runs)
print(f"RUNS2056 both_absent_runs={_runs} longest_len={_maxlen} "
      f"longest_runs={[x for x in _runs if len(x)==_maxlen]} n_both={sum(r['both'] for r in rows)}/{len(rows)}")
def agg2056(lab,sel):
    wi=np.concatenate([r['wi'] for r in sel])
    cash_wk=1-combo_wk[wi]
    o=dict(lab=lab,nmo=len(sel),nwk=len(wi),wi=wi,
        cash_moEq=float(np.mean([r['cash'] for r in sel])),
        cash_wkEq=float(cash_wk.mean()),
        cash_gap_moEq=float(np.mean([r['cash_gap'] for r in sel])),
        cash_gap_wkEq=float(cash_wk.mean()-(1-all_combo)),
        cashweek_excess=float((cash_wk-(1-all_combo)).sum()),
        contrib={nm:float(np.mean([r['contrib'][nm] for r in sel])) for nm in names},
        leg={nm:float(np.mean([r['leg'][nm] for r in sel])) for nm in names},
        bench_bps_wk=float(rb[wi].mean()*1e4), bench_sum_bps=float(rb[wi].sum()*1e4),
        bench_comp_pct=float((np.prod(1+rb[wi])-1)*100),
        A_bps_wk=float(A_seedmean[wi].mean()*1e4), A_sum_bps=float(A_seedmean[wi].sum()*1e4),
        Ap_bps_wk=float(A_leg_wk["PANIC"][wi].mean()*1e4),
        Ap_sum_bps=float(A_leg_wk["PANIC"][wi].sum()*1e4),
        A62_sum_bps=float(A_leg_wk["62"][wi].sum()*1e4),
        AW4_sum_bps=float(A_leg_wk["W4"][wi].sum()*1e4),
        bench_pos_mo=sum(1 for r in sel if r['bench_bps']>0),
        Ap_neg_mo=sum(1 for r in sel if A_leg_wk["PANIC"][r['wi']].sum()<0))
    print(f"AGG2056 {lab} months={[r['mo'] for r in sel]} nmo={o['nmo']} nwk={o['nwk']} "
          +" ".join(f"{nm}_expo_moEq={o['leg'][nm]:.4f}" for nm in names)+
          f" cash_moEq={o['cash_moEq']:.4f} cash_wkEq={o['cash_wkEq']:.4f} "
          f"cash_gap_moEq={o['cash_gap_moEq']:+.4f} cash_gap_wkEq={o['cash_gap_wkEq']:+.4f} "
          f"cashweek_excess={o['cashweek_excess']:+.4f} "
          +" ".join(f"{nm}_cashcontrib_moEq={o['contrib'][nm]:+.4f}" for nm in names)+
          f" bench_bps_wk={o['bench_bps_wk']:.1f} bench_sum_bps={o['bench_sum_bps']:.1f} "
          f"bench_comp_pct={o['bench_comp_pct']:.2f} bench_pos_months={o['bench_pos_mo']}/{o['nmo']} "
          f"A_bps_wk_seedmean={o['A_bps_wk']:.1f} A_sum_bps={o['A_sum_bps']:.1f} "
          f"A62_sum_bps={o['A62_sum_bps']:.1f} AW4_sum_bps={o['AW4_sum_bps']:.1f} "
          f"A_panic_bps_wk={o['Ap_bps_wk']:.1f} A_panic_sum_bps={o['Ap_sum_bps']:.1f} "
          f"A_panic_neg_months={o['Ap_neg_mo']}/{o['nmo']}")
    return o
# month-by-month path with running sums (streak, then comparator)
def path2056(lab,sel):
    cumAp=cumA=cumB=cumCW=0.0; out=[]
    for r in sel:
        wi=r['wi']
        ap=float(A_leg_wk["PANIC"][wi].sum()*1e4); a=float(A_seedmean[wi].sum()*1e4)
        b=float(rb[wi].sum()*1e4); cw=float(((1-combo_wk[wi])-(1-all_combo)).sum())
        cumAp+=ap; cumA+=a; cumB+=b; cumCW+=cw
        out.append(dict(mo=r['mo'],ap=ap,a=a,b=b,cw=cw))
        print(f"PATH2056 {lab} {r['mo']} nwk={r['nwk']} ndays={r['ndays']} panic_days={r['panic_days']} "
              f"nDN_max={r['ndn_max']:.0f} 62_expo={r['leg']['62']:.4f} W4_expo={r['leg']['W4']:.4f} "
              f"PANIC_expo={r['leg']['PANIC']:.4f} cash={r['cash']:.4f} cash_gap_vs_all={r['cash_gap']:+.4f} "
              +" ".join(f"{nm}_cashcontrib={r['contrib'][nm]:+.4f}" for nm in names)+
              f" cashweek_excess_mo={cw:+.4f} cum_cashweek_excess={cumCW:+.4f} "
              f"bench_bps_wk={r['bench_bps']:.1f} bench_sum_bps={b:.1f} cum_bench_sum_bps={cumB:.1f} "
              f"A_bps_wk_seedmean={A_seedmean[wi].mean()*1e4:.1f} A_sum_bps={a:.1f} cum_A_sum_bps={cumA:.1f} "
              f"A_panic_bps_wk={r['A_panic_bps']:.1f} A_panic_sum_bps={ap:.1f} cum_A_panic_sum_bps={cumAp:.1f}")
    return out
p_streak=path2056("streak2023",streak)
p_sep=path2056("sep2024",[sep])
a_streak=agg2056("streak_2023-06..11",streak)
a_sep=agg2056("single_2024-09",[sep])
# tie streak(s) other than the tasked one, same agg caliber (context, not headline)
for x in _runs:
    if len(x)==_maxlen and x!=streak_mos:
        agg2056("tie_longest_"+"_".join([x[0],x[-1]]),[_row[m] for m in x])
agg2056("all_both_absent",[r for r in rows if r['both']])
# concentration within streak (monthly A_panic sums)
_aps=np.array([x['ap'] for x in p_streak]); _mos=[x['mo'] for x in p_streak]
_neg=_aps[_aps<0]; _pos=_aps[_aps>0]
print(f"CONC2056 streak A_panic monthly sums bps={dict(zip(_mos,np.round(_aps,1)))} "
      f"net={_aps.sum():.1f} gross_neg={_neg.sum():.1f} gross_pos={_pos.sum():.1f} "
      f"pos_offset_share_of_gross_neg%={_pos.sum()/abs(_neg.sum())*100:.1f} "
      f"worst_month={_mos[int(np.argmin(_aps))]} worst_month_bps={_aps.min():.1f} "
      f"worst_share_of_gross_neg%={abs(_aps.min())/abs(_neg.sum())*100:.1f} "
      f"best_month={_mos[int(np.argmax(_aps))]} best_month_bps={_aps.max():.1f} "
      f"max_abs_month_share_of_sum_abs%={np.abs(_aps).max()/np.abs(_aps).sum()*100:.1f}")
# weekly concentration: worst week in streak vs in 2024-09
for lab,sel in [("streak2023",streak),("sep2024",[sep])]:
    wi=np.concatenate([r['wi'] for r in sel]); apw=A_leg_wk["PANIC"][wi]*1e4
    j=int(np.argmin(apw))
    print(f"WEEKCONC2056 {lab} nwk={len(wi)} A_panic_wk_bps_min={apw.min():.1f} "
          f"worst_week={wk_lab[wi[j]]} bench_bps_that_wk={rb[wi[j]]*1e4:.1f} "
          f"A_panic_wk_bps_max={apw.max():.1f} neg_weeks={int((apw<0).sum())}/{len(wi)} "
          f"gross_neg_wk_bps={apw[apw<0].sum():.1f} gross_pos_wk_bps={apw[apw>0].sum():.1f}")
# head-to-head ratios (signed; magnitudes labelled)
print(f"COMPARE2056 cash_moEq streak={a_streak['cash_moEq']:.4f} sep={a_sep['cash_moEq']:.4f} "
      f"diff_streak_minus_sep={a_streak['cash_moEq']-a_sep['cash_moEq']:+.4f} "
      f"cashweek_excess streak={a_streak['cashweek_excess']:+.4f} sep={a_sep['cashweek_excess']:+.4f} "
      f"ratio_streak_over_sep={a_streak['cashweek_excess']/a_sep['cashweek_excess']:.2f} "
      f"bench_bps_wk streak={a_streak['bench_bps_wk']:.1f} sep={a_sep['bench_bps_wk']:.1f} "
      f"A_panic_bps_wk streak={a_streak['Ap_bps_wk']:.1f} sep={a_sep['Ap_bps_wk']:.1f} "
      f"A_panic_sum_bps streak={a_streak['Ap_sum_bps']:.1f} sep={a_sep['Ap_sum_bps']:.1f} "
      f"abs_ratio_sep_over_streak_net={abs(a_sep['Ap_sum_bps'])/abs(a_streak['Ap_sum_bps']):.2f} "
      f"abs_ratio_sep_over_streak_gross_neg={abs(a_sep['Ap_sum_bps'])/abs(_neg.sum()):.2f} "
      f"A_sum_bps streak={a_streak['A_sum_bps']:.1f} sep={a_sep['A_sum_bps']:.1f}")
print("NOTE2056 cashweek_excess=sum over weeks of (weekly cash - full-period week-equal cash), "
      "unit=week; A/bench sums are arithmetic sums of weekly bps (bench_comp_pct is compounded); "
      "A_panic=-Rb/3 in both-absent weeks (expo=0), so its drag sign is minus bench sign; "
      "descriptive accounting only, no counterfactual, no rule change.")
checks.append(("both_absent_25_of_71_2056",bool(sum(r['both'] for r in rows)==25 and len(rows)==71)))
checks.append(("longest_streak_6_2056",bool(_maxlen==6 and streak_mos in _runs)))
checks.append(("streak_all_both_absent_2056",bool(all(r['both'] for r in streak))))
checks.append(("sep2024_bench_398_2056",bool(abs(sep['bench_bps']-398.0)<0.05 and sep['panic_days']==0
    and sep['leg']["PANIC"]<1e-12 and abs(sep['cash']-0.6483)<5e-5)))
checks.append(("streak_path_sums_close_2056",bool(abs(sum(x['ap'] for x in p_streak)-a_streak['Ap_sum_bps'])<1e-6
    and abs(sum(x['a'] for x in p_streak)-a_streak['A_sum_bps'])<1e-6
    and abs(sum(x['cw'] for x in p_streak)-a_streak['cashweek_excess'])<1e-9)))
checks.append(("streak_cashcontrib_closes_2056",bool(abs(sum(a_streak['contrib'].values())-a_streak['cash_gap_moEq'])<1e-9
    and abs(sum(a_sep['contrib'].values())-a_sep['cash_gap_moEq'])<1e-9)))
checks.append(("A_legs_sum_2056",bool(abs(a_streak['A62_sum_bps']+a_streak['AW4_sum_bps']
    +a_streak['Ap_sum_bps']-a_streak['A_sum_bps'])<1e-6)))


# ---------- 2061: tied streak 2025-05..10 monthly decomposition vs 2023-06..11 ----------
# Frozen 2056 caliber. Both are longest (6mo) both-absent runs. Monthly bench,
# A_panic, cash, panic_days/expo, cumulative path; concentration: gross neg/pos
# monthly sums, offset share, worst-month share, uniformity (sd/mean of monthly
# A_panic sums, share of net by month). No rule change, no threshold scan.
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2061 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("TRIALS2061 trials=0 frozen 2056 legs/costs/definitions; fixed tied streaks 2025-05..10 vs 2023-06..11; no threshold scan; no rule change; no counterfactual fill; no split-half; no passing verdict (292)")
mos25=["2025-05","2025-06","2025-07","2025-08","2025-09","2025-10"]
sel25=[_row[m] for m in mos25]; sel23=streak
p25=path2056("streak2025_2061",sel25)
p23=path2056("streak2023_2061",sel23)
a25=agg2056("streak_2025-05..10_2061",sel25)
a23=agg2056("streak_2023-06..11_2061",sel23)
def conc2061(lab,p,a):
    aps=np.array([x['ap'] for x in p]); mos=[x['mo'] for x in p]
    neg=aps[aps<0]; pos=aps[aps>0]
    off=(pos.sum()/abs(neg.sum())*100) if len(neg) and neg.sum()!=0 else float('nan')
    wi=np.concatenate([_row[m]['wi'] for m in mos]); apw=A_leg_wk["PANIC"][wi]*1e4
    j=int(np.argmin(apw))
    print(f"CONC2061 {lab} A_panic_monthly_sums_bps={dict(zip(mos,np.round(aps,1)))} "
          f"net={aps.sum():.1f} gross_neg={neg.sum():.1f} gross_pos={pos.sum():.1f} "
          f"pos_offset_share_of_gross_neg%={off:.1f} neg_months={len(neg)}/{len(aps)} pos_months={len(pos)}/{len(aps)} "
          f"worst_month={mos[int(np.argmin(aps))]} worst_month_bps={aps.min():.1f} "
          f"worst_share_of_gross_neg%={abs(aps.min())/abs(neg.sum())*100:.1f} "
          f"worst_share_of_net_abs%={abs(aps.min())/abs(aps.sum())*100:.1f} "
          f"best_month={mos[int(np.argmax(aps))]} best_month_bps={aps.max():.1f} "
          f"max_abs_month_share_of_sum_abs%={np.abs(aps).max()/np.abs(aps).sum()*100:.1f} "
          f"monthly_mean_bps={aps.mean():.1f} monthly_sd_bps={aps.std(ddof=1):.1f} "
          f"monthly_min_bps={aps.min():.1f} monthly_max_bps={aps.max():.1f} "
          f"share_of_net_by_month%={[round(float(x/aps.sum()*100),1) for x in aps]}")
    print(f"WEEKCONC2061 {lab} nwk={len(wi)} A_panic_wk_bps_min={apw.min():.1f} worst_week={wk_lab[wi[j]]} "
          f"bench_bps_that_wk={rb[wi[j]]*1e4:.1f} A_panic_wk_bps_max={apw.max():.1f} "
          f"neg_weeks={int((apw<0).sum())}/{len(wi)} gross_neg_wk_bps={apw[apw<0].sum():.1f} "
          f"gross_pos_wk_bps={apw[apw>0].sum():.1f} "
          f"pos_offset_share_of_gross_neg_wk%={(apw[apw>0].sum()/abs(apw[apw<0].sum())*100) if (apw<0).any() else float('nan'):.1f}")
    return aps
aps25=conc2061("streak2025",p25,a25)
aps23=conc2061("streak2023",p23,a23)
print(f"COMPARE2061 bench_bps_wk 2025={a25['bench_bps_wk']:.1f} 2023={a23['bench_bps_wk']:.1f} "
      f"bench_sum_bps 2025={a25['bench_sum_bps']:.1f} 2023={a23['bench_sum_bps']:.1f} "
      f"bench_comp_pct 2025={a25['bench_comp_pct']:.2f} 2023={a23['bench_comp_pct']:.2f} "
      f"A_panic_sum_bps 2025={a25['Ap_sum_bps']:.1f} 2023={a23['Ap_sum_bps']:.1f} "
      f"abs_ratio_2025_over_2023net={abs(a25['Ap_sum_bps'])/abs(a23['Ap_sum_bps']):.2f} "
      f"A_panic_bps_wk 2025={a25['Ap_bps_wk']:.1f} 2023={a23['Ap_bps_wk']:.1f} "
      f"cash_moEq 2025={a25['cash_moEq']:.4f} 2023={a23['cash_moEq']:.4f} "
      f"cashweek_excess 2025={a25['cashweek_excess']:+.4f} 2023={a23['cashweek_excess']:+.4f} "
      f"A_sum_bps 2025={a25['A_sum_bps']:.1f} 2023={a23['A_sum_bps']:.1f} "
      f"A62_sum_bps 2025={a25['A62_sum_bps']:.1f} 2023={a23['A62_sum_bps']:.1f} "
      f"AW4_sum_bps 2025={a25['AW4_sum_bps']:.1f} 2023={a23['AW4_sum_bps']:.1f} "
      f"bench_pos_months 2025={a25['bench_pos_mo']}/6 2023={a23['bench_pos_mo']}/6 "
      f"A_panic_neg_months 2025={a25['Ap_neg_mo']}/6 2023={a23['Ap_neg_mo']}/6")
print("NOTE2061 A_panic=-Rb/3 in both-absent weeks; monthly sums arithmetic weekly bps; "
      "uniform accumulation = all/same-sign months, low worst-month share, zero/low offset; "
      "descriptive accounting only, no counterfactual, no rule change.")
checks.append(("anchor_2025_bench_90.8_2061",bool(abs(a25['bench_bps_wk']-90.8)<0.05)))
checks.append(("anchor_2025_Apanic_-786.8_2061",bool(abs(a25['Ap_sum_bps']-(-786.8))<0.05)))
checks.append(("anchor_2023_cash_0.6954_2061",bool(abs(a23['cash_moEq']-0.6954)<5e-5)))
checks.append(("anchor_2023_Apanic_-71.1_2061",bool(abs(a23['Ap_sum_bps']-(-71.1))<0.05)))
checks.append(("both_streaks_both_absent_2061",bool(all(r['both'] and r['panic_days']==0 and r['leg']["PANIC"]<1e-12 for r in sel25+sel23) and mos25 in _runs and streak_mos in _runs)))
checks.append(("path_sums_close_2061",bool(abs(sum(x['ap'] for x in p25)-a25['Ap_sum_bps'])<1e-6 and abs(sum(x['ap'] for x in p23)-a23['Ap_sum_bps'])<1e-6 and abs(sum(x['b'] for x in p25)-a25['bench_sum_bps'])<1e-6)))
checks.append(("A_legs_sum_2061",bool(abs(a25['A62_sum_bps']+a25['AW4_sum_bps']+a25['Ap_sum_bps']-a25['A_sum_bps'])<1e-6)))


# ---------- 2066: 2025-09 weak month vs other 5 months of 2025-05..10 ----------
# Frozen 2061 caliber. Fixed partition: sep=[2025-09], other5=rest of streak.
# Question: is Sep weak A_panic share (3.8%) bench pullback or exposure fill-in?
# A_panic=(ebar_panic-1)*Rb/3 with ebar_panic==0 all streak weeks => -Rb/3 exactly,
# so panic-leg exposure cannot fill; other legs (62/W4) only move cash/A_total.
# Exact per-leg mean split: mean(A_l)=((mean e_l-1)*mean Rb + cov_pop(e_l,Rb))/3.
# Counterfactuals below are arithmetic accounting only (bench at other5 mean;
# W4 expo at other5 mean), not rules. No threshold scan, no split-half, no pass.
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2066 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("TRIALS2066 trials=0 frozen 2061 legs/costs/definitions; fixed Sep vs other5 partition; no threshold scan; no rule change; no split-half; no passing verdict (292)")
sep25=[_row["2025-09"]]; oth25=[_row[m] for m in mos25 if m!="2025-09"]
a_sep25=agg2056("sep_2025-09_2066",sep25)
a_oth25=agg2056("other5_2025_2066",oth25)
p_sep25=path2056("sep2025_2066",sep25)
p_oth25=path2056("other5_2025_2066",oth25)
def detail2066(lab,sel):
    wi=np.concatenate([r['wi'] for r in sel]); di=np.concatenate([np.array(GROUPS[j]) for j in wi])
    b=rb[wi]*1e4; ap=A_leg_wk["PANIC"][wi]*1e4
    o=dict(lab=lab,wi=wi,di=di,nwk=len(wi),ndays=len(di),
        bench_wk=float(b.mean()),bench_sum=float(b.sum()),bench_comp=float((np.prod(1+rb[wi])-1)*100),
        bench_sd=float(b.std(ddof=1)) if len(b)>1 else 0.0,bench_min=float(b.min()),bench_max=float(b.max()),
        bench_poswk=int((b>0).sum()),bench_grosspos=float(b[b>0].sum()),bench_grossneg=float(b[b<0].sum()),
        Ap_wk=float(ap.mean()),Ap_sum=float(ap.sum()),Ap_negwk=int((ap<0).sum()),
        Ap_grossneg=float(ap[ap<0].sum()),Ap_grosspos=float(ap[ap>0].sum()),
        A_wk=float(A_seedmean[wi].mean()*1e4),A_sum=float(A_seedmean[wi].sum()*1e4),
        cash_wkEq=float((1-combo_wk[wi]).mean()),cash_moEq=float(np.mean([r['cash'] for r in sel])),
        leg_wkEq={nm:float(leg_ebar[nm][wi].mean()) for nm in names},
        leg_moEq={nm:float(np.mean([r['leg'][nm] for r in sel])) for nm in names},
        panic_days=int(panic_day[di].sum()),ndn_mean=float(ndn_day[di].mean()),
        ndn_med=float(np.median(ndn_day[di])),ndn_max=float(ndn_day[di].max()),
        ndn_top3=sorted(ndn_day[di].tolist(),reverse=True)[:3],
        gate_open_share=float(gate_day[di].mean()),mask_pool_day=float(mask_pool[di].mean()),
        cand62_day=float(cand62[di].mean()),cand62_days=int((cand62[di]>0).sum()),
        w4_cand_day=float(w4_cand[di].mean()),w4_band_sum=int(w4_band[di].sum()),
        w4_band_days=int((w4_band[di]>0).sum()))
    print(f"DETAIL2066 {lab} months={[r['mo'] for r in sel]} nwk={o['nwk']} ndays={o['ndays']} "
          f"bench_bps_wk={o['bench_wk']:.1f} bench_sum_bps={o['bench_sum']:.1f} bench_comp_pct={o['bench_comp']:.2f} "
          f"bench_wk_sd_bps={o['bench_sd']:.1f} bench_wk_min_bps={o['bench_min']:.1f} bench_wk_max_bps={o['bench_max']:.1f} "
          f"bench_pos_weeks={o['bench_poswk']}/{o['nwk']} bench_gross_pos_bps={o['bench_grosspos']:.1f} bench_gross_neg_bps={o['bench_grossneg']:.1f} "
          f"A_panic_bps_wk={o['Ap_wk']:.1f} A_panic_sum_bps={o['Ap_sum']:.1f} A_panic_neg_weeks={o['Ap_negwk']}/{o['nwk']} "
          f"A_panic_gross_neg_bps={o['Ap_grossneg']:.1f} A_panic_gross_pos_bps={o['Ap_grosspos']:.1f} "
          f"A_bps_wk={o['A_wk']:.1f} A_sum_bps={o['A_sum']:.1f} "
          + " ".join(f"{nm}_expo_wkEq={o['leg_wkEq'][nm]:.4f}" for nm in names) + " "
          + " ".join(f"{nm}_expo_moEq={o['leg_moEq'][nm]:.4f}" for nm in names) +
          f" cash_wkEq={o['cash_wkEq']:.4f} cash_moEq={o['cash_moEq']:.4f} "
          f"panic_days={o['panic_days']} nDN_mean={o['ndn_mean']:.1f} nDN_median={o['ndn_med']:.1f} nDN_max={o['ndn_max']:.0f} nDN_top3={[int(x) for x in o['ndn_top3']]} "
          f"gate_open_day_share={o['gate_open_share']:.4f} mask_pool_per_day={o['mask_pool_day']:.2f} "
          f"cand62_per_day={o['cand62_day']:.2f} cand62_days={o['cand62_days']}/{o['ndays']} "
          f"w4_cand_per_day={o['w4_cand_day']:.2f} w4_band_sum={o['w4_band_sum']} w4_band_days={o['w4_band_days']}/{o['ndays']}")
    for nm in names:
        e=leg_ebar[nm][wi]; covp=float(np.mean((e-e.mean())*(rb[wi]-rb[wi].mean())))
        mean_term=float((e.mean()-1)*rb[wi].mean()/3*1e4); cov_term=float(covp/3*1e4)
        print(f"LEGDECOMP2066 {lab} {nm} expo_wkEq={e.mean():.4f} A_leg_bps_wk={A_leg_wk[nm][wi].mean()*1e4:.1f} "
              f"A_leg_sum_bps={A_leg_wk[nm][wi].sum()*1e4:.1f} mean_term_bps_wk={mean_term:.1f} cov_term_bps_wk={cov_term:.1f} "
              f"expo_wk_min={e.min():.4f} expo_wk_max={e.max():.4f} expo_pos_weeks={int((e>1e-12).sum())}/{len(wi)}")
    return o
d_sep=detail2066("sep_2025-09",sep25); d_oth=detail2066("other5",oth25)
# weekly rows: Sep then other5 (chronological within group)
for lab,sel in [("sep_2025-09",sep25),("other5",oth25)]:
    for r in sel:
        for j in r['wi']:
            g=np.array(GROUPS[j])
            print(f"WEEK2066 {lab} {r['mo']} {wk_lab[j]} {dts[g[0]]}..{dts[g[-1]]} ndays={len(g)} "
                  f"bench_bps={rb[j]*1e4:.1f} A_panic_bps={A_leg_wk['PANIC'][j]*1e4:.1f} A_bps={A_seedmean[j]*1e4:.1f} "
                  + " ".join(f"{nm}_expo={leg_ebar[nm][j]:.4f}" for nm in names) +
                  f" cash={1-combo_wk[j]:.4f} panic_days={int(panic_day[g].sum())} nDN_mean={ndn_day[g].mean():.1f} nDN_max={ndn_day[g].max():.0f} "
                  f"gate_open={int(gate_day[g].sum())}/{len(g)} cand62_sum={int(cand62[g].sum())} w4_band_sum={int(w4_band[g].sum())}")
# head-to-head + accounting counterfactuals
_share_sep=a_sep25['Ap_sum_bps']/a25['Ap_sum_bps']*100
_cash_diff=d_sep['cash_wkEq']-d_oth['cash_wkEq']
_cash_contrib={nm:-(d_sep['leg_wkEq'][nm]-d_oth['leg_wkEq'][nm])/3 for nm in names}
_cf_bench_Ap_wk=-d_oth['bench_wk']/3; _cf_bench_Ap_sum=_cf_bench_Ap_wk*d_sep['nwk']
# W4 fill-in accounting: Sep A_W4 if W4 expo were other5 wkEq mean every Sep week
_cf_w4_A_sum=float(((d_oth['leg_wkEq']['W4']-1)*rb[d_sep['wi']]/3).sum()*1e4)
_act_w4_A_sum=float(A_leg_wk['W4'][d_sep['wi']].sum()*1e4)
print(f"COMPARE2066 sep_share_of_streak_Apanic%={_share_sep:.1f} sep_share_of_streak_bench_sum%={d_sep['bench_sum']/a25['bench_sum_bps']*100:.1f} "
      f"bench_bps_wk sep={d_sep['bench_wk']:.1f} other5={d_oth['bench_wk']:.1f} ratio_sep_over_other5={d_sep['bench_wk']/d_oth['bench_wk']:.3f} "
      f"A_panic_bps_wk sep={d_sep['Ap_wk']:.1f} other5={d_oth['Ap_wk']:.1f} "
      f"cash_wkEq sep={d_sep['cash_wkEq']:.4f} other5={d_oth['cash_wkEq']:.4f} diff_sep_minus_other5={_cash_diff:+.4f} "
      + " ".join(f"{nm}_cashcontrib_to_diff={_cash_contrib[nm]:+.4f}" for nm in names) +
      f" panic_days sep={d_sep['panic_days']} other5={d_oth['panic_days']} nDN_max sep={d_sep['ndn_max']:.0f} other5={d_oth['ndn_max']:.0f} "
      f"nDN_mean sep={d_sep['ndn_mean']:.1f} other5={d_oth['ndn_mean']:.1f}")
print(f"ACCT2066 if_sep_bench_at_other5_mean A_panic_bps_wk={_cf_bench_Ap_wk:.1f} A_panic_sum_bps={_cf_bench_Ap_sum:.1f} "
      f"actual_sep_A_panic_sum_bps={d_sep['Ap_sum']:.1f} diff_actual_minus_acct={d_sep['Ap_sum']-_cf_bench_Ap_sum:+.1f} "
      f"sep_W4_A_sum_actual_bps={_act_w4_A_sum:.1f} sep_W4_A_sum_if_expo_at_other5_mean_bps={_cf_w4_A_sum:.1f} "
      f"W4_fillin_effect_bps={_act_w4_A_sum-_cf_w4_A_sum:+.1f} (accounting only, A_panic unaffected by W4 expo)")
print("NOTE2066 A_panic=-Rb/3 exactly in both-absent weeks; Sep share of streak A_panic equals Sep share of streak bench sum by identity; "
      "other-leg expo moves cash/A_total only; descriptive accounting, no rule change.")
checks.append(("anchor_sep_share_3.8_2066",bool(abs(_share_sep-3.8)<0.05)))
checks.append(("anchor_sep_bench_17.9_Ap_-29.9_2066",bool(abs(d_sep['bench_wk']-17.9)<0.05 and abs(d_sep['Ap_sum']-(-29.9))<0.05)))
checks.append(("panic_expo_zero_sep_other5_2066",bool(d_sep['leg_wkEq']['PANIC']<1e-12 and d_oth['leg_wkEq']['PANIC']<1e-12 and d_sep['panic_days']==0 and d_oth['panic_days']==0)))
checks.append(("Apanic_identity_sep_other5_2066",bool(np.abs(A_leg_wk['PANIC'][d_sep['wi']]+rb[d_sep['wi']]/3).max()<1e-12 and np.abs(A_leg_wk['PANIC'][d_oth['wi']]+rb[d_oth['wi']]/3).max()<1e-12)))
checks.append(("sep_plus_other5_closes_2066",bool(abs(d_sep['Ap_sum']+d_oth['Ap_sum']-a25['Ap_sum_bps'])<1e-6 and abs(d_sep['bench_sum']+d_oth['bench_sum']-a25['bench_sum_bps'])<1e-6 and d_sep['nwk']+d_oth['nwk']==a25['nwk'])))
checks.append(("cash_diff_decomp_closes_2066",bool(abs(sum(_cash_contrib.values())-_cash_diff)<1e-9)))
checks.append(("A_legs_sum_sep_2066",bool(abs(sum(float(A_leg_wk[nm][d_sep['wi']].sum()*1e4) for nm in names)-d_sep['A_sum'])<1e-6)))


# ---------- 2076: 2025-09 W37 cash-drag daily decomposition vs W39 ----------
# Frozen 2066 caliber. Weekly A=(ebar_combo-1)*Rb, A_l=(ebar_l-1)*Rb/3,
# cash=1-ebar_combo, ebar=seed-mean weekly mean of daily expo, Rb=compounded
# weekly bench. Daily analogue (descriptive only): A_day=(expo_combo_day-1)*
# bench_day, A_l_day=(expo_l_day-1)*bench_day/3, bench_day=mret (EW main).
# Daily sums are arithmetic bps; weekly Rb compounds, so daily-sum vs weekly
# diff is printed, not hidden. W4 fill-in incremental vs zero expo that week:
# ebar_W4*Rb/3 (only weeks with ebar_W4>0 contribute); also vs other5 mean
# expo (2066 ACCT baseline): (ebar_W4-other5_mean)*Rb/3. No rule change.
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2076 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("TRIALS2076 trials=0 frozen 2066 legs/costs/definitions; fixed W37 vs W39 daily decomposition; no threshold scan; no rule change; no split-half; no passing verdict (292)")
sep_wi=d_sep['wi']
bench_d=mret[s0:e0+1]
expo_d={nm:EXPO[0.005][nm].mean(0) for nm in names}
combo_d=np.mean([expo_d[nm] for nm in names],axis=0)
A_d=(combo_d-1)*bench_d
Aleg_d={nm:(expo_d[nm]-1)*bench_d/3 for nm in names}
legret_d={nm:np.mean([drets(LINES[0.005][nm][k]) for k in range(30)],axis=0) for nm in names}
legret_wk={nm:weekly(LINES[0.005][nm]).mean(0) for nm in names}
legret_wk_med={nm:np.median(weekly(LINES[0.005][nm]),axis=0) for nm in names}
oth5_w4=float(d_oth['leg_wkEq']['W4'])
wk2076={}
for j in sep_wi:
    g=np.array(GROUPS[j])
    fill0=float(leg_ebar['W4'][j]*rb[j]/3*1e4)
    fill_oth=float((leg_ebar['W4'][j]-oth5_w4)*rb[j]/3*1e4)
    wk2076[wk_lab[j]]=dict(j=int(j),g=g,fill0=fill0,fill_oth=fill_oth,
        bench_wk=float(rb[j]*1e4),bench_dsum=float(bench_d[g].sum()*1e4),
        A_wk=float(A_seedmean[j]*1e4),A_dsum=float(A_d[g].sum()*1e4),
        Ap_wk=float(A_leg_wk['PANIC'][j]*1e4),Ap_dsum=float(Aleg_d['PANIC'][g].sum()*1e4),
        AW4_wk=float(A_leg_wk['W4'][j]*1e4),A62_wk=float(A_leg_wk['62'][j]*1e4))
    print(f"WEEK2076 {wk_lab[j]} {dts[g[0]]}..{dts[g[-1]]} ndays={len(g)} "
          f"bench_wk_bps={rb[j]*1e4:.1f} bench_daily_sum_bps={bench_d[g].sum()*1e4:.1f} "
          f"compounding_diff_bps={rb[j]*1e4-bench_d[g].sum()*1e4:+.1f} "
          + " ".join(f"{nm}_expo={leg_ebar[nm][j]:.4f}" for nm in names) +
          f" combo_expo={combo_wk[j]:.4f} cash={1-combo_wk[j]:.4f} "
          f"A_wk_bps={A_seedmean[j]*1e4:.1f} A_daily_sum_bps={A_d[g].sum()*1e4:.1f} "
          f"A62_wk_bps={A_leg_wk['62'][j]*1e4:.1f} AW4_wk_bps={A_leg_wk['W4'][j]*1e4:.1f} "
          f"A_panic_wk_bps={A_leg_wk['PANIC'][j]*1e4:.1f} A_panic_daily_sum_bps={Aleg_d['PANIC'][g].sum()*1e4:.1f} "
          f"W4_fill_vs_zero_bps={fill0:+.1f} W4_fill_vs_other5mean_bps={fill_oth:+.1f} "
          + " ".join(f"{nm}_legret_wk_seedmean_pct={legret_wk[nm][j]*100:+.2f}" for nm in names) + " "
          + " ".join(f"{nm}_legret_wk_seedmed_pct={legret_wk_med[nm][j]*100:+.2f}" for nm in names) +
          f" w4_band_sum={int(w4_band[g].sum())} cand62_sum={int(cand62[g].sum())} "
          f"nDN_mean={ndn_day[g].mean():.1f} nDN_max={ndn_day[g].max():.0f} gate_open={int(gate_day[g].sum())}/{len(g)}")
for lab in ["2025-37","2025-39"]:
    j=wk2076[lab]['j']; g=wk2076[lab]['g']
    for i in g:
        print(f"DAY2076 {lab} {dts[i]} bench_bps={bench_d[i]*1e4:+.1f} "
              + " ".join(f"{nm}_expo={expo_d[nm][i]:.4f}" for nm in names) +
              f" combo_expo={combo_d[i]:.4f} cash={1-combo_d[i]:.4f} "
              f"A_day_bps={A_d[i]*1e4:+.1f} "
              + " ".join(f"A_{nm}_day_bps={Aleg_d[nm][i]*1e4:+.1f}" for nm in names) +
              f" W4_fill_vs_zero_day_bps={expo_d['W4'][i]*bench_d[i]/3*1e4:+.1f} "
              + " ".join(f"{nm}_legret_day_seedmean_bps={legret_d[nm][i]*1e4:+.1f}" for nm in names) +
              f" nDN={ndn_day[i]:.0f} gate_open={int(gate_day[i])} cand62={int(cand62[i])} w4_band={int(w4_band[i])}")
    bd=bench_d[g]*1e4; ad=A_d[g]*1e4; apd=Aleg_d['PANIC'][g]*1e4
    fd=expo_d['W4'][g]*bench_d[g]/3*1e4
    print(f"DAYSUM2076 {lab} bench_daily_sum_bps={bd.sum():.1f} bench_gross_pos_bps={bd[bd>0].sum():.1f} "
          f"bench_gross_neg_bps={bd[bd<0].sum():.1f} bench_pos_days={int((bd>0).sum())}/{len(g)} "
          f"bench_worst_day={dts[g[int(np.argmin(bd))]]} bench_worst_bps={bd.min():.1f} "
          f"bench_best_day={dts[g[int(np.argmax(bd))]]} bench_best_bps={bd.max():.1f} "
          f"A_daily_sum_bps={ad.sum():.1f} A_daily_gross_neg_bps={ad[ad<0].sum():.1f} "
          f"A_daily_gross_pos_bps={ad[ad>0].sum():.1f} A_worst_day={dts[g[int(np.argmin(ad))]]} "
          f"A_worst_day_bps={ad.min():.1f} A_worst_day_share_of_gross_neg%={abs(ad.min())/abs(ad[ad<0].sum())*100 if (ad<0).any() else float('nan'):.1f} "
          f"A_panic_daily_sum_bps={apd.sum():.1f} A_panic_daily_gross_neg_bps={apd[apd<0].sum():.1f} "
          f"A_panic_daily_gross_pos_bps={apd[apd>0].sum():.1f} "
          f"W4_fill_vs_zero_daily_sum_bps={fd.sum():.1f} W4_fill_vs_zero_wk_bps={wk2076[lab]['fill0']:+.1f} "
          f"W4_legret_wk_seedmean_pct={legret_wk['W4'][j]*100:+.2f} W4_legret_wk_seedmed_pct={legret_wk_med['W4'][j]*100:+.2f} "
          f"W4_legret_daily_sum_seedmean_bps={legret_d['W4'][g].sum()*1e4:+.1f}")
# September gross/net concentration and the two-peak accounting
A_sep=A_seedmean[sep_wi]*1e4; Ap_sep=A_leg_wk['PANIC'][sep_wi]*1e4; AW4_sep=A_leg_wk['W4'][sep_wi]*1e4
fill0_sep=np.array([wk2076[wk_lab[j]]['fill0'] for j in sep_wi])
filloth_sep=np.array([wk2076[wk_lab[j]]['fill_oth'] for j in sep_wi])
j37=wk2076["2025-37"]['j']; j39=wk2076["2025-39"]['j']
i37=list(sep_wi).index(j37); i39=list(sep_wi).index(j39)
print(f"SEP2076 A_net_bps={A_sep.sum():.1f} A_gross_neg_bps={A_sep[A_sep<0].sum():.1f} A_gross_pos_bps={A_sep[A_sep>0].sum():.1f} "
      f"A_neg_weeks={int((A_sep<0).sum())}/{len(sep_wi)} worst_A_week={wk_lab[sep_wi[int(np.argmin(A_sep))]]} worst_A_bps={A_sep.min():.1f} "
      f"W37_share_of_A_gross_neg%={abs(A_sep[i37])/abs(A_sep[A_sep<0].sum())*100:.1f} "
      f"A_panic_net_bps={Ap_sep.sum():.1f} A_panic_gross_neg_bps={Ap_sep[Ap_sep<0].sum():.1f} "
      f"A_panic_gross_pos_bps={Ap_sep[Ap_sep>0].sum():.1f} worst_Apanic_week={wk_lab[sep_wi[int(np.argmin(Ap_sep))]]} "
      f"worst_Apanic_bps={Ap_sep.min():.1f} W37_share_of_Apanic_gross_neg%={abs(Ap_sep[i37])/abs(Ap_sep[Ap_sep<0].sum())*100:.1f} "
      f"AW4_net_bps={AW4_sep.sum():.1f} AW4_gross_neg_bps={AW4_sep[AW4_sep<0].sum():.1f} AW4_W39_bps={AW4_sep[i39]:+.1f} "
      f"W4_fill_vs_zero_sep_bps={fill0_sep.sum():+.1f} W4_fill_vs_zero_W39_bps={fill0_sep[i39]:+.1f} "
      f"W39_share_of_fill_vs_zero%={fill0_sep[i39]/fill0_sep.sum()*100 if abs(fill0_sep.sum())>1e-9 else float('nan'):.1f} "
      f"W4_fill_vs_other5_sep_bps={filloth_sep.sum():+.1f} W4_fill_vs_other5_W39_bps={filloth_sep[i39]:+.1f} "
      f"W39_share_of_fill_vs_other5%={filloth_sep[i39]/filloth_sep.sum()*100:.1f} "
      f"A_W39_bps={A_sep[i39]:+.1f} A_panic_W39_bps={Ap_sep[i39]:+.1f} bench_W39_bps={rb[j39]*1e4:.1f} "
      f"W4_expo_sep_wkEq={leg_ebar['W4'][sep_wi].mean():.4f} W4_expo_other5_wkEq={oth5_w4:.4f} "
      f"W4_expo_ratio_sep_over_other5={leg_ebar['W4'][sep_wi].mean()/oth5_w4:.2f} "
      f"W4_expo_pos_weeks_sep={int((leg_ebar['W4'][sep_wi]>1e-12).sum())}/{len(sep_wi)} "
      f"w4_band_sep={int(w4_band[np.concatenate([np.array(GROUPS[j]) for j in sep_wi])].sum())} "
      f"w4_band_W39={int(w4_band[np.array(GROUPS[j39])].sum())}")
print("NOTE2076 -71.7bps is W37 A_panic component (=(0-1)*Rb/3), not total A cash drag "
      "(W37 A total is printed above, about double, because 62 full + W4/panic zero => combo expo 1/3, cash 2/3); "
      "W39 absolute A/AW4 are positive, its drag is incremental fill-in vs zero/other5 baseline only; "
      "daily A sums differ from weekly A by bench compounding and within-week expo timing; descriptive only.")
_f39=float(expo_d['W4'][np.array(GROUPS[j39])].max())
_gross39=float(legret_wk['W4'][j39]/_f39+0.005)
_fill_d_sep=float(sum(expo_d['W4'][np.array(GROUPS[j])].dot(bench_d[np.array(GROUPS[j])])/3*1e4 for j in sep_wi))
print(f"ANCHOR2071_W39 W4_lot_fraction={_f39:.4f} W4_legret_wk_pct={legret_wk['W4'][j39]*100:+.2f} "
      f"implied_gross_trade_ret_pct={_gross39*100:+.2f} must=+16.27 "
      f"W4_fill_vs_zero_daily_sum_sep_bps={_fill_d_sep:+.1f} W4_fill_vs_zero_wk_sep_bps={fill0_sep.sum():+.1f} "
      f"wk_minus_daily_fill_bps={fill0_sep.sum()-_fill_d_sep:+.1f}")
checks.append(("anchor_2071_W4_gross_trade_+16.27_2076",bool(abs(_gross39*100-16.27)<0.05)))
checks.append(("anchor_2066_bench_sep17.9_other108.1_2076",bool(abs(d_sep['bench_wk']-17.9)<0.05 and abs(d_oth['bench_wk']-108.1)<0.05)))
checks.append(("anchor_2066_panic_trig0_W4ratio2.01_fill-14.5_2076",bool(d_sep['panic_days']==0 and abs(leg_ebar['W4'][sep_wi].mean()/oth5_w4-2.01)<0.005 and abs(filloth_sep.sum()-(-14.5))<0.05)))
checks.append(("anchor_W37_Apanic_-71.7_2076",bool(abs(Ap_sep[i37]-(-71.7))<0.05 and int(np.argmin(Ap_sep))==i37)))
checks.append(("anchor_W37_Atotal_double_Apanic_2076",bool(abs(A_sep[i37]-2*Ap_sep[i37])<0.05 and abs(combo_wk[j37]-1/3)<1e-9)))
checks.append(("anchor_2071_W4_only_W39_band3_bench-110.2_2076",bool(int((leg_ebar['W4'][sep_wi]>1e-12).sum())==1 and leg_ebar['W4'][j39]>1e-12 and int(w4_band[np.array(GROUPS[j39])].sum())==3 and abs(rb[j39]*1e4-(-110.2))<0.05)))
checks.append(("daily_A_legs_sum_2076",bool(np.abs(A_d-sum(Aleg_d.values())).max()<1e-12)))
checks.append(("sep_A_legs_sum_2076",bool(abs(A_sep.sum()-(float(A_leg_wk['62'][sep_wi].sum()*1e4)+AW4_sep.sum()+Ap_sep.sum()))<1e-6)))
checks.append(("fill_vs_zero_only_W39_2076",bool(abs(fill0_sep.sum()-fill0_sep[i39])<1e-9)))

# ---------- 2081: 2025-09 W40 second-peak daily decomposition vs W37 ----------
# Frozen 2076 caliber verbatim above. Fixed contrast: W40 (2nd most negative A
# week in 2025-09) vs W37 (most negative), daily bench/expo/cash/A + Sep gross-
# negative tail composition. Cash-drag type iff expo path = W37 type (62 full,
# W4/panic zero, cash 2/3, A=-2/3*Rb, AW4=Apanic=A/2); exposure type would need
# nonzero/timing-varying W4/panic expo. Daily A analogue as 2076. No rule change.
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", os.path.abspath(__file__)]:
    _h=hashlib.sha256()
    with open(_p,"rb") as _f:
        for _chunk in iter(lambda:_f.read(1<<20),b""): _h.update(_chunk)
    print(f"MANIFEST2081 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("TRIALS2081 trials=0 frozen 2076/2066 legs/costs/definitions; fixed W40 vs W37 daily decomposition; no threshold scan; no rule change; no split-half; no passing verdict (292)")
j40=wk2076["2025-40"]['j']; i40=list(sep_wi).index(j40)
for lab in ["2025-40","2025-37"]:
    j=wk2076[lab]['j']; g=wk2076[lab]['g']
    print(f"WEEK2081 {lab} {dts[g[0]]}..{dts[g[-1]]} ndays={len(g)} "
          f"bench_wk_bps={rb[j]*1e4:.1f} bench_daily_sum_bps={bench_d[g].sum()*1e4:.1f} "
          f"bench_per_day_bps={rb[j]*1e4/len(g):+.1f} "
          + " ".join(f"{nm}_expo={leg_ebar[nm][j]:.4f}" for nm in names) +
          f" combo_expo={combo_wk[j]:.4f} cash={1-combo_wk[j]:.4f} "
          f"A_wk_bps={A_seedmean[j]*1e4:.1f} A_daily_sum_bps={A_d[g].sum()*1e4:.1f} "
          f"A_per_day_bps={A_seedmean[j]*1e4/len(g):+.1f} "
          f"A62_wk_bps={A_leg_wk['62'][j]*1e4:.1f} AW4_wk_bps={A_leg_wk['W4'][j]*1e4:.1f} "
          f"A_panic_wk_bps={A_leg_wk['PANIC'][j]*1e4:.1f} "
          f"A_over_bench={A_seedmean[j]/rb[j]:+.4f} "
          + " ".join(f"{nm}_legret_wk_seedmean_pct={legret_wk[nm][j]*100:+.2f}" for nm in names) + " "
          + " ".join(f"{nm}_legret_wk_seedmed_pct={legret_wk_med[nm][j]*100:+.2f}" for nm in names) +
          f" w4_band_sum={int(w4_band[g].sum())} cand62_sum={int(cand62[g].sum())} "
          f"nDN_mean={ndn_day[g].mean():.1f} nDN_max={ndn_day[g].max():.0f} gate_open={int(gate_day[g].sum())}/{len(g)}")
    for i in g:
        print(f"DAY2081 {lab} {dts[i]} bench_bps={bench_d[i]*1e4:+.1f} "
              + " ".join(f"{nm}_expo={expo_d[nm][i]:.4f}" for nm in names) +
              f" combo_expo={combo_d[i]:.4f} cash={1-combo_d[i]:.4f} "
              f"A_day_bps={A_d[i]*1e4:+.1f} "
              + " ".join(f"A_{nm}_day_bps={Aleg_d[nm][i]*1e4:+.1f}" for nm in names) +
              " " + " ".join(f"{nm}_legret_day_seedmean_bps={legret_d[nm][i]*1e4:+.1f}" for nm in names) +
              f" nDN={ndn_day[i]:.0f} gate_open={int(gate_day[i])} cand62={int(cand62[i])} w4_band={int(w4_band[i])}")
    bd=bench_d[g]*1e4; ad=A_d[g]*1e4
    print(f"DAYSUM2081 {lab} ndays={len(g)} bench_daily_sum_bps={bd.sum():.1f} bench_gross_pos_bps={bd[bd>0].sum():.1f} "
          f"bench_gross_neg_bps={bd[bd<0].sum():.1f} bench_pos_days={int((bd>0).sum())}/{len(g)} "
          f"bench_best_day={dts[g[int(np.argmax(bd))]]} bench_best_bps={bd.max():+.1f} "
          f"bench_best_day_share_of_gross_pos%={bd.max()/bd[bd>0].sum()*100 if (bd>0).any() else float('nan'):.1f} "
          f"A_daily_sum_bps={ad.sum():.1f} A_daily_gross_neg_bps={ad[ad<0].sum():.1f} "
          f"A_daily_gross_pos_bps={ad[ad>0].sum():.1f} A_neg_days={int((ad<0).sum())}/{len(g)} "
          f"A_worst_day={dts[g[int(np.argmin(ad))]]} A_worst_day_bps={ad.min():.1f} "
          f"A_worst_day_share_of_gross_neg%={abs(ad.min())/abs(ad[ad<0].sum())*100 if (ad<0).any() else float('nan'):.1f} "
          f"A_top2_days_share_of_gross_neg%={abs(np.sort(ad)[:2].sum())/abs(ad[ad<0].sum())*100 if (ad<0).any() else float('nan'):.1f} "
          f"expo_range_combo={combo_d[g].max()-combo_d[g].min():.4f} cash_range={(1-combo_d[g]).max()-(1-combo_d[g]).min():.4f}")
# September gross-negative tail composition (weekly A, 2076 caliber)
_neg=A_sep[A_sep<0]; _pos=A_sep[A_sep>0]
_order=np.argsort(A_sep)
print(f"SEP2081 A_net_bps={A_sep.sum():.1f} A_gross_neg_bps={_neg.sum():.1f} A_gross_pos_bps={_pos.sum():.1f} "
      f"A_neg_weeks={int((A_sep<0).sum())}/{len(sep_wi)} A_pos_weeks={int((A_sep>0).sum())}/{len(sep_wi)} "
      f"rank1_week={wk_lab[sep_wi[_order[0]]]} rank1_A_bps={A_sep[_order[0]]:.1f} "
      f"rank1_share_of_gross_neg%={abs(A_sep[_order[0]])/abs(_neg.sum())*100:.1f} "
      f"rank2_week={wk_lab[sep_wi[_order[1]]]} rank2_A_bps={A_sep[_order[1]]:.1f} "
      f"rank2_share_of_gross_neg%={abs(A_sep[_order[1]])/abs(_neg.sum())*100:.1f} "
      f"rank2_over_rank1_abs={abs(A_sep[_order[1]])/abs(A_sep[_order[0]]):.3f} "
      f"top2_share_of_gross_neg%={abs(A_sep[_order[:2]].sum())/abs(_neg.sum())*100:.1f} "
      f"pos_offset_share_of_gross_neg%={_pos.sum()/abs(_neg.sum())*100:.1f} "
      f"net_over_gross_neg%={abs(A_sep.sum())/abs(_neg.sum())*100:.1f} "
      + " ".join(f"{wk_lab[sep_wi[k]]}_A_bps={A_sep[k]:+.1f}" for k in range(len(sep_wi))) + " "
      + " ".join(f"{wk_lab[sep_wi[k]]}_bench_bps={rb[sep_wi[k]]*1e4:+.1f}" for k in range(len(sep_wi))) + " "
      + " ".join(f"{wk_lab[sep_wi[k]]}_cash={1-combo_wk[sep_wi[k]]:.4f}" for k in range(len(sep_wi))))
# September daily tail: where W40/W37 days sit among all Sep days (daily A analogue)
_sep_days=np.concatenate([np.array(GROUPS[j]) for j in sep_wi])
_ad_sep=A_d[_sep_days]*1e4; _bd_sep=bench_d[_sep_days]*1e4
_g40=np.array(GROUPS[j40]); _g37=np.array(GROUPS[j37])
print(f"SEPDAILY2081 ndays={len(_sep_days)} bench_daily_sum_bps={_bd_sep.sum():.1f} "
      f"A_daily_sum_bps={_ad_sep.sum():.1f} A_daily_gross_neg_bps={_ad_sep[_ad_sep<0].sum():.1f} "
      f"A_daily_gross_pos_bps={_ad_sep[_ad_sep>0].sum():.1f} A_neg_days={int((_ad_sep<0).sum())}/{len(_sep_days)} "
      f"W37_daily_A_sum_bps={A_d[_g37].sum()*1e4:.1f} W37_share_of_daily_gross_neg%={abs(A_d[_g37][A_d[_g37]<0].sum()*1e4)/abs(_ad_sep[_ad_sep<0].sum())*100:.1f} "
      f"W40_daily_A_sum_bps={A_d[_g40].sum()*1e4:.1f} W40_share_of_daily_gross_neg%={abs(A_d[_g40][A_d[_g40]<0].sum()*1e4)/abs(_ad_sep[_ad_sep<0].sum())*100:.1f} "
      f"W37plusW40_share_of_daily_gross_neg%={(abs(A_d[_g37][A_d[_g37]<0].sum()*1e4)+abs(A_d[_g40][A_d[_g40]<0].sum()*1e4))/abs(_ad_sep[_ad_sep<0].sum())*100:.1f} "
      f"worst_sep_day={dts[_sep_days[int(np.argmin(_ad_sep))]]} worst_sep_A_day_bps={_ad_sep.min():.1f} "
      f"W40_day_ranks_in_sep_A_asc=" + ",".join(str(int((_ad_sep<A_d[i]*1e4).sum())+1) for i in _g40) +
      f" W37_day_ranks_in_sep_A_asc=" + ",".join(str(int((_ad_sep<A_d[i]*1e4).sum())+1) for i in _g37))
print("NOTE2081 W40 is a 2-trading-day week by first-day month attribution (2025-09-29..30); "
      "per-day rates printed alongside weekly totals so duration is not hidden; "
      "daily A sums differ from weekly A by bench compounding only when expo is constant; descriptive only.")
checks.append(("anchor_W40_A_-74.9_2081",bool(abs(A_sep[i40]-(-74.9))<0.05 and int(_order[1])==i40)))
checks.append(("anchor_W37_A_-143.4_share65.7_2081",bool(abs(A_sep[i37]-(-143.4))<0.05 and abs(abs(A_sep[i37])/abs(_neg.sum())*100-65.7)<0.05 and int(_order[0])==i37)))
checks.append(("anchor_W40_share34.3_top2_100_2081",bool(abs(abs(A_sep[i40])/abs(_neg.sum())*100-34.3)<0.05 and abs(abs(A_sep[_order[:2]].sum())/abs(_neg.sum())*100-100.0)<0.05 and int((A_sep<0).sum())==2)))
checks.append(("W40_W37_same_cash_type_2081",bool(abs(combo_wk[j40]-1/3)<1e-9 and abs(combo_wk[j37]-1/3)<1e-9
    and leg_ebar['62'][j40]>1-1e-9 and leg_ebar['W4'][j40]<1e-12 and leg_ebar['PANIC'][j40]<1e-12
    and abs(A_seedmean[j40]+2*rb[j40]/3)<1e-12 and abs(A_seedmean[j37]+2*rb[j37]/3)<1e-12)))
checks.append(("W40_legs_equal_split_2081",bool(abs(AW4_sep[i40]-Ap_sep[i40])<0.05 and abs(AW4_sep[i40]-A_sep[i40]/2)<0.05
    and abs(float(A_leg_wk['62'][j40]*1e4))<0.05)))
checks.append(("W40_ndays2_bench112.3_2081",bool(len(_g40)==2 and abs(rb[j40]*1e4-112.3)<0.05 and abs(rb[j37]*1e4-215.1)<0.05)))
checks.append(("daily_A_legs_sum_W40W37_2081",bool(np.abs(A_d[np.concatenate([_g40,_g37])]-sum(Aleg_d[nm][np.concatenate([_g40,_g37])] for nm in names)).max()<1e-12)))
checks.append(("sep_tail_closes_2081",bool(abs(_neg.sum()+_pos.sum()-A_sep.sum())<1e-6 and abs(A_sep.sum()-(-73.1))<0.05)))

for nm,okc in checks: print(f"CHECK {nm} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)}")
