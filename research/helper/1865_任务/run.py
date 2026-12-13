"""1865 attribution of 1860 odd-half negative filter gain. Engine verbatim
from 1860 (itself 1846); ONLY additions: (a) candidate-event layer per
parity half: excluded (loss at t-1) vs retained candidates, fwd10 gross
P[t+10]/P[t]-1 (1860 EVENT1846 holding convention, capped at e0), share,
yearly, candidate-day-paired diff, tails; (b) actual-slot layer from the
same 30-seed filter/nofilter runs: pooled trade returns by loss flag,
per-seed exact log-terminal decomposition into trade-count vs per-trade
effect, occupancy/idle, entry overlap. Attribution only: no filter
change, no alternative split, no threshold scan, no passing claim.
--- original 1860 docstring follows ---
1860 split-half (292 gate) for 1846 earnings no-loss filter variant.
Engine/data/filter verbatim from 1846 run.py (62 cold rule, flat cost,
sealed-first -> pend substitute; filter = mask & ~loss[t-1], loss=latest
fin_bs pubDate<=t-1 netProfit<0, missing kept). ONLY new dimension:
candidate pool split by last digit of 6-digit code, odd vs even
(percentiles/gate/elig computed on full universe as in 1846, then
candidate list restricted to parity half; pend substitute same half).
Each half: filter variant at 0.25/0.5/1% flat, 30 seeds rng(k,t),
nofilter half at 0.5% descriptive, random-elig control restricted to
same parity half at 0.5% (same gate/hold/seeds). Five lines (292 /
existing prereg definition; 1846 itself defined no five lines):
0.5% terminal median>1.44, segments 2021-23 & 2024-26 both>1,
p10>1.0, random increment (median - same-half random median)>0.2,
bootstrap p10>1.0 (500 resamples/seed x30 seeds, rng 20261211 reset
per half, trade factors 1+r-cost, 292 bootstrap form). Both halves
all five -> passing candidate; any half fails -> downgrade/observe.
No other split, no threshold scan, 0 new params. Data ends 2026-11-30.
"""
import os, warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/fin_bs.csv.gz"]:
    print(f"INPUT {p} sha256={hashlib.sha256(open(p,'rb').read()).hexdigest()[:16]} size={os.path.getsize(p)}")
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

# ---------- earnings loss matrix, point-in-time on pubDate ----------
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype={"code": str, "pubDate": str, "statDate": str})
fin["np"] = pd.to_numeric(fin["netProfit"], errors="coerce")
print(f"FIN rows={len(fin)} cols={list(fin.columns)} codes={fin['code'].nunique()} "
      f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} statDate={fin['statDate'].min()}..{fin['statDate'].max()} "
      f"netProfit_nan={fin['np'].isna().mean():.4f} netProfit_neg_share_rows={(fin['np']<0).mean():.4f}")
codes = {s: i for i, s in enumerate(syms)}
fin["si"] = fin["code"].str.replace(".", "", regex=False).map(codes)
print(f"FIN codes_matched_rows={fin['si'].notna().mean():.4f} codes_matched={fin.loc[fin['si'].notna(),'code'].nunique()}/{N}")
fin = fin[fin["si"].notna()].copy(); fin["si"] = fin["si"].astype(int)
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
fin["pub_ord"] = np.array([pd.Timestamp(x).toordinal() for x in fin["pubDate"]])
loss = np.zeros((T, N), bool); has_fin = np.zeros((T, N), bool); age_days = np.full((T, N), np.nan)
for si, g in fin.sort_values(["si", "pub_ord"]).groupby("si"):
    pub = g["pub_ord"].to_numpy(); npv = g["np"].to_numpy(float)
    k = np.searchsorted(pub, day_ord, side="right") - 1
    ok = k >= 0
    has_fin[ok, si] = True
    loss[ok, si] = np.isfinite(npv[k[ok]]) & (npv[k[ok]] < 0)
    age_days[ok, si] = day_ord[ok] - pub[k[ok]]

# ---------- shared weekly/EW (1844 verbatim) ----------
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves),1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def curve_stats(name, curves, mret):
    fin_ = curves[:,-1]; ext = np.hstack([np.ones((len(curves),1)), curves])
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
    o=dict(med=float(np.median(fin_)),p10=float(np.percentile(fin_,10)),p90=float(np.percentile(fin_,90)),
           mn=float(fin_.min()),mx=float(fin_.max()),below1=float((fin_<1).mean()),ge2=float((fin_>=2).mean()),
           mdd_med=float(np.median(mdd)),mdd_worst=float(mdd.min()),segs=segs,yrs=yrs,
           eqw=float(eqw[-1]),t0=float(np.median(t0)),t0_p10=float(np.percentile(t0,10)),
           te=float(np.median(te)),te_p10=float(np.percentile(te,10)))
    print(f"CELL {name} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} min={o['mn']:.4f} max={o['mx']:.4f} "
          f"below1={o['below1']:.4f} ge2={o['ge2']:.4f} mdd_med={o['mdd_med']:.4f} mdd_worst={o['mdd_worst']:.4f} "
          f"seg21_23={segs[0]:.4f} seg24_26={segs[1]:.4f} yrs="+" ".join(f"{2021+i}={y:.4f}" for i,y in enumerate(yrs))+
          f" wk_t0_med={o['t0']:.3f} wk_t0_p10={o['t0_p10']:.3f} wk_tEW_med={o['te']:.3f} wk_tEW_p10={o['te_p10']:.3f} "
          f"eqw_term={o['eqw']:.4f} nweeks={len(GROUPS)}")
    return o, fin_, mdd, w

# ---------- 62 features (1844/1765 verbatim) ----------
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
mask_f = mask & ~loss
last_digit = np.array([int(s[-1]) for s in syms])
parity = {"odd": last_digit % 2 == 1, "even": last_digit % 2 == 0}
print(f"PARITY1860 odd_codes={int(parity['odd'].sum())} even_codes={int(parity['even'].sum())} main_odd={int((main&parity['odd']).sum())} main_even={int((main&parity['even']).sum())} examples_odd={[syms[i] for i in np.where(parity['odd'])[0][:3]]} examples_even={[syms[i] for i in np.where(parity['even'])[0][:3]]}")

def make_cands(mask_):
    c=[None]*T
    for t in range(s0,e0):
        if not above[t-1]: continue
        idx=np.where(mask_[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): c[t]=idx
    return c
cands_nf = make_cands(mask); cands_f = make_cands(mask_f); cands_r = make_cands(elig_b)
cands_half = {}
for h in ["odd","even"]:
    cands_half[(h,"filter")] = make_cands(mask_f & parity[h][None,:])
    cands_half[(h,"nofilter")] = make_cands(mask & parity[h][None,:])
    cands_half[(h,"rand")] = make_cands(elig_b & parity[h][None,:])
    for mode in ["filter","nofilter","rand"]:
        cc=cands_half[(h,mode)]
        tot=sum(len(c) for c in cc[s0:e0] if c is not None); nd=sum(1 for c in cc[s0:e0] if c is not None)
        print(f"FUNNEL1860 half={h} {mode} cand_days={nd} cand_pool_total={tot} pool_per_cand_day={tot/max(nd,1):.2f}")
for label, cands in [("nofilter",cands_nf),("filter",cands_f)]:
    tot=sum(len(c) for c in cands[s0:e0] if c is not None)
    nd=sum(1 for c in cands[s0:e0] if c is not None)
    print(f"FUNNEL1846 {label} cand_days={nd} cand_pool_total={tot} pool_per_cand_day={tot/max(nd,1):.2f}")
# candidate-level earnings composition (nofilter pool, signal day t-1)
pool=[(t,int(i)) for t in range(s0,e0) if cands_nf[t] is not None for i in cands_nf[t]]
lp=np.array([loss[t-1,i] for t,i in pool]); hp=np.array([has_fin[t-1,i] for t,i in pool])
ag=np.array([age_days[t-1,i] for t,i in pool],float)
elig_loss_share = float((loss[s0:e0]&elig_b[s0:e0]).sum()/elig_b[s0:e0].sum())
print(f"POOL1846 nofilter_pool={len(pool)} loss_share={lp.mean():.4f} loss_n={int(lp.sum())} "
      f"has_fin_share={hp.mean():.4f} no_fin_n={int((~hp).sum())} fin_age_days_med={np.nanmedian(ag):.0f} "
      f"fin_age_p90={np.nanpercentile(ag,90):.0f} elig_loss_share_alldays={elig_loss_share:.4f} "
      f"mask_days_med={np.median(mask[s0:e0].sum(1)):.0f} mask_f_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} "
      f"elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} gate_days={int(above[s0:e0].sum())}/{e0-s0}")
for y in range(2021,2027):
    pp=[(t,i) for t,i in pool if int(days[t][:4])==y]
    if pp: print(f"POOLYR1846 {y} pool={len(pp)} loss_share={np.mean([loss[t-1,i] for t,i in pp]):.4f}")
# event descriptive: 10d forward gross from entry t close, retained vs excluded
for label, sel in [("retained",~lp),("excluded_loss",lp)]:
    rr=np.array([P[min(t+10,e0),i]/P[t,i]-1 for (t,i),s in zip(pool,sel) if s],float)
    print(f"EVENT1846 {label} n={len(rr)} fwd10_gross_mean={rr.mean():.4f} med={np.median(rr):.4f} "
          f"win={(rr>0).mean():.4f} t={rr.mean()/(rr.std(ddof=1)/np.sqrt(len(rr))):.3f} min={rr.min():.4f} max={rr.max():.4f}")

# ---------- 1865 candidate-event attribution per parity half ----------
def ev_stats(rr):
    rr=np.asarray(rr,float)
    if len(rr)==0: return "n=0"
    t=rr.mean()/(rr.std(ddof=1)/np.sqrt(len(rr))) if len(rr)>1 and rr.std(ddof=1)>0 else float('nan')
    return (f"n={len(rr)} fwd10_gross_mean={rr.mean():.4f} net0.5_mean={rr.mean()-0.005:.4f} "
            f"med={np.median(rr):.4f} win={(rr>0).mean():.4f} t_naive={t:.3f} "
            f"p10={np.percentile(rr,10):.4f} p90={np.percentile(rr,90):.4f} "
            f"ge20={(rr>=0.20).mean():.4f} ge50={(rr>=0.50).mean():.4f} le_m10={(rr<=-0.10).mean():.4f} "
            f"min={rr.min():.4f} max={rr.max():.4f} logmean_net0.5={np.log(np.maximum(1+rr-0.005,1e-9)).mean():.4f}")
for h in ["odd","even"]:
    cc=cands_half[(h,"nofilter")]; cf=cands_half[(h,"filter")]
    pool_h=[(t,int(i)) for t in range(s0,e0) if cc[t] is not None for i in cc[t]]
    filt_set=set((t,int(i)) for t in range(s0,e0) if cf[t] is not None for i in cf[t])
    ret=[(t,i) for t,i in pool_h if not loss[t-1,i]]; exc=[(t,i) for t,i in pool_h if loss[t-1,i]]
    print(f"ATTR1865 half={h} pool_nofilter={len(pool_h)} retained={len(ret)} excluded_loss={len(exc)} "
          f"excluded_share={len(exc)/max(len(pool_h),1):.4f} retained_eq_filter_pool={set(ret)==filt_set} "
          f"filter_pool={len(filt_set)} cand_days_nofilter={sum(1 for c in cc[s0:e0] if c is not None)} "
          f"cand_days_filter={sum(1 for c in cf[s0:e0] if c is not None)} "
          f"fwd_truncated_at_e0={sum(1 for t,i in pool_h if t+10>e0)}")
    fwd=lambda pp: np.array([P[min(t+10,e0),i]/P[t,i]-1 for t,i in pp],float)
    rr_ret, rr_exc = fwd(ret), fwd(exc)
    print(f"EVENT1865 half={h} retained {ev_stats(rr_ret)}")
    print(f"EVENT1865 half={h} excluded_loss {ev_stats(rr_exc)}")
    welch=stats.ttest_ind(rr_exc,rr_ret,equal_var=False)
    print(f"EVENT1865 half={h} diff_excluded_minus_retained mean={rr_exc.mean()-rr_ret.mean():.4f} "
          f"med={np.median(rr_exc)-np.median(rr_ret):.4f} win={(rr_exc>0).mean()-(rr_ret>0).mean():.4f} "
          f"ge20={(rr_exc>=0.20).mean()-(rr_ret>=0.20).mean():.4f} welch_t_naive={welch.statistic:.3f}")
    # candidate-day paired: days containing both types, day-mean diff
    from collections import defaultdict
    byday=defaultdict(lambda: ([],[]))
    for (t,i),r in zip(ret,rr_ret): byday[t][0].append(r)
    for (t,i),r in zip(exc,rr_exc): byday[t][1].append(r)
    dd=np.array([np.mean(v[1])-np.mean(v[0]) for v in byday.values() if v[0] and v[1]],float)
    print(f"DAYPAIR1865 half={h} days_both={len(dd)} daymean_diff_mean={dd.mean():.4f} med={np.median(dd):.4f} "
          f"frac_pos={(dd>0).mean():.4f} t_naive={dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))):.3f}")
    for y in range(2021,2027):
        ry=[r for (t,i),r in zip(ret,rr_ret) if int(days[t][:4])==y]
        ey=[r for (t,i),r in zip(exc,rr_exc) if int(days[t][:4])==y]
        if ry or ey:
            print(f"EVENTYR1865 half={h} {y} retained_n={len(ry)} excluded_n={len(ey)} "
                  f"excluded_share={len(ey)/max(len(ry)+len(ey),1):.4f} "
                  f"retained_mean={np.mean(ry) if ry else float('nan'):.4f} retained_med={np.median(ry) if ry else float('nan'):.4f} "
                  f"excluded_mean={np.mean(ey) if ey else float('nan'):.4f} excluded_med={np.median(ey) if ey else float('nan'):.4f} "
                  f"diff_mean={(np.mean(ey)-np.mean(ry)) if ry and ey else float('nan'):.4f}")

def run62(k,cost,cands,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1
    eq=np.zeros(e0-s0+1); att=blk=sub=entries=ntr=loss_entries=0; trade_r=[]; detail=[]
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trade_r.append(r)
            detail.append((ent,t,int(hold),float(r),bool(loss[ent-1,hold]))); hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1
                if loss[t-1,hold]: loss_entries+=1
                pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; sub+=1
                else:
                    hold=i; ent=t; exd=t+Hd; entries+=1
                    if loss[t-1,hold]: loss_entries+=1
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,dict(att=att,blk=blk,sub=sub,entries=entries,ntr=ntr,trade_r=trade_r,loss_entries=loss_entries,detail=detail)


def run_cell(name, cands, cost):
    curves=[]; sts=[]
    for k in range(30):
        eq,st=run62(k,cost,cands); curves.append(eq); sts.append(st)
    curves=np.array(curves); o,fin_,mdd,w=curve_stats(name,curves,mret)
    print(f"FUNNEL1860 {name} att_med={np.median([x['att'] for x in sts]):.0f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"blk_med={np.median([x['blk'] for x in sts]):.0f} loss_entries_med={np.median([x['loss_entries'] for x in sts]):.0f} "
          f"loss_entries_pooled={sum(x['loss_entries'] for x in sts)} entries_pooled={sum(x['entries'] for x in sts)} "
          f"trades_pooled={sum(x['ntr'] for x in sts)}")
    return o,fin_,mdd,sts,w

def bootstrap_p10(sts, cost=0.005, n_boot=500, seed0=20261211):
    rng=np.random.default_rng(seed0); terms=[]
    for st in sts:
        rr=np.array(st['trade_r'],float)
        if len(rr)==0: continue
        fac=1+rr-cost
        idx=rng.integers(0,len(fac),size=(n_boot,len(fac)))
        terms.extend(np.prod(fac[idx],axis=1).tolist())
    terms=np.array(terms)
    return dict(n_boot=len(terms),p10=float(np.percentile(terms,10)),
                med=float(np.median(terms)),frac_lt1=float((terms<1).mean()))

# full-sample anchor reproduction (1846) before split verdict
full={}
for mode,cands in [("nofilter",cands_nf),("filter",cands_f)]:
    for cost in [0.0025,0.005,0.01]:
        full[(mode,cost)]=run_cell(f"FULL62_{mode}_flat{cost}",cands,cost)
ok=all(abs(full[("nofilter",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
okf=abs(full[("filter",0.005)][0]['med']-2.8828)<0.00005
print(f"ANCHOR1860 nofilter_meds={[round(full[('nofilter',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok} filter_0.5_med={full[('filter',0.005)][0]['med']:.4f} must=2.8828 match={okf}")
if not (ok and okf): print("STOP anchor mismatch"); raise SystemExit(1)

verdicts={}
for h in ["odd","even"]:
    cells={}
    for cost in [0.0025,0.005,0.01]:
        cells[("filter",cost)]=run_cell(f"HALF_{h}_filter_flat{cost}",cands_half[(h,"filter")],cost)
    cells[("nofilter",0.005)]=run_cell(f"HALF_{h}_nofilter_flat0.005",cands_half[(h,"nofilter")],0.005)
    cells[("rand",0.005)]=run_cell(f"HALF_{h}_rand_elig_flat0.005",cands_half[(h,"rand")],0.005)
    o,fin_,mdd,sts,w=cells[("filter",0.005)]
    o_r,fin_r,mdd_r,sts_r,w_r=cells[("rand",0.005)]
    o_n,fin_n,mdd_n,sts_n,w_n=cells[("nofilter",0.005)]
    boot=bootstrap_p10(sts)
    rand_inc=o['med']-o_r['med']
    lines=[o['med']>1.44, o['segs'][0]>1 and o['segs'][1]>1, o['p10']>1.0,
           rand_inc>0.2, boot['p10']>1.0]
    verdicts[h]=all(lines)
    tr=[stats.ttest_rel(w[k],w_r[k]).statistic for k in range(30)]
    tn=[stats.ttest_rel(w[k],w_n[k]).statistic for k in range(30)]
    pdiff=fin_-fin_n
    print(f"BOOT1860 half={h} n_boot={boot['n_boot']} boot_p10={boot['p10']:.4f} boot_med={boot['med']:.4f} boot_frac_lt1={boot['frac_lt1']:.4f}")
    print(f"DIFF1860 half={h} filter_vs_rand rand_med={o_r['med']:.4f} rand_inc={rand_inc:.4f} wk_t_rand_med={np.median(tr):.3f} wk_t_rand_p10={np.percentile(tr,10):.3f} "
          f"filter_vs_nofilter nofilter_med={o_n['med']:.4f} med_diff={o['med']-o_n['med']:.4f} paired_diff_med={np.median(pdiff):.4f} "
          f"paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} frac_filter_gt={(pdiff>0).mean():.4f} "
          f"wk_paired_diff_t_med={np.median(tn):.3f} wk_paired_diff_t_p10={np.percentile(tn,10):.3f} "
          f"seg21_diff={o['segs'][0]-o_n['segs'][0]:.4f} seg24_diff={o['segs'][1]-o_n['segs'][1]:.4f} mdd_med_diff_pp={100*(o['mdd_med']-o_n['mdd_med']):.2f}")
    print(f"FIVELINE1860 half={h} L1_med_gt1.44={lines[0]} med={o['med']:.4f} med_ge2_descriptive={o['med']>=2} "
          f"L2_segs_gt1={lines[1]} seg21_23={o['segs'][0]:.4f} seg24_26={o['segs'][1]:.4f} "
          f"L3_p10_gt1={lines[2]} p10={o['p10']:.4f} L4_rand_inc_gt0.2={lines[3]} rand_inc={rand_inc:.4f} "
          f"L5_boot_p10_gt1={lines[4]} boot_p10={boot['p10']:.4f} pass={sum(lines)}/5 all_five={all(lines)}")
    rr=np.array([r for st in sts for r in st['trade_r']],float)
    print(f"TRADE1860 half={h} filter n_pooled={len(rr)} gross_mean={rr.mean():.4f} gross_med={np.median(rr):.4f} win={(rr>0).mean():.4f} min={rr.min():.4f} max={rr.max():.4f}")
    # ---------- 1865 actual-slot attribution (same runs, 0.5%) ----------
    det_f=[d for st in sts for d in st['detail']]; det_n=[d for st in sts_n for d in st['detail']]
    for label,det in [("filter_all",det_f),
                      ("nofilter_retained",[d for d in det_n if not d[4]]),
                      ("nofilter_excluded_loss_actual",[d for d in det_n if d[4]]),
                      ("nofilter_all",det_n)]:
        r=np.array([d[3] for d in det],float)
        print(f"SLOT1865 half={h} {label} {ev_stats(r)} hold_days_mean={np.mean([d[1]-d[0] for d in det]):.2f}")
    # per-seed exact log decomposition: logTerm_f-logTerm_n
    #   = (n_f-n_n)*meanlog_n  [count] + n_f*(meanlog_f-meanlog_n) [per-trade]
    comps=[]
    for sf,sn in zip(sts,sts_n):
        lf=np.log(np.maximum(1+np.array(sf['trade_r'],float)-0.005,1e-9))
        ln=np.log(np.maximum(1+np.array(sn['trade_r'],float)-0.005,1e-9))
        comps.append((len(lf)-len(ln), lf.sum()-ln.sum(), (len(lf)-len(ln))*ln.mean(),
                      len(lf)*(lf.mean()-ln.mean()), lf.mean(), ln.mean()))
    comps=np.array(comps,float)
    print(f"DECOMP1865 half={h} d_n_trades_med={np.median(comps[:,0]):.1f} d_logterm_med={np.median(comps[:,1]):.4f} "
          f"count_effect_med={np.median(comps[:,2]):.4f} pertrade_effect_med={np.median(comps[:,3]):.4f} "
          f"meanlog_filter_med={np.median(comps[:,4]):.4f} meanlog_nofilter_med={np.median(comps[:,5]):.4f} "
          f"frac_seeds_count_effect_neg={(comps[:,2]<0).mean():.4f} frac_seeds_pertrade_neg={(comps[:,3]<0).mean():.4f}")
    for label,stsx in [("filter",sts),("nofilter",sts_n)]:
        occ=np.array([sum(d[1]-d[0] for d in st['detail']) for st in stsx],float)
        print(f"OCC1865 half={h} {label} trades_med={np.median([st['ntr'] for st in stsx]):.0f} "
              f"att_med={np.median([st['att'] for st in stsx]):.0f} blk_med={np.median([st['blk'] for st in stsx]):.0f} "
              f"occupied_days_med={np.median(occ):.0f} idle_days_med={np.median((e0-s0+1)-occ):.0f} window_days={e0-s0+1}")
    ov=[]; ovd=[]
    for sf,sn in zip(sts,sts_n):
        a=set((d[0],d[2]) for d in sf['detail']); b=set((d[0],d[2]) for d in sn['detail'])
        ov.append(len(a&b)/max(len(a|b),1))
        ad=set(d[0] for d in sf['detail']); bd=set(d[0] for d in sn['detail'])
        ovd.append(len(ad&bd)/max(len(ad|bd),1))
    print(f"OVERLAP1865 half={h} same_entry_stock_jaccard_med={np.median(ov):.4f} same_entry_day_jaccard_med={np.median(ovd):.4f}")
    for y in range(2021,2027):
        parts=[]
        for label,det in [("filter",det_f),("nofilter_ret",[d for d in det_n if not d[4]]),
                          ("nofilter_loss",[d for d in det_n if d[4]])]:
            r=np.array([d[3] for d in det if int(days[d[0]][:4])==y],float)
            parts.append(f"{label}_n={len(r)} {label}_mean={r.mean() if len(r) else float('nan'):.4f}")
        print(f"SLOTYR1865 half={h} {y} "+" ".join(parts))

both=all(verdicts.values())
print(f"VERDICT1860 odd_all_five={verdicts['odd']} even_all_five={verdicts['even']} both_halves_pass={both} "
      f"conclusion={'PASSING_CANDIDATE' if both else 'DOWNGRADE_OBSERVE_ONLY'}")
print("TRIALS1865 attribution only on 1860 runs: candidate-event 2 halves x retained/excluded + yearly + day-paired; actual-slot pooled by loss flag + per-seed log decomposition; new_param_search=0; no filter change, no alternative split, no threshold scan, no rescue")
print("TRIALS1860 full_anchor_repro=2arms x3costs; halves filter=2halves x3costs x30seeds; halves nofilter descriptive=2x1(0.5%); same-half random controls=2x1(0.5%); bootstrap=2 groups 500/seed x30; new_param_search=0; split=code last-digit odd/even only, no alternative split, no threshold scan")
print("NOTE1860 percentiles/gate/elig on full universe (1846 verbatim), parity restricts candidate list only (incl pend); five lines per 292/existing prereg (1846 defined none): med>1.44, both segs>1, p10>1, random increment>0.2 vs same-half random-elig, bootstrap p10>1; med>=2 printed descriptive only, not a sixth line; rolling OOS N/A (frozen rule, no fitted params), true OOS from 2026-12-14 paper, UNVERIFIED; pubDate semantics/fin_bs survivorship UNVERIFIED as in 1846; pooled trades overlap across seeds, not independent")
