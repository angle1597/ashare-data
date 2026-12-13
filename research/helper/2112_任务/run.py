"""2112: 2026 decay attribution decision version. Engines/caliber verbatim from 2091/2086 (frozen 62/W4/PANIC, 2021-01-04..2026-11-30, 30 seeds, flat 0.25/0.5/1%, headline 0.5%). Only addition: exact daily 3-way decomposition of 2026 (Jan-Nov, 219d) per leg+combo: r_t = b_t [benchmark full exposure] + (e_t-1)*b_t [exposure] + (r_t-e_t*b_t) [selection/timing residual incl costs]; multiplicative counterfactuals f_bench=prod(1+b), f_expo=prod(1+e*b), f_act=prod(1+r); exposure effect=f_expo/f_bench, selection=f_act/f_expo. Historical Jan-Nov 2021-25 same decomposition; trailing fixed 60/126/252d windows ending 2026-11-30. Decision lines are ONE pre-declared round-number set for future paper checks (no threshold scan, trials=0); applying them to 2026-11-30 is a landing check, not evidence. No pass claim (292, no split-half). 2105 local dir absent, not used (unverified)."""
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

# ---------- 2112 decomposition + decision lines ----------
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2112_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2112 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
print("CUTOFF2112 window=2021-01-04..2026-11-30 y2026=Jan-Nov_219d incomplete_year=1 "
      "src_dirs=2086,2087,2091 local; 2105 local dir absent unverified not_used=1")

names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
COMBO = {}; CEXPO = {}
for cost in [0.0025, 0.005, 0.01]:
    COMBO[cost] = np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names], axis=0))
                            for k in range(30)])
    CEXPO[cost] = np.mean([EXPO[cost][nm] for nm in names], axis=0)
    curve_stats(f"COMBO_EW_RB_flat{cost}", COMBO[cost])
CURVES = {nm: LINES[0.005][nm] for nm in names}; CURVES["COMBO"] = COMBO[0.005]
EXPOS = {nm: EXPO[0.005][nm] for nm in names}; EXPOS["COMBO"] = CEXPO[0.005]
ALL = ["62", "W4", "PANIC", "COMBO"]
bench_d = mret[s0:e0+1]  # daily main-board EW return, aligned to dts

def decomp(curves, expos, i0, i1):
    """Per-seed exact decomposition over dts[i0..i1]. Returns dict of arrays."""
    b = bench_d[i0:i1+1]
    out = {k: [] for k in ["f_act","f_bench","f_expo","expo_eff","sel","expo_mean",
                           "arith_bench","arith_expo","arith_sel","arith_tot","comp_diff","mdd"]}
    for k in range(len(curves)):
        r = drets(curves[k])[i0:i1+1]; e = np.clip(expos[k][i0:i1+1], 0.0, 1.0)
        f_act = float(np.prod(1+r)); f_bench = float(np.prod(1+b)); f_expo = float(np.prod(1+e*b))
        ext = np.concatenate([[1.0], np.cumprod(1+r)])
        out["f_act"].append(f_act); out["f_bench"].append(f_bench); out["f_expo"].append(f_expo)
        out["expo_eff"].append(f_expo/f_bench); out["sel"].append(f_act/f_expo)
        out["expo_mean"].append(float(e.mean()))
        out["arith_bench"].append(float(b.sum())); out["arith_expo"].append(float(((e-1)*b).sum()))
        out["arith_sel"].append(float((r-e*b).sum())); out["arith_tot"].append(float(r.sum()))
        out["comp_diff"].append(f_act-1-float(r.sum()))
        out["mdd"].append(float((ext/np.maximum.accumulate(ext)-1).min()))
    return {k: np.array(v) for k, v in out.items()}

def show(tag, nm, dc):
    med = lambda k: float(np.median(dc[k]))
    print(f"{tag} {nm} f_act_med={med('f_act'):.4f} f_act_p10={np.percentile(dc['f_act'],10):.4f} f_act_p90={np.percentile(dc['f_act'],90):.4f} "
          f"f_bench={med('f_bench'):.4f} f_expo_med={med('f_expo'):.4f} expo_eff_med={med('expo_eff'):.4f} "
          f"sel_med={med('sel'):.4f} sel_p10={np.percentile(dc['sel'],10):.4f} sel_p90={np.percentile(dc['sel'],90):.4f} "
          f"sel_lt1_share={float((dc['sel']<1).mean()):.4f} expo_mean_med={med('expo_mean'):.4f} "
          f"arith_bench_pp={med('arith_bench')*100:+.2f} arith_expo_pp={med('arith_expo')*100:+.2f} "
          f"arith_sel_pp={med('arith_sel')*100:+.2f} arith_tot_pp={med('arith_tot')*100:+.2f} comp_diff_pp={med('comp_diff')*100:+.2f} "
          f"mdd_med_pct={med('mdd')*100:.2f}")
    return dc

i26 = [i for i, x in enumerate(dts) if x.startswith("2026")]
assert len(i26) == 219 and dts[i26[0]] >= "2026-01-01" and dts[i26[-1]] == "2026-11-30"
D26 = {}
for nm in ALL:
    D26[nm] = show("DECOMP2026", nm, decomp(CURVES[nm], EXPOS[nm], i26[0], i26[-1]))
# cost sensitivity of 2026 selection (same trades/exposure, cost in residual)
for cost in [0.0025, 0.01]:
    for nm in ALL:
        cv = COMBO[cost] if nm == "COMBO" else LINES[cost][nm]
        ex = CEXPO[cost] if nm == "COMBO" else EXPO[cost][nm]
        show(f"DECOMP2026_cost{cost}", nm, decomp(cv, ex, i26[0], i26[-1]))
# historical Jan-Nov 2021-2025, same decomposition (context, not threshold fitting)
for y in range(2021, 2026):
    iy = [i for i, x in enumerate(dts) if int(x[:4]) == y and int(x[5:7]) <= 11]
    for nm in ALL:
        show(f"HISTJANOV{y}", nm, decomp(CURVES[nm], EXPOS[nm], iy[0], iy[-1]))
# trailing fixed windows ending 2026-11-30 (no month picking)
TRAIL = {}
for Wd in [60, 126, 252]:
    for nm in ALL:
        TRAIL[(Wd, nm)] = show(f"TRAIL{Wd}", nm, decomp(CURVES[nm], EXPOS[nm], len(dts)-Wd, len(dts)-1))

# ---- ONE pre-declared decision rule set (round numbers, no scan; trials=0) ----
# Monthly check on first trading day, trailing 126d + 252d, per leg (combo = mean of legs, not separately gated):
#  STOP leg : sel126 < 0.94  OR  sel252 < 0.96          (selection itself broken, not benchmark)
#  HALVE    : sel126 < 0.98  OR  sel252 < 1.00  OR  f_act126 < 0.85 (absolute bleed guard)
#  CONTINUE : otherwise.  Benchmark-only fall (sel>=lines, f_act low via f_bench) -> HALVE at most, never STOP.
#  Re-entry after STOP: 126d sel >= 0.98 at a monthly check (paper shadow continues while stopped).
SEL126_STOP, SEL252_STOP, SEL126_HALVE, SEL252_HALVE, FACT126_HALVE = 0.94, 0.96, 0.98, 1.00, 0.85
print(f"RULE2112 monthly_check trailing126_252 STOP_if sel126<{SEL126_STOP} or sel252<{SEL252_STOP}; "
      f"HALVE_if sel126<{SEL126_HALVE} or sel252<{SEL252_HALVE} or f_act126<{FACT126_HALVE}; else CONTINUE; "
      f"reentry sel126>=0.98; benchmark_only_fall_never_STOP=1 thresholds_scanned=0")
for nm in ALL:
    s126 = float(np.median(TRAIL[(126, nm)]["sel"])); s252 = float(np.median(TRAIL[(252, nm)]["sel"]))
    f126 = float(np.median(TRAIL[(126, nm)]["f_act"])); fb126 = float(np.median(TRAIL[(126, nm)]["f_bench"]))
    s60 = float(np.median(TRAIL[(60, nm)]["sel"])); s26 = float(np.median(D26[nm]["sel"]))
    verdict = ("STOP" if (s126 < SEL126_STOP or s252 < SEL252_STOP)
               else "HALVE" if (s126 < SEL126_HALVE or s252 < SEL252_HALVE or f126 < FACT126_HALVE)
               else "CONTINUE")
    print(f"LANDING2112 {nm} sel60_med={s60:.4f} sel126_med={s126:.4f} sel252_med={s252:.4f} sel2026_med={s26:.4f} "
          f"f_act126_med={f126:.4f} f_bench126={fb126:.4f} verdict_at_2026-11-30={verdict} "
          f"dist_sel126_to_stop={s126-SEL126_STOP:+.4f} dist_sel252_to_stop={s252-SEL252_STOP:+.4f}")

checks = []
checks.append(("anchor_2091", bool(ok)))
checks.append(("combo_med_3.0055", bool(abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5)))
_f26 = {nm: float(np.median(D26[nm]["f_act"])) for nm in ALL}
checks.append(("y2026_factors_match_2091", bool(
    abs(_f26["62"]-0.9520) < 5e-5 and abs(_f26["W4"]-0.9424) < 5e-5 and
    abs(_f26["PANIC"]-0.8594) < 5e-5 and abs(_f26["COMBO"]-0.9274) < 5e-5 and
    abs(float(np.median(D26["COMBO"]["f_bench"]))-0.8438) < 5e-5)))
_id1 = max(float(np.abs(dc["arith_bench"]+dc["arith_expo"]+dc["arith_sel"]-dc["arith_tot"]).max()) for dc in D26.values())
_id2 = max(float(np.abs(dc["f_bench"]*dc["expo_eff"]*dc["sel"]-dc["f_act"]).max()) for dc in D26.values())
checks.append(("arith_identity", bool(_id1 < 1e-12)))
checks.append(("mult_identity", bool(_id2 < 1e-12)))
checks.append(("expo_in_01", bool(all(EXPOS[nm].min() >= -1e-9 and EXPOS[nm].max() <= 1+1e-9 for nm in ALL))))
print(f"IDENTITY2112 arith_max_err={_id1:.3e} mult_max_err={_id2:.3e} y2026_factors=" +
      " ".join(f"{nm}={_f26[nm]:.4f}" for nm in ALL))
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0 thresholds_scanned=0")
