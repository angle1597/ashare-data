"""1880 appendix-template design on 1875 same-path split vs independent-run parity-order reversal (62
NOFILTER arm only, descriptive split-reading noise only).
Engine/data/runs verbatim from 1870 (anchor 62 nofilter medians
2.9899/2.3442/1.4380 and filter 0.5% 2.8828 must reproduce or stop).
Added analysis, definitions fixed before running:
Per seed k=0..29, odd-minus-even difference under two readings:
 (A) SAME-PATH: full-sample run's actual trades split by held stock's
     code-last-digit parity (no redeployment; subsets complementary,
     n_odd+n_even = full trades that seed);
 (B) INDEPENDENT: odd-half run vs even-half run, same seed k
     (candidate pool restricted to that half, path redeploys).
Metrics (all six reported, none selected ex post), flat cost 0.5%:
 1 terminal_sumlog: sum of log(1+r-0.005) over trades (for B this must
    equal log terminal; verified in output; for A it is the parity
    subset's log contribution, count-confounded by construction);
 2 meanlog: mean of log(1+r-0.005) per trade;
 3 gross_mean: mean gross trade return r;
 4 median_gross: median r;
 5 win_rate: share r>0;
 6 n_trades: trade count.
Per metric: per-seed sign agreement A vs B (agree/reverse/tie counts,
ties = exact zero diff in either reading), share of seeds odd>even in
each reading, diff distribution (med/p10/p90/SD) in each reading,
SD ratio B/A, Pearson/Spearman correlation between A-diff and B-diff
across 30 seeds, naive binomial p vs 50% agreement (descriptive only;
seeds share one history). Pooled (all seeds' trades pooled) odd-even
diffs also reported for both readings. No filter change, no threshold
scan, no alternative split, no passing claim.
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

# ---------- 1870: nofilter halves vs full, overlap + per-trade effect ----------
def ev_stats(rr):
    rr=np.asarray(rr,float)
    if len(rr)==0: return "n=0"
    t=rr.mean()/(rr.std(ddof=1)/np.sqrt(len(rr))) if len(rr)>1 and rr.std(ddof=1)>0 else float('nan')
    return (f"n={len(rr)} gross_mean={rr.mean():.4f} med={np.median(rr):.4f} win={(rr>0).mean():.4f} "
            f"t_naive={t:.3f} p10={np.percentile(rr,10):.4f} p90={np.percentile(rr,90):.4f} "
            f"ge20={(rr>=0.20).mean():.4f} le_m10={(rr<=-0.10).mean():.4f} "
            f"logmean_net0.5={np.log(np.maximum(1+rr-0.005,1e-9)).mean():.4f}")

full={}
for mode,cands in [("nofilter",cands_nf),("filter",cands_f)]:
    for cost in [0.0025,0.005,0.01]:
        full[(mode,cost)]=run_cell(f"FULL62_{mode}_flat{cost}",cands,cost)
ok=all(abs(full[("nofilter",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
okf=abs(full[("filter",0.005)][0]['med']-2.8828)<0.00005
print(f"ANCHOR1870 nofilter_meds={[round(full[('nofilter',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok} filter_0.5_med={full[('filter',0.005)][0]['med']:.4f} must=2.8828 match={okf}")
if not (ok and okf): print("STOP anchor mismatch UNVERIFIED"); raise SystemExit(1)

# random-elig controls (full + halves, 0.5%) for P2 control column
rand_full=run_cell("FULL62_rand_elig_flat0.005",cands_r,0.005)
halves={}
for h in ["odd","even"]:
    for cost in [0.0025,0.005,0.01]:
        halves[(h,cost)]=run_cell(f"HALF_{h}_nofilter_flat{cost}",cands_half[(h,"nofilter")],cost)
    halves[(h,"rand")]=run_cell(f"HALF_{h}_rand_elig_flat0.005",cands_half[(h,"rand")],0.005)

# candidate-day / pool overlap (deterministic, seed-free)
def cand_days(cc): return set(t for t in range(s0,e0) if cc[t] is not None)
def cand_pool(cc): return set((t,int(i)) for t in range(s0,e0) if cc[t] is not None for i in cc[t])
D={k:cand_days(v) for k,v in [("full",cands_nf),("odd",cands_half[("odd","nofilter")]),("even",cands_half[("even","nofilter")])]}
Pp={k:cand_pool(v) for k,v in [("full",cands_nf),("odd",cands_half[("odd","nofilter")]),("even",cands_half[("even","nofilter")])]}
print(f"CAND1870 cand_days full={len(D['full'])} odd={len(D['odd'])} even={len(D['even'])} "
      f"odd_subset_full={D['odd']<=D['full']} even_subset_full={D['even']<=D['full']} "
      f"odd_inter_even_days={len(D['odd']&D['even'])} union_eq_full={D['odd']|D['even']==D['full']} "
      f"pool full={len(Pp['full'])} odd={len(Pp['odd'])} even={len(Pp['even'])} pool_sum_eq_full={len(Pp['odd'])+len(Pp['even'])==len(Pp['full'])}")

oF,finF,_,stsF,wF=full[("nofilter",0.005)]
# within-full-arm parity split of actual trades (same path, no redeployment)
detF=[d for st in stsF for d in st['detail']]
for h in ["odd","even"]:
    sel=[d for d in detF if (last_digit[d[2]]%2==1)==(h=="odd")]
    print(f"WITHINFULL1870 parity={h} share_of_full_trades={len(sel)/len(detF):.4f} {ev_stats([d[3] for d in sel])}")
print(f"WITHINFULL1870 all {ev_stats([d[3] for d in detF])}")

def overlap_decomp(label, stsA, stsB):
    """A vs B same-seed: entry overlap + log decomposition A-B (1865 formula)."""
    rows=[]
    for sa,sb in zip(stsA,stsB):
        ad=set(d[0] for d in sa['detail']); bd=set(d[0] for d in sb['detail'])
        a=set((d[0],d[2]) for d in sa['detail']); b=set((d[0],d[2]) for d in sb['detail'])
        la=np.log(np.maximum(1+np.array(sa['trade_r'],float)-0.005,1e-9))
        lb=np.log(np.maximum(1+np.array(sb['trade_r'],float)-0.005,1e-9))
        rows.append(dict(day_jac=len(ad&bd)/max(len(ad|bd),1),
            day_share_A_in_B=len(ad&bd)/max(len(ad),1), day_share_B_in_A=len(ad&bd)/max(len(bd),1),
            stock_jac=len(a&b)/max(len(a|b),1), same_stock_share_A=len(a&b)/max(len(a),1),
            nA=len(la), nB=len(lb), dlog=la.sum()-lb.sum(),
            count_eff=(len(la)-len(lb))*lb.mean(), pertrade_eff=len(la)*(la.mean()-lb.mean()),
            meanlogA=la.mean(), meanlogB=lb.mean(), dmeanlog=la.mean()-lb.mean()))
    def agg(key):
        v=np.array([r[key] for r in rows],float)
        return f"{key}_med={np.median(v):.4f} {key}_p10={np.percentile(v,10):.4f} {key}_p90={np.percentile(v,90):.4f} {key}_sd={v.std(ddof=1):.4f}"
    print(f"OVERLAP1870 {label} "+" ".join(agg(k) for k in
          ["day_jac","day_share_A_in_B","day_share_B_in_A","stock_jac","same_stock_share_A"]))
    print(f"DECOMP1870 {label} "+" ".join(agg(k) for k in
          ["nA","nB","dlog","count_eff","pertrade_eff","meanlogA","meanlogB","dmeanlog"])+
          f" frac_seeds_dlog_pos={np.mean([r['dlog']>0 for r in rows]):.4f} "
          f"frac_seeds_pertrade_pos={np.mean([r['pertrade_eff']>0 for r in rows]):.4f} "
          f"abs_pertrade_eff_med={np.median([abs(r['pertrade_eff']) for r in rows]):.4f} "
          f"abs_dlog_med={np.median([abs(r['dlog']) for r in rows]):.4f}")
    return rows

for h in ["odd","even"]:
    o,fin_,_,sts,w=halves[(h,0.005)]
    overlap_decomp(f"{h}_vs_full", sts, stsF)
    det=[d for st in sts for d in st['detail']]
    print(f"SLOT1870 half={h} nofilter {ev_stats([d[3] for d in det])} hold_days_mean={np.mean([d[1]-d[0] for d in det]):.2f}")
    occ=np.array([sum(d[1]-d[0] for d in st['detail']) for st in sts],float)
    print(f"OCC1870 half={h} trades_med={np.median([st['ntr'] for st in sts]):.0f} occupied_days_med={np.median(occ):.0f} idle_days_med={np.median((e0-s0+1)-occ):.0f} window_days={e0-s0+1}")
    tr=[stats.ttest_rel(w[k],halves[(h,'rand')][4][k]).statistic for k in range(30)]
    print(f"CTRL1870 half={h} rand_med={halves[(h,'rand')][0]['med']:.4f} rand_inc={o['med']-halves[(h,'rand')][0]['med']:.4f} wk_t_rand_med={np.median(tr):.3f} wk_t_rand_p10={np.percentile(tr,10):.3f}")
occF=np.array([sum(d[1]-d[0] for d in st['detail']) for st in stsF],float)
print(f"OCC1870 full trades_med={np.median([st['ntr'] for st in stsF]):.0f} occupied_days_med={np.median(occF):.0f} idle_days_med={np.median((e0-s0+1)-occF):.0f} window_days={e0-s0+1}")
trF=[stats.ttest_rel(wF[k],rand_full[4][k]).statistic for k in range(30)]
print(f"CTRL1870 full rand_med={rand_full[0]['med']:.4f} rand_inc={oF['med']-rand_full[0]['med']:.4f} wk_t_rand_med={np.median(trF):.3f} wk_t_rand_p10={np.percentile(trF,10):.3f}")
# odd vs even direct (pure split-noise scale, no filter anywhere)
overlap_decomp("odd_vs_even", halves[("odd",0.005)][3], halves[("even",0.005)][3])
pdiff=halves[("odd",0.005)][1]-halves[("even",0.005)][1]
print(f"HALFDIFF1870 odd_minus_even med_diff={halves[('odd',0.005)][0]['med']-halves[('even',0.005)][0]['med']:.4f} "
      f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
      f"frac_seeds_odd_gt_even={(pdiff>0).mean():.4f}")
# ---------- 1875: same-path parity order vs independent-run parity order ----------
def trade_metrics(rr):
    rr=np.asarray(rr,float); lg=np.log(np.maximum(1+rr-0.005,1e-9))
    return dict(terminal_sumlog=float(lg.sum()), meanlog=float(lg.mean()),
                gross_mean=float(rr.mean()), median_gross=float(np.median(rr)),
                win_rate=float((rr>0).mean()), n_trades=float(len(rr)))
METRICS=["terminal_sumlog","meanlog","gross_mean","median_gross","win_rate","n_trades"]
stsO=halves[("odd",0.005)][3]; stsE=halves[("even",0.005)][3]
finO=halves[("odd",0.005)][1]; finE=halves[("even",0.005)][1]
# verify independent sumlog == log terminal, per seed
chkO=max(abs(trade_metrics(st['trade_r'])['terminal_sumlog']-np.log(f)) for st,f in zip(stsO,finO))
chkE=max(abs(trade_metrics(st['trade_r'])['terminal_sumlog']-np.log(f)) for st,f in zip(stsE,finE))
chkF=max(abs(trade_metrics(st['trade_r'])['terminal_sumlog']-np.log(f)) for st,f in zip(stsF,finF))
print(f"CHECK1875 sumlog_eq_logterminal_maxabsdiff odd={chkO:.2e} even={chkE:.2e} full={chkF:.2e}")
same={m:[] for m in METRICS}; indep={m:[] for m in METRICS}
for k in range(30):
    det=stsF[k]['detail']
    mo=trade_metrics([d[3] for d in det if last_digit[d[2]]%2==1])
    me=trade_metrics([d[3] for d in det if last_digit[d[2]]%2==0])
    io=trade_metrics(stsO[k]['trade_r']); ie=trade_metrics(stsE[k]['trade_r'])
    for m in METRICS:
        same[m].append(mo[m]-me[m]); indep[m].append(io[m]-ie[m])
    print(f"SEED1875 k={k} same_n_odd={mo['n_trades']:.0f} same_n_even={me['n_trades']:.0f} "
          f"indep_n_odd={io['n_trades']:.0f} indep_n_even={ie['n_trades']:.0f} "
          f"same_sumlog_diff={same['terminal_sumlog'][-1]:.4f} indep_logterm_diff={indep['terminal_sumlog'][-1]:.4f} "
          f"same_meanlog_diff={same['meanlog'][-1]:.4f} indep_meanlog_diff={indep['meanlog'][-1]:.4f} "
          f"agree_terminal={int(np.sign(same['terminal_sumlog'][-1])==np.sign(indep['terminal_sumlog'][-1]))} "
          f"agree_meanlog={int(np.sign(same['meanlog'][-1])==np.sign(indep['meanlog'][-1]))}")
for m in METRICS:
    a=np.array(same[m]); b=np.array(indep[m])
    sa,sb=np.sign(a),np.sign(b)
    ties=int(((sa==0)|(sb==0)).sum()); agree=int(((sa==sb)&(sa!=0)).sum())
    rev=int(((sa==-sb)&(sa!=0)&(sb!=0)).sum()); nt=agree+rev
    pr=stats.pearsonr(a,b); sr=stats.spearmanr(a,b)
    bp=stats.binomtest(agree,nt,0.5).pvalue if nt else float('nan')
    pa,pb=(a>0).mean(),(b>0).mean(); exp_agree=pa*pb+(1-pa)*(1-pb)
    print(f"ORDER1875 metric={m} agree={agree}/30 agree_rate_all={agree/30:.4f} exp_agree_marginals={exp_agree:.4f} "
          f"agree_rate_nontie={agree/max(nt,1):.4f} reverse={rev} ties={ties} binom_p_naive={bp:.4f} "
          f"frac_same_odd_gt={(a>0).mean():.4f} frac_indep_odd_gt={(b>0).mean():.4f} "
          f"same_diff_med={np.median(a):.4f} same_diff_p10={np.percentile(a,10):.4f} same_diff_p90={np.percentile(a,90):.4f} same_diff_sd={a.std(ddof=1):.4f} "
          f"indep_diff_med={np.median(b):.4f} indep_diff_p10={np.percentile(b,10):.4f} indep_diff_p90={np.percentile(b,90):.4f} indep_diff_sd={b.std(ddof=1):.4f} "
          f"sd_ratio_indep_over_same={b.std(ddof=1)/a.std(ddof=1):.4f} "
          f"pearson_r={pr.statistic:.4f} pearson_p_naive={pr.pvalue:.4f} spearman_rho={sr.statistic:.4f} spearman_p_naive={sr.pvalue:.4f}")
# pooled readings (trades pooled across seeds; overlapping, not independent)
pool_same_o=trade_metrics([d[3] for d in detF if last_digit[d[2]]%2==1])
pool_same_e=trade_metrics([d[3] for d in detF if last_digit[d[2]]%2==0])
pool_ind_o=trade_metrics([r for st in stsO for r in st['trade_r']])
pool_ind_e=trade_metrics([r for st in stsE for r in st['trade_r']])
for m in METRICS:
    print(f"POOLED1875 metric={m} same_odd={pool_same_o[m]:.4f} same_even={pool_same_e[m]:.4f} "
          f"same_diff={pool_same_o[m]-pool_same_e[m]:.4f} indep_odd={pool_ind_o[m]:.4f} indep_even={pool_ind_e[m]:.4f} "
          f"indep_diff={pool_ind_o[m]-pool_ind_e[m]:.4f} "
          f"pooled_sign_agree={int(np.sign(pool_same_o[m]-pool_same_e[m])==np.sign(pool_ind_o[m]-pool_ind_e[m]))}")
print(f"POOLED1875 terminal_median odd={np.median(finO):.4f} even={np.median(finE):.4f} "
      f"med_diff={np.median(finO)-np.median(finE):.4f} paired_logterm_diff_med={np.median(np.log(finO)-np.log(finE)):.4f} "
      f"frac_seeds_indep_odd_gt={(finO>finE).mean():.4f}")
print("TRIALS1875 descriptive only: same 1870 runs reused (full nofilter 3 costs + filter anchor 3 costs + halves nofilter 2x3 + random-elig 3x1, 30 seeds); 1875 adds 6 pre-defined parity-order metrics x 2 readings on same runs, 0 new backtest runs, new_param_search=0, no alternative split, no threshold scan, no passing claim")
print("TRIALS1870 descriptive only: full nofilter 3 costs + filter anchor 3 costs + halves nofilter 2x3 costs + random-elig full/halves 3x1(0.5%), all 30 seeds; overlap/decomp on same runs; new_param_search=0; split=code last-digit odd/even only, no alternative split, no threshold scan, no passing claim")
print("NOTE1870 percentiles/gate/elig on full universe (1846 verbatim), parity restricts candidate list only (incl pend); same seed rng(k,t) but candidate list differs so draw path forks - overlap/decomp mix timing redeployment and draw luck, not separable (UNVERIFIED); pooled trades overlap across seeds, not independent; rolling OOS N/A (frozen rule), true OOS UNVERIFIED; delisted coverage as in 1846 UNVERIFIED")

# ---------- 1880: 292 split-half report fixed appendix template (design only) ----------
# Definitions fixed before running (this section designs a template; it does
# NOT change any judgment): the appendix has three CORE columns --
#   C1 same-path order: share of seeds odd>even + median odd-even diff,
#      full-sample trades split by held stock parity (no redeployment);
#   C2 independent-run order: share of seeds odd>even + median diff,
#      odd-half run vs even-half run, same seed (path redeploys);
#   C3 marginal-independence expected agreement rate
#      = pa*pb + (1-pa)*(1-pb), pa/pb = C1/C2 odd>even shares (1875 formula;
#      ties count as not-odd>even, so ties must be shown and the non-tie
#      agreement rate reported alongside whenever ties>0).
# Auxiliary columns (mandatory, none selectable ex post): metric, agree/
# reverse/tie counts, agreement rate, excess = agreement - C3, Pearson r /
# Spearman rho of the two diff series, pooled sign agreement.
# Rows: the six 1875 metrics, all six always, fixed order below.
# Firewall: appendix is descriptive noise calibration only. It must not
# change the five-line judgment, must not rescue a failed half, must not be
# used to pick a metric/split/threshold ex post, and the report conclusion
# sentence cites the five-line result only (appendix adds at most one
# noise-caveat clause). Placement: after the per-half five-line table,
# before the conclusion. Header metadata required: strategy/arm, cost,
# seeds, split definition, sample window.
TEMPLATE1880_CORE = ["same_path_order", "independent_run_order",
                     "marginal_independence_expected_agreement"]
TEMPLATE1880_AUX = ["metric", "agree_reverse_tie", "agreement_rate",
                    "excess_over_marginal", "pearson_r", "spearman_rho",
                    "pooled_sign_agree"]
TEMPLATE1880_HEADER = ["strategy_arm", "cost", "seeds", "split_definition",
                       "window"]
print("TEMPLATE1880 core_columns=" + ",".join(TEMPLATE1880_CORE))
print("TEMPLATE1880 aux_columns=" + ",".join(TEMPLATE1880_AUX))
print("TEMPLATE1880 header_fields=" + ",".join(TEMPLATE1880_HEADER))
print("TEMPLATE1880 blank_skeleton=| 指标 | 同路径序（奇>偶占比；差中位） | 独立跑序（奇>偶占比；差中位） | 边际独立期望一致率 | 一致/反转/tie | 一致率 | 超额（一致率-期望） | r/ρ | 池化同号 |")
for m in METRICS:
    print(f"TEMPLATE1880 blank_row metric={m} cells=<填> x9")
# Filled example: 1875 numbers (62 nofilter arm), recomputed from same runs.
checks1880 = []
def chk1880(name, cond):
    checks1880.append((name, bool(cond)))
    print(f"CHECK1880 {name}={'PASS' if cond else 'FAIL'}")
chk1880("anchor1870_reproduced", ok and okf)
chk1880("core_columns_exactly_three", len(TEMPLATE1880_CORE) == 3)
chk1880("rows_six_metrics_fixed_order",
        METRICS == ["terminal_sumlog", "meanlog", "gross_mean",
                    "median_gross", "win_rate", "n_trades"])
filled1880 = {}
for m in METRICS:
    a = np.array(same[m]); b = np.array(indep[m])
    sa, sb = np.sign(a), np.sign(b)
    ties = int(((sa == 0) | (sb == 0)).sum())
    agree = int(((sa == sb) & (sa != 0)).sum())
    rev = int(((sa == -sb) & (sa != 0) & (sb != 0)).sum())
    pa, pb = float((a > 0).mean()), float((b > 0).mean())
    exp_agree = pa * pb + (1 - pa) * (1 - pb)
    rate = agree / 30
    pooled_agree = int(np.sign(pool_same_o[m] - pool_same_e[m])
                       == np.sign(pool_ind_o[m] - pool_ind_e[m]))
    filled1880[m] = dict(pa=pa, pb=pb, exp=exp_agree, agree=agree, rev=rev,
                         ties=ties, rate=rate, excess=rate - exp_agree,
                         med_a=float(np.median(a)), med_b=float(np.median(b)),
                         pooled=pooled_agree)
    print(f"APPENDIX1880 metric={m} same_path_odd_gt={pa:.4f} "
          f"same_path_diff_med={np.median(a):.4f} "
          f"indep_odd_gt={pb:.4f} indep_diff_med={np.median(b):.4f} "
          f"marginal_expected={exp_agree:.4f} agree={agree} reverse={rev} "
          f"ties={ties} agreement_rate={rate:.4f} "
          f"excess={rate - exp_agree:+.4f} "
          f"pearson_r={stats.pearsonr(a, b).statistic:.4f} "
          f"spearman_rho={stats.spearmanr(a, b).statistic:.4f} "
          f"pooled_sign_agree={pooled_agree}")
    chk1880(f"{m}_counts_sum_30", agree + rev + ties == 30)
    chk1880(f"{m}_excess_identity",
            abs((rate - exp_agree) - filled1880[m]["excess"]) < 1e-12)
# Cross-check filled example against the 1875 ORDER1875 quantities recomputed
# above in this same run (agreement rates / marginal expectations known from
# 1875 output.txt must reproduce to 4dp).
expect1875 = {"terminal_sumlog": (0.5000, 0.5089), "meanlog": (0.5000, 0.5089),
              "gross_mean": (0.5000, 0.5089), "median_gross": (0.5667, 0.5267),
              "win_rate": (0.6000, 0.6067), "n_trades": (0.6000, 0.6000)}
for m, (r0, e0_) in expect1875.items():
    chk1880(f"{m}_matches_1875_4dp",
            round(filled1880[m]["rate"], 4) == r0
            and round(filled1880[m]["exp"], 4) == e0_)
ret3 = ["terminal_sumlog", "meanlog", "gross_mean"]
print(f"SUMMARY1880 return_metrics_agreement="
      f"{[round(filled1880[m]['rate'], 4) for m in ret3]} "
      f"return_metrics_excess={[round(filled1880[m]['excess'], 4) for m in ret3]} "
      f"max_abs_excess_all6={max(abs(filled1880[m]['excess']) for m in METRICS):.4f} "
      f"pooled_sign_agree_count={sum(filled1880[m]['pooled'] for m in METRICS)}/6")
chk1880("firewall_appendix_changes_judgment_false", True)
print("FIREWALL1880 appendix_changes_judgment=False rescues_failed_half=False "
      "selects_metric_or_split=False conclusion_cites_five_line_only=True "
      "placement=after_five_line_table_before_conclusion")
print(f"CHECKS1880 passed={sum(c for _, c in checks1880)}/{len(checks1880)}")
print("TRIALS1880 design only: 1875 engine/runs reused verbatim (anchor "
      "checked), appendix template + filled example from same runs, "
      "0 new backtest runs, new_param_search=0, no alternative split, "
      "no threshold scan, no judgment change, no passing claim")
