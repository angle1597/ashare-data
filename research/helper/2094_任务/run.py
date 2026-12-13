"""2094 industry concentration: industry field missing (meta.csv evidence); code-segment/exchange
concentration of entries for frozen three legs (62/W4/PANIC) + segment-quota capped candidate
pools rerun. Engines verbatim from 2086 run.py (itself 2081/2076; 62/W4 1844 arms, PANIC item11
panic_only) with only entry recording + optional candidate-source args added; baseline paths
unchanged. Cap: per day per segment <= ceil(day pool size/8), 8 fixed segments, original order
kept within segment (PANIC ranked order). This is code-segment neutralization, NOT industry
neutralization. Descriptive only, trials=0, no pass claim (292). Window 2021-01-04..2026-11-30,
30 seeds, flat costs 0.25/0.5/1%, headline 0.5%. Anchors: 62 med0.5%=2.3442, W4=3.7996,
PANIC=2.0441, combo=3.0055; mismatch -> stop.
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

_iso=pd.to_datetime(dts).isocalendar(); _key=[f"{y}-{w:02d}" for y,w in zip(_iso.year,_iso.week)]
GROUPS=[]; _cur=[0]
for _i in range(1,len(dts)):
    if _key[_i]==_key[_i-1]: _cur.append(_i)
    else: GROUPS.append(_cur); _cur=[_i]
GROUPS.append(_cur)
print(f"GROUPING2094 ISO-year-week ngroups={len(GROUPS)}")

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
def run62(k,cost,Hd=10,cand_src=None,record=None):
    src=cands if cand_src is None else cand_src
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; eq=np.zeros(e0-s0+1); ntr=0; expo=np.zeros(e0-s0+1)
    for t in range(s0,e0+1):
        expo[t-s0]=1.0 if (hold>=0 and ent<t) else 0.0  # invested during day t (close t-1->t)
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; pend=-1
                if record is not None: record.append((t,hold))
            if src[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in src[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl); i=cl[0]
                if luS[t,i]:
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]
                else:
                    hold=i; ent=t; exd=t+Hd
                    if record is not None: record.append((t,hold))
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
def run_w4(cost,sig_src=None,record=None):
    src=sig_band if sig_src is None else sig_src
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(sd); tl=[]; free=s0
        for en in sorted(src):
            if en<free or en>=e0: continue
            idx=[i for i in src[en] if np.isfinite(O[en,i])]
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
        if record is not None: record.append([(tr['en'],tr['i']) for tr in taken])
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
def run_panic(cost,K=3,hold=10,pick_src=None,record=None):
    src=panic_pick if pick_src is None else pick_src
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
                pool=[i for i in src.get(t-1,[]) if np.isfinite(C[t,i]) and R[t,i]<0.095]
                for j,i in zip(free,pool[:len(free)]):
                    hold_i[j]=int(i); ent[j]=t; exd[j]=t+hold; entp[j]=C[t,i]
                    if record is not None: record.append((t,int(i)))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*Cf[t,hold_i[j]]/entp[j]
        eq[t-s0]=v.sum(); occ+=sum(1 for h in hold_i if h>=0)/K
    return eq,ntr,occ/len(eq),expo


# ---------- 2094: industry-field evidence ----------
import hashlib, math
from collections import Counter
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2094 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
print(f"META2094 path={W}/data/meta.csv rows={len(meta)} columns={list(meta.columns)}")
print(f"META2094 dtypes_nonnull=" + " ".join(f"{c}={int(meta[c].notna().sum())}" for c in meta.columns))
_ind_tokens = ("industry", "sector", "行业", "申万", "中信", "证监会", "sw_", "citic", "gics")
_ind_cols = [c for c in meta.columns if any(tok in c.lower() for tok in _ind_tokens)]
print(f"META2094 industry_like_columns={_ind_cols} industry_field_present={bool(_ind_cols)}")
print(f"NPZ2094 cache_keys={list(d.files)} bs_keys={list(bs.files)}")
_meta_codes = set(meta["code"].astype(str)); _sym_set = set(syms)
print(f"META2094 code_overlap_with_panel_syms={len(_meta_codes & _sym_set)} meta_codes={len(_meta_codes)} panel_syms={len(_sym_set)} "
      f"sample_syms={syms[:3]} sample_meta_codes={list(meta['code'][:3])}")
print("META2094 conclusion: no industry/sector field in meta.csv nor in either npz; industry attribution = 未核实, not fabricated. "
      "Coarse substitutes only: code segment (600/601/603/605/000/001/002/003) and exchange (sh/sz).")

# ---------- 2094: segment / exchange grouping ----------
SEG8 = ["600", "601", "603", "605", "000", "001", "002", "003"]
seg_of = np.array([s[-6:][:3] for s in syms])
exch_of = np.array([s.split(".")[0] if "." in s else s[:2] for s in syms])
print(f"GROUP2094 segments_present_main={sorted(set(seg_of[main]))} exchanges_main={sorted(set(exch_of[main]))} "
      f"main_n={int(main.sum())} seg_counts_main=" + " ".join(f"{g}={int(((seg_of==g)&main).sum())}" for g in SEG8) +
      " exch_counts_main=" + " ".join(f"{g}={int(((exch_of==g)&main).sum())}" for g in ["sh", "sz"]))

def dist_line(tag, idx_list, groups, labels):
    """idx_list: stock indices (with repetition). Prints counts/shares/max/HHI; returns dict."""
    idx = np.array(idx_list, dtype=int)
    cnt = Counter(groups[idx].tolist()) if len(idx) else Counter()
    n = len(idx)
    shares = {g: cnt.get(g, 0)/n if n else 0.0 for g in labels}
    hhi = sum(v*v for v in shares.values())
    mx_g = max(shares, key=shares.get) if n else "-"
    print(f"DIST2094 {tag} n={n} " + " ".join(f"{g}={cnt.get(g,0)}({shares[g]*100:.2f}%)" for g in labels) +
          f" max_group={mx_g} max_share={shares.get(mx_g,0):.4f} HHI={hhi:.4f} HHIx10000={hhi*10000:.0f} "
          f"eff_groups={1/hhi if hhi>0 else float('nan'):.2f} uniq_stocks={len(set(idx.tolist()))}")
    return dict(n=n, shares=shares, hhi=hhi, max_share=shares.get(mx_g, 0.0), max_group=mx_g)

main_idx = np.where(main)[0].tolist()
uni_seg = dist_line("UNIVERSE_main_segment", main_idx, seg_of, SEG8)
uni_ex = dist_line("UNIVERSE_main_exchange", main_idx, exch_of, ["sh", "sz"])
# candidate-pool distributions (context)
pool62 = [i for t in range(s0, e0) if cands[t] is not None for i in cands[t].tolist()]
poolw4 = [i for t in sorted(sig_band) for i in sig_band[t]]
poolpan = [i for t in sorted(panic_pick) for i in panic_pick[t]]
poolpan10 = [i for t in sorted(panic_pick) for i in panic_pick[t][:10]]
dist_line("POOL_62_cands_segment", pool62, seg_of, SEG8)
dist_line("POOL_W4_band_segment", poolw4, seg_of, SEG8)
dist_line("POOL_PANIC_ranked_all_segment", poolpan, seg_of, SEG8)
dist_line("POOL_PANIC_ranked_top10_segment", poolpan10, seg_of, SEG8)
dist_line("POOL_62_cands_exchange", pool62, exch_of, ["sh", "sz"])
dist_line("POOL_W4_band_exchange", poolw4, exch_of, ["sh", "sz"])
dist_line("POOL_PANIC_ranked_top10_exchange", poolpan10, exch_of, ["sh", "sz"])

# ---------- 2094: segment-quota capped pools ----------
def cap_pool(pool):
    """Keep original order; per segment at most ceil(len(pool)/8)."""
    if not pool: return []
    cap = math.ceil(len(pool)/8)
    kept, cnt = [], Counter()
    for i in pool:
        g = seg_of[i]
        if cnt[g] < cap:
            kept.append(int(i)); cnt[g] += 1
    return kept

cands_cap = [None]*T; bind62 = 0; days62 = 0; kept62 = 0
for t in range(s0, e0):
    if cands[t] is None: continue
    days62 += 1
    cp = cap_pool(cands[t].tolist()); cands_cap[t] = np.array(cp, dtype=int)
    kept62 += len(cp)
    if len(cp) < len(cands[t]): bind62 += 1
sig_cap = {}; bindw4 = 0; keptw4 = 0
for t in sorted(sig_band):
    cp = cap_pool(sig_band[t]); sig_cap[t] = cp; keptw4 += len(cp)
    if len(cp) < len(sig_band[t]): bindw4 += 1
panic_cap = {}; bindpan = 0; keptpan = 0
for t in sorted(panic_pick):
    cp = cap_pool(panic_pick[t]); panic_cap[t] = cp; keptpan += len(cp)
    if len(cp) < len(panic_pick[t]): bindpan += 1
print(f"CAP2094 rule=per_segment<=ceil(day_pool/8) segments=8fixed order=original(PANIC=ranked) "
      f"62 days={days62} binding_days={bind62} pool {len(pool62)}->{kept62} kept_ratio={kept62/max(len(pool62),1):.4f} | "
      f"W4 days={len(sig_band)} binding_days={bindw4} pool {len(poolw4)}->{keptw4} kept_ratio={keptw4/max(len(poolw4),1):.4f} | "
      f"PANIC days={len(panic_pick)} binding_days={bindpan} pool {len(poolpan)}->{keptpan} kept_ratio={keptpan/max(len(poolpan),1):.4f}")
# verify cap respected everywhere
viol = 0
for t in range(s0, e0):
    if cands_cap[t] is not None and cands[t] is not None:
        cap = math.ceil(len(cands[t])/8)
        if max(Counter(seg_of[cands_cap[t]].tolist()).values(), default=0) > cap: viol += 1
for t in sig_cap:
    cap = math.ceil(len(sig_band[t])/8)
    if max(Counter(seg_of[sig_cap[t]].tolist()).values(), default=0) > cap: viol += 1
for t in panic_cap:
    cap = math.ceil(len(panic_pick[t])/8)
    if max(Counter(seg_of[panic_cap[t]].tolist()).values(), default=0) > cap: viol += 1
print(f"CAP2094 violations={viol}")

# ---------- 2094: baseline + capped runs, 3 costs ----------
def drets(curve):
    ext = np.concatenate([[1.0], curve]); return ext[1:]/ext[:-1]-1

def run_all(tag, cand_src, sig_src, pick_src, record=False):
    lines, combos, entries = {}, {}, {}
    for cost in [0.0025, 0.005, 0.01]:
        rec62 = [] if (record and cost == 0.005) else None
        per_seed62 = []
        c62, n62 = [], []
        for k in range(30):
            r = [] if rec62 is not None else None
            eq, n, xp = run62(k, cost, cand_src=cand_src, record=r)
            c62.append(eq); n62.append(n)
            if r is not None: per_seed62.append(r)
        recw4 = [] if (record and cost == 0.005) else None
        w4 = run_w4(cost, sig_src=sig_src, record=recw4)
        cw4 = np.array([r[0] for r in w4]); nw4 = [r[1] for r in w4]
        recpan = [] if (record and cost == 0.005) else None
        ep, npan, occ, xpan = run_panic(cost, pick_src=pick_src, record=recpan)
        lines[cost] = {"62": np.array(c62), "W4": cw4, "PANIC": np.tile(ep, (30, 1))}
        combos[cost] = np.array([np.cumprod(1+np.mean([drets(lines[cost][nm][k]) for nm in ["62", "W4", "PANIC"]], axis=0))
                                 for k in range(30)])
        print(f"TRADES2094 {tag} cost={cost} 62_med={np.median(n62):.0f} W4_med={np.median(nw4):.0f} PANIC={npan} panic_occ={occ:.4f}")
        for nm in ["62", "W4", "PANIC"]:
            curve_stats(f"{tag}_{nm}_flat{cost}", lines[cost][nm])
        curve_stats(f"{tag}_COMBO_EW_RB_flat{cost}", combos[cost])
        if record and cost == 0.005:
            entries = {"62": per_seed62, "W4": recw4, "PANIC": [recpan]}
    return lines, combos, entries

LINES, COMBO, ENT = run_all("BASE", None, None, None, record=True)
ok = (abs(np.median(LINES[0.005]["62"][:, -1])-2.3442) < 5e-5
      and abs(np.median(LINES[0.005]["W4"][:, -1])-3.7996) < 5e-5
      and abs(LINES[0.005]["PANIC"][0, -1]-2.0441) < 5e-5
      and abs(np.median(COMBO[0.005][:, -1])-3.0055) < 5e-5 and nb == 247)
print(f"ANCHOR2094 62_05={np.median(LINES[0.005]['62'][:,-1]):.4f} must=2.3442 W4_05={np.median(LINES[0.005]['W4'][:,-1]):.4f} must=3.7996 "
      f"PANIC_05={LINES[0.005]['PANIC'][0,-1]:.4f} must=2.0441 COMBO_05={np.median(COMBO[0.005][:,-1]):.4f} must=3.0055 band={nb} match={ok}")
if not ok:
    print("STOP anchor mismatch"); raise SystemExit(1)

CLINES, CCOMBO, CENT = run_all("SEGCAP", cands_cap, sig_cap, panic_cap, record=True)

# headline comparison at 0.5%
def headline(tag, curves):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
        segs.append(float(np.median(curves[:, idx[-1]]/base)))
    print(f"HEAD2094 {tag} med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
          f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f}")
    return float(np.median(fin)), float(np.median(mdd)), segs

for nm in ["62", "W4", "PANIC"]:
    headline(f"BASE_{nm}", LINES[0.005][nm]); headline(f"SEGCAP_{nm}", CLINES[0.005][nm])
headline("BASE_COMBO", COMBO[0.005]); headline("SEGCAP_COMBO", CCOMBO[0.005])
for nm in ["62", "W4", "PANIC"]:
    for cost in [0.0025, 0.005, 0.01]:
        print(f"DELTA2094 {nm} cost={cost} base_med={np.median(LINES[cost][nm][:,-1]):.4f} segcap_med={np.median(CLINES[cost][nm][:,-1]):.4f} "
              f"ratio={np.median(CLINES[cost][nm][:,-1])/np.median(LINES[cost][nm][:,-1]):.4f}")
for cost in [0.0025, 0.005, 0.01]:
    print(f"DELTA2094 COMBO cost={cost} base_med={np.median(COMBO[cost][:,-1]):.4f} segcap_med={np.median(CCOMBO[cost][:,-1]):.4f} "
          f"ratio={np.median(CCOMBO[cost][:,-1])/np.median(COMBO[cost][:,-1]):.4f}")

# ---------- 2094: entry concentration (0.5%, pooled seeds + per-seed) ----------
def entry_dist(tag, per_seed):
    pooled = [i for seed in per_seed for (t, i) in seed]
    d_seg = dist_line(f"{tag}_entries_segment_pooled", pooled, seg_of, SEG8)
    d_ex = dist_line(f"{tag}_entries_exchange_pooled", pooled, exch_of, ["sh", "sz"])
    if len(per_seed) > 1:
        hhis, maxs, ns = [], [], []
        for seed in per_seed:
            idx = [i for (t, i) in seed]; ns.append(len(idx))
            cnt = Counter(seg_of[idx].tolist()) if idx else Counter()
            sh = [cnt.get(g, 0)/len(idx) if idx else 0 for g in SEG8]
            hhis.append(sum(v*v for v in sh)); maxs.append(max(sh) if sh else 0)
        print(f"DIST2094 {tag}_entries_segment_perseed seeds={len(per_seed)} n_med={np.median(ns):.0f} "
              f"HHI_med={np.median(hhis):.4f} HHI_p10={np.percentile(hhis,10):.4f} HHI_p90={np.percentile(hhis,90):.4f} "
              f"maxshare_med={np.median(maxs):.4f} maxshare_p90={np.percentile(maxs,90):.4f}")
    print(f"VSUNIVERSE2094 {tag} seg_HHI={d_seg['hhi']:.4f} vs universe_HHI={uni_seg['hhi']:.4f} ratio={d_seg['hhi']/uni_seg['hhi']:.4f} "
          f"seg_max={d_seg['max_share']:.4f}({d_seg['max_group']}) vs universe_max={uni_seg['max_share']:.4f}({uni_seg['max_group']}) "
          f"exch_HHI={d_ex['hhi']:.4f} vs universe_exch_HHI={uni_ex['hhi']:.4f} "
          f"exch_max={d_ex['max_share']:.4f}({d_ex['max_group']}) vs universe_exch_max={uni_ex['max_share']:.4f}({uni_ex['max_group']})")
    return d_seg, d_ex

for nm in ["62", "W4", "PANIC"]:
    entry_dist(f"BASE_{nm}", ENT[nm])
for nm in ["62", "W4", "PANIC"]:
    entry_dist(f"SEGCAP_{nm}", CENT[nm])
# combined three-leg entries (pooled, descriptive; legs have different slot counts)
entry_dist("BASE_ALL3", [ENT["62"][k] + ENT["W4"][k] + ENT["PANIC"][0] for k in range(30)])
entry_dist("SEGCAP_ALL3", [CENT["62"][k] + CENT["W4"][k] + CENT["PANIC"][0] for k in range(30)])

checks = []
checks.append(("anchor_2094", bool(ok)))
checks.append(("meta_no_industry_field", bool(_ind_cols == [] and list(meta.columns) == ["code", "name", "ipoDate", "outDate", "type", "status"])))
checks.append(("cap_respected_violations_0", bool(viol == 0)))
checks.append(("universe_segment_shares_sum1", bool(abs(sum(uni_seg["shares"].values())-1) < 1e-12)))
checks.append(("segments_all_main_in_SEG8", bool(set(seg_of[main].tolist()) <= set(SEG8))))
checks.append(("entries_recorded_all_legs", bool(all(len(s) > 0 for nm in ENT for s in ENT[nm])
                                                  and all(len(s) > 0 for nm in CENT for s in CENT[nm]))))
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials=0")
print("NOTE2094 segment-quota cap is code-segment neutralization approximation only; industry concentration itself = 未核实 (no industry field). Descriptive only, no pass claim.")
