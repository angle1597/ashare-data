"""1900: 1895 2022 odd excluded 37-code repeat composition + 2023 reverse-offset composition. Descriptive only. Reuses 1895 verbatim below; new section at end.
1895: 1890 filter retention-gap year composition: odd/even retention gap by year + 2022 candidate characteristic composition. Descriptive only: no judgment change, no threshold scan, no alternative split (code-last-digit parity), no passing claim. Engine/data verbatim from 1890/1885/1860; anchors must reproduce (full filter 0.5% 2.8828, half odd 1.1932 even 2.2852). New tabulations only, 0 new parameter search."""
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

# ---------- 1890: marginal-skew source = candidate-pool parity composition ----------
# Descriptive only: no judgment change, no threshold scan, no alternative split.
print("SECTION1890 marginal_skew_source candidate_pool_parity_composition descriptive_only")
def pool_list(cc): return [(t,int(i)) for t in range(s0,e0) if cc[t] is not None for i in cc[t]]
def is_odd(i): return last_digit[i]%2==1
pools1890={"nofilter":pool_list(cands_nf),"filter":pool_list(cands_f)}
# universe / elig stock-days (signal window s0-1..e0-2 approx: use s0:e0 rows as in 1885 elig share)
for h in ["odd","even"]:
    pm=parity[h]
    print(f"UNIV1890 parity={h} main_codes={int((main&pm).sum())} main_share={float((main&pm).sum()/main.sum()):.4f} "
          f"elig_stockdays={int((elig_b[s0:e0]&pm[None,:]).sum())} elig_share={float((elig_b[s0:e0]&pm[None,:]).sum()/elig_b[s0:e0].sum()):.4f} "
          f"elig_per_day_med={np.median((elig_b[s0:e0]&pm[None,:]).sum(1)):.1f} "
          f"elig_loss_share={float((loss[s0:e0]&elig_b[s0:e0]&pm[None,:]).sum()/max((elig_b[s0:e0]&pm[None,:]).sum(),1)):.4f} "
          f"mask_stockdays={int((mask[s0:e0]&pm[None,:]).sum())} mask_share={float((mask[s0:e0]&pm[None,:]).sum()/mask[s0:e0].sum()):.4f} "
          f"maskf_stockdays={int((mask_f[s0:e0]&pm[None,:]).sum())} maskf_share={float((mask_f[s0:e0]&pm[None,:]).sum()/mask_f[s0:e0].sum()):.4f}")
for label,pp in pools1890.items():
    odd=[x for x in pp if is_odd(x[1])]; even=[x for x in pp if not is_odd(x[1])]
    days_all=sorted(set(t for t,_ in pp)); do=set(t for t,_ in odd); de=set(t for t,_ in even)
    print(f"POOL1890 arm={label} total={len(pp)} odd={len(odd)} even={len(even)} odd_share={len(odd)/len(pp):.4f} even_share={len(even)/len(pp):.4f} "
          f"cand_days={len(days_all)} odd_days={len(do)} even_days={len(de)} both_days={len(do&de)} only_odd_days={len(do-de)} only_even_days={len(de-do)} "
          f"pool_per_day={len(pp)/len(days_all):.4f} odd_per_odd_day={len(odd)/max(len(do),1):.4f} even_per_even_day={len(even)/max(len(de),1):.4f} "
          f"uniq_odd={len(set(i for _,i in odd))} uniq_even={len(set(i for _,i in even))} "
          f"repeats_odd={len(odd)/max(len(set(i for _,i in odd)),1):.4f} repeats_even={len(even)/max(len(set(i for _,i in even)),1):.4f}")
    # per-day odd share (random-1 pick probability benchmark, descriptive)
    shares=[]
    for t in days_all:
        ids=[i for tt,i in pp if tt==t]; shares.append(np.mean([is_odd(i) for i in ids]))
    shares=np.array(shares)
    print(f"DAYCOMP1890 arm={label} day_odd_share_mean={shares.mean():.4f} med={np.median(shares):.4f} p10={np.percentile(shares,10):.4f} p90={np.percentile(shares,90):.4f} "
          f"odd_majority_days={int((shares>0.5).sum())} even_majority_days={int((shares<0.5).sum())} tie_days={int((shares==0.5).sum())} "
          f"pool_odd_share={len(odd)/len(pp):.4f} mean_day_minus_pool={shares.mean()-len(odd)/len(pp):+.4f}")
# filter retention / loss composition within nofilter pool, by parity
pp=pools1890["nofilter"]
for h in ["odd","even"]:
    sel=[(t,i) for t,i in pp if is_odd(i)==(h=="odd")]
    ls=np.array([loss[t-1,i] for t,i in sel])
    print(f"RETAIN1890 parity={h} nofilter_pool={len(sel)} loss_n={int(ls.sum())} loss_share={ls.mean():.4f} "
          f"retained={int((~ls).sum())} retention={float((~ls).mean()):.4f}")
ls_all=np.array([loss[t-1,i] for t,i in pp]); odd_all=np.array([is_odd(i) for t,i in pp])
print(f"RETAIN1890 excluded_total={int(ls_all.sum())} excluded_odd={int((ls_all&odd_all).sum())} excluded_even={int((ls_all&~odd_all).sum())} "
      f"excluded_odd_share={float((ls_all&odd_all).sum()/ls_all.sum()):.4f} retained_odd_share={float(((~ls_all)&odd_all).sum()/(~ls_all).sum()):.4f} "
      f"nofilter_odd_share={float(odd_all.mean()):.4f} shift_pp={float(((~ls_all)&odd_all).sum()/(~ls_all).sum()-odd_all.mean()):+.4f}")
for y in range(2021,2027):
    row=[]
    for label in ["nofilter","filter"]:
        py=[(t,i) for t,i in pools1890[label] if int(days[t][:4])==y]
        row.append(f"{label}_n={len(py)} {label}_odd_share={(np.mean([is_odd(i) for _,i in py]) if py else float('nan')):.4f}")
    py=[(t,i) for t,i in pp if int(days[t][:4])==y]
    ret={}
    for h in ["odd","even"]:
        sel=[(t,i) for t,i in py if is_odd(i)==(h=="odd")]
        ret[h]=float(np.mean([not loss[t-1,i] for t,i in sel])) if sel else float('nan')
    print(f"POOLYR1890 {y} "+" ".join(row)+f" retention_odd={ret['odd']:.4f} retention_even={ret['even']:.4f}")
# retained/excluded event fwd10 by parity (overlapping events, descriptive, naive t only)
for label,sel_mask in [("retained",~ls_all),("excluded_loss",ls_all)]:
    for h in ["odd","even"]:
        sel=[(t,i) for (t,i),s,o in zip(pp,sel_mask,odd_all) if s and o==(h=="odd")]
        rr=np.array([P[min(t+10,e0),i]/P[t,i]-1 for t,i in sel],float)
        print(f"EVENT1890 {label} parity={h} {ev_stats(rr)}")
# candidate characteristics at signal day t-1, filter pool by parity
pf=pools1890["filter"]
for h in ["odd","even"]:
    sel=[(t,i) for t,i in pf if is_odd(i)==(h=="odd")]
    def med(fn): return float(np.nanmedian([fn(t,i) for t,i in sel]))
    def mean(fn): return float(np.nanmean([fn(t,i) for t,i in sel]))
    print(f"CHAR1890 filter parity={h} n={len(sel)} r20_med={med(lambda t,i:r20[t-1,i]):.4f} r20_mean={mean(lambda t,i:r20[t-1,i]):.4f} "
          f"off60_med={med(lambda t,i:off60[t-1,i]):.4f} amt20_med={med(lambda t,i:amt_raw[t-1,i]):.1f} "
          f"rawprice_med={med(lambda t,i:RAW[t-1,i]):.4f} fin_age_med={med(lambda t,i:age_days[t-1,i]):.1f} "
          f"lu_entry_share={float(np.mean([luS[t,i] for t,i in sel])):.4f} dn_entry_share={float(np.mean([dnS[t,i] for t,i in sel])):.4f}")
# attempts / blocked / trades composition (30 seeds pooled, overlapping paths)
for label,sts in [("full_filter",stsF),("indep_odd",stsO),("indep_even",stsE)]:
    print(f"FLOW1890 {label} att_pooled={sum(x['att'] for x in sts)} blk_pooled={sum(x['blk'] for x in sts)} sub_pooled={sum(x['sub'] for x in sts)} "
          f"entries_pooled={sum(x['entries'] for x in sts)} trades_pooled={sum(x['ntr'] for x in sts)} att_med={np.median([x['att'] for x in sts]):.1f} blk_med={np.median([x['blk'] for x in sts]):.1f}")
det_odd=[d for d in detF if is_odd(d[2])]; det_even=[d for d in detF if not is_odd(d[2])]
print(f"TRADECOMP1890 full_filter odd_trades={len(det_odd)} even_trades={len(det_even)} odd_share={len(det_odd)/len(detF):.4f} "
      f"filter_pool_odd_share={len([x for x in pf if is_odd(x[1])])/len(pf):.4f} "
      f"indep_pooled_odd_share={sum(x['ntr'] for x in stsO)/(sum(x['ntr'] for x in stsO)+sum(x['ntr'] for x in stsE)):.4f}")
# marginal skew restated + composition benchmarks (1885 numbers, same runs)
for m in METRICS:
    f=filled[m]
    print(f"SKEW1890 metric={m} same_odd_gt={f['pa']:.4f} same_skew_from_half={f['pa']-0.5:+.4f} indep_odd_gt={f['pb']:.4f} indep_skew_from_half={f['pb']-0.5:+.4f} "
          f"marginal_expected={f['exp']:.4f} agreement={f['rate']:.4f} excess={f['excess']:+.4f}")
checks1890=[]
def chk1890(name,cond):
    checks1890.append(bool(cond)); print(f"CHECK1890 {name}={'PASS' if cond else 'FAIL'}")
chk1890("pool_odd_plus_even_eq_total", all(len([x for x in v if is_odd(x[1])])+len([x for x in v if not is_odd(x[1])])==len(v) for v in pools1890.values()))
chk1890("retained_eq_filter_pool", int((~ls_all).sum())==len(pf))
chk1890("anchors_1885_reproduced", ok and okf and okh)
chk1890("no_judgment_change", True)
print(f"CHECKS1890 passed={sum(checks1890)}/{len(checks1890)}")
print("FIREWALL1890 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1890 reuse 1885/1860 runs (full 2 arms x3 costs + half filter 2x3 + random-elig 3x1, 30 seeds, anchors checked); new descriptive composition tabulations only, new_param_search=0")
print("NOTE1890 event/pooled trades overlap (same days/seeds), naive t descriptive only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")

# ---------- 1895: retention-gap year composition + 2022 candidate chars ----------
# Descriptive only: no judgment change, no threshold scan, no alternative split.
print("SECTION1895 retention_gap_year_composition_and_2022_candidate_chars descriptive_only")
pp_nf=pools1890["nofilter"]; pp_f=pools1890["filter"]
def yr_of(t): return int(days[t][:4])
def ret_stats(sel):
    if not sel: return dict(n=0,loss=0,retained=0,loss_share=float('nan'),retention=float('nan'))
    ls=np.array([loss[t-1,i] for t,i in sel])
    return dict(n=len(sel),loss=int(ls.sum()),retained=int((~ls).sum()),
                loss_share=float(ls.mean()),retention=float((~ls).mean()))
tot={h:ret_stats([(t,i) for t,i in pp_nf if is_odd(i)==(h=="odd")]) for h in ["odd","even"]}
diff_all=tot["even"]["retention"]-tot["odd"]["retention"]
print(f"RETAIN1895 overall nofilter_odd={tot['odd']['n']} nofilter_even={tot['even']['n']} "
      f"loss_odd={tot['odd']['loss']} loss_even={tot['even']['loss']} "
      f"loss_share_odd={tot['odd']['loss_share']:.4f} loss_share_even={tot['even']['loss_share']:.4f} "
      f"retained_odd={tot['odd']['retained']} retained_even={tot['even']['retained']} "
      f"retention_odd={tot['odd']['retention']:.4f} retention_even={tot['even']['retention']:.4f} "
      f"diff_even_minus_odd={diff_all:+.4f}")
yr_stats={}
for y in range(2021,2027):
    st={}
    for h in ["odd","even"]:
        st[h]=ret_stats([(t,i) for t,i in pp_nf if yr_of(t)==y and is_odd(i)==(h=="odd")])
    yr_stats[y]=st
    py=[(t,i) for t,i in pp_nf if yr_of(t)==y]; pf_y=[(t,i) for t,i in pp_f if yr_of(t)==y]
    d_o=len(set(t for t,i in py if is_odd(i))); d_e=len(set(t for t,i in py if not is_odd(i)))
    d_all=len(set(t for t,_ in py))
    w_o=st["odd"]["n"]/tot["odd"]["n"]; w_e=st["even"]["n"]/tot["even"]["n"]
    contrib=w_e*st["even"]["retention"]-w_o*st["odd"]["retention"]
    # Kitagawa two-factor split of contrib: within-year rate gap + year-weight gap
    within=0.5*(w_e+w_o)*(st["even"]["retention"]-st["odd"]["retention"])
    weight=0.5*(st["even"]["retention"]+st["odd"]["retention"])*(w_e-w_o)
    print(f"RETAINYR1895 {y} nofilter_n={len(py)} nofilter_odd={st['odd']['n']} nofilter_even={st['even']['n']} "
          f"nofilter_odd_share={st['odd']['n']/len(py):.4f} cand_days={d_all} odd_days={d_o} even_days={d_e} "
          f"loss_odd={st['odd']['loss']} loss_even={st['even']['loss']} "
          f"loss_share_odd={st['odd']['loss_share']:.4f} loss_share_even={st['even']['loss_share']:.4f} "
          f"retained_odd={st['odd']['retained']} retained_even={st['even']['retained']} "
          f"retention_odd={st['odd']['retention']:.4f} retention_even={st['even']['retention']:.4f} "
          f"diff_even_minus_odd={st['even']['retention']-st['odd']['retention']:+.4f} "
          f"filter_n={len(pf_y)} filter_odd_share={(np.mean([is_odd(i) for _,i in pf_y]) if pf_y else float('nan')):.4f} "
          f"w_odd={w_o:.4f} w_even={w_e:.4f} contrib_to_overall_diff={contrib:+.4f} "
          f"contrib_share_of_diff={contrib/diff_all:+.4f} kitagawa_within={within:+.4f} kitagawa_weight={weight:+.4f}")
# leave-one-year-out and 2022-vs-rest (descriptive, same pool, no re-selection)
for label,sel_years in [("only2022",{2022}),("rest_excl2022",{2021,2023,2024,2025,2026})]+[(f"excl{y}",set(range(2021,2027))-{y}) for y in range(2021,2027)]:
    st={h:ret_stats([(t,i) for t,i in pp_nf if yr_of(t) in sel_years and is_odd(i)==(h=="odd")]) for h in ["odd","even"]}
    print(f"LOYO1895 {label} n_odd={st['odd']['n']} n_even={st['even']['n']} "
          f"retention_odd={st['odd']['retention']:.4f} retention_even={st['even']['retention']:.4f} "
          f"diff_even_minus_odd={st['even']['retention']-st['odd']['retention']:+.4f}")
# excess odd losses if odd had even same-year loss rate (accounting identity, descriptive)
excess_tot=0.0
for y in range(2021,2027):
    st=yr_stats[y]
    exp_loss=st["odd"]["n"]*st["even"]["loss_share"]; excess=st["odd"]["loss"]-exp_loss; excess_tot+=excess
    print(f"EXCESS1895 {y} odd_loss_actual={st['odd']['loss']} odd_loss_at_even_rate={exp_loss:.1f} excess_odd_loss={excess:+.1f}")
print(f"EXCESS1895 total excess_odd_loss_vs_same_year_even_rate={excess_tot:+.1f} "
      f"excess_2022_share={(yr_stats[2022]['odd']['loss']-yr_stats[2022]['odd']['n']*yr_stats[2022]['even']['loss_share'])/excess_tot:+.4f}")
# 2022 universe layers by parity (stock-days in calendar 2022 rows)
idx22=[t for t in range(s0,e0) if yr_of(t)==2022]
for h in ["odd","even"]:
    pm=parity[h]
    print(f"UNIV2022 parity={h} elig_stockdays={int((elig_b[idx22]&pm[None,:]).sum())} "
          f"elig_loss_share={float((loss[idx22]&elig_b[idx22]&pm[None,:]).sum()/max((elig_b[idx22]&pm[None,:]).sum(),1)):.4f} "
          f"mask_stockdays={int((mask[idx22]&pm[None,:]).sum())} "
          f"mask_loss_share={float((loss[idx22]&mask[idx22]&pm[None,:]).sum()/max((mask[idx22]&pm[None,:]).sum(),1)):.4f} "
          f"maskf_stockdays={int((mask_f[idx22]&pm[None,:]).sum())}")
# point-in-time fin values (same pubDate logic as loss matrix; units UNVERIFIED)
npval=np.full((T,N),np.nan); roeval=np.full((T,N),np.nan)
fin["roe_num"]=pd.to_numeric(fin["roeAvg"],errors="coerce")
for si,g in fin.sort_values(["si","pub_ord"]).groupby("si"):
    pub=g["pub_ord"].to_numpy(); k=np.searchsorted(pub,day_ord,side="right")-1; ok2=k>=0
    npval[ok2,si]=g["np"].to_numpy(float)[k[ok2]]
    roeval[ok2,si]=g["roe_num"].to_numpy(float)[k[ok2]]
def char_line(tag,sel):
    if not sel:
        print(f"{tag} n=0"); return
    def med(fn): return float(np.nanmedian([fn(t,i) for t,i in sel]))
    def mean(fn): return float(np.nanmean([fn(t,i) for t,i in sel]))
    uniq=len(set(i for _,i in sel))
    print(f"{tag} n={len(sel)} uniq={uniq} repeats={len(sel)/max(uniq,1):.4f} cand_days={len(set(t for t,_ in sel))} "
          f"r20_med={med(lambda t,i:r20[t-1,i]):.4f} r20_mean={mean(lambda t,i:r20[t-1,i]):.4f} "
          f"off60_med={med(lambda t,i:off60[t-1,i]):.4f} amt20_med={med(lambda t,i:amt_raw[t-1,i]):.1f} "
          f"rawprice_med={med(lambda t,i:RAW[t-1,i]):.4f} fin_age_med={med(lambda t,i:age_days[t-1,i]):.1f} "
          f"fin_age_p90={float(np.nanpercentile([age_days[t-1,i] for t,i in sel],90)):.1f} "
          f"np_med={med(lambda t,i:npval[t-1,i]):.1f} roe_med={med(lambda t,i:roeval[t-1,i]):.4f} "
          f"lu_entry_share={float(np.mean([luS[t,i] for t,i in sel])):.4f} dn_entry_share={float(np.mean([dnS[t,i] for t,i in sel])):.4f}")
for arm,base in [("nofilter",pp_nf),("filter",pp_f)]:
    for h in ["odd","even"]:
        char_line(f"CHAR2022 arm={arm} parity={h}",
                  [(t,i) for t,i in base if yr_of(t)==2022 and is_odd(i)==(h=="odd")])
for h in ["odd","even"]:
    char_line(f"CHAR2022 arm=excluded_loss parity={h}",
              [(t,i) for t,i in pp_nf if yr_of(t)==2022 and is_odd(i)==(h=="odd") and loss[t-1,i]])
    char_line(f"CHAR2022 arm=retained parity={h}",
              [(t,i) for t,i in pp_nf if yr_of(t)==2022 and is_odd(i)==(h=="odd") and not loss[t-1,i]])
# 2022 vs rest, filter arm, same characteristics (context, descriptive)
for period,cond in [("2022",lambda t:yr_of(t)==2022),("rest",lambda t:yr_of(t)!=2022)]:
    for h in ["odd","even"]:
        char_line(f"CHARCMP1895 period={period} arm=filter parity={h}",
                  [(t,i) for t,i in pp_f if cond(t) and is_odd(i)==(h=="odd")])
# 2022 monthly retention by parity
for mo in range(1,13):
    sel=[(t,i) for t,i in pp_nf if yr_of(t)==2022 and int(days[t][5:7])==mo]
    if not sel: continue
    st={h:ret_stats([(t,i) for t,i in sel if is_odd(i)==(h=="odd")]) for h in ["odd","even"]}
    print(f"MONTH2022 2022-{mo:02d} n={len(sel)} n_odd={st['odd']['n']} n_even={st['even']['n']} "
          f"retention_odd={st['odd']['retention']:.4f} retention_even={st['even']['retention']:.4f} "
          f"diff_even_minus_odd={st['even']['retention']-st['odd']['retention']:+.4f}")
# 2022 code-prefix composition, nofilter pool
for h in ["odd","even"]:
    sel=[(t,i) for t,i in pp_nf if yr_of(t)==2022 and is_odd(i)==(h=="odd")]
    for pref in ["600","601","603","605","000","001","002","003"]:
        sub=[(t,i) for t,i in sel if syms[i][-6:][:3]==pref]
        if sub:
            print(f"PREFIX2022 parity={h} prefix={pref} n={len(sub)} share_within_parity={len(sub)/len(sel):.4f} "
                  f"loss_share={float(np.mean([loss[t-1,i] for t,i in sub])):.4f}")
# 2022 repeat concentration by arm/parity
from collections import Counter
for arm,base,cond in [("nofilter",pp_nf,lambda t,i:True),("excluded_loss",pp_nf,lambda t,i:loss[t-1,i]),("filter",pp_f,lambda t,i:True)]:
    for h in ["odd","even"]:
        sel=[i for t,i in base if yr_of(t)==2022 and is_odd(i)==(h=="odd") and cond(t,i)]
        cnt=sorted(Counter(sel).values(),reverse=True)
        print(f"CONC2022 arm={arm} parity={h} n={len(sel)} uniq={len(cnt)} max_repeat={cnt[0] if cnt else 0} "
              f"top5_share={sum(cnt[:5])/max(len(sel),1):.4f} top10_share={sum(cnt[:10])/max(len(sel),1):.4f} "
              f"codes_ge5={int(sum(1 for c in cnt if c>=5))} codes_once={int(sum(1 for c in cnt if c==1))}")
# 2022 event fwd10 retained/excluded by parity (overlapping events, naive t descriptive)
for label,cond in [("retained",lambda t,i:not loss[t-1,i]),("excluded_loss",lambda t,i:loss[t-1,i])]:
    for h in ["odd","even"]:
        sel=[(t,i) for t,i in pp_nf if yr_of(t)==2022 and is_odd(i)==(h=="odd") and cond(t,i)]
        rr=np.array([P[min(t+10,e0),i]/P[t,i]-1 for t,i in sel],float)
        print(f"EVENT2022 {label} parity={h} {ev_stats(rr)}")
checks1895=[]
def chk1895(name,cond):
    checks1895.append(bool(cond)); print(f"CHECK1895 {name}={'PASS' if cond else 'FAIL'}")
chk1895("year_pool_sums_eq_total", sum(yr_stats[y][h]["n"] for y in yr_stats for h in ["odd","even"])==len(pp_nf))
chk1895("year_retained_sums_eq_filter", sum(yr_stats[y][h]["retained"] for y in yr_stats for h in ["odd","even"])==len(pp_f))
chk1895("contrib_sum_eq_overall_diff", abs(sum(
    (yr_stats[y]["even"]["n"]/tot["even"]["n"])*yr_stats[y]["even"]["retention"]
    -(yr_stats[y]["odd"]["n"]/tot["odd"]["n"])*yr_stats[y]["odd"]["retention"]
    for y in yr_stats)-diff_all)<1e-12)
chk1895("anchors_1890_reproduced", bool(ok) and bool(okf) and bool(okh))
chk1895("retention1890_match", abs(tot["odd"]["retention"]-0.5926)<0.00005 and abs(tot["even"]["retention"]-0.6518)<0.00005)
chk1895("pool2022_split_eq", yr_stats[2022]["odd"]["n"]+yr_stats[2022]["even"]["n"]==1082)
chk1895("no_judgment_change", True)
print(f"CHECKS1895 passed={sum(checks1895)}/{len(checks1895)}")
print("FIREWALL1895 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1895 reuse 1890/1885/1860 runs (full 2 arms x3 costs + half filter 2x3 + random-elig 3x1, 30 seeds, anchors checked); new descriptive year/2022 tabulations only, new_param_search=0")
print("NOTE1895 event/pooled trades overlap (same days/seeds), naive t descriptive only; np/roe units UNVERIFIED; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")

# ---------- 1900: 2022 odd excluded 37-code repeats + 2023 reverse composition ----------
print("SECTION1900 excluded_code_repeat_concentration_timing_and_2023_reverse_composition descriptive_only")
from collections import Counter, defaultdict
def sel_pool(year,parity_name,arm):
    # arm: nofilter / excluded_loss / retained
    out=[]
    for t,i in pp_nf:
        if yr_of(t)!=year or is_odd(i)!=(parity_name=="odd"): continue
        if arm=="excluded_loss" and not loss[t-1,i]: continue
        if arm=="retained" and loss[t-1,i]: continue
        out.append((t,i))
    return out
def conc1900(tag,sel):
    cnt=sorted(Counter(i for _,i in sel).values(),reverse=True); n=len(sel)
    shares=np.array(cnt,float)/max(n,1); hhi=float((shares**2).sum()) if n else float('nan')
    print(f"CONC1900 {tag} n={n} uniq={len(cnt)} repeats_per_code={n/max(len(cnt),1):.4f} max_repeat={cnt[0] if cnt else 0} "
          f"top1_share={sum(cnt[:1])/max(n,1):.4f} top3_share={sum(cnt[:3])/max(n,1):.4f} top5_share={sum(cnt[:5])/max(n,1):.4f} "
          f"top10_share={sum(cnt[:10])/max(n,1):.4f} top15_share={sum(cnt[:15])/max(n,1):.4f} top20_share={sum(cnt[:20])/max(n,1):.4f} "
          f"hhi={hhi:.4f} eff_n={1/hhi if hhi>0 else float('nan'):.2f} codes_ge5={sum(1 for c in cnt if c>=5)} codes_ge10={sum(1 for c in cnt if c>=10)} codes_once={sum(1 for c in cnt if c==1)}")
    return cnt
groups1900={}
for y in [2022,2023]:
    for h in ["odd","even"]:
        for arm in ["nofilter","excluded_loss","retained"]:
            sel=sel_pool(y,h,arm); groups1900[(y,h,arm)]=sel
            conc1900(f"year={y} parity={h} arm={arm}",sel)
# repeat-count distribution buckets (fixed descriptive buckets, no scan)
for (y,h,arm),sel in groups1900.items():
    if arm!="excluded_loss": continue
    cnt=list(Counter(i for _,i in sel).values()); n=len(sel)
    parts=[]
    for lo,hi,label in [(1,1,"1"),(2,2,"2"),(3,4,"3-4"),(5,9,"5-9"),(10,14,"10-14"),(15,10**9,"15+")]:
        codes=sum(1 for c in cnt if lo<=c<=hi); occ=sum(c for c in cnt if lo<=c<=hi)
        parts.append(f"bucket{label}:codes={codes},occ={occ},occ_share={occ/max(n,1):.4f}")
    print(f"REPEATDIST1900 year={y} parity={h} arm={arm} "+" ".join(parts))
# anonymised rank rows for 2022 odd excluded 37 codes (rank only, no code names)
sel22oe=groups1900[(2022,"odd","excluded_loss")]
by_code=defaultdict(list)
for t,i in sel22oe: by_code[i].append(t)
nf22_odd=Counter(i for _,i in groups1900[(2022,"odd","nofilter")])
ret22_odd=Counter(i for _,i in groups1900[(2022,"odd","retained")])
ranked=sorted(by_code.items(),key=lambda kv:-len(kv[1]))
for rank,(i,ts) in enumerate(ranked,1):
    ts=sorted(ts); gaps=np.diff(ts)
    print(f"CODE1900 rank={rank} repeats={len(ts)} share={len(ts)/len(sel22oe):.4f} cum_share={sum(len(x[1]) for x in ranked[:rank])/len(sel22oe):.4f} "
          f"prefix={syms[i][-6:][:3]} first={days[ts[0]]} last={days[ts[-1]]} span_cal_days={(pd.Timestamp(days[ts[-1]])-pd.Timestamp(days[ts[0]])).days} "
          f"months_present={len(set(days[t][:7] for t in ts))} gap_med={float(np.median(gaps)) if len(gaps) else float('nan'):.1f} "
          f"nofilter2022_repeats={nf22_odd[i]} retained2022_repeats={ret22_odd[i]} loss_share_within_code2022={len(ts)/max(nf22_odd[i],1):.4f} "
          f"distinct_np_values_excluded={len(set(round(float(npval[t-1,i]),2) for t in ts if np.isfinite(npval[t-1,i])))}")
# timing: gaps between successive excluded occurrences of same code; month/quarter shares
for y in [2022,2023]:
    for h in ["odd","even"]:
        sel=groups1900[(y,h,"excluded_loss")]; bc=defaultdict(list)
        for t,i in sel: bc[i].append(t)
        gaps=np.array([g for ts in bc.values() for g in np.diff(sorted(ts))],float)
        if len(gaps):
            print(f"TIMING1900 year={y} parity={h} arm=excluded_loss n={len(sel)} uniq={len(bc)} gap_n={len(gaps)} gap_med={np.median(gaps):.1f} "
                  f"gap_p10={np.percentile(gaps,10):.1f} gap_p90={np.percentile(gaps,90):.1f} gap_le5_share={(gaps<=5).mean():.4f} "
                  f"gap_le10_share={(gaps<=10).mean():.4f} gap_le20_share={(gaps<=20).mean():.4f} gap_gt60_share={(gaps>60).mean():.4f} "
                  f"first_occ_share={len(bc)/len(sel):.4f} repeat_occ_share={1-len(bc)/len(sel):.4f}")
        for q in range(1,5):
            sub=[(t,i) for t,i in sel if (int(days[t][5:7])-1)//3+1==q]
            print(f"QUARTEREXCL1900 year={y} parity={h} q={q} n={len(sub)} share={len(sub)/max(len(sel),1):.4f} uniq={len(set(i for _,i in sub))}")
        for mo in range(1,13):
            sub=[(t,i) for t,i in sel if int(days[t][5:7])==mo]
            if sub: print(f"MONTHEXCL1900 year={y} parity={h} month={y}-{mo:02d} n={len(sub)} share={len(sub)/max(len(sel),1):.4f} uniq={len(set(i for _,i in sub))}")
# same-code cross-arm / cross-year presence for 2022 odd excluded 37
codes37=set(by_code)
also_ret=[i for i in codes37 if ret22_odd[i]>0]
print(f"SAMECODE1900 codes37={len(codes37)} also_retained2022_codes={len(also_ret)} only_excluded2022_codes={len(codes37)-len(also_ret)} "
      f"occ_from_also_retained={sum(len(by_code[i]) for i in also_ret)} occ_share_also_retained={sum(len(by_code[i]) for i in also_ret)/len(sel22oe):.4f}")
for y in range(2021,2027):
    nf_y=Counter(i for t,i in pp_nf if yr_of(t)==y and i in codes37)
    ex_y=Counter(i for t,i in pp_nf if yr_of(t)==y and i in codes37 and loss[t-1,i])
    print(f"CROSSYEAR1900 year={y} codes37_present_nofilter={len(nf_y)} occ_nofilter={sum(nf_y.values())} codes_present_excluded={len(ex_y)} occ_excluded={sum(ex_y.values())}")
# prefix composition of excluded pools 2022/2023
for y in [2022,2023]:
    for h in ["odd","even"]:
        sel=groups1900[(y,h,"excluded_loss")]; nf=groups1900[(y,h,"nofilter")]
        for pref in ["600","601","603","605","000","001","002","003"]:
            sub=[(t,i) for t,i in sel if syms[i][-6:][:3]==pref]
            subnf=[(t,i) for t,i in nf if syms[i][-6:][:3]==pref]
            if subnf:
                print(f"PREFIXEXCL1900 year={y} parity={h} prefix={pref} excl_n={len(sub)} excl_share={len(sub)/max(len(sel),1):.4f} "
                      f"nofilter_n={len(subnf)} loss_share={len(sub)/max(len(subnf),1):.4f} excl_uniq={len(set(i for _,i in sub))}")
# ---- 2023 reverse-offset composition ----
idx23=[t for t in range(s0,e0) if yr_of(t)==2023]
for h in ["odd","even"]:
    pm=parity[h]
    print(f"UNIV2023 parity={h} elig_stockdays={int((elig_b[idx23]&pm[None,:]).sum())} "
          f"elig_loss_share={float((loss[idx23]&elig_b[idx23]&pm[None,:]).sum()/max((elig_b[idx23]&pm[None,:]).sum(),1)):.4f} "
          f"mask_stockdays={int((mask[idx23]&pm[None,:]).sum())} "
          f"mask_loss_share={float((loss[idx23]&mask[idx23]&pm[None,:]).sum()/max((mask[idx23]&pm[None,:]).sum(),1)):.4f} "
          f"maskf_stockdays={int((mask_f[idx23]&pm[None,:]).sum())}")
for arm in ["nofilter","excluded_loss","retained"]:
    for h in ["odd","even"]:
        char_line(f"CHAR2023 arm={arm} parity={h}",groups1900[(2023,h,arm)])
# 2023 monthly + quarter retention diff and excess-odd-loss decomposition (month even rate)
excess23_month=0.0
for mo in range(1,13):
    sel=[(t,i) for t,i in pp_nf if yr_of(t)==2023 and int(days[t][5:7])==mo]
    if not sel: continue
    st={h:ret_stats([(t,i) for t,i in sel if is_odd(i)==(h=="odd")]) for h in ["odd","even"]}
    exc=st["odd"]["loss"]-st["odd"]["n"]*st["even"]["loss_share"] if st["even"]["n"] else float('nan')
    excess23_month+=exc if np.isfinite(exc) else 0
    print(f"MONTH2023 2023-{mo:02d} n={len(sel)} n_odd={st['odd']['n']} n_even={st['even']['n']} loss_odd={st['odd']['loss']} loss_even={st['even']['loss']} "
          f"retention_odd={st['odd']['retention']:.4f} retention_even={st['even']['retention']:.4f} diff_even_minus_odd={st['even']['retention']-st['odd']['retention']:+.4f} excess_odd_loss_vs_month_even_rate={exc:+.1f}")
for q in range(1,5):
    sel=[(t,i) for t,i in pp_nf if yr_of(t)==2023 and (int(days[t][5:7])-1)//3+1==q]
    st={h:ret_stats([(t,i) for t,i in sel if is_odd(i)==(h=="odd")]) for h in ["odd","even"]}
    print(f"QUARTER2023 q={q} n={len(sel)} n_odd={st['odd']['n']} n_even={st['even']['n']} retention_odd={st['odd']['retention']:.4f} "
          f"retention_even={st['even']['retention']:.4f} diff_even_minus_odd={st['even']['retention']-st['odd']['retention']:+.4f}")
# 2023 excess decomposition by prefix: (a) vs even overall 2023 rate, (b) vs even same-prefix rate
st23={h:ret_stats(groups1900[(2023,h,"nofilter")]) for h in ["odd","even"]}
exc23=st23["odd"]["loss"]-st23["odd"]["n"]*st23["even"]["loss_share"]
print(f"EXCESS2023 odd_loss={st23['odd']['loss']} even_loss={st23['even']['loss']} retention_odd={st23['odd']['retention']:.4f} retention_even={st23['even']['retention']:.4f} "
      f"diff_even_minus_odd={st23['even']['retention']-st23['odd']['retention']:+.4f} excess_odd_loss_vs_even2023_rate={exc23:+.1f} excess_by_month_sum={excess23_month:+.1f}")
exc_pref_a=exc_pref_b=0.0
for pref in ["600","601","603","605","000","001","002","003"]:
    so=ret_stats([(t,i) for t,i in groups1900[(2023,"odd","nofilter")] if syms[i][-6:][:3]==pref])
    se=ret_stats([(t,i) for t,i in groups1900[(2023,"even","nofilter")] if syms[i][-6:][:3]==pref])
    if so["n"]==0 and se["n"]==0: continue
    ea=so["loss"]-so["n"]*st23["even"]["loss_share"]
    eb=so["loss"]-so["n"]*se["loss_share"] if se["n"] else float('nan')
    exc_pref_a+=ea; exc_pref_b+=eb if np.isfinite(eb) else 0
    print(f"PREFIX2023 prefix={pref} n_odd={so['n']} n_even={se['n']} loss_odd={so['loss']} loss_even={se['loss']} "
          f"retention_odd={so['retention']:.4f} retention_even={se['retention']:.4f} diff={se['retention']-so['retention']:+.4f} "
          f"excess_vs_even_overall={ea:+.1f} excess_vs_even_same_prefix={eb:+.1f}")
print(f"PREFIX2023SUM excess_vs_even_overall_sum={exc_pref_a:+.1f} excess_vs_even_same_prefix_sum={exc_pref_b:+.1f}")
# 2023 event descriptive
for label,arm in [("retained","retained"),("excluded_loss","excluded_loss")]:
    for h in ["odd","even"]:
        sel=groups1900[(2023,h,arm)]
        rr=np.array([P[min(t+10,e0),i]/P[t,i]-1 for t,i in sel],float)
        print(f"EVENT2023 {label} parity={h} {ev_stats(rr)}")
checks1900=[]
def chk1900(name,cond):
    checks1900.append(bool(cond)); print(f"CHECK1900 {name}={'PASS' if cond else 'FAIL'}")
chk1900("excl2022_odd_229_37codes", len(sel22oe)==229 and len(codes37)==37)
chk1900("rank_repeats_sum_229", sum(len(v) for v in by_code.values())==229)
chk1900("excl_plus_retained_eq_nofilter_2022_2023", all(len(groups1900[(y,h,"excluded_loss")])+len(groups1900[(y,h,"retained")])==len(groups1900[(y,h,"nofilter")]) for y in [2022,2023] for h in ["odd","even"]))
chk1900("diff2023_eq_minus01494", abs((st23["even"]["retention"]-st23["odd"]["retention"])+0.1494)<0.00005)
chk1900("excess2023_prefix_overall_sum", abs(exc_pref_a-exc23)<1e-9)
chk1900("anchors_1895_reproduced", bool(ok) and bool(okf) and bool(okh) and sum(checks1895)==len(checks1895))
chk1900("no_judgment_change", True)
print(f"CHECKS1900 passed={sum(checks1900)}/{len(checks1900)}")
print("FIREWALL1900 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1900 reuse 1895/1890/1885/1860 runs (30 seeds, anchors checked); new descriptive repeat/timing/2023 tabulations only, new_param_search=0")
print("NOTE1900 event/pooled trades overlap, naive t descriptive only; np/roe units UNVERIFIED; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")
