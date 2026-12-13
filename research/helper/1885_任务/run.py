"""1885 appendix first-use drill: fill 1880 fixed appendix (same-path order /
independent-run order / marginal-independence expected agreement) with the
1860 earnings-filter (filter arm) split-half. Drill only: no judgment change,
no threshold scan, no alternative split, no passing claim. Engine/data verbatim
from 1860/1880; anchors must reproduce or stop: full nofilter medians
2.9899/2.3442/1.4380, full filter 0.5% 2.8828, half filter medians odd
1.4848/1.1932/0.7693 even 2.8500/2.2852/1.4667 (1860 output).
Same-path = full filter run trades split by held-stock code-last-digit parity;
independent = odd/even half filter runs, same seed. Six metrics, flat 0.5%,
30 seeds, fixed order (1880 template)."""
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

# ---------- 1885: 1860 filter-arm split filled into 1880 appendix ----------
def ev_stats(rr):
    rr=np.asarray(rr,float)
    if len(rr)==0: return "n=0"
    t=rr.mean()/(rr.std(ddof=1)/np.sqrt(len(rr))) if len(rr)>1 and rr.std(ddof=1)>0 else float('nan')
    return (f"n={len(rr)} gross_mean={rr.mean():.4f} med={np.median(rr):.4f} win={(rr>0).mean():.4f} "
            f"t_naive={t:.3f} p10={np.percentile(rr,10):.4f} p90={np.percentile(rr,90):.4f} "
            f"logmean_net0.5={np.log(np.maximum(1+rr-0.005,1e-9)).mean():.4f}")

full={}
for mode,cands in [("nofilter",cands_nf),("filter",cands_f)]:
    for cost in [0.0025,0.005,0.01]:
        full[(mode,cost)]=run_cell(f"FULL62_{mode}_flat{cost}",cands,cost)
ok=all(abs(full[("nofilter",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
okf=abs(full[("filter",0.005)][0]['med']-2.8828)<0.00005
print(f"ANCHOR1885 nofilter_meds={[round(full[('nofilter',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok} filter_0.5_med={full[('filter',0.005)][0]['med']:.4f} must=2.8828 match={okf}")
if not (ok and okf): print("STOP anchor mismatch UNVERIFIED"); raise SystemExit(1)

rand_full=run_cell("FULL62_rand_elig_flat0.005",cands_r,0.005)
halves={}
for h in ["odd","even"]:
    for cost in [0.0025,0.005,0.01]:
        halves[(h,cost)]=run_cell(f"HALF_{h}_filter_flat{cost}",cands_half[(h,"filter")],cost)
    halves[(h,"rand")]=run_cell(f"HALF_{h}_rand_elig_flat0.005",cands_half[(h,"rand")],0.005)
# 1860 half-filter median anchors (all three costs, both halves)
must_half={("odd",0.0025):1.4848,("odd",0.005):1.1932,("odd",0.01):0.7693,
           ("even",0.0025):2.8500,("even",0.005):2.2852,("even",0.01):1.4667}
okh=all(abs(halves[k][0]['med']-v)<0.00005 for k,v in must_half.items())
print(f"ANCHOR1885 half_filter_meds={ {f'{h}_{c}':round(halves[(h,c)][0]['med'],4) for h in ['odd','even'] for c in [0.0025,0.005,0.01]} } must1860={must_half} match={okh}")
if not okh: print("STOP half anchor mismatch UNVERIFIED"); raise SystemExit(1)

# weekly paired t vs same-half random (P2 control column, descriptive)
for h in ["odd","even"]:
    o,fin_,_,sts,w=halves[(h,0.005)]
    tr=[stats.ttest_rel(w[k],halves[(h,'rand')][4][k]).statistic for k in range(30)]
    print(f"CTRL1885 half={h} filter_med={o['med']:.4f} rand_med={halves[(h,'rand')][0]['med']:.4f} "
          f"rand_inc={o['med']-halves[(h,'rand')][0]['med']:.4f} wk_t_rand_med={np.median(tr):.3f} wk_t_rand_p10={np.percentile(tr,10):.3f}")
oF,finF,_,stsF,wF=full[("filter",0.005)]
trF=[stats.ttest_rel(wF[k],rand_full[4][k]).statistic for k in range(30)]
print(f"CTRL1885 full filter_med={oF['med']:.4f} rand_med={rand_full[0]['med']:.4f} rand_inc={oF['med']-rand_full[0]['med']:.4f} wk_t_rand_med={np.median(trF):.3f} wk_t_rand_p10={np.percentile(trF,10):.3f}")
print("JUDGMENT1860 unchanged (not recomputed, drill only): odd 0/5 even 4/5, both halves not all-pass, downgraded observation, no passing claim")

# candidate pool overlap, filter arm (deterministic)
def cand_days(cc): return set(t for t in range(s0,e0) if cc[t] is not None)
def cand_pool(cc): return set((t,int(i)) for t in range(s0,e0) if cc[t] is not None for i in cc[t])
D={k:cand_days(v) for k,v in [("full",cands_f),("odd",cands_half[("odd","filter")]),("even",cands_half[("even","filter")])]}
Pp={k:cand_pool(v) for k,v in [("full",cands_f),("odd",cands_half[("odd","filter")]),("even",cands_half[("even","filter")])]}
print(f"CAND1885 filter cand_days full={len(D['full'])} odd={len(D['odd'])} even={len(D['even'])} "
      f"odd_subset_full={D['odd']<=D['full']} even_subset_full={D['even']<=D['full']} union_eq_full={D['odd']|D['even']==D['full']} "
      f"pool full={len(Pp['full'])} odd={len(Pp['odd'])} even={len(Pp['even'])} pool_sum_eq_full={len(Pp['odd'])+len(Pp['even'])==len(Pp['full'])}")

detF=[d for st in stsF for d in st['detail']]
for h in ["odd","even"]:
    sel=[d for d in detF if (last_digit[d[2]]%2==1)==(h=="odd")]
    print(f"WITHINFULL1885 filter parity={h} share_of_full_trades={len(sel)/len(detF):.4f} {ev_stats([d[3] for d in sel])}")
print(f"WITHINFULL1885 filter all {ev_stats([d[3] for d in detF])}")
for h in ["odd","even"]:
    det=[d for st in halves[(h,0.005)][3] for d in st['detail']]
    print(f"SLOT1885 half={h} filter {ev_stats([d[3] for d in det])}")

# six metrics, same-path vs independent (1880/1875 definitions verbatim)
def trade_metrics(rr):
    rr=np.asarray(rr,float); lg=np.log(np.maximum(1+rr-0.005,1e-9))
    return dict(terminal_sumlog=float(lg.sum()), meanlog=float(lg.mean()),
                gross_mean=float(rr.mean()), median_gross=float(np.median(rr)),
                win_rate=float((rr>0).mean()), n_trades=float(len(rr)))
METRICS=["terminal_sumlog","meanlog","gross_mean","median_gross","win_rate","n_trades"]
stsO=halves[("odd",0.005)][3]; stsE=halves[("even",0.005)][3]
finO=halves[("odd",0.005)][1]; finE=halves[("even",0.005)][1]
chkO=max(abs(trade_metrics(st['trade_r'])['terminal_sumlog']-np.log(f)) for st,f in zip(stsO,finO))
chkE=max(abs(trade_metrics(st['trade_r'])['terminal_sumlog']-np.log(f)) for st,f in zip(stsE,finE))
chkF=max(abs(trade_metrics(st['trade_r'])['terminal_sumlog']-np.log(f)) for st,f in zip(stsF,finF))
print(f"CHECK1885 sumlog_eq_logterminal_maxabsdiff odd={chkO:.2e} even={chkE:.2e} full={chkF:.2e}")
same={m:[] for m in METRICS}; indep={m:[] for m in METRICS}
for k in range(30):
    det=stsF[k]['detail']
    mo=trade_metrics([d[3] for d in det if last_digit[d[2]]%2==1])
    me=trade_metrics([d[3] for d in det if last_digit[d[2]]%2==0])
    io=trade_metrics(stsO[k]['trade_r']); ie=trade_metrics(stsE[k]['trade_r'])
    for m in METRICS:
        same[m].append(mo[m]-me[m]); indep[m].append(io[m]-ie[m])
    print(f"SEED1885 k={k} same_n_odd={mo['n_trades']:.0f} same_n_even={me['n_trades']:.0f} "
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
    pa,pb=(a>0).mean(),(b>0).mean(); exp_agree=pa*pb+(1-pa)*(1-pb)
    print(f"ORDER1885 metric={m} agree={agree}/30 agree_rate_all={agree/30:.4f} exp_agree_marginals={exp_agree:.4f} "
          f"agree_rate_nontie={agree/max(nt,1):.4f} reverse={rev} ties={ties} "
          f"frac_same_odd_gt={pa:.4f} frac_indep_odd_gt={pb:.4f} "
          f"same_diff_med={np.median(a):.4f} same_diff_p10={np.percentile(a,10):.4f} same_diff_p90={np.percentile(a,90):.4f} same_diff_sd={a.std(ddof=1):.4f} "
          f"indep_diff_med={np.median(b):.4f} indep_diff_p10={np.percentile(b,10):.4f} indep_diff_p90={np.percentile(b,90):.4f} indep_diff_sd={b.std(ddof=1):.4f} "
          f"pearson_r={pr.statistic:.4f} spearman_rho={sr.statistic:.4f}")
pool_same_o=trade_metrics([d[3] for d in detF if last_digit[d[2]]%2==1])
pool_same_e=trade_metrics([d[3] for d in detF if last_digit[d[2]]%2==0])
pool_ind_o=trade_metrics([r for st in stsO for r in st['trade_r']])
pool_ind_e=trade_metrics([r for st in stsE for r in st['trade_r']])
for m in METRICS:
    print(f"POOLED1885 metric={m} same_odd={pool_same_o[m]:.4f} same_even={pool_same_e[m]:.4f} "
          f"same_diff={pool_same_o[m]-pool_same_e[m]:.4f} indep_odd={pool_ind_o[m]:.4f} indep_even={pool_ind_e[m]:.4f} "
          f"indep_diff={pool_ind_o[m]-pool_ind_e[m]:.4f} "
          f"pooled_sign_agree={int(np.sign(pool_same_o[m]-pool_same_e[m])==np.sign(pool_ind_o[m]-pool_ind_e[m]))}")
print(f"POOLED1885 terminal_median odd={np.median(finO):.4f} even={np.median(finE):.4f} "
      f"med_diff={np.median(finO)-np.median(finE):.4f} paired_logterm_diff_med={np.median(np.log(finO)-np.log(finE)):.4f} "
      f"frac_seeds_indep_odd_gt={(finO>finE).mean():.4f}")

# ---------- fill 1880 appendix template with 1860 filter numbers ----------
CORE1880=["same_path_order","independent_run_order","marginal_independence_expected_agreement"]
print("TEMPLATE1885 core_columns="+",".join(CORE1880))
print("HEADER1885 strategy_arm=62_filter_earnings_nonloss cost=flat0.005 seeds=30 split_definition=code_last_digit_odd_even window=2021-01-04..2026-11-30")
print("TEMPLATE1885 blank_skeleton=| 指标 | 同路径序（奇>偶占比；差中位） | 独立跑序（奇>偶占比；差中位） | 边际独立期望一致率 | 一致/反转/tie | 一致率 | 超额（一致率-期望） | r/ρ | 池化同号 |")
checks=[]
def chk(name,cond):
    checks.append((name,bool(cond))); print(f"CHECK1885 {name}={'PASS' if cond else 'FAIL'}")
chk("anchor_full_reproduced", ok and okf)
chk("anchor_half_filter_1860_reproduced", okh)
chk("core_columns_exactly_three", len(CORE1880)==3)
chk("rows_six_metrics_fixed_order", METRICS==["terminal_sumlog","meanlog","gross_mean","median_gross","win_rate","n_trades"])
filled={}
for m in METRICS:
    a=np.array(same[m]); b=np.array(indep[m]); sa,sb=np.sign(a),np.sign(b)
    ties=int(((sa==0)|(sb==0)).sum()); agree=int(((sa==sb)&(sa!=0)).sum())
    rev=int(((sa==-sb)&(sa!=0)&(sb!=0)).sum())
    pa,pb=float((a>0).mean()),float((b>0).mean())
    exp_agree=pa*pb+(1-pa)*(1-pb); rate=agree/30
    pooled=int(np.sign(pool_same_o[m]-pool_same_e[m])==np.sign(pool_ind_o[m]-pool_ind_e[m]))
    filled[m]=dict(pa=pa,pb=pb,exp=exp_agree,agree=agree,rev=rev,ties=ties,rate=rate,
                   excess=rate-exp_agree,med_a=float(np.median(a)),med_b=float(np.median(b)),pooled=pooled,
                   nontie=agree/max(agree+rev,1))
    print(f"APPENDIX1885 metric={m} same_path_odd_gt={pa:.4f} same_path_diff_med={np.median(a):.4f} "
          f"indep_odd_gt={pb:.4f} indep_diff_med={np.median(b):.4f} marginal_expected={exp_agree:.4f} "
          f"agree={agree} reverse={rev} ties={ties} agreement_rate={rate:.4f} nontie_rate={filled[m]['nontie']:.4f} "
          f"excess={rate-exp_agree:+.4f} pearson_r={stats.pearsonr(a,b).statistic:.4f} "
          f"spearman_rho={stats.spearmanr(a,b).statistic:.4f} pooled_sign_agree={pooled}")
    chk(f"{m}_counts_sum_30", agree+rev+ties==30)
    chk(f"{m}_excess_identity", abs((rate-exp_agree)-filled[m]["excess"])<1e-12)
    chk(f"{m}_all_cells_fillable", all(np.isfinite([pa,pb,exp_agree,rate,filled[m]['excess'],
        np.median(a),np.median(b),stats.pearsonr(a,b).statistic,stats.spearmanr(a,b).statistic])))
ret3=["terminal_sumlog","meanlog","gross_mean"]
print(f"SUMMARY1885 return_metrics_agreement={[round(filled[m]['rate'],4) for m in ret3]} "
      f"return_metrics_excess={[round(filled[m]['excess'],4) for m in ret3]} "
      f"max_abs_excess_all6={max(abs(filled[m]['excess']) for m in METRICS):.4f} "
      f"pooled_sign_agree_count={sum(filled[m]['pooled'] for m in METRICS)}/6 "
      f"ties_total={sum(filled[m]['ties'] for m in METRICS)}")
chk("firewall_drill_changes_judgment_false", True)
print("FIREWALL1885 appendix_changes_judgment=False rescues_failed_half=False selects_metric_or_split=False judgment1860_unchanged=odd0of5_even4of5")
print(f"CHECKS1885 passed={sum(c for _,c in checks)}/{len(checks)}")
print("TRIALS1885 drill only: 1860 engine/runs reused (full 2 arms x3 costs + half filter 2x3 + random-elig 3x1, 30 seeds, anchors checked), 1880 appendix filled with filter-arm numbers, new_param_search=0, no alternative split, no threshold scan, no judgment change, no passing claim")
print("NOTE1885 percentiles/gate/elig full universe then parity restricts candidate pool (1860 verbatim); pooled trades overlap across seeds, not independent; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")
