"""2098: delisting & suspension handling audit of frozen three-leg main line
(62/W4/PANIC) + EW combo at flat 0.5% cost. Descriptive only, trials=0, no rule
change, no threshold scan, no split-half, no pass claim (292).
Engines verbatim from 2086 run.py (itself 2019/1856 caliber; 62/W4 1844 current
arms, PANIC item11 panic_only verbatim); only trade recording + delisting-zero
accounting below is new. Combo = per-seed daily-rebalanced equal weight.
Window 2021-01-04..2026-11-30, 30 seeds, costs 0.25/0.5/1% flat (headline
0.5%). meta.csv outDate gives delisting dates. Zero caliber: a held stock whose
outDate falls in (entry, exit] is worth 0 from outDate on (62 full position ->
cash 0; PANIC slot -> 0; W4 invested lot fraction lost). W4 sensitivity also
takes trades baseline drops because exit_defer finds no finite close ever
again, when the cause is an in-window outDate, and zeroes them.
Anchors must match or stop: 62 med 2.9899/2.3442/1.4380; W4 0.5% 3.7996,
1% 1.9034; PANIC 0.5% 2.0441; combo 0.5% med 3.0055.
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
# --- 2098: delisting dates from meta.csv (code sh.600000 -> sym sh600000) ---
META = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
META["sym"] = META["code"].str.replace(".", "", regex=False)
_sym_idx = {s: i for i, s in enumerate(syms)}
out_date = [None]*len(syms); meta_name = [None]*len(syms)
for _, _r in META.iterrows():
    if _r["sym"] in _sym_idx:
        meta_name[_sym_idx[_r["sym"]]] = _r["name"]
        if isinstance(_r["outDate"], str) and _r["outDate"]:
            out_date[_sym_idx[_r["sym"]]] = _r["outDate"][:10]
import bisect as _bisect
# out_t[i] = first panel day >= outDate (None if no outDate or after panel end)
out_t = [(_bisect.bisect_left(days, out_date[i]) if out_date[i] else None) for i in range(len(syms))]
out_t = [t if (t is not None and t < len(days)) else None for t in out_t]
def crossed(i, en, ex):
    """delisting date falls inside holding interval (en, ex] (panel indices)."""
    return out_t[i] is not None and en < out_t[i] <= ex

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
def run62(k,cost,Hd=10,zero=False,record=None):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0; expo=np.zeros(e0-s0+1)
    for t in range(s0,e0+1):
        expo[t-s0]=1.0 if (hold>=0 and ent<t) else 0.0  # invested during day t (close t-1->t)
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1
            if record is not None: record.append(dict(leg="62",seed=k,i=int(hold),en=int(ent),ex=int(t),sched=int(exd),r=float(r),f=1.0))
            if zero and crossed(hold,ent,t): cash=0.0
            else: cash*=(1+r-cost)
            ntr+=1; hold=-1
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
        eq[t-s0]=(0.0 if (zero and crossed(hold,ent,t)) else cash*P[t,hold]/P[ent,hold]) if hold>=0 else cash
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
def run_w4(cost,zero=False,record=None,zero_dropped=False,drop_record=None):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in sorted(sig_band):
            if en<free or en>=e0: continue
            idx=[i for i in sig_band[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_defer(en,i,en+1); dz=False
            if x is None and zero_dropped and out_t[i] is not None and en<out_t[i]<=e0:
                x=min(out_t[i],e0); dz=True
            if x is None or x<=en:
                if drop_record is not None: drop_record.append(dict(seed=sd,i=int(i),en=int(en),out=out_date[i]))
                continue
            tl.append(dict(en=en,ex=x,i=i,dz=dz)); free=x+1
        taken=[]; free2=s0
        for tr in tl:
            en,x,i=tr['en'],tr['ex'],tr['i']
            if en<free2: continue
            f=lot_fraction(O[en,i])
            if f<=0: continue
            _r=-1.0 if tr.get('dz') else float(C[x,i]/O[en,i]-1)
            taken.append(dict(en=en,ex=x,i=i,r=_r,f=float(f),dz=bool(tr.get('dz')))); free2=x+1
            if record is not None: record.append(dict(leg="W4",seed=sd,i=int(i),en=int(en),ex=int(x),sched=int(en+1),r=_r,f=float(f),dz=bool(tr.get('dz'))))
        curve=np.ones(e0-s0+1); base=1.0; ti=0; expo=np.zeros(e0-s0+1)
        for t in range(s0,e0+1):
            while ti<len(taken) and taken[ti]['ex']<t: ti+=1
            if ti<len(taken) and taken[ti]['en']<=t<=taken[ti]['ex']:
                tr=taken[ti]; expo[t-s0]=tr['f']  # lot fraction invested during day t (open entry)
                if t<tr['ex']:
                    curve[t-s0]=base*(1-tr['f']) if (zero and crossed(tr['i'],tr['en'],t)) else base*(1+tr['f']*(Cf[t,tr['i']]/O[tr['en'],tr['i']]-1))
                else:
                    _r=-1.0 if (zero and crossed(tr['i'],tr['en'],tr['ex'])) else tr['r']
                    base*=max(0.0,1+tr['f']*(_r-cost)); curve[t-s0]=base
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
def run_panic(cost,K=3,hold=10,zero=False,record=None):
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
                if record is not None: record.append(dict(leg="PANIC",seed=0,i=int(i),en=int(ent[j]),ex=int(t),sched=int(exd[j]),r=float(r),f=1.0/K))
                if zero and crossed(i,ent[j],t): cap[j]=0.0
                else: cap[j]*=(1+r-cost)
                ntr+=1; hold_i[j]=-1
        if (t-1) in pset:
            free=[j for j in range(K) if hold_i[j]<0]
            if free:
                pool=[i for i in panic_pick.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=0.0 if (zero and crossed(hold_i[j],ent[j],t)) else cap[j]*Cf[t,hold_i[j]]/entp[j]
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

# ---------- 2098: combo / census / sample / holdings audit / zero caliber ----------
import hashlib, os as _os
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv",
           _os.path.expanduser("~/workspace/2086_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2098 sha256={_h.hexdigest()} bytes={_os.path.getsize(_p)} path={_p}")

_iso = pd.to_datetime(dts).isocalendar(); _key = [f"{y}-{w:02d}" for y, w in zip(_iso.year, _iso.week)]
GROUPS = []; _cur = [0]
for _i in range(1, len(dts)):
    if _key[_i] == _key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur = [_i]
GROUPS.append(_cur)
print(f"GROUPING2098 ISO-year-week chronological ngroups={len(GROUPS)}")
names = ["62", "W4", "PANIC"]
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1
def combo_of(lines):
    return np.array([np.cumprod(1+np.mean([drets(lines[nm][k]) for nm in names], axis=0)) for k in range(30)])
COMBO = {c: combo_of(LINES[c]) for c in LINES}
for c in [0.0025, 0.005, 0.01]:
    curve_stats(f"COMBO_EW_RB_flat{c}", COMBO[c])
print(f"ANCHOR2098 62_05={np.median(LINES[0.005]['62'][:,-1]):.4f} must=2.3442 "
      f"W4_05={np.median(LINES[0.005]['W4'][:,-1]):.4f} must=3.7996 "
      f"PANIC_05={LINES[0.005]['PANIC'][0,-1]:.4f} must=2.0441 "
      f"COMBO_05={np.median(COMBO[0.005][:,-1]):.4f} must=3.0055")

# delisting census: meta coverage vs panel
_in_meta = np.array([meta_name[i] is not None for i in range(N)])
_out = np.array([out_date[i] is not None for i in range(N)])
_out_win = np.array([bool(out_date[i]) and days[s0] <= out_date[i] <= days[e0] for i in range(N)])
_tw = traded[s0:e0+1]
last_w = np.where(_tw.any(0), s0 + (e0-s0) - np.argmax(_tw[::-1], axis=0), -1)
_nov = days.index("2026-11-02")
_ceased = (last_w >= s0) & (last_w < _nov)
print(f"CENSUS2098 panel_syms={N} meta_rows={len(META)} meta_matched={int(_in_meta.sum())} "
      f"panel_not_in_meta={int((~_in_meta).sum())} outDate_any={int(_out.sum())} "
      f"outDate_in_window={int(_out_win.sum())} outDate_before_window={int(sum(1 for i in range(N) if out_date[i] and out_date[i]<days[s0]))} "
      f"outDate_after_window={int(sum(1 for i in range(N) if out_date[i] and out_date[i]>days[e0]))} "
      f"ceased_before_2026-11={int(_ceased.sum())} ceased_and_out_in_window={int((_ceased&_out_win).sum())} "
      f"ceased_no_out_in_window={int((_ceased&~_out_win).sum())} out_in_window_not_ceased={int((_out_win&~_ceased).sum())} "
      f"never_traded_in_window={int((last_w<0).sum())} window={days[s0]}..{days[e0]}")
print("CENSUS2098 panel_not_in_meta_traded_in_2026-11="
      f"{int(((~_in_meta)&(last_w>=_nov)).sum())} panel_not_in_meta_ceased={int(((~_in_meta)&_ceased).sum())} "
      f"panel_not_in_meta_never={int(((~_in_meta)&(last_w<0)).sum())}")
_by_year = {y: int(sum(1 for i in range(N) if out_date[i] and int(out_date[i][:4])==y and _out_win[i])) for y in range(2021,2027)}
print("CENSUS2098 out_in_window_by_year " + " ".join(f"{y}={v}" for y,v in _by_year.items()))
for i in range(N):
    if _ceased[i] and not _out_win[i]:
        print(f"CENSUSX2098 ceased_no_out_in_window sym={syms[i]} name={meta_name[i]} outDate={out_date[i]} last_traded_in_window={days[last_w[i]]}")
    if _out_win[i] and not _ceased[i]:
        print(f"CENSUSX2098 out_in_window_not_ceased sym={syms[i]} name={meta_name[i]} outDate={out_date[i]} last_traded_in_window={days[last_w[i]] if last_w[i]>=0 else 'none'}")

# panel treatment after last finite close, over all in-window delistings
_lastC = np.full(N,-1); _lastTr = np.full(N,-1)
for i in range(N):
    _f = np.where(np.isfinite(C[:,i]))[0]; _t = np.where(traded[:,i])[0]
    if len(_f): _lastC[i] = _f[-1]
    if len(_t): _lastTr[i] = _t[-1]
_ow = np.where(_out_win)[0]
_c_after_out = int(sum(1 for i in _ow if any(np.isfinite(C[t,i]) for t in range(T) if days[t] > out_date[i])))
_c_on_out = int(sum(1 for i in _ow if out_t[i] is not None and days[out_t[i]] == out_date[i] and np.isfinite(C[out_t[i],i])))
_cf_frozen = int(sum(1 for i in _ow if _lastC[i]>=0 and Cf[e0,i]==C[_lastC[i],i]))
_filled_after_lasttrade = [int((_lastC[i]-_lastTr[i])) for i in _ow if _lastC[i]>=0 and _lastTr[i]>=0]
print(f"PANEL2098 out_in_window={len(_ow)} finiteC_strictly_after_outDate={_c_after_out} finiteC_on_outDate={_c_on_out} "
      f"isST_at_lastTraded={int(sum(1 for i in _ow if _lastTr[i]>=0 and ISST[_lastTr[i],i]))} "
      f"Cf_at_window_end_eq_last_finiteC={_cf_frozen} "
      f"lastC_minus_lastTraded_days_med={np.median(_filled_after_lasttrade):.0f} "
      f"max={max(_filled_after_lasttrade)} gt0={sum(1 for x in _filled_after_lasttrade if x>0)} "
      f"lastC_price_lt3={int(sum(1 for i in _ow if _lastC[i]>=0 and C[_lastC[i],i]<3))} "
      f"lastC_price_med={np.median([C[_lastC[i],i] for i in _ow if _lastC[i]>=0]):.4f}")

# deterministic sample of 10: in-window outDate, main board, sort by (outDate, sym),
# equidistant indices floor(i*(n-1)/9), i=0..9
_pool = sorted([i for i in _ow if main[i]], key=lambda i: (out_date[i], syms[i]))
_sel_idx = [int(i*(len(_pool)-1)/9) for i in range(10)]
_sample = [_pool[j] for j in _sel_idx]
print(f"SAMPLE2098 pool={len(_pool)} rule=sort(outDate,sym) idx=floor(i*(n-1)/9) indices={_sel_idx}")
for i in _sample:
    _lc, _lt = _lastC[i], _lastTr[i]
    print(f"SAMPLE10 sym={syms[i]} name={meta_name[i]} outDate={out_date[i]} out_t_day={days[out_t[i]] if out_t[i] is not None else 'none'} "
          f"last_finiteC={days[_lc]} lastC_price={C[_lc,i]:.4f} last_traded={days[_lt]} lastTraded_price={C[_lt,i]:.4f} "
          f"filledC_days_after_lastTraded={_lc-_lt} Cf_window_end={Cf[e0,i]:.4f} "
          f"finiteC_on_or_after_out_t={int(np.isfinite(C[out_t[i]:,i]).sum()) if out_t[i] is not None else -1} "
          f"finiteC_strictly_after_outDate={int(sum(1 for t in range(T) if days[t]>out_date[i] and np.isfinite(C[t,i])))} "
          f"max_abs_R_after_lastC={float(np.abs(R[_lc+1:,i]).max()) if _lc+1<T else 0.0:.4f} "
          f"isST_lastTraded={bool(ISST[_lt,i])} RAW_lastTraded={RAW[_lt,i]:.4f}")

# holdings audit: rerun 0.5% with recording; curves must equal baseline exactly
REC = {nm: [] for nm in names}; DROPS = []
_c62 = np.array([run62(k, 0.005, record=REC["62"])[0] for k in range(30)])
_w4r = run_w4(0.005, record=REC["W4"], drop_record=DROPS)
_cw4 = np.array([r[0] for r in _w4r])
_ep = run_panic(0.005, record=REC["PANIC"])[0]
_rec_err = max(float(np.abs(_c62-LINES[0.005]["62"]).max()), float(np.abs(_cw4-LINES[0.005]["W4"]).max()),
               float(np.abs(_ep-LINES[0.005]["PANIC"][0]).max()))
print(f"RECORD2098 max_curve_err_vs_baseline={_rec_err:.3e} trades62={len(REC['62'])} tradesW4={len(REC['W4'])} tradesPANIC={len(REC['PANIC'])}")

def max_gap(i, en, ex):
    """longest run of non-traded panel days in (en, ex]; also total non-traded."""
    seg = ~traded[en+1:ex+1, i]; best = cur = 0
    for x in seg:
        cur = cur+1 if x else 0; best = max(best, cur)
    return best, int(seg.sum())
for nm in names:
    rec = REC[nm]
    cr = [r for r in rec if crossed(r["i"], r["en"], r["ex"])]
    past_last = [r for r in rec if _lastTr[r["i"]] >= 0 and r["ex"] > _lastTr[r["i"]]]
    gaps = [max_gap(r["i"], r["en"], r["ex"]) for r in rec]
    defer = [r["ex"]-r["sched"] for r in rec]
    forced = [r for r in rec if r["ex"] == e0]
    later_out = [r for r in rec if out_t[r["i"]] is not None and out_t[r["i"]] > r["ex"]]
    min_to_out = min([out_t[r["i"]]-r["en"] for r in rec if out_t[r["i"]] is not None and out_t[r["i"]] > r["en"]], default=None)
    per_seed_cr = [sum(1 for r in cr if r["seed"]==k) for k in range(30)] if nm!="PANIC" else [len(cr)]
    print(f"HOLD2098 {nm} trades={len(rec)} cross_delist={len(cr)} cross_per_seed_max={max(per_seed_cr)} "
          f"exit_after_lastTraded={len(past_last)} forced_exit_window_end={len(forced)} "
          f"maxgap_ge5={sum(1 for g,_ in gaps if g>=5)} maxgap_ge10={sum(1 for g,_ in gaps if g>=10)} "
          f"maxgap_ge20={sum(1 for g,_ in gaps if g>=20)} maxgap_max={max(g for g,_ in gaps)} "
          f"nontraded_in_hold_max={max(t for _,t in gaps)} defer_ge5={sum(1 for x in defer if x>=5)} "
          f"defer_ge10={sum(1 for x in defer if x>=10)} defer_max={max(defer)} "
          f"held_stock_delists_after_exit={len(later_out)} min_entry_to_outDate_days={min_to_out}")
    for r in cr + [x for x in past_last if x not in cr][:5]:
        print(f"HOLDX2098 {nm} seed={r['seed']} sym={syms[r['i']]} name={meta_name[r['i']]} "
              f"en={days[r['en']]} sched={days[r['sched']]} ex={days[r['ex']]} outDate={out_date[r['i']]} "
              f"lastTraded={days[_lastTr[r['i']]] if _lastTr[r['i']]>=0 else 'none'} r={r['r']:.4f}")

# W4 dropped signals: exit_defer finds no finite close again (all 247 band signals + per-seed picks)
_all_drop = [(t,i) for t in sorted(sig_band) for i in sig_band[t] if exit_defer(t,i,t+1) is None]
_all_drop_out = [(t,i) for t,i in _all_drop if out_t[i] is not None and t < out_t[i] <= e0]
print(f"W4DROP2098 band_signals={nb} exit_defer_none={len(_all_drop)} of_which_outDate_in_window_after_entry={len(_all_drop_out)} "
      f"per_seed_picked_dropped={len(DROPS)} per_seed_dropped_with_outDate={sum(1 for r in DROPS if r['out'])}")
for t,i in _all_drop:
    print(f"W4DROPX2098 en={days[t]} sym={syms[i]} name={meta_name[i]} outDate={out_date[i]} "
          f"last_finiteC={days[_lastC[i]] if _lastC[i]>=0 else 'none'} lastTraded={days[_lastTr[i]] if _lastTr[i]>=0 else 'none'}")

# sample-10 ever held / crossed by any leg
for i in _sample:
    held = {nm: sum(1 for r in REC[nm] if r["i"]==i) for nm in names}
    cr = {nm: sum(1 for r in REC[nm] if r["i"]==i and crossed(i,r["en"],r["ex"])) for nm in names}
    print(f"SAMPLEHOLD2098 sym={syms[i]} held62={held['62']} heldW4={held['W4']} heldPANIC={held['PANIC']} "
          f"cross62={cr['62']} crossW4={cr['W4']} crossPANIC={cr['PANIC']}")

# zero caliber at 0.5%: held-position zero; W4 also zero+dropped-taken sensitivity
Z = {}
Z["62"] = np.array([run62(k, 0.005, zero=True)[0] for k in range(30)])
Z["W4"] = np.array([r[0] for r in run_w4(0.005, zero=True)])
Z["PANIC"] = np.tile(run_panic(0.005, zero=True)[0], (30,1))
Z["COMBO"] = combo_of(Z)
ZD_W4 = np.array([r[0] for r in run_w4(0.005, zero=True, zero_dropped=True)])
ZD = dict(Z); ZD["W4"] = ZD_W4; ZD["COMBO"] = combo_of(ZD)
for nm in names + ["COMBO"]:
    curve_stats(f"ZERO_{nm}_flat0.005", Z[nm])
curve_stats("ZERO_W4_DROPPED_TAKEN_flat0.005", ZD_W4)
curve_stats("ZERO_COMBO_W4DROPPED_flat0.005", ZD["COMBO"])
for nm in names + ["COMBO"]:
    base = LINES[0.005][nm] if nm in names else COMBO[0.005]
    print(f"ZEROCMP2098 {nm} base_med={np.median(base[:,-1]):.4f} zero_med={np.median(Z[nm][:,-1]):.4f} "
          f"zero_p10={np.percentile(Z[nm][:,-1],10):.4f} zero_p90={np.percentile(Z[nm][:,-1],90):.4f} "
          f"ratio_med={np.median(Z[nm][:,-1])/np.median(base[:,-1]):.4f} "
          f"seeds_changed={int((np.abs(Z[nm][:,-1]-base[:,-1])>1e-12).sum())}/30 "
          f"max_abs_diff={float(np.abs(Z[nm]-base).max()):.3e}")
print(f"ZEROCMP2098 W4_dropped_taken zero_med={np.median(ZD_W4[:,-1]):.4f} "
      f"p10={np.percentile(ZD_W4[:,-1],10):.4f} p90={np.percentile(ZD_W4[:,-1],90):.4f} "
      f"seeds_changed_vs_base={int((np.abs(ZD_W4[:,-1]-LINES[0.005]['W4'][:,-1])>1e-12).sum())}/30 "
      f"COMBO_w4dropped zero_med={np.median(ZD['COMBO'][:,-1]):.4f} "
      f"p10={np.percentile(ZD['COMBO'][:,-1],10):.4f} p90={np.percentile(ZD['COMBO'][:,-1],90):.4f}")

checks = []
checks.append(("anchor_62_W4_PANIC_2098", bool(ok)))
checks.append(("combo_med_3.0055_2098", bool(abs(np.median(COMBO[0.005][:,-1])-3.0055) < 5e-5)))
checks.append(("record_curves_eq_baseline_2098", bool(_rec_err < 1e-12)))
checks.append(("sample10_deterministic_2098", bool(len(_sample)==10 and len(set(_sample))==10)))
checks.append(("no_finiteC_after_outDate_2098", bool(_c_after_out == 0)))
checks.append(("Cf_frozen_at_lastC_2098", bool(_cf_frozen == len(_ow))))
checks.append(("zero_le_baseline_2098", bool(all((Z[nm][:,-1] <= (LINES[0.005][nm] if nm in names else COMBO[0.005])[:,-1] + 1e-12).all() for nm in names+["COMBO"]))))
checks.append(("zero_eq_baseline_iff_no_cross_2098", bool(all(
    (float(np.abs(Z[nm]-(LINES[0.005][nm] if nm in names else COMBO[0.005])).max()) < 1e-12)
    == (sum(1 for r in REC[nm] if crossed(r["i"],r["en"],r["ex"])) == 0) for nm in names))))
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)} trials=0")
