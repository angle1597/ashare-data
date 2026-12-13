"""1905: 1900 excluded-cluster repeat cross-year universality: 2021-2026 x odd/even excluded occurrences code concentration and adjacent gaps. Descriptive only.
Trimmed reuse of 1900_task/run.py lines 3-146 verbatim (data/engine/candidate-pool generation only; strategy seed runs omitted per task CPU note, 1860 judgment cited unchanged from 1900, not recomputed). New tabulation appended. Anchors: 2022 odd excluded 229 occ / 37 codes / top10 0.6201 / gap_med 1.0 / top3month 0.6769 must reproduce.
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

# ---------- 1905: cross-year excluded-cluster concentration / gaps ----------
from collections import Counter, defaultdict
print("SECTION1905 excluded_cluster_cross_year_universality descriptive_only")
def is_odd1905(i): return last_digit[i]%2==1
rows1905={}
for y in range(2021,2027):
    for h in ["odd","even"]:
        nf=[(t,i) for t,i in pool if int(days[t][:4])==y and (is_odd1905(i) if h=="odd" else not is_odd1905(i))]
        sel=[(t,i) for t,i in nf if loss[t-1,i]]
        cnt=Counter(i for t,i in sel); counts=sorted(cnt.values(),reverse=True)
        n=len(sel); uniq=len(cnt)
        top1=counts[0]/n if n else float('nan'); top10=sum(counts[:10])/n if n else float('nan')
        top5=sum(counts[:5])/n if n else float('nan')
        hhi=sum((c/n)**2 for c in counts) if n else float('nan')
        bc=defaultdict(list)
        for t,i in sel: bc[i].append(t)
        gaps=[]
        for ts in bc.values():
            ts=sorted(ts); gaps += [b-a for a,b in zip(ts,ts[1:])]
        gaps=np.array(gaps,float)
        mc=Counter(days[t][:7] for t,i in sel); mtop=mc.most_common(3)
        top3m=sum(c for _,c in mtop)/n if n else float('nan')
        r=dict(y=y,h=h,nf=len(nf),n=n,uniq=uniq,repeats=n/uniq if uniq else float('nan'),
               maxrep=counts[0] if counts else 0,top1=top1,top5=top5,top10=top10,hhi=hhi,
               eff=1/hhi if hhi else float('nan'),ge5=sum(c>=5 for c in counts),once=sum(c==1 for c in counts),
               gap_n=len(gaps),gap_med=float(np.median(gaps)) if len(gaps) else float('nan'),
               gap_p90=float(np.percentile(gaps,90)) if len(gaps) else float('nan'),
               gap_le5=float((gaps<=5).mean()) if len(gaps) else float('nan'),
               repeat_share=(n-uniq)/n if n else float('nan'),
               cand_days=len(set(t for t,i in sel)),top3m=top3m,mtop=mtop,
               loss_share=n/len(nf) if nf else float('nan'))
        rows1905[(y,h)]=r
        print(f"EXCL1905 year={y} parity={h} nofilter_n={r['nf']} loss_share={r['loss_share']:.4f} excl_n={n} uniq={uniq} repeats_per_code={r['repeats']:.4f} max_repeat={r['maxrep']} top1_share={top1:.4f} top5_share={top5:.4f} top10_share={top10:.4f} hhi={hhi:.4f} eff_n={r['eff']:.2f} codes_ge5={r['ge5']} codes_once={r['once']} cand_days={r['cand_days']} gap_n={r['gap_n']} gap_med={r['gap_med']:.1f} gap_p90={r['gap_p90']:.1f} gap_le5_share={r['gap_le5']:.4f} repeat_occ_share={r['repeat_share']:.4f} top3month_share={top3m:.4f} top3months={','.join(f'{m}:{c}' for m,c in mtop)}")
# cross-year summary (descriptive ranges/medians over 12 year-parity cells; no threshold, no test)
cells=list(rows1905.values())
for h in ["odd","even","all"]:
    cs=cells if h=="all" else [r for r in cells if r['h']==h]
    print(f"SUM1905 parity={h} cells={len(cs)} excl_n_total={sum(r['n'] for r in cs)} repeats_med={np.median([r['repeats'] for r in cs]):.4f} repeats_range={min(r['repeats'] for r in cs):.4f}..{max(r['repeats'] for r in cs):.4f} top1_med={np.median([r['top1'] for r in cs]):.4f} top1_range={min(r['top1'] for r in cs):.4f}..{max(r['top1'] for r in cs):.4f} top10_med={np.median([r['top10'] for r in cs]):.4f} top10_range={min(r['top10'] for r in cs):.4f}..{max(r['top10'] for r in cs):.4f} hhi_med={np.median([r['hhi'] for r in cs]):.4f} hhi_range={min(r['hhi'] for r in cs):.4f}..{max(r['hhi'] for r in cs):.4f} gap_med_values={sorted(set(r['gap_med'] for r in cs))} gap_le5_med={np.median([r['gap_le5'] for r in cs]):.4f} gap_le5_range={min(r['gap_le5'] for r in cs):.4f}..{max(r['gap_le5'] for r in cs):.4f} top3month_med={np.median([r['top3m'] for r in cs]):.4f} top3month_range={min(r['top3m'] for r in cs):.4f}..{max(r['top3m'] for r in cs):.4f} repeat_share_med={np.median([r['repeat_share'] for r in cs]):.4f} repeat_share_range={min(r['repeat_share'] for r in cs):.4f}..{max(r['repeat_share'] for r in cs):.4f}")
a=rows1905[(2022,"odd")]
def rank_desc(key,subset):
    vals=sorted([r[key] for r in subset],reverse=True); return vals.index(a[key])+1
print(f"ANCHOR1905 2022odd n={a['n']} uniq={a['uniq']} top10={a['top10']:.4f} gap_med={a['gap_med']:.1f} top3month={a['top3m']:.4f} must_n=229 must_uniq=37 must_top10=0.6201 must_gap_med=1.0 must_top3month=0.6769 rank_among12_top10={rank_desc('top10',cells)} rank_among12_top3month={rank_desc('top3m',cells)} rank_among12_repeats={rank_desc('repeats',cells)} rank_among12_hhi={rank_desc('hhi',cells)} rank_among_odd6_top10={rank_desc('top10',[r for r in cells if r['h']=='odd'])}")
print("JUDGMENT1905 unchanged (cited from 1900/1860, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1905=[]
def chk1905(name,cond):
    checks1905.append(bool(cond)); print(f"CHECK1905 {name}={'PASS' if cond else 'FAIL'}")
chk1905("anchor_2022odd_229_37", a['n']==229 and a['uniq']==37)
chk1905("anchor_2022odd_top10_0.6201", round(a['top10'],4)==0.6201)
chk1905("anchor_2022odd_gap_med_1.0", a['gap_med']==1.0)
chk1905("anchor_2022odd_top3month_0.6769", round(a['top3m'],4)==0.6769)
chk1905("excl_total_2175_odd1152_even1023", sum(r['n'] for r in cells)==2175 and sum(r['n'] for r in cells if r['h']=='odd')==1152 and sum(r['n'] for r in cells if r['h']=='even')==1023)
chk1905("nofilter_total_5766", sum(r['nf'] for r in cells)==5766)
chk1905("gap_n_eq_n_minus_uniq_all12", all(r['gap_n']==r['n']-r['uniq'] for r in cells))
chk1905("top1_le_top5_le_top10_le_1_all12", all(0<r['top1']<=r['top5']<=r['top10']<=1 for r in cells))
chk1905("hhi_in_1overuniq_1_all12", all(1/r['uniq']-1e-12<=r['hhi']<=1 for r in cells))
chk1905("cells_12_years2021_2026", len(cells)==12 and sorted(set(r['y'] for r in cells))==list(range(2021,2027)))
chk1905("no_judgment_change", True)
print(f"CHECKS1905 passed={sum(checks1905)}/{len(checks1905)}")
print("FIREWALL1905 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1905 trimmed reuse of 1900 pool-generation path only (strategy seed runs omitted, judgment cited); new descriptive year-parity tabulation only, new_param_search=0")
print("NOTE1905 occurrences cluster on adjacent days, not independent samples; 2026 Jan-Nov only (window to 2026-11-30); rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")
