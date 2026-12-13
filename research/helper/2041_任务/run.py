"""2041: 2024 monthly concentration of A sum-of-squares (2036/2031 caliber frozen).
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

# ---------- 2041: 2024 monthly concentration of A SS (descriptive, no rule change) ----------
# Week assigned to month/year of its first trading day (same convention as wk_year).
# SS shares: pooled-demeaned A (2036 definition); within-2024 share = month SS / 2024 SS.
# Bench SS: pooled-demeaned weekly bench return Rb, same construction.
# A == (combo_ebar-1)*Rb exactly (mean of legs); verified below. Constant-expo
# counterfactual is arithmetic attribution only, not a rule.
wk_month=np.array([dts[g[0]][:7] for g in GROUPS])
idx24=np.where(wk_year==2024)[0]
A24=A[:,idx24]
ss24=((A24-A.mean(1,keepdims=True))**2).sum(1)
ss24_share=ss24/SS_tot*100
print(f"ANCHOR2041 2024_SS_share_pooled%={med3(ss24_share)} must=37.40 nwk2024={len(idx24)}")
checks.append(("anchor_2024_ss_37.40",bool(abs(np.median(ss24_share)-37.40)<0.01)))
combo_ebar=np.mean([expo_leg[nm] for nm in names],axis=0)  # (30,nwk)
idA=np.abs(A-(combo_ebar-1)*rb[None,:]).max()
print(f"IDENTITY2041 max|A-(ebar_combo-1)*Rb|={idA:.3e}")
checks.append(("A_expo_identity",bool(idA<1e-12)))
bench_ss_tot=((rb-rb.mean())**2).sum(); bench_ss24=((rb[idx24]-rb.mean())**2).sum()
print(f"BENCHSS2024 share_pooled%={bench_ss24/bench_ss_tot*100:.2f} bench_sd2024_bps={rb[idx24].std(ddof=1)*1e4:.1f} bench_sd_pooled_bps={rb.std(ddof=1)*1e4:.1f}")
rows=[]
for mo in sorted(set(wk_month[idx24])):
    idx=np.where(wk_month==mo)[0]
    ss_m=((A[:,idx]-A.mean(1,keepdims=True))**2).sum(1)
    bss_m=((rb[idx]-rb.mean())**2).sum()
    varA_share=np.array([A[k,idx].var(ddof=1)/d["Eact"][k,idx].var(ddof=1)*100 if len(idx)>2 else np.nan for k in range(30)])
    row=dict(mo=mo,nwk=len(idx),expo=float(combo_ebar[:,idx].mean()),
             Amean=float(np.median(A[:,idx].mean(1))*1e4),Asd=float(np.median(A[:,idx].std(1,ddof=1))*1e4),
             ss_pool=float(np.median(ss_m/SS_tot*100)),ss_24=float(np.median(ss_m/ss24*100)),
             bench_mean=float(rb[idx].mean()*1e4),bench_sd=float(rb[idx].std(ddof=1)*1e4),
             bench_ss_pool=float(bss_m/bench_ss_tot*100),bench_ss_24=float(bss_m/bench_ss24*100),
             share_varA=float(np.median(varA_share)))
    rows.append(row)
    print(f"MONTH2024 {mo} nwk={row['nwk']} combo_expo={row['expo']:.4f} cash={1-row['expo']:.4f} "
          f"A_mean_bps_med={row['Amean']:.1f} A_sd_bps_med={row['Asd']:.2f} share_varA_within_month%_med={row['share_varA']:.2f} "
          f"SS_share_pooled%_med={row['ss_pool']:.2f} SS_share_within2024%_med={row['ss_24']:.2f} "
          f"bench_mean_bps={row['bench_mean']:.1f} bench_sd_bps={row['bench_sd']:.1f} "
          f"benchSS_share_pooled%={row['bench_ss_pool']:.2f} benchSS_share_within2024%={row['bench_ss_24']:.2f}")
checks.append(("month_partition_2024",bool(sum(r['nwk'] for r in rows)==len(idx24) and len(rows)==12)))
checks.append(("month_ss_sums_2024",bool(abs(sum(r['ss_24'] for r in rows)-100)<0.5)))
srt=sorted(rows,key=lambda r:-r['ss_24']); bsrt=sorted(rows,key=lambda r:-r['bench_ss_24'])
def conc(vals):
    v=np.array(vals)/100.0; return (v[0]*100, v[:2].sum()*100, v[:3].sum()*100, v[:4].sum()*100,
                                   float((v**2).sum()), float(1/(v**2).sum()))
ca=conc([r['ss_24'] for r in srt]); cb=conc([r['bench_ss_24'] for r in bsrt])
print("RANK2024_A "+" ".join(f"{r['mo'][5:]}:{r['ss_24']:.2f}%" for r in srt))
print("RANK2024_BENCHSS "+" ".join(f"{r['mo'][5:]}:{r['bench_ss_24']:.2f}%" for r in bsrt))
print(f"CONC2024 A_top1%={ca[0]:.2f} top2%={ca[1]:.2f} top3%={ca[2]:.2f} top4%={ca[3]:.2f} HHI={ca[4]:.4f} eff_months={ca[5]:.2f} "
      f"uniform_HHI={1/12:.4f} months_above_uniform={sum(1 for r in rows if r['ss_24']>100/12)}")
print(f"CONC2024_BENCH benchSS_top1%={cb[0]:.2f} top2%={cb[1]:.2f} top3%={cb[2]:.2f} top4%={cb[3]:.2f} HHI={cb[4]:.4f} eff_months={cb[5]:.2f}")
from scipy.stats import spearmanr, pearsonr
print(f"CORR2024_MONTH spearman_Ashare_vs_benchSSshare={spearmanr([r['ss_24'] for r in rows],[r['bench_ss_24'] for r in rows]).statistic:.3f} "
      f"spearman_Ashare_vs_bench_sd={spearmanr([r['ss_24'] for r in rows],[r['bench_sd'] for r in rows]).statistic:.3f} "
      f"spearman_Ashare_vs_cash={spearmanr([r['ss_24'] for r in rows],[1-r['expo'] for r in rows]).statistic:.3f} n=12")
for lab,mos in [("2024H1",[f"2024-{m:02d}" for m in range(1,7)]),("2024H2",[f"2024-{m:02d}" for m in range(7,13)]),
                ("2024Q1",[f"2024-{m:02d}" for m in range(1,4)]),("2024Q2",[f"2024-{m:02d}" for m in range(4,7)]),
                ("2024Q3",[f"2024-{m:02d}" for m in range(7,10)]),("2024Q4",[f"2024-{m:02d}" for m in range(10,13)])]:
    idx=np.where(np.isin(wk_month,mos))[0]
    ss=((A[:,idx]-A.mean(1,keepdims=True))**2).sum(1)
    print(f"PERIOD2024 {lab} nwk={len(idx)} SS_share_pooled%_med={np.median(ss/SS_tot*100):.2f} SS_share_within2024%_med={np.median(ss/ss24*100):.2f} "
          f"combo_expo={combo_ebar[:,idx].mean():.4f} bench_sd_bps={rb[idx].std(ddof=1)*1e4:.1f} bench_mean_bps={rb[idx].mean()*1e4:.1f}")
# top weeks within 2024
wk_ss24=np.median(((A24-A.mean(1,keepdims=True))**2)/ss24[:,None]*100,axis=0)
ordw=np.argsort(-wk_ss24)
print("TOPWEEKS2024 "+" ".join(f"{wk_lab[idx24[j]]}({dts[GROUPS[idx24[j]][0]]}):{wk_ss24[j]:.2f}%" for j in ordw[:6])+
      f" top1wk%={wk_ss24[ordw[0]]:.2f} top4wk%={wk_ss24[ordw[:4]].sum():.2f}")
# constant-expo arithmetic counterfactual (2024 mean combo expo, per seed)
expo24=float(combo_ebar[:,idx24].mean())
Acf=(expo24-1)*rb
ss_cf_tot=((Acf-Acf.mean())**2).sum(); ss_cf24=((Acf[idx24]-Acf.mean())**2).sum()
cf_rows=[]
for mo in sorted(set(wk_month[idx24])):
    idx=np.where(wk_month==mo)[0]
    cf_rows.append(((Acf[idx]-Acf.mean())**2).sum()/ss_cf24*100)
cf_srt=sorted(cf_rows,reverse=True)
print(f"CONSTEXPO2041 expo24={expo24:.4f} SS2024_share_pooled%={ss_cf24/ss_cf_tot*100:.2f} "
      f"within2024_top1%={cf_srt[0]:.2f} top3%={sum(cf_srt[:3]):.2f} HHI={sum((x/100)**2 for x in cf_rows):.4f} (arithmetic only)")
# context: each year's top month share within year + monthly bench sd distribution
allmo=[]
for y in range(2021,2027):
    idxy=np.where(wk_year==y)[0]
    ssy=((A[:,idxy]-A.mean(1,keepdims=True))**2).sum(1)
    mrows=[]
    for mo in sorted(set(wk_month[idxy])):
        idx=np.where(wk_month==mo)[0]
        ss_m=((A[:,idx]-A.mean(1,keepdims=True))**2).sum(1)
        mrows.append((mo,float(np.median(ss_m/ssy*100)),float(rb[idx].std(ddof=1)*1e4),len(idx)))
        allmo.append((mo,float(rb[idx].std(ddof=1)*1e4)))
    mrows_s=sorted(mrows,key=lambda x:-x[1])
    print(f"YEARMONTH {y} nmonths={len(mrows)} top_month={mrows_s[0][0]} top_share_within_year%={mrows_s[0][1]:.2f} "
          f"top3_share%={sum(x[1] for x in mrows_s[:3]):.2f} bench_sd_month_med_bps={np.median([x[2] for x in mrows]):.1f} bench_sd_month_max_bps={max(x[2] for x in mrows):.1f}")
bsd=np.array([x[1] for x in allmo]); bsd24=np.array([r['bench_sd'] for r in rows])
print(f"BENCHSD_MONTHS all_n={len(allmo)} med_bps={np.median(bsd):.1f} p90_bps={np.percentile(bsd,90):.1f} max_bps={bsd.max():.1f} "
      f"2024_med_bps={np.median(bsd24):.1f} 2024_min_bps={bsd24.min():.1f} 2024_max_bps={bsd24.max():.1f} "
      f"2024_months_above_allmed={int((bsd24>np.median(bsd)).sum())}/12 2024_months_above_allp90={int((bsd24>np.percentile(bsd,90)).sum())}/12")
print("TRIALS2041 frozen 2036 legs/costs; 2024 monthly/quarterly splits fixed descriptive partitions; "
      "new_param_search=0; no threshold scan; no rule change; no split-half; no passing verdict (292)")
print("NOTE2041 week->month by first trading day; monthly share_varA denominator=within-month Var(Eact), "
      "nwk~4-5 noisy, SS shares are main caliber; bench EW no cost; delisting coverage per leg unverified.")

for nm,okc in checks: print(f"CHECK {nm} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)}")
print("TRIALS2036 legs=3 frozen x costs(0.25/0.5/1% anchors+all-share), main 0.5%; yearly/gate splits fixed "
      "descriptive partitions; new_param_search=0; no rule change; no split-half; no passing verdict (292)")
print("NOTE2036 A=(ebar-1)*Rb weekly combo mean of legs (2031); subset share_varA denominator=within-subset "
      "Var(Eact), not pooled; SS_share uses pooled-demeaned A; gate=62 lvl>MA20 known day-1 (above[t-1]); "
      "expo conventions differ by leg (62 binary/W4 lot/panic prev-close weight); daily-rebalance cost not "
      "charged unverified; benchmark EW no cost; delisting coverage per leg unverified; 2026 Jan-Nov only.")
