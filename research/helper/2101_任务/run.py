"""2101: capital-capacity re-estimate for frozen three-leg main line
(62/W4/PANIC) + EW combo. Engines verbatim from 2086_task/run.py
(62/W4 1844 current arms, PANIC item11 panic_only), parameterized only by
entry fill fraction phi: required_yuan = capital * equity_multiple_before_entry
* slot_weight (62 weight 1; W4 weight = engine lot_fraction f frozen;
PANIC slot equity cap_j, starts 1/3); phi=min(1, lim*amt[entry_day,stock]/
required_yuan), amt from bs_aligned_v2.npz (yuan). Partial fill: invested
fraction phi of slot, rest cash, trade factor 1+phi*(r-cost) (final open
position marked 1+phi*r_mark, no cost, as engine). Exit side not capped.
Baseline capital=None => phi=1 must reproduce anchors 62 2.3442 / W4 3.7996 /
PANIC 2.0441 / combo 3.0055 at flat 0.5% or stop. Grid capital
1e4/1e5/1e6/1e7 yuan x lim 2%/5% of entry-day amount, 30 seeds, cost 0.5%.
Combo = per-seed daily-rebalanced EW of partial-fill leg curves.
Descriptive only, trials=0, no rule change, no pass claim (292).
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
def phi_of(capital, lim, req_mult, t, i):
    if capital is None: return 1.0
    a = AMTBS[t, i]
    if not np.isfinite(a) or a <= 0: return 0.0
    return float(min(1.0, lim * a / (capital * req_mult)))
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
def run62(k,cost,Hd=10,capital=None,lim=None):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0; expo=np.zeros(e0-s0+1); hold_phi=1.0; entries=[]
    for t in range(s0,e0+1):
        expo[t-s0]=1.0 if (hold>=0 and ent<t) else 0.0  # invested during day t (close t-1->t)
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+hold_phi*(r-cost)); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
                hold_phi=phi_of(capital,lim,cash,t,hold); entries.append((t,int(hold),hold_phi,float(AMTBS[t,hold]),float(cash)))
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
                    hold_phi=phi_of(capital,lim,cash,t,hold); entries.append((t,int(hold),hold_phi,float(AMTBS[t,hold]),float(cash)))
        eq[t-s0]=cash*(1-hold_phi+hold_phi*P[t,hold]/P[ent,hold]) if hold>=0 else cash
    return eq,ntr,expo,entries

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
def run_w4(cost,capital=None,lim=None):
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
        curve=np.ones(e0-s0+1); base=1.0; ti=0; expo=np.zeros(e0-s0+1); entries=[]
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]
                if 'phi' not in tr:
                    tr['phi']=phi_of(capital,lim,base*tr['f'],tr['en'],tr['i'])
                    entries.append((tr['en'],int(tr['i']),tr['phi'],float(AMTBS[tr['en'],tr['i']]),float(base*tr['f'])))
                expo[t-s0]=tr['f']*tr['phi']
                if t<tr['ex']: curve[t-s0]=base*(1+tr['f']*tr['phi']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else: base*=(1+tr['f']*tr['phi']*(tr['r']-cost)); curve[t-s0]=base
            else: curve[t-s0]=base
        runs.append((curve,len(taken),expo,entries))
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
def run_panic(cost,K=3,hold=10,capital=None,lim=None):
    cap=np.full(K,1.0/K); hold_i=[-1]*K; ent=[0]*K; exd=[0]*K; entp=np.zeros(K)
    eq=np.zeros(e0-s0+1); ntr=0; occ=0; expo=np.zeros(e0-s0+1); hold_phi=[1.0]*K; entries=[]
    pset=set(panic_days)
    for t in range(s0,e0+1):
        if t>s0:  # invested value at prev close / prev equity
            inv=sum(cap[j]*hold_phi[j]*Cf[t-1,hold_i[j]]/entp[j] for j in range(K) if hold_i[j]>=0 and ent[j]<t)
            expo[t-s0]=inv/eq[t-s0-1] if eq[t-s0-1]>0 else 0.0
        for j in range(K):
            i=hold_i[j]
            if i>=0 and t>=exd[j] and ((valid[t,i] and R[t,i]>-0.095) or t==e0):
                r=(C[t,i] if np.isfinite(C[t,i]) else Cf[t,i])/entp[j]-1
                cap[j]*=(1+hold_phi[j]*(r-cost)); ntr+=1; hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
                    hold_phi[j]=phi_of(capital,lim,cap[j],t,int(i)); entries.append((t,int(i),hold_phi[j],float(AMTBS[t,int(i)]),float(cap[j])))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*(1-hold_phi[j]+hold_phi[j]*Cf[t,hold_i[j]]/entp[j])
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq),expo,entries

# ---------- build lines per cost ----------
LINES={}; EXPO={}
for cost in [0.0025,0.005,0.01]:
    c62=[]; n62=[]; x62=[]
    for k in range(30):
        eq,n,xp,_e=run62(k,cost); c62.append(eq); n62.append(n); x62.append(xp)
    w4=run_w4(cost); cw4=np.array([r[0] for r in w4]); nw4=[r[1] for r in w4]; xw4=np.array([r[2] for r in w4])
    ep,npan,occ,xpan,_ep=run_panic(cost)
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

# ---------- combo (2086 caliber) ----------
import hashlib
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.abspath(__file__)]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2101 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

# ISO year+week chronological groups (2031 caliber) for combo curve_stats
_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
print(f"GROUPING2101 ISO-year-week chronological ngroups={len(GROUPS)}")

names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
COMBO = {}
for cost in [0.0025, 0.005, 0.01]:
    COMBO[cost] = np.array([np.cumprod(1+np.mean([drets(LINES[cost][nm][k]) for nm in names], axis=0))
                            for k in range(30)])
    curve_stats(f"COMBO_EW_RB_flat{cost}", COMBO[cost])

# ---------- 2101: capacity grid ----------
COST = 0.005; CAPS = [1e4, 1e5, 1e6, 1e7]; LIMS = [0.02, 0.05]
def run_all(cap, lim):
    c62 = []; e62 = []
    for k in range(30):
        eq, n, xp, en = run62(k, COST, capital=cap, lim=lim); c62.append(eq); e62 += en
    w4 = run_w4(COST, capital=cap, lim=lim)
    cw4 = np.array([r[0] for r in w4]); ew4 = [e for r in w4 for e in r[3]]
    ep, npan, occ, xpan, epan = run_panic(COST, capital=cap, lim=lim)
    curves = {"62": np.array(c62), "W4": cw4, "PANIC": np.tile(ep, (30, 1))}
    curves["COMBO"] = np.array([np.cumprod(1+np.mean([drets(curves[nm][k]) for nm in names], axis=0))
                                for k in range(30)])
    return curves, {"62": e62, "W4": ew4, "PANIC": epan}

base_curves, base_entries = run_all(None, None)
for nm in names:
    ent = base_entries[nm]; amts = np.array([e[3] for e in ent]); reqm = np.array([e[4] for e in ent])
    ok_amt = np.isfinite(amts) & (amts > 0)
    print(f"ENTRIES2101 {nm} pooled_entries={len(ent)} amt_missing_or_nonpos={int((~ok_amt).sum())} "
          f"entry_amt_yuan_p10={np.percentile(amts[ok_amt],10):.0f} entry_amt_yuan_med={np.median(amts[ok_amt]):.0f} "
          f"entry_amt_yuan_p90={np.percentile(amts[ok_amt],90):.0f} req_mult_med={np.median(reqm):.4f} "
          f"req_mult_p90={np.percentile(reqm,90):.4f} base_term_med={np.median(base_curves[nm][:,-1]):.4f}")
print(f"ENTRIES2101 COMBO base_term_med={np.median(base_curves['COMBO'][:,-1]):.4f} "
      f"base_term_p10={np.percentile(base_curves['COMBO'][:,-1],10):.4f} base_term_p90={np.percentile(base_curves['COMBO'][:,-1],90):.4f}")

RESULTS = {}
for lim in LIMS:
    for cap in CAPS:
        curves, entries = run_all(cap, lim)
        for nm in names + ["COMBO"]:
            term = curves[nm][:, -1]
            if nm == "COMBO":
                phis = np.array([e[2] for leg in names for e in entries[leg]])
            else:
                phis = np.array([e[2] for e in entries[nm]])
            full = float((phis >= 1-1e-12).mean()); meanphi = float(phis.mean())
            p10phi = float(np.percentile(phis, 10)); medphi = float(np.median(phis))
            RESULTS[(lim, cap, nm)] = dict(full=full, meanphi=meanphi, term_med=float(np.median(term)),
                                           phis=phis, term=term)
            print(f"CAP2101 {nm} cap_yuan={cap:.0f} lim={lim:.2f} pooled_entries={len(phis)} "
                  f"full_fill_share={full:.4f} mean_phi={meanphi:.4f} med_phi={medphi:.4f} p10_phi={p10phi:.4f} "
                  f"term_med={np.median(term):.4f} term_p10={np.percentile(term,10):.4f} term_p90={np.percentile(term,90):.4f} "
                  f"term_vs_base_med_ratio={np.median(term)/np.median(base_curves[nm][:,-1]):.4f}")

# tiny-capital identity: phi must be 1 everywhere (amt present) => curves = baseline
tiny_curves, tiny_entries = run_all(1.0, 0.02)
tiny_diff = max(float(np.abs(tiny_curves[nm]-base_curves[nm]).max()) for nm in names+["COMBO"])
tiny_minphi = min(min(e[2] for e in tiny_entries[nm]) for nm in names)
print(f"IDENTITY2101 tiny_cap_max_curve_diff={tiny_diff:.3e} tiny_cap_min_phi={tiny_minphi:.6f}")

checks = []
checks.append(("anchor_62_W4_PANIC_2101", bool(ok)))
checks.append(("combo_med_3.0055_2101", bool(abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5)))
checks.append(("baseline_runall_eq_anchor_curves_2101", bool(
    max(float(np.abs(base_curves[nm]-LINES[0.005][nm]).max()) for nm in names) < 1e-12
    and float(np.abs(base_curves["COMBO"]-COMBO[0.005]).max()) < 1e-12)))
checks.append(("tiny_cap_identity_2101", bool(tiny_diff < 1e-12 and tiny_minphi == 1.0)))
checks.append(("phi_in_0_1_2101", bool(all(((v["phis"] >= 0) & (v["phis"] <= 1)).all() for v in RESULTS.values()))))
checks.append(("full_and_meanphi_nonincr_in_cap_2101", bool(all(
    RESULTS[(lim, CAPS[i], nm)]["full"] >= RESULTS[(lim, CAPS[i+1], nm)]["full"]-1e-12
    and RESULTS[(lim, CAPS[i], nm)]["meanphi"] >= RESULTS[(lim, CAPS[i+1], nm)]["meanphi"]-1e-12
    for lim in LIMS for nm in names+["COMBO"] for i in range(len(CAPS)-1)))))
checks.append(("full_and_meanphi_lim5_ge_lim2_2101", bool(all(
    RESULTS[(0.05, cap, nm)]["full"] >= RESULTS[(0.02, cap, nm)]["full"]-1e-12
    and RESULTS[(0.05, cap, nm)]["meanphi"] >= RESULTS[(0.02, cap, nm)]["meanphi"]-1e-12
    for cap in CAPS for nm in names+["COMBO"]))))
checks.append(("amt_present_all_entries_2101", bool(all(
    int((~(np.isfinite(np.array([e[3] for e in base_entries[nm]])) & (np.array([e[3] for e in base_entries[nm]]) > 0))).sum()) == 0
    for nm in names))))
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
