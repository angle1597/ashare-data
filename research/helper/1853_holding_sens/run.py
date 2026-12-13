"""1853: holding-period sensitivity 3/5/10/20d, 62 frozen (1844/1765 engine verbatim, mode=current only). Costs 0.25/0.5/1% flat, 30 seeds same rng(k,t). Anchor Hd=10 med 2.9899/2.3442/1.4380 must match. Descriptive only, no new holding selection, no passing verdict (1837 neighbourhood already, 292). Data 2021-01-04..2026-11-30."""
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
print("DEF1853 62: luS=traded&(R>=0.095)&(Cf>=Hf*0.999) close-sealed; current=shuffled-first sealed->pend first non-sealed substitute bought next non-sealed traded close (1765 verbatim); Hd in [3,5,10,20] close sell (only varied param), limit-down/suspension defer, flat roundtrip cost deducted at exit factor (1+r-cost). rng(k,t) shuffle identical across arms until paths diverge.")

# ---------- shared weekly/EW ----------
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def curve_stats(name, curves, mret):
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
    return o, fin, mdd

# ---------- 62 features (1765 verbatim) ----------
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
m = main & traded & ~bad & (np.arange(T)[:,None]>0)
mret = np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
mask = elig_b & (pct_within(r20,elig_b)>0.6) & (pct_within(amt_raw,elig_b)<=0.2) & (pct_within(off60,elig_b)<=0.2)
cands=[None]*T
for t in range(s0,e0):
    if not above[t-1]: continue
    idx=np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(idx): cands[t]=idx
pool_tot=sum(len(c) for c in cands[s0:e0] if c is not None)
pool_sealed=sum(int(luS[t,c].sum()) for t,c in enumerate(cands) if c is not None and s0<=t<e0)
pool_days=sum(1 for c in cands[s0:e0] if c is not None)
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} "
      f"gate_days={int(above[s0:e0].sum())}/{e0-s0} cand_days={pool_days} cand_pool_total={pool_tot} "
      f"cand_pool_sealed={pool_sealed} cand_pool_sealed_share={pool_sealed/pool_tot:.4f}")

def run62(k,cost,mode,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1
    eq=np.zeros(e0-s0+1); att=blk=sub=nosub=entries=pend_entries=sealed_entries=ntr=0
    trade_r=[]; sealed_r=[]; sub_r=[]
    cur_sealed=False; cur_sub=False
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trade_r.append(r)
            if cur_sealed: sealed_r.append(r)
            if cur_sub: sub_r.append(r)
            hold=-1; cur_sealed=cur_sub=False
        if t<e0:
            if mode=="current" and pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1; pend_entries+=1; cur_sub=True; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    if mode=="pretend":
                        hold=i; ent=t; exd=t+Hd; entries+=1; sealed_entries+=1; cur_sealed=True
                    elif mode=="current":
                        rest=[x for x in cl[1:] if not luS[t,x]]
                        if rest: pend=rest[0]; sub+=1
                        else: nosub+=1
                    # skip: nothing
                else:
                    hold=i; ent=t; exd=t+Hd; entries+=1
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,dict(att=att,blk=blk,sub=sub,nosub=nosub,entries=entries,pend_entries=pend_entries,
                   sealed_entries=sealed_entries,ntr=ntr,trade_r=trade_r,sealed_r=sealed_r,sub_r=sub_r)


res={}
for Hd in [3,5,10,20]:
    for cost in [0.0025,0.005,0.01]:
        curves=[]; sts=[]
        for k in range(30):
            eq,st=run62(k,cost,"current",Hd=Hd); curves.append(eq); sts.append(st)
        curves=np.array(curves); o,fin,mdd=curve_stats(f"Hd{Hd}_flat{cost}",curves,mret)
        tr=np.array([r for st in sts for r in st['trade_r']],float)
        print(f"FUNNEL Hd={Hd} cost={cost} att_med={np.median([x['att'] for x in sts]):.0f} entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} trades_pooled={sum(x['ntr'] for x in sts)} blk_med={np.median([x['blk'] for x in sts]):.0f} pend_entries_med={np.median([x['pend_entries'] for x in sts]):.0f} gross_trade_mean={tr.mean():.4f} gross_trade_med={np.median(tr):.4f} win={(tr>0).mean():.4f}")
        res[(Hd,cost)]=(o,fin,mdd,sts)
ok=all(abs(res[(10,c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR Hd10 meds={[round(res[(10,c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)
for cost in [0.0025,0.005,0.01]:
    a=res[(10,cost)]
    for Hd in [3,5,20]:
        b=res[(Hd,cost)]; pdiff=b[1]-a[1]
        print(f"DIFF Hd{Hd}-Hd10 cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} paired_diff_med={np.median(pdiff):.4f} paired_ratio_med={np.median(b[1]/a[1]):.4f} frac_seeds_gt_Hd10={(pdiff>0).mean():.4f} mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f}")
print("TRIALS1853 Hd=[3,5,10,20] (task-given) x costs(0.25/0.5/1%)=12 cells x30 seeds; other params frozen 62; new_param_search=0 beyond given Hd grid; no split-half, no passing verdict, no holding selection (1837/292); pooled trade stats not independent (same seeds/signals overlap)")
print("NOTE1853 shorter Hd=more trades/more cost drag+more re-entry chances; longer Hd=fewer trades, exit defer (limit-down/suspension) still applies, final open position marked at e0 close without exit cost (1844 verbatim).")
