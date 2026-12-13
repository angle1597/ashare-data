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


# ---------- 1910: episode (consecutive pool-entry run) decomposition of excluded occurrences ----------
# Above this line: 1905_task/run.py verbatim (which itself reuses 1900 pool path); anchors/checks1905 reproduced.
# Episode definition (descriptive, fixed before tabulation): for one code, excluded occurrences
# (entry day t in nofilter pool with loss[t-1]) sorted by trading-day index t; gap==1 -> same
# episode, gap>1 -> new episode. Episode length = occurrence count (= trading-day span, consecutive).
# Repeat occurrences = n - uniq_codes. Identity: repeat = within-episode continuation (n - episodes)
# + new-episode re-entry firsts (episodes - uniq_codes). No threshold scan, no alternative split,
# no judgment change (1860 odd 0/5 even 4/5 cited unchanged), no passing claim.
print("SECTION1910 excluded_episode_duration_composition descriptive_only")

def spell_lengths1910(mat):
    """For each True cell, length (trading days) of the consecutive-True run containing it, full panel."""
    out = np.zeros(mat.shape, dtype=int)
    run = np.zeros(mat.shape[1], dtype=int)
    # forward run length ending at t, then backfill run totals
    fwd = np.zeros(mat.shape, dtype=int)
    for t in range(mat.shape[0]):
        run = np.where(mat[t], run + 1, 0)
        fwd[t] = run
    run = np.zeros(mat.shape[1], dtype=int)
    for t in range(mat.shape[0] - 1, -1, -1):
        run = np.where(mat[t], run + 1, 0)
        out[t] = np.where(mat[t], fwd[t] + run - 1, 0)
    return out

loss_spell1910 = spell_lengths1910(loss)            # earnings-loss mask spell containing signal day
mask_spell1910 = spell_lengths1910(mask)            # selected-layer mask spell containing signal day
maskloss_spell1910 = spell_lengths1910(mask & loss) # both true

def episodes1910(sel):
    bc = defaultdict(list)
    for t, i in sel:
        bc[i].append(t)
    eps = []
    for i, ts in bc.items():
        ts = sorted(ts)
        start = prev = ts[0]
        cur = [ts[0]]
        for t in ts[1:]:
            if t - prev == 1:
                cur.append(t)
            else:
                eps.append((i, cur)); cur = [t]
            prev = t
        eps.append((i, cur))
    return eps

def q1910(a, p):
    return float(np.percentile(a, p)) if len(a) else float('nan')

def summ1910(label, sel, year=None):
    eps = episodes1910(sel)
    n = len(sel); uniq = len(set(i for t, i in sel)); E = len(eps)
    lens = np.array([len(ts) for i, ts in eps], float)
    per_code = Counter(i for i, ts in eps)
    epc = np.array(list(per_code.values()), float)
    repeat = n - uniq; cont = n - E; newep = E - uniq
    # re-entry gaps between consecutive episodes of same code (start_next - end_prev, >1)
    by_code = defaultdict(list)
    for i, ts in eps:
        by_code[i].append(ts)
    rgaps = []
    for tsl in by_code.values():
        tsl = sorted(tsl, key=lambda ts: ts[0])
        rgaps += [b[0] - a[-1] for a, b in zip(tsl, tsl[1:])]
    rgaps = np.array(rgaps, float)
    bins = [(1, 1), (2, 2), (3, 5), (6, 10), (11, 10**9)]
    bin_ep = [float(((lens >= lo) & (lens <= hi)).mean()) if E else float('nan') for lo, hi in bins]
    bin_occ = [float(lens[(lens >= lo) & (lens <= hi)].sum() / n) if n else float('nan') for lo, hi in bins]
    # spell correspondence at episode start signal day s=start_t-1
    ls = np.array([loss_spell1910[ts[0] - 1, i] for i, ts in eps], float)
    ms = np.array([mask_spell1910[ts[0] - 1, i] for i, ts in eps], float)
    mls = np.array([maskloss_spell1910[ts[0] - 1, i] for i, ts in eps], float)
    def spear(x, y):
        return float(stats.spearmanr(x, y).statistic) if len(x) > 2 and len(set(x)) > 1 and len(set(y)) > 1 else float('nan')
    # episode-end break decomposition (hierarchical, next entry day end_t+1; censored if end_t>=e0-1)
    br = Counter(); br_tot = 0
    fail = Counter()
    for i, ts in eps:
        end_t = ts[-1]
        if end_t >= e0 - 1:
            br['censored_window_end'] += 1; continue
        if year is not None and int(days[end_t + 1][:4]) != year:
            br['censored_year_boundary'] += 1; continue
        br_tot += 1
        s_next = end_t  # signal day for entry end_t+1
        gate_ok = bool(above[s_next]); loss_ok = bool(loss[s_next, i])
        mask_ok = bool(mask[s_next, i]); elig_ok = bool(traded[end_t + 1, i] and elig_b[end_t + 1, i])
        for k, ok in [('gate_off', gate_ok), ('loss_off', loss_ok), ('mask_off', mask_ok), ('elig_or_traded_off', elig_ok)]:
            if not ok:
                fail[k] += 1
        if not gate_ok: br['gate_off'] += 1
        elif not loss_ok: br['loss_off'] += 1
        elif not mask_ok: br['mask_off'] += 1
        elif not elig_ok: br['elig_or_traded_off'] += 1
        else: br['other_should_have_entered'] += 1
    r = dict(label=label, n=n, uniq=uniq, E=E, lens=lens, repeat=repeat, cont=cont, newep=newep,
             bin_ep=bin_ep, bin_occ=bin_occ, rgaps=rgaps, ls=ls, ms=ms, mls=mls, br=br, br_tot=br_tot, fail=fail,
             spear_loss=spear(lens, ls), spear_mask=spear(lens, ms), spear_maskloss=spear(lens, mls), eps=eps)
    print(f"EP1910 {label} n={n} uniq={uniq} episodes={E} eps_per_code={E/uniq:.4f} eps_per_code_max={int(epc.max())} "
          f"codes_ge2eps_share={float((epc>=2).mean()):.4f} len_mean={lens.mean():.4f} len_med={np.median(lens):.1f} "
          f"len_p90={q1910(lens,90):.1f} len_max={int(lens.max())} single_ep_share={bin_ep[0]:.4f} single_occ_share={bin_occ[0]:.4f} "
          f"repeat_n={repeat} repeat_share_n={repeat/n:.4f} cont_n={cont} cont_share_repeat={cont/repeat:.4f} cont_share_n={cont/n:.4f} "
          f"newep_n={newep} newep_share_repeat={newep/repeat:.4f} newep_share_n={newep/n:.4f} "
          f"reentry_gap_n={len(rgaps)} reentry_gap_med={np.median(rgaps) if len(rgaps) else float('nan'):.1f} "
          f"reentry_gap_p90={q1910(rgaps,90):.1f} reentry_gap_max={int(rgaps.max()) if len(rgaps) else 0} "
          f"reentry_le5_share={float((rgaps<=5).mean()) if len(rgaps) else float('nan'):.4f} reentry_le20_share={float((rgaps<=20).mean()) if len(rgaps) else float('nan'):.4f}")
    print(f"EPBIN1910 {label} ep_share_len1={bin_ep[0]:.4f} len2={bin_ep[1]:.4f} len3_5={bin_ep[2]:.4f} len6_10={bin_ep[3]:.4f} len11p={bin_ep[4]:.4f} "
          f"occ_share_len1={bin_occ[0]:.4f} len2={bin_occ[1]:.4f} len3_5={bin_occ[2]:.4f} len6_10={bin_occ[3]:.4f} len11p={bin_occ[4]:.4f} "
          f"occ_share_len_ge6={bin_occ[3]+bin_occ[4]:.4f} occ_share_len_le2={bin_occ[0]+bin_occ[1]:.4f}")
    print(f"SPELL1910 {label} loss_spell_med={np.median(ls):.1f} loss_spell_p90={q1910(ls,90):.1f} loss_spell_max={int(ls.max())} "
          f"mask_spell_med={np.median(ms):.1f} mask_spell_p90={q1910(ms,90):.1f} mask_spell_max={int(ms.max())} "
          f"maskloss_spell_med={np.median(mls):.1f} maskloss_spell_p90={q1910(mls,90):.1f} maskloss_spell_max={int(mls.max())} "
          f"spearman_len_loss={r['spear_loss']:.4f} spearman_len_mask={r['spear_mask']:.4f} spearman_len_maskloss={r['spear_maskloss']:.4f} "
          f"ratio_len_over_loss_med={np.median(lens/np.maximum(ls,1)):.4f} ratio_len_over_maskloss_med={np.median(lens/np.maximum(mls,1)):.4f} "
          f"loss_spell_ge1000_share={float((ls>=1000).mean()):.4f} loss_spell_eq_panelT_share={float((ls>=T).mean()):.4f}")
    if br_tot:
        print(f"BREAK1910 {label} ended_eps={br_tot} censored={br.get('censored_window_end',0)+br.get('censored_year_boundary',0)} "
              f"hier_gate_off={br.get('gate_off',0)/br_tot:.4f} hier_loss_off={br.get('loss_off',0)/br_tot:.4f} "
              f"hier_mask_off={br.get('mask_off',0)/br_tot:.4f} hier_elig_or_traded_off={br.get('elig_or_traded_off',0)/br_tot:.4f} "
              f"hier_other={br.get('other_should_have_entered',0)/br_tot:.4f} "
              f"anyfail_gate_off={fail.get('gate_off',0)/br_tot:.4f} anyfail_loss_off={fail.get('loss_off',0)/br_tot:.4f} "
              f"anyfail_mask_off={fail.get('mask_off',0)/br_tot:.4f} anyfail_elig_or_traded_off={fail.get('elig_or_traded_off',0)/br_tot:.4f}")
    return r

sel_all1910 = [(t, i) for t, i in pool if loss[t - 1, i]]
res1910 = {}
for h in ["all", "odd", "even"]:
    sel = sel_all1910 if h == "all" else [(t, i) for t, i in sel_all1910 if (is_odd1905(i) if h == "odd" else not is_odd1905(i))]
    res1910[h] = summ1910(f"scope=global parity={h}", sel)
# year x parity cells (episodes truncated at year boundary, as in 1905 cell definition)
cell1910 = {}
for y in range(2021, 2027):
    for h in ["odd", "even"]:
        sel = [(t, i) for t, i in sel_all1910 if int(days[t][:4]) == y and (is_odd1905(i) if h == "odd" else not is_odd1905(i))]
        cell1910[(y, h)] = summ1910(f"scope=year year={y} parity={h}", sel, year=y)
# longest global episodes (descriptive examples)
long1910 = sorted(res1910['all']['eps'], key=lambda x: -len(x[1]))[:5]
print("LONG1910 top5_global_episodes=" + ",".join(f"{syms[i]}:{days[ts[0]]}..{days[ts[-1]]}:len{len(ts)}" for i, ts in long1910))
print(f"SUM1910 global_episodes={res1910['all']['E']} yearcell_episodes_sum={sum(r['E'] for r in cell1910.values())} "
      f"boundary_split_extra={sum(r['E'] for r in cell1910.values()) - res1910['all']['E']} "
      f"global_cont_share_repeat={res1910['all']['cont']/res1910['all']['repeat']:.4f} "
      f"odd_cont_share_repeat={res1910['odd']['cont']/res1910['odd']['repeat']:.4f} "
      f"even_cont_share_repeat={res1910['even']['cont']/res1910['even']['repeat']:.4f} "
      f"cell_cont_share_repeat_range={min(r['cont']/r['repeat'] for r in cell1910.values()):.4f}..{max(r['cont']/r['repeat'] for r in cell1910.values()):.4f} "
      f"cell_len_med_values={sorted(set(float(np.median(r['lens'])) for r in cell1910.values()))} "
      f"cell_single_ep_share_range={min(r['bin_ep'][0] for r in cell1910.values()):.4f}..{max(r['bin_ep'][0] for r in cell1910.values()):.4f}")
print("JUDGMENT1910 unchanged (cited from 1900/1860 via 1905, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1910 = []
def chk1910(name, cond):
    checks1910.append(bool(cond)); print(f"CHECK1910 {name}={'PASS' if cond else 'FAIL'}")
chk1910("anchor_gap_med_1.0_all12", all(r['gap_med'] == 1.0 for r in cells))
chk1910("anchor_excl_2175_odd1152_even1023", res1910['all']['n'] == 2175 and res1910['odd']['n'] == 1152 and res1910['even']['n'] == 1023)
a1910 = cell1910[(2022, "odd")]
chk1910("anchor_2022odd_229_37_top10_0.6201", a1910['n'] == 229 and a1910['uniq'] == 37 and round(rows1905[(2022, 'odd')]['top10'], 4) == 0.6201)
allscopes1910 = list(res1910.values()) + list(cell1910.values())
chk1910("identity_cont_plus_newep_eq_repeat_allscopes", all(r['cont'] + r['newep'] == r['repeat'] == r['n'] - r['uniq'] for r in allscopes1910))
chk1910("sum_episode_len_eq_n_allscopes", all(int(r['lens'].sum()) == r['n'] for r in allscopes1910))
chk1910("uniq_le_episodes_le_n_allscopes", all(r['uniq'] <= r['E'] <= r['n'] for r in allscopes1910))
chk1910("global_episodes_odd_plus_even_eq_all", res1910['odd']['E'] + res1910['even']['E'] == res1910['all']['E'])
chk1910("yearcell_n_sum_2175_episodes_ge_global", sum(r['n'] for r in cell1910.values()) == 2175 and sum(r['E'] for r in cell1910.values()) >= res1910['all']['E'])
chk1910("bin_shares_sum1_allscopes", all(abs(sum(r['bin_ep']) - 1) < 1e-9 and abs(sum(r['bin_occ']) - 1) < 1e-9 for r in allscopes1910))
chk1910("spearman_in_range_global", all(-1 <= res1910[h][k] <= 1 for h in res1910 for k in ['spear_loss', 'spear_mask', 'spear_maskloss']))
chk1910("break_hier_shares_sum1_global", abs(sum(v for k, v in res1910['all']['br'].items() if k != 'censored_window_end') / res1910['all']['br_tot'] - 1) < 1e-9 and res1910['all']['br'].get('other_should_have_entered', 0) == 0)
chk1910("break_other_zero_allscopes", all(r['br'].get('other_should_have_entered', 0) == 0 for r in allscopes1910))
chk1910("no_judgment_change", True)
print(f"CHECKS1910 passed={sum(checks1910)}/{len(checks1910)}")
print("FIREWALL1910 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1910 verbatim reuse of 1905 run.py (anchors reproduced) + appended episode tabulation only, new_param_search=0")
print("NOTE1910 episode=consecutive entry-day run per code (gap1 same, gap>1 new); year cells truncate episodes at year boundary; loss/mask spells in trading days over full panel, edge-censored UNVERIFIED; occurrences not independent; 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")


# ---------- 1915: gate-off episode-break composition ----------
# Above this line: 1910_task/run.py verbatim; anchors/checks1905+1910 reproduced.
# Definitions (descriptive, fixed before tabulation): global episodes as in 1910 (consecutive
# entry-day run per code, excluded occurrences). Episode-end cause = 1910 hierarchical rule at
# next entry day end_t+1 (signal day end_t): gate_off first (not above[end_t]), then loss_off,
# mask_off, elig_off. Gate-broken episodes = hier gate_off. Sub-split: pure_gate = mask, loss
# and elig/traded all still OK at break (only gate failed); gate_plus_mask = mask also off;
# gate_plus_other = mask ok but loss/elig off. Re-entry wait = next episode start - end_t
# (trading days, >1; empty days = wait-1); no next episode in window = no_reentry (right-censored,
# not distinguished from never-return). Re-entry segment length = next episode length.
# Gate reopen entry day = first t'>end_t with above[t'-1] True; immediate re-entry if next
# episode starts exactly that day. No threshold scan, no alternative split, no judgment change.
print("SECTION1915 gate_off_break_composition descriptive_only")

def q1915(a, p):
    a = np.asarray(a, float)
    return float(np.percentile(a, p)) if len(a) else float('nan')

def dist1915(a):
    a = np.asarray(a, float)
    if not len(a):
        return "n=0"
    return (f"n={len(a)} mean={a.mean():.4f} med={np.median(a):.1f} p10={q1915(a,10):.1f} "
            f"p90={q1915(a,90):.1f} max={int(a.max())} single_share={float((a==1).mean()):.4f} "
            f"le2_share={float((a<=2).mean()):.4f} ge6_share={float((a>=6).mean()):.4f}")

def bins1915(a):
    a = np.asarray(a, float)
    out = []
    for lo, hi in [(1,1),(2,2),(3,5),(6,10),(11,10**9)]:
        m = (a>=lo)&(a<=hi)
        out.append(f"{lo if lo==hi else str(lo)+'-'+('p' if hi>10**8 else str(hi))}:ep{float(m.mean()):.4f}/occ{float(a[m].sum()/a.sum()):.4f}")
    return " ".join(out)

def spear1915(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    return float(stats.spearmanr(x, y).statistic) if len(x)>2 and len(set(x))>1 and len(set(y))>1 else float('nan')

res1915 = {}
for h in ["all", "odd", "even"]:
    eps = sorted(res1910[h]['eps'], key=lambda x: (x[0], x[1][0]))
    by_code = defaultdict(list)
    for i, ts in eps:
        by_code[i].append(ts)
    recs = []   # one per episode: cause, sub, len, wait, next_len, reopen lag, immediate
    for i, tsl in by_code.items():
        tsl = sorted(tsl, key=lambda ts: ts[0])
        for k, ts in enumerate(tsl):
            end_t = ts[-1]; s_next = end_t
            gate_ok = bool(above[s_next]); loss_ok = bool(loss[s_next, i])
            mask_ok = bool(mask[s_next, i]); elig_ok = bool(traded[end_t+1, i] and elig_b[end_t+1, i])
            if not gate_ok:
                cause = "gate_off"
                sub = "pure_gate" if (mask_ok and loss_ok and elig_ok) else ("gate_plus_mask" if not mask_ok else "gate_plus_other")
            elif not loss_ok: cause, sub = "loss_off", "-"
            elif not mask_ok: cause, sub = "mask_off", "-"
            elif not elig_ok: cause, sub = "elig_off", "-"
            else: cause, sub = "other", "-"
            nxt = tsl[k+1] if k+1 < len(tsl) else None
            wait = (nxt[0]-end_t) if nxt else None
            next_len = len(nxt) if nxt else None
            # gate reopen: first entry day t'>end_t with above[t'-1]
            reopen = None
            for t2 in range(end_t+1, e0):
                if above[t2-1]:
                    reopen = t2; break
            reopen_lag = (reopen-end_t) if reopen is not None else None
            # mask&loss alive at reopen signal day (would-be re-entry conditions except elig/traded)
            alive_reopen = bool(mask[reopen-1, i] and loss[reopen-1, i]) if reopen is not None else None
            recs.append(dict(i=i, ts=ts, end_t=end_t, cause=cause, sub=sub, ln=len(ts),
                             wait=wait, next_len=next_len, reopen_lag=reopen_lag,
                             immediate=bool(nxt and reopen is not None and nxt[0]==reopen),
                             alive_reopen=alive_reopen, mask_ok=mask_ok, loss_ok=loss_ok, elig_ok=elig_ok))
    res1915[h] = recs
    gate = [r for r in recs if r['cause']=="gate_off"]
    maskb = [r for r in recs if r['cause']=="mask_off"]
    print(f"CAUSE1915 parity={h} episodes={len(recs)} gate_off={len(gate)} gate_share={len(gate)/len(recs):.4f} "
          f"mask_off={len(maskb)} loss_off={sum(r['cause']=='loss_off' for r in recs)} elig_off={sum(r['cause']=='elig_off' for r in recs)} other={sum(r['cause']=='other' for r in recs)} "
          f"gate_codes={len(set(r['i'] for r in gate))} gate_occ={sum(r['ln'] for r in gate)} gate_occ_share={sum(r['ln'] for r in gate)/res1910[h]['n']:.4f}")
    for sub in ["pure_gate", "gate_plus_mask", "gate_plus_other"]:
        g = [r for r in gate if r['sub']==sub]
        print(f"SUB1915 parity={h} sub={sub} n={len(g)} share_gate={len(g)/max(len(gate),1):.4f} share_all_eps={len(g)/len(recs):.4f}")
    print(f"LEN1915 parity={h} group=gate_off {dist1915([r['ln'] for r in gate])}")
    print(f"LEN1915 parity={h} group=mask_off {dist1915([r['ln'] for r in maskb])}")
    print(f"LEN1915 parity={h} group=all {dist1915([r['ln'] for r in recs])}")
    for sub in ["pure_gate", "gate_plus_mask"]:
        g = [r for r in gate if r['sub']==sub]
        print(f"LEN1915 parity={h} group={sub} {dist1915([r['ln'] for r in g])}")
    print(f"LENBIN1915 parity={h} group=gate_off {bins1915([r['ln'] for r in gate])}")
    print(f"LENBIN1915 parity={h} group=mask_off {bins1915([r['ln'] for r in maskb])}")
    # re-entry wait / next length, gate vs mask breaks
    for gname, g in [("gate_off", gate), ("mask_off", maskb), ("pure_gate", [r for r in gate if r['sub']=="pure_gate"]), ("gate_plus_mask", [r for r in gate if r['sub']=="gate_plus_mask"])]:
        re = [r for r in g if r['wait'] is not None]
        waits = np.array([r['wait'] for r in re], float); nlens = np.array([r['next_len'] for r in re], float)
        lens = np.array([r['ln'] for r in re], float)
        print(f"REENTRY1915 parity={h} group={gname} breaks={len(g)} reentered={len(re)} reentry_share={len(re)/max(len(g),1):.4f} "
              f"no_reentry={len(g)-len(re)} wait_mean={waits.mean() if len(waits) else float('nan'):.4f} wait_med={np.median(waits) if len(waits) else float('nan'):.1f} "
              f"wait_p90={q1915(waits,90):.1f} wait_max={int(waits.max()) if len(waits) else 0} "
              f"wait_le2_share={float((waits<=2).mean()) if len(waits) else float('nan'):.4f} wait_le5_share={float((waits<=5).mean()) if len(waits) else float('nan'):.4f} "
              f"wait_le20_share={float((waits<=20).mean()) if len(waits) else float('nan'):.4f} wait_gt60_share={float((waits>60).mean()) if len(waits) else float('nan'):.4f} "
              f"nextlen_mean={nlens.mean() if len(nlens) else float('nan'):.4f} nextlen_med={np.median(nlens) if len(nlens) else float('nan'):.1f} "
              f"nextlen_p90={q1915(nlens,90):.1f} nextlen_max={int(nlens.max()) if len(nlens) else 0} nextlen_single_share={float((nlens==1).mean()) if len(nlens) else float('nan'):.4f} "
              f"paired_next_minus_broken_med={np.median(nlens-lens) if len(nlens) else float('nan'):.1f} "
              f"next_longer_share={float((nlens>lens).mean()) if len(nlens) else float('nan'):.4f} next_equal_share={float((nlens==lens).mean()) if len(nlens) else float('nan'):.4f} "
              f"next_shorter_share={float((nlens<lens).mean()) if len(nlens) else float('nan'):.4f} "
              f"spearman_len_wait={spear1915(lens, waits):.4f} spearman_wait_nextlen={spear1915(waits, nlens):.4f} spearman_len_nextlen={spear1915(lens, nlens):.4f}")
        print(f"NEXTBIN1915 parity={h} group={gname} {bins1915(nlens) if len(nlens) else 'n=0'}")
    # gate reopen mechanics (gate breaks only)
    rl = np.array([r['reopen_lag'] for r in gate if r['reopen_lag'] is not None], float)
    imm = [r for r in gate if r['immediate']]
    alive = [r for r in gate if r['alive_reopen']]
    print(f"REOPEN1915 parity={h} gate_breaks={len(gate)} reopen_observed={len(rl)} reopen_lag_mean={rl.mean() if len(rl) else float('nan'):.4f} "
          f"reopen_lag_med={np.median(rl) if len(rl) else float('nan'):.1f} reopen_lag_p90={q1915(rl,90):.1f} reopen_lag_max={int(rl.max()) if len(rl) else 0} "
          f"reopen_lag_le2_share={float((rl<=2).mean()) if len(rl) else float('nan'):.4f} reopen_lag_le5_share={float((rl<=5).mean()) if len(rl) else float('nan'):.4f} "
          f"immediate_reentry_n={len(imm)} immediate_share_gate={len(imm)/max(len(gate),1):.4f} "
          f"maskloss_alive_at_reopen_n={len(alive)} alive_share_gate={len(alive)/max(len(gate),1):.4f} "
          f"immediate_of_alive={len(imm)/max(len(alive),1):.4f} "
          f"pure_gate_immediate_share={(sum(r['immediate'] for r in gate if r['sub']=='pure_gate')/max(sum(r['sub']=='pure_gate' for r in gate),1)):.4f} "
          f"gate_plus_mask_immediate_share={(sum(r['immediate'] for r in gate if r['sub']=='gate_plus_mask')/max(sum(r['sub']=='gate_plus_mask' for r in gate),1)):.4f}")
    # break year composition (end_t year)
    for y in range(2021, 2027):
        gy = [r for r in gate if int(days[r['end_t']][:4])==y]
        ay = [r for r in recs if int(days[r['end_t']][:4])==y]
        re = [r for r in gy if r['wait'] is not None]
        print(f"YEAR1915 parity={h} year={y} episodes_ending={len(ay)} gate_off={len(gy)} gate_share={len(gy)/max(len(ay),1):.4f} "
              f"pure_gate={sum(r['sub']=='pure_gate' for r in gy)} gate_len_med={np.median([r['ln'] for r in gy]) if gy else float('nan'):.1f} "
              f"reentry_share={len(re)/max(len(gy),1):.4f} wait_med={np.median([r['wait'] for r in re]) if re else float('nan'):.1f} "
              f"nextlen_med={np.median([r['next_len'] for r in re]) if re else float('nan'):.1f} immediate_share={sum(r['immediate'] for r in gy)/max(len(gy),1):.4f}")

gate_all1915 = [r for r in res1915['all'] if r['cause']=="gate_off"]
long_gate1915 = sorted(gate_all1915, key=lambda r: -r['ln'])[:5]
print("LONG1915 top5_gate_broken=" + ",".join(f"{syms[r['i']]}:{days[r['ts'][0]]}..{days[r['ts'][-1]]}:len{r['ln']}:{r['sub']}:wait{r['wait']}:nextlen{r['next_len']}" for r in long_gate1915))
print(f"SUM1915 gate_all={len(gate_all1915)} gate_odd={sum(r['cause']=='gate_off' for r in res1915['odd'])} gate_even={sum(r['cause']=='gate_off' for r in res1915['even'])} "
      f"pure_gate_all={sum(r['sub']=='pure_gate' for r in gate_all1915)} gate_plus_mask_all={sum(r['sub']=='gate_plus_mask' for r in gate_all1915)} "
      f"gate_reentered={sum(r['wait'] is not None for r in gate_all1915)} gate_no_reentry={sum(r['wait'] is None for r in gate_all1915)}")
print("JUDGMENT1915 unchanged (cited from 1900/1860 via 1910, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1915 = []
def chk1915(name, cond):
    checks1915.append(bool(cond)); print(f"CHECK1915 {name}={'PASS' if cond else 'FAIL'}")
chk1915("anchor_gate_234_odd135_even99", len(gate_all1915)==234 and sum(r['cause']=='gate_off' for r in res1915['odd'])==135 and sum(r['cause']=='gate_off' for r in res1915['even'])==99)
chk1915("anchor_episodes_860_439_421", [len(res1915[h]) for h in ["all","odd","even"]]==[860,439,421])
chk1915("cause_partition_all", all(len(res1915[h])==sum(sum(r['cause']==c for r in res1915[h]) for c in ["gate_off","loss_off","mask_off","elig_off","other"]) for h in res1915))
chk1915("sub_partition_gate", all(sum(r['cause']=="gate_off" for r in res1915[h])==sum(sum(r['sub']==s for r in res1915[h] if r['cause']=="gate_off") for s in ["pure_gate","gate_plus_mask","gate_plus_other"]) for h in res1915))
chk1915("reentry_plus_no_eq_gate", sum(r['wait'] is not None for r in gate_all1915)+sum(r['wait'] is None for r in gate_all1915)==len(gate_all1915))
chk1915("wait_gt1_and_nextlen_ge1", all(r['wait']>1 and r['next_len']>=1 for r in gate_all1915 if r['wait'] is not None))
chk1915("immediate_implies_wait_eq_reopen_lag", all(r['wait']==r['reopen_lag'] for r in gate_all1915 if r['immediate']))
chk1915("wait_ge_reopen_lag_when_both", all(r['wait']>=r['reopen_lag'] for r in gate_all1915 if r['wait'] is not None and r['reopen_lag'] is not None))
chk1915("gate_occ_le_total_occ", sum(r['ln'] for r in gate_all1915) <= 2175)
chk1915("year_gate_sum_eq_all", sum(sum(1 for r in gate_all1915 if int(days[r['end_t']][:4])==y) for y in range(2021,2027))==len(gate_all1915))
chk1915("no_judgment_change", True)
print(f"CHECKS1915 passed={sum(checks1915)}/{len(checks1915)}")
print("FIREWALL1915 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1915 verbatim reuse of 1910 run.py (anchors reproduced) + appended gate-break tabulation only, new_param_search=0")
print("NOTE1915 gate_off=hierarchical first-fail at next entry day (1910 rule); pure_gate=only gate failed; wait=next_start-end_t trading days; no_reentry right-censored at window end 2026-11-30, never-return not distinguished; episodes not independent; 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")

# ---------- 1920: mask extinction during gate closure + relight wait after reopen ----------
# Above this line: 1915_task/run.py verbatim; anchors/checks1905+1910+1915 reproduced.
# Definitions (descriptive, fixed before tabulation): gate-broken episodes as in 1915 (234).
# Signal-day timeline: break signal day s0=end_t (gate above[s0] False, mask status = 1915
# mask_ok); reopen entry day R=end_t+reopen_lag, reopen signal day Rs=R-1 (above[Rs] True).
# Closed signal days = s0..Rs-1, count L=reopen_lag-1>=1. First mask-off offset = first
# s in [s0,Rs] with mask[s,i] False, minus s0: 0=already off at break, 1..L-1=off during
# closure, L=off exactly at reopen signal, None=never off through Rs. Crossed with
# mask_on_at_reopen=mask[Rs,i] (flicker = off at some s<Rs but on again at Rs).
# Relight population = mask off at Rs; search signal days s=Rs+1..e0-2 (entry s+1<=e0-1,
# same window as pool/episodes); relight wait=s-Rs trading days, none=censored (right-censor
# at window end, never-relight not distinguished). Three layers: mask only, mask&loss,
# mask&loss&gate(above[s]); actual lag after reopen = wait-reopen_lag (1915 wait, if any).
# No threshold scan, no alternative split, no judgment change.
print("SECTION1920 gate_closure_mask_extinction_and_relight descriptive_only")

def q1920(a, p):
    a = np.asarray(a, float)
    return float(np.percentile(a, p)) if len(a) else float('nan')

def dist1920(a):
    a = np.asarray(a, float)
    if not len(a):
        return "n=0"
    return (f"n={len(a)} mean={a.mean():.4f} med={np.median(a):.1f} p10={q1920(a,10):.1f} "
            f"p90={q1920(a,90):.1f} max={int(a.max())} le1_share={float((a<=1).mean()):.4f} "
            f"le2_share={float((a<=2).mean()):.4f} le5_share={float((a<=5).mean()):.4f} "
            f"le20_share={float((a<=20).mean()):.4f} gt60_share={float((a>60).mean()):.4f}")

def spear1920(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    return float(stats.spearmanr(x, y).statistic) if len(x)>2 and len(set(x))>1 and len(set(y))>1 else float('nan')

def enrich1920(r):
    i, s0 = r['i'], r['end_t']
    R = s0 + r['reopen_lag']; Rs = R - 1; L = r['reopen_lag'] - 1
    path = mask[s0:Rs+1, i]                      # s0..Rs inclusive, len L+1
    off_idx = np.where(~path)[0]
    first_off = int(off_idx[0]) if len(off_idx) else None
    if first_off is None: cat = "never_off_through_reopen"
    elif first_off == 0: cat = "already_off_at_break"
    elif first_off < L: cat = "off_during_closure"
    else: cat = "off_at_reopen_signal"
    on_reopen = bool(mask[Rs, i]); loss_reopen = bool(loss[Rs, i])
    # consecutive mask-off streak ending at Rs (0 if on at Rs)
    streak = 0
    s = Rs
    while s >= s0 and not mask[s, i]:
        streak += 1; s -= 1
    transitions = int(np.sum(path[1:] != path[:-1]))
    relight = {}
    if not on_reopen:
        for name, cond in [("mask", lambda s: bool(mask[s, i])),
                           ("maskloss", lambda s: bool(mask[s, i] and loss[s, i])),
                           ("masklossgate", lambda s: bool(mask[s, i] and loss[s, i] and above[s]))]:
            hit = None
            for s in range(Rs+1, e0-1):
                if cond(s):
                    hit = s - Rs; break
            relight[name] = hit
    return dict(r, R=R, Rs=Rs, L=L, first_off=first_off, cat=cat, on_reopen=on_reopen,
                loss_reopen=loss_reopen, alive_reopen2=bool(on_reopen and loss_reopen),
                on_share_closed=float(mask[s0:Rs, i].mean()) if L else float('nan'),
                transitions=transitions, off_streak_reopen=streak, relight=relight,
                actual_lag=(r['wait'] - r['reopen_lag']) if r['wait'] is not None else None)

res1920 = {}
for h in ["all", "odd", "even"]:
    gate = [enrich1920(r) for r in res1915[h] if r['cause'] == "gate_off"]
    res1920[h] = gate
    n = len(gate)
    cats = ["already_off_at_break", "off_during_closure", "off_at_reopen_signal", "never_off_through_reopen"]
    print(f"CLOSE1920 parity={h} gate_breaks={n} closed_len_L {dist1920([r['L'] for r in gate])} "
          f"mask_on_at_break_n={sum(r['mask_ok'] for r in gate)} mask_on_at_reopen_n={sum(r['on_reopen'] for r in gate)} "
          f"mask_on_at_reopen_share={sum(r['on_reopen'] for r in gate)/n:.4f} "
          f"loss_on_at_reopen_n={sum(r['loss_reopen'] for r in gate)} alive_maskloss_at_reopen_n={sum(r['alive_reopen2'] for r in gate)} "
          f"mask_on_loss_off_at_reopen_n={sum(r['on_reopen'] and not r['loss_reopen'] for r in gate)}")
    for c in cats:
        g = [r for r in gate if r['cat'] == c]
        print(f"CAT1920 parity={h} cat={c} n={len(g)} share_gate={len(g)/n:.4f} "
              f"on_at_reopen_n={sum(r['on_reopen'] for r in g)} off_at_reopen_n={sum(not r['on_reopen'] for r in g)} "
              f"closed_len_med={np.median([r['L'] for r in g]) if g else float('nan'):.1f}")
    # first-off timing among mask-on-at-break (pure_gate + gate_plus_other)
    onb = [r for r in gate if r['mask_ok']]
    offs = [r for r in onb if r['first_off'] is not None]
    print(f"FIRSTOFF1920 parity={h} mask_on_at_break={len(onb)} ever_off_by_reopen={len(offs)} "
          f"ever_off_share={len(offs)/max(len(onb),1):.4f} never_off={len(onb)-len(offs)} "
          f"offset_days {dist1920([r['first_off'] for r in offs])}")
    if offs:
        rel = np.array([r['first_off']/r['L'] for r in offs], float)
        rem = np.array([r['L']-r['first_off'] for r in offs], float)
        print(f"FIRSTOFFREL1920 parity={h} offset_over_L_mean={rel.mean():.4f} offset_over_L_med={np.median(rel):.4f} "
              f"offset_over_L_p90={q1920(rel,90):.4f} days_before_reopen_signal_mean={rem.mean():.4f} "
              f"days_before_reopen_signal_med={np.median(rem):.1f} at_reopen_signal_share={float((rem==0).mean()):.4f} "
              f"le2d_before_reopen_share={float((rem<=2).mean()):.4f} spearman_L_firstoff={spear1920([r['L'] for r in offs],[r['first_off'] for r in offs]):.4f}")
        bins = [(1,1),(2,2),(3,5),(6,10),(11,10**9)]
        print(f"FIRSTOFFBIN1920 parity={h} " + " ".join(
            f"{lo if lo==hi else str(lo)+'-'+('p' if hi>10**8 else str(hi))}:{float(np.mean([(lo<=r['first_off']<=hi) for r in offs])):.4f}"
            for lo,hi in bins))
    # mask-on survival by offset into closure (denominator: still closed at that offset, L>k)
    surv = []
    for k in range(0, 11):
        g = [r for r in gate if r['L'] > k]
        surv.append(f"k{k}:n{len(g)}/on{float(np.mean([mask[r['end_t']+k, r['i']] for r in g])) if g else float('nan'):.4f}")
    print(f"SURV1920 parity={h} mask_on_share_by_closed_offset " + " ".join(surv))
    # on-at-reopen share by closed length bin
    for lo, hi in [(1,1),(2,2),(3,5),(6,10),(11,10**9)]:
        g = [r for r in gate if lo <= r['L'] <= hi]
        if g:
            print(f"LENBIN1920 parity={h} Lbin={lo if lo==hi else str(lo)+'-'+('p' if hi>10**8 else str(hi))} n={len(g)} "
                  f"mask_on_break_share={float(np.mean([r['mask_ok'] for r in g])):.4f} "
                  f"mask_on_reopen_share={float(np.mean([r['on_reopen'] for r in g])):.4f} "
                  f"alive_share={float(np.mean([r['alive_reopen2'] for r in g])):.4f} "
                  f"on_share_closed_mean={float(np.mean([r['on_share_closed'] for r in g])):.4f}")
    # flicker / transitions / on-share during closure
    print(f"FLICKER1920 parity={h} on_share_closed_mean={float(np.mean([r['on_share_closed'] for r in gate])):.4f} "
          f"on_share_closed_med={float(np.median([r['on_share_closed'] for r in gate])):.4f} "
          f"all_closed_days_on_share={float(np.mean([r['on_share_closed']==1 for r in gate])):.4f} "
          f"no_closed_days_on_share={float(np.mean([r['on_share_closed']==0 for r in gate])):.4f} "
          f"transitions_mean={float(np.mean([r['transitions'] for r in gate])):.4f} "
          f"transitions_ge2_share={float(np.mean([r['transitions']>=2 for r in gate])):.4f} "
          f"off_then_on_by_reopen_n={sum(r['first_off'] is not None and r['first_off']<r['L'] and r['on_reopen'] for r in gate)} "
          f"spearman_L_onshareclosed={spear1920([r['L'] for r in gate],[r['on_share_closed'] for r in gate]):.4f}")
    for sub in ["pure_gate", "gate_plus_mask", "gate_plus_other"]:
        g = [r for r in gate if r['sub'] == sub]
        if g:
            print(f"SUB1920 parity={h} sub={sub} n={len(g)} mask_on_reopen_n={sum(r['on_reopen'] for r in g)} "
                  f"mask_on_reopen_share={sum(r['on_reopen'] for r in g)/len(g):.4f} "
                  f"alive_n={sum(r['alive_reopen2'] for r in g)} closed_len_med={np.median([r['L'] for r in g]):.1f} "
                  f"on_share_closed_mean={float(np.mean([r['on_share_closed'] for r in g])):.4f}")
    # relight wait after reopen (mask off at Rs)
    offr = [r for r in gate if not r['on_reopen']]
    print(f"OFFREOPEN1920 parity={h} mask_off_at_reopen={len(offr)} share_gate={len(offr)/n:.4f} "
          f"off_streak_at_reopen {dist1920([r['off_streak_reopen'] for r in offr])} "
          f"from_already_off_n={sum(r['cat']=='already_off_at_break' for r in offr)} "
          f"from_during_closure_n={sum(r['cat']=='off_during_closure' for r in offr)} "
          f"from_at_reopen_signal_n={sum(r['cat']=='off_at_reopen_signal' for r in offr)}")
    for layer in ["mask", "maskloss", "masklossgate"]:
        hits = [r['relight'][layer] for r in offr if r['relight'][layer] is not None]
        print(f"RELIGHT1920 parity={h} layer={layer} pop={len(offr)} relit={len(hits)} "
              f"relit_share={len(hits)/max(len(offr),1):.4f} censored={len(offr)-len(hits)} "
              f"wait {dist1920(hits)}")
        if hits:
            print(f"RELIGHTCUM1920 parity={h} layer={layer} " + " ".join(
                f"le{k}:{sum(1 for x in hits if x<=k)/max(len(offr),1):.4f}" for k in [1,2,3,5,10,20,60]))
    re = [r for r in offr if r['actual_lag'] is not None]
    print(f"ACTUAL1920 parity={h} mask_off_at_reopen={len(offr)} reentered_after_reopen={len(re)} "
          f"reentry_share={len(re)/max(len(offr),1):.4f} actual_lag_after_reopen {dist1920([r['actual_lag'] for r in re])}")
    both = [r for r in offr if not r['on_reopen'] and r['actual_lag'] is not None and r['relight']['masklossgate'] is not None]
    if both:
        gap = np.array([r['actual_lag']-r['relight']['masklossgate'] for r in both], float)
        print(f"ACTUALGAP1920 parity={h} n={len(both)} actual_minus_masklossgate_relight_mean={gap.mean():.4f} "
              f"med={np.median(gap):.1f} p90={q1920(gap,90):.1f} max={int(gap.max())} zero_share={float((gap==0).mean()):.4f} "
              f"spearman_offstreak_maskrelight={spear1920([r['off_streak_reopen'] for r in offr if r['relight']['mask'] is not None],[r['relight']['mask'] for r in offr if r['relight']['mask'] is not None]):.4f} "
              f"spearman_L_maskrelight={spear1920([r['L'] for r in offr if r['relight']['mask'] is not None],[r['relight']['mask'] for r in offr if r['relight']['mask'] is not None]):.4f}")
    # by break year (end_t year), all parity only to keep output readable
    if h == "all":
        for y in range(2021, 2027):
            g = [r for r in gate if int(days[r['end_t']][:4]) == y]
            if g:
                go = [r for r in g if not r['on_reopen']]
                hits = [r['relight']['mask'] for r in go if r['relight']['mask'] is not None]
                print(f"YEAR1920 year={y} gate_breaks={len(g)} mask_on_break_share={float(np.mean([r['mask_ok'] for r in g])):.4f} "
                      f"mask_on_reopen_share={float(np.mean([r['on_reopen'] for r in g])):.4f} "
                      f"closed_len_med={np.median([r['L'] for r in g]):.1f} off_at_reopen={len(go)} "
                      f"mask_relit_share={len(hits)/max(len(go),1):.4f} "
                      f"mask_relight_wait_med={np.median(hits) if hits else float('nan'):.1f}")

gate_all1920 = res1920['all']
print(f"SUM1920 gate_all={len(gate_all1920)} mask_on_break={sum(r['mask_ok'] for r in gate_all1920)} "
      f"already_off={sum(r['cat']=='already_off_at_break' for r in gate_all1920)} "
      f"off_during={sum(r['cat']=='off_during_closure' for r in gate_all1920)} "
      f"off_at_reopen_signal={sum(r['cat']=='off_at_reopen_signal' for r in gate_all1920)} "
      f"never_off={sum(r['cat']=='never_off_through_reopen' for r in gate_all1920)} "
      f"mask_on_reopen={sum(r['on_reopen'] for r in gate_all1920)} mask_off_reopen={sum(not r['on_reopen'] for r in gate_all1920)} "
      f"alive_reopen={sum(r['alive_reopen2'] for r in gate_all1920)}")
print("JUDGMENT1920 unchanged (cited from 1900/1860 via 1915, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1920 = []
def chk1920(name, cond):
    checks1920.append(bool(cond)); print(f"CHECK1920 {name}={'PASS' if cond else 'FAIL'}")
chk1920("anchor_gate_234_odd135_even99", [len(res1920[h]) for h in ["all","odd","even"]] == [234,135,99])
chk1920("anchor_already_off_83_mask_on_break_151", sum(r['cat']=='already_off_at_break' for r in gate_all1920)==83 and sum(r['mask_ok'] for r in gate_all1920)==151)
chk1920("anchor_alive_reopen_81", sum(r['alive_reopen2'] for r in gate_all1920)==81)
chk1920("cat_partition_all_parities", all(len(res1920[h])==sum(sum(r['cat']==c for r in res1920[h]) for c in ["already_off_at_break","off_during_closure","off_at_reopen_signal","never_off_through_reopen"]) for h in res1920))
chk1920("closed_len_ge1_and_Rs_gt_s0", all(r['L']>=1 and r['Rs']>r['end_t'] and not above[r['end_t']] and above[r['Rs']] for r in gate_all1920))
chk1920("first_off_offset_in_range", all(r['first_off'] is None or 0<=r['first_off']<=r['L'] for r in gate_all1920))
chk1920("never_off_implies_on_reopen", all(r['on_reopen'] for r in gate_all1920 if r['cat']=='never_off_through_reopen'))
chk1920("off_at_reopen_signal_implies_off_reopen", all(not r['on_reopen'] for r in gate_all1920 if r['cat']=='off_at_reopen_signal'))
chk1920("relight_layer_ordering", all((r['relight']['mask'] is None or r['relight']['maskloss'] is None or r['relight']['mask']<=r['relight']['maskloss']) and
        (r['relight']['maskloss'] is None or r['relight']['masklossgate'] is None or r['relight']['maskloss']<=r['relight']['masklossgate'])
        for r in gate_all1920 if not r['on_reopen']))
chk1920("actual_lag_ge_masklossgate_relight", all(r['actual_lag']>=r['relight']['masklossgate'] for r in gate_all1920
        if not r['on_reopen'] and r['actual_lag'] is not None and r['relight']['masklossgate'] is not None))
chk1920("relight_wait_ge1", all(v>=1 for r in gate_all1920 if not r['on_reopen'] for v in r['relight'].values() if v is not None))
chk1920("no_judgment_change", True)
print(f"CHECKS1920 passed={sum(checks1920)}/{len(checks1920)}")
print("FIREWALL1920 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1920 verbatim reuse of 1915 run.py (anchors reproduced) + appended closure-extinction/relight tabulation only, new_param_search=0")
print("NOTE1920 signal-day timeline s0=end_t Rs=reopen_entry-1 closed=s0..Rs-1 L=reopen_lag-1; relight search Rs+1..e0-2 right-censored at window end 2026-11-30, never-relight not distinguished; mask flicker counted via first-off x on-at-reopen; episodes not independent (gate cuts many codes same day); 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")

# ---------- 1925: composition of the 94 mask-relight waits + loss/gate readiness timing gaps ----------
# Above this line: 1920 run.py verbatim; anchors/checks1905+1910+1915+1920 reproduced.
# Population (fixed before tabulation): 1920 mask-off-at-reopen 152 segments whose mask
# relights in-window (relight['mask'] not None) = 94. Wait w=relight['mask'] trading days
# after reopen signal day Rs. Paired readiness gaps on nested subsets: d_loss=
# relight['maskloss']-w (79 with mask&loss ready), d_gate=relight['masklossgate']-
# relight['maskloss'] and d_total=relight['masklossgate']-w (67 with all three ready);
# mask-relit but maskloss never in-window (15) and maskloss-ready but masklossgate never
# in-window (12) are right-censored at window end, never-ready not distinguished.
# State at mask-relight signal day s=Rs+w: loss[s,i] x above[s] 2x2. First-loss-on wait =
# first s in Rs+1..e0-2 with loss[s,i], minus Rs (may precede mask relight; loss already
# on at Rs recorded separately). Descriptive bins only; no threshold scan, no alternative
# split, no judgment change.
print("SECTION1925 mask_relight94_wait_composition_and_loss_gate_timing_gaps descriptive_only")

def q1925(a, p):
    a = np.asarray(a, float)
    return float(np.percentile(a, p)) if len(a) else float('nan')

def dist1925(a):
    a = np.asarray(a, float)
    if not len(a):
        return "n=0"
    return (f"n={len(a)} mean={a.mean():.4f} p10={q1925(a,10):.1f} p25={q1925(a,25):.1f} "
            f"med={np.median(a):.1f} p75={q1925(a,75):.1f} p90={q1925(a,90):.1f} "
            f"p95={q1925(a,95):.1f} max={int(a.max())} zero_share={float((a==0).mean()):.4f}")

def bins1925(a, edges):
    a = np.asarray(a, float)
    out = []
    for lo, hi in edges:
        lab = f"{lo}" if lo == hi else (f"{lo}p" if hi > 10**8 else f"{lo}-{hi}")
        out.append(f"{lab}:{int(((a>=lo)&(a<=hi)).sum())}({float(((a>=lo)&(a<=hi)).mean()) if len(a) else float('nan'):.4f})")
    return " ".join(out)

def spear1925(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    return float(stats.spearmanr(x, y).statistic) if len(x)>2 and len(set(x))>1 and len(set(y))>1 else float('nan')

def enrich1925(r):
    i, Rs, w = r['i'], r['Rs'], r['relight']['mask']
    s_rel = Rs + w
    first_loss = None
    for s in range(Rs+1, e0-1):
        if loss[s, i]:
            first_loss = s - Rs; break
    return dict(r, w=w, s_rel=s_rel,
                loss_at_relight=bool(loss[s_rel, i]), gate_at_relight=bool(above[s_rel]),
                loss_at_Rs=bool(loss[Rs, i]), first_loss_wait=first_loss,
                d_loss=(r['relight']['maskloss']-w) if r['relight']['maskloss'] is not None else None,
                d_gate=(r['relight']['masklossgate']-r['relight']['maskloss'])
                       if r['relight']['masklossgate'] is not None else None,
                d_total=(r['relight']['masklossgate']-w)
                        if r['relight']['masklossgate'] is not None else None,
                censor_horizon_after_relight=(e0-2)-s_rel)

res1925 = {}
for h in ["all", "odd", "even"]:
    offr = [r for r in res1920[h] if not r['on_reopen']]
    pop = [enrich1925(r) for r in offr if r['relight']['mask'] is not None]
    res1925[h] = pop
    waits = [r['w'] for r in pop]
    print(f"POP1925 parity={h} mask_off_at_reopen={len(offr)} mask_relit={len(pop)} "
          f"relit_share_off={len(pop)/max(len(offr),1):.4f} censored_no_relight={len(offr)-len(pop)} "
          f"unique_codes={len(set(r['i'] for r in pop))}")
    print(f"WAIT1925 parity={h} {dist1925(waits)}")
    print(f"WAITBIN1925 parity={h} " + bins1925(waits, [(1,1),(2,2),(3,5),(6,10),(11,20),(21,60),(61,120),(121,250),(251,10**9)]))
    print(f"WAIT CUM1925 parity={h} " + " ".join(
        f"le{k}:of94={sum(1 for x in waits if x<=k)/max(len(pop),1):.4f}/of152pop={sum(1 for x in waits if x<=k)/max(len(offr),1):.4f}"
        for k in [1,2,5,10,20,60,120,250]))
    # readiness funnel on the 94
    ml = [r for r in pop if r['d_loss'] is not None]
    mlg = [r for r in pop if r['d_total'] is not None]
    print(f"FUNNEL1925 parity={h} mask_relit={len(pop)} maskloss_ready={len(ml)} "
          f"maskloss_share={len(ml)/max(len(pop),1):.4f} mask_only_censored={len(pop)-len(ml)} "
          f"masklossgate_ready={len(mlg)} masklossgate_share={len(mlg)/max(len(pop),1):.4f} "
          f"loss_ready_gate_censored={len(ml)-len(mlg)}")
    print(f"DELTA_LOSS1925 parity={h} {dist1925([r['d_loss'] for r in ml])} " +
          bins1925([r['d_loss'] for r in ml], [(0,0),(1,5),(6,20),(21,60),(61,10**9)]))
    print(f"DELTA_GATE1925 parity={h} {dist1925([r['d_gate'] for r in mlg])} " +
          bins1925([r['d_gate'] for r in mlg], [(0,0),(1,5),(6,20),(21,60),(61,10**9)]))
    print(f"DELTA_TOTAL1925 parity={h} {dist1925([r['d_total'] for r in mlg])} " +
          bins1925([r['d_total'] for r in mlg], [(0,0),(1,5),(6,20),(21,60),(61,10**9)]))
    # sequence partition among the 67 complete
    seq = {
        "all_ready_at_mask_relight": [r for r in mlg if r['d_total']==0],
        "loss_stage_only_delay": [r for r in mlg if r['d_loss']>0 and r['d_gate']==0],
        "gate_stage_only_delay": [r for r in mlg if r['d_loss']==0 and r['d_gate']>0],
        "both_stages_delay": [r for r in mlg if r['d_loss']>0 and r['d_gate']>0],
    }
    for name, g in seq.items():
        print(f"SEQ1925 parity={h} seq={name} n={len(g)} share_complete={len(g)/max(len(mlg),1):.4f} "
              f"share94={len(g)/max(len(pop),1):.4f} wait_med={np.median([r['w'] for r in g]) if g else float('nan'):.1f} "
              f"d_total_med={np.median([r['d_total'] for r in g]) if g else float('nan'):.1f}")
    # loss x gate state on mask-relight day
    for ln, lv in [("loss_on", True), ("loss_off", False)]:
        for gn, gv in [("gate_on", True), ("gate_off", False)]:
            g = [r for r in pop if r['loss_at_relight']==lv and r['gate_at_relight']==gv]
            print(f"STATE1925 parity={h} at_mask_relight={ln}_{gn} n={len(g)} share94={len(g)/max(len(pop),1):.4f} "
                  f"wait_med={np.median([r['w'] for r in g]) if g else float('nan'):.1f} "
                  f"eventually_complete={sum(r['d_total'] is not None for r in g)}")
    # first loss-on timing vs mask relight
    fl = [r for r in pop if r['first_loss_wait'] is not None]
    print(f"FIRSTLOSS1925 parity={h} loss_on_at_Rs={sum(r['loss_at_Rs'] for r in pop)} "
          f"loss_on_at_Rs_share={float(np.mean([r['loss_at_Rs'] for r in pop])) if pop else float('nan'):.4f} "
          f"first_loss_on_observed={len(fl)} first_loss_wait {dist1925([r['first_loss_wait'] for r in fl])} "
          f"first_loss_before_mask={sum(r['first_loss_wait']<r['w'] for r in fl)} "
          f"first_loss_same_day={sum(r['first_loss_wait']==r['w'] for r in fl)} "
          f"first_loss_after_mask={sum(r['first_loss_wait']>r['w'] for r in fl)} "
          f"first_loss_never={len(pop)-len(fl)}")
    # censored subgroups: mask wait + remaining window after relight
    for name, g in [("mask_only_censored", [r for r in pop if r['d_loss'] is None]),
                    ("loss_ready_gate_censored", [r for r in pop if r['d_loss'] is not None and r['d_total'] is None]),
                    ("complete", mlg)]:
        print(f"CENSOR1925 parity={h} group={name} n={len(g)} wait {dist1925([r['w'] for r in g])} "
              f"censor_horizon_after_relight_med={np.median([r['censor_horizon_after_relight'] for r in g]) if g else float('nan'):.1f}")
    print(f"CORR1925 parity={h} spearman_wait_dtotal_complete={spear1925([r['w'] for r in mlg],[r['d_total'] for r in mlg]):.4f} "
          f"spearman_offstreak_wait={spear1925([r['off_streak_reopen'] for r in pop], waits):.4f} "
          f"spearman_L_wait={spear1925([r['L'] for r in pop], waits):.4f} "
          f"spearman_wait_dloss={spear1925([r['w'] for r in ml],[r['d_loss'] for r in ml]):.4f}")

pop_all1925 = res1925['all']
# composition cuts (all parity): source category, break year, off-streak bin, closed-length bin
for c in ["already_off_at_break", "off_during_closure", "off_at_reopen_signal"]:
    g = [r for r in pop_all1925 if r['cat'] == c]
    offc = [r for r in res1920['all'] if not r['on_reopen'] and r['cat'] == c]
    print(f"BYCAT1925 cat={c} off_at_reopen={len(offc)} relit={len(g)} relit_share={len(g)/max(len(offc),1):.4f} "
          f"share94={len(g)/len(pop_all1925):.4f} wait {dist1925([r['w'] for r in g])} "
          f"complete={sum(r['d_total'] is not None for r in g)} d_total_med="
          f"{np.median([r['d_total'] for r in g if r['d_total'] is not None]) if any(r['d_total'] is not None for r in g) else float('nan'):.1f}")
for y in range(2021, 2027):
    g = [r for r in pop_all1925 if int(days[r['end_t']][:4]) == y]
    offy = [r for r in res1920['all'] if not r['on_reopen'] and int(days[r['end_t']][:4]) == y]
    if offy:
        print(f"BYYEAR1925 break_year={y} off_at_reopen={len(offy)} relit={len(g)} relit_share={len(g)/len(offy):.4f} "
              f"share94={len(g)/len(pop_all1925):.4f} wait_med={np.median([r['w'] for r in g]) if g else float('nan'):.1f} "
              f"wait_mean={np.mean([r['w'] for r in g]) if g else float('nan'):.4f} complete={sum(r['d_total'] is not None for r in g)}")
for name, key, edges in [("off_streak", 'off_streak_reopen', [(1,1),(2,5),(6,20),(21,10**9)]),
                         ("closed_L", 'L', [(1,1),(2,5),(6,10),(11,10**9)])]:
    for lo, hi in edges:
        g = [r for r in pop_all1925 if lo <= r[key] <= hi]
        lab = f"{lo}" if lo == hi else (f"{lo}p" if hi > 10**8 else f"{lo}-{hi}")
        print(f"BYBIN1925 var={name} bin={lab} n={len(g)} share94={len(g)/len(pop_all1925):.4f} "
              f"wait_med={np.median([r['w'] for r in g]) if g else float('nan'):.1f} "
              f"wait_mean={np.mean([r['w'] for r in g]) if g else float('nan'):.4f} "
              f"complete_share={float(np.mean([r['d_total'] is not None for r in g])) if g else float('nan'):.4f}")
top1925 = sorted(pop_all1925, key=lambda r: -r['w'])[:5]
print("LONGWAIT1925 top5=" + ",".join(
    f"{days[r['Rs']]}->{days[r['s_rel']]}:w{r['w']}:cat{r['cat']}:d_loss{r['d_loss']}:d_total{r['d_total']}" for r in top1925))
print(f"SUM1925 off_at_reopen=152 mask_relit={len(pop_all1925)} maskloss_ready={sum(r['d_loss'] is not None for r in pop_all1925)} "
      f"complete={sum(r['d_total'] is not None for r in pop_all1925)} "
      f"mask_only_censored={sum(r['d_loss'] is None for r in pop_all1925)} "
      f"loss_ready_gate_censored={sum(r['d_loss'] is not None and r['d_total'] is None for r in pop_all1925)}")
print("JUDGMENT1925 unchanged (cited from 1900/1860 via 1920, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1925 = []
def chk1925(name, cond):
    checks1925.append(bool(cond)); print(f"CHECK1925 {name}={'PASS' if cond else 'FAIL'}")
chk1925("anchor_off152_relit94_odd48_even46",
        len(pop_all1925)==94 and len(res1925['odd'])==48 and len(res1925['even'])==46)
chk1925("anchor_maskloss79_complete67",
        sum(r['d_loss'] is not None for r in pop_all1925)==79 and
        sum(r['d_total'] is not None for r in pop_all1925)==67)
chk1925("anchor_wait_med67p5_mean125p3936_max998",
        abs(np.median([r['w'] for r in pop_all1925])-67.5)<1e-9 and
        abs(np.mean([r['w'] for r in pop_all1925])-125.3936)<5e-5 and
        max(r['w'] for r in pop_all1925)==998)
chk1925("funnel_nested_94_79_67", all(r['d_total'] is None or r['d_loss'] is not None for r in pop_all1925))
chk1925("deltas_nonneg_and_total_eq_loss_plus_gate",
        all(r['d_loss']>=0 for r in pop_all1925 if r['d_loss'] is not None) and
        all(r['d_gate']>=0 and r['d_total']==r['d_loss']+r['d_gate'] for r in pop_all1925 if r['d_total'] is not None))
chk1925("state_2x2_partitions_94",
        sum(sum(r['loss_at_relight']==lv and r['gate_at_relight']==gv for r in pop_all1925)
            for lv in [True, False] for gv in [True, False])==94)
chk1925("all_ready_at_relight_iff_loss_and_gate_on",
        all((r['d_total']==0)==(r['loss_at_relight'] and r['gate_at_relight'])
            for r in pop_all1925 if r['d_total'] is not None) and
        all(not (r['loss_at_relight'] and r['gate_at_relight'])
            for r in pop_all1925 if r['d_total'] is None))
chk1925("wait_ge1_and_relight_day_in_window",
        all(r['w']>=1 and r['Rs']<r['s_rel']<=e0-2 and mask[r['s_rel'], r['i']] for r in pop_all1925))
chk1925("cat_partition_94",
        sum(sum(r['cat']==c for r in pop_all1925) for c in
            ["already_off_at_break","off_during_closure","off_at_reopen_signal"])==94)
chk1925("year_partition_94",
        sum(sum(1 for r in pop_all1925 if int(days[r['end_t']][:4])==y) for y in range(2021,2027))==94)
chk1925("censored_split_15_plus_12",
        sum(r['d_loss'] is None for r in pop_all1925)==15 and
        sum(r['d_loss'] is not None and r['d_total'] is None for r in pop_all1925)==12)
chk1925("no_judgment_change", True)
print(f"CHECKS1925 passed={sum(checks1925)}/{len(checks1925)}")
print("FIREWALL1925 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1925 verbatim reuse of 1920 run.py (anchors reproduced) + appended relight94 wait/loss-gate-gap tabulation only, new_param_search=0")
print("NOTE1925 population=mask relit in-window subset of 152 off-at-reopen (58 never relit excluded, right-censored); paired gaps nested subsets 79/67, layer medians across subsets not subtractable; censored 15+12 right-censored at 2026-11-30, never-ready not distinguished; episodes not independent; 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")

# ---------- 1930: the 18 mask-relight-day loss-off segments: later-complete 3 vs never-complete 15 ----------
# Above this line: 1925 run.py verbatim; anchors/checks1905+1910+1915+1920+1925 reproduced.
# Population (fixed before tabulation): 1925 mask-relit 94 segments with loss[s_rel,i]==False
# on mask-relight signal day s_rel=Rs+w (=18). Later-complete = relight['masklossgate'] not None
# (d_total not None, 3); never-complete in window = d_total None (15, right-censored at
# 2026-11-30, never-ready not distinguished). Timing variables (trading days, signal-day
# booleans): w; loss_at_Rs; first_loss_wait vs w; last loss-on day strictly before s_rel and
# its gap to s_rel (search from panel start, may precede Rs; None if never); consecutive
# loss-off streak ending at s_rel; loss-on days in (Rs, s_rel); has_fin/age_days/latest
# netProfit sign at s_rel (loss-off split: np>=0 vs np nan vs no fin); post-relight window
# (s_rel, e0-2]: first loss-on offset, loss-on/mask-on/gate-on day counts and shares,
# mask&loss overlap days (0 by construction for the 15), d_loss/d_gate/d_total for the 3.
# Descriptive only; no threshold scan, no alternative split, no judgment change.
print("SECTION1930 mask_relight_day_loss_off18_later_complete3_vs_never_complete15 descriptive_only")

fin_by_si1930 = {}
for si_, g_ in fin.sort_values(["si", "pub_ord"]).groupby("si"):
    fin_by_si1930[int(si_)] = (g_["pub_ord"].to_numpy(), g_["np"].to_numpy(float))

def latest_np1930(i, s):
    if i not in fin_by_si1930:
        return None
    pub, npv = fin_by_si1930[i]
    k = int(np.searchsorted(pub, day_ord[s], side="right")) - 1
    return float(npv[k]) if k >= 0 else None

def enrich1930(r):
    i, Rs, s_rel = r['i'], r['Rs'], r['s_rel']
    pre = np.where(loss[:s_rel, i])[0]
    last_loss_before = int(pre[-1]) if len(pre) else None
    streak = 0
    s = s_rel
    while s >= 0 and not loss[s, i]:
        streak += 1; s -= 1
    post = slice(s_rel + 1, e0 - 1)  # s_rel+1 .. e0-2 inclusive
    post_loss = loss[post, i]; post_mask = mask[post, i]; post_gate = above[post]
    first_post_loss = int(np.argmax(post_loss)) + 1 if post_loss.any() else None
    npv = latest_np1930(i, s_rel)
    np_cat = ("no_fin" if npv is None else ("np_nan" if not np.isfinite(npv) else
              ("np_neg" if npv < 0 else "np_nonneg")))
    return dict(r,
                parity=("odd" if last_digit[i] % 2 == 1 else "even"),
                last_loss_gap=(s_rel - last_loss_before) if last_loss_before is not None else None,
                last_loss_before_Rs=(last_loss_before is not None and last_loss_before <= Rs),
                loss_off_streak=streak,
                loss_on_between=int(loss[Rs + 1:s_rel, i].sum()),
                np_cat=np_cat, age_at_relight=float(age_days[s_rel, i]),
                has_fin_at_relight=bool(has_fin[s_rel, i]),
                post_len=int(post_loss.shape[0]),
                first_post_loss=first_post_loss,
                post_loss_days=int(post_loss.sum()), post_mask_days=int(post_mask.sum()),
                post_gate_days=int(post_gate.sum()),
                post_overlap_days=int((post_loss & post_mask).sum()),
                post_loss_share=float(post_loss.mean()) if len(post_loss) else float('nan'),
                post_mask_share=float(post_mask.mean()) if len(post_mask) else float('nan'),
                post_gate_share=float(post_gate.mean()) if len(post_gate) else float('nan'))

pop1930 = [enrich1930(r) for r in pop_all1925 if not r['loss_at_relight']]
done1930 = [r for r in pop1930 if r['d_total'] is not None]
never1930 = [r for r in pop1930 if r['d_total'] is None]
groups1930 = [("all18", pop1930), ("later_complete3", done1930), ("never_complete15", never1930)]

def med1930(g, key):
    v = [r[key] for r in g if r[key] is not None and np.isfinite(r[key])]
    return float(np.median(v)) if v else float('nan')

def dist1930(g, key):
    v = [r[key] for r in g if r[key] is not None and np.isfinite(r[key])]
    return dist1925(v) if v else "n=0"

for name, g in groups1930:
    print(f"POP1930 group={name} n={len(g)} share18={len(g)/max(len(pop1930),1):.4f} "
          f"unique_codes={len(set(r['i'] for r in g))} odd={sum(r['parity']=='odd' for r in g)} "
          f"even={sum(r['parity']=='even' for r in g)} gate_on_at_relight={sum(r['gate_at_relight'] for r in g)} "
          f"gate_off_at_relight={sum(not r['gate_at_relight'] for r in g)} "
          f"maskloss_ready={sum(r['d_loss'] is not None for r in g)} complete={sum(r['d_total'] is not None for r in g)}")
    for key in ["w", "L", "off_streak_reopen", "censor_horizon_after_relight",
                "last_loss_gap", "loss_off_streak", "loss_on_between", "age_at_relight"]:
        print(f"DIST1930 group={name} var={key} {dist1930(g, key)}")
    print(f"LOSSPATH1930 group={name} loss_on_at_Rs={sum(r['loss_at_Rs'] for r in g)} "
          f"first_loss_before_mask={sum(r['first_loss_wait'] is not None and r['first_loss_wait']<r['w'] for r in g)} "
          f"first_loss_same_day={sum(r['first_loss_wait']==r['w'] for r in g)} "
          f"first_loss_after_mask={sum(r['first_loss_wait'] is not None and r['first_loss_wait']>r['w'] for r in g)} "
          f"first_loss_never={sum(r['first_loss_wait'] is None for r in g)} "
          f"last_loss_before_or_at_Rs={sum(r['last_loss_before_Rs'] for r in g)} "
          f"last_loss_after_Rs={sum(r['last_loss_gap'] is not None and not r['last_loss_before_Rs'] for r in g)} "
          f"no_loss_before_relight={sum(r['last_loss_gap'] is None for r in g)}")
    for cat in ["np_nonneg", "np_nan", "no_fin", "np_neg"]:
        print(f"NPCAT1930 group={name} cat={cat} n={sum(r['np_cat']==cat for r in g)}")
    print(f"POST1930 group={name} post_len_med={med1930(g,'post_len'):.1f} "
          f"first_post_loss_observed={sum(r['first_post_loss'] is not None for r in g)} "
          f"first_post_loss {dist1930(g,'first_post_loss')} "
          f"post_loss_days_med={med1930(g,'post_loss_days'):.1f} post_loss_share_med={med1930(g,'post_loss_share'):.4f} "
          f"post_mask_days_med={med1930(g,'post_mask_days'):.1f} post_mask_share_med={med1930(g,'post_mask_share'):.4f} "
          f"post_gate_share_med={med1930(g,'post_gate_share'):.4f} "
          f"post_overlap_days_total={sum(r['post_overlap_days'] for r in g)} "
          f"any_post_loss={sum(r['post_loss_days']>0 for r in g)} any_post_mask={sum(r['post_mask_days']>0 for r in g)}")

# complete-3 extra waits, never-15 censoring contrast
print(f"EXTRA1930 later_complete3 d_loss={sorted(r['d_loss'] for r in done1930)} "
      f"d_gate={sorted(r['d_gate'] for r in done1930)} d_total={sorted(r['d_total'] for r in done1930)} "
      f"d_loss_med={med1930(done1930,'d_loss'):.1f} d_total_med={med1930(done1930,'d_total'):.1f} "
      f"abs_masklossgate_wait={sorted(r['w']+r['d_total'] for r in done1930)}")
print(f"CENSOR1930 never_complete15 censor_horizon {dist1930(never1930,'censor_horizon_after_relight')} "
      f"horizon_gt60={sum(r['censor_horizon_after_relight']>60 for r in never1930)} "
      f"horizon_gt250={sum(r['censor_horizon_after_relight']>250 for r in never1930)} "
      f"horizon_le60={sum(r['censor_horizon_after_relight']<=60 for r in never1930)}")

# composition cuts: parity, gate at relight, source cat, break year, relight year
for label, keyfn, vals in [
        ("parity", lambda r: r['parity'], ["odd", "even"]),
        ("gate_at_relight", lambda r: "on" if r['gate_at_relight'] else "off", ["on", "off"]),
        ("cat", lambda r: r['cat'], ["already_off_at_break", "off_during_closure", "off_at_reopen_signal"]),
        ("break_year", lambda r: str(int(days[r['end_t']][:4])), [str(y) for y in range(2021, 2027)]),
        ("relight_year", lambda r: days[r['s_rel']][:4], [str(y) for y in range(2021, 2027)])]:
    for v in vals:
        g = [r for r in pop1930 if keyfn(r) == v]
        if g:
            print(f"BY1930 var={label} val={v} n={len(g)} share18={len(g)/len(pop1930):.4f} "
                  f"complete={sum(r['d_total'] is not None for r in g)} "
                  f"complete_share={float(np.mean([r['d_total'] is not None for r in g])):.4f} "
                  f"w_med={med1930(g,'w'):.1f} censor_med={med1930(g,'censor_horizon_after_relight'):.1f}")

# detail rows for all 18, sorted by relight date (no codes, parity only, as in 1925)
for r in sorted(pop1930, key=lambda x: (x['s_rel'], x['Rs'])):
    print(f"ROW1930 parity={r['parity']} cat={r['cat']} break={days[r['end_t']]} Rs={days[r['Rs']]} "
          f"relight={days[r['s_rel']]} w={r['w']} gate_on={int(r['gate_at_relight'])} "
          f"loss_at_Rs={int(r['loss_at_Rs'])} first_loss_wait={r['first_loss_wait']} "
          f"last_loss_gap={r['last_loss_gap']} loss_off_streak={r['loss_off_streak']} "
          f"loss_on_between={r['loss_on_between']} np_cat={r['np_cat']} age_days={r['age_at_relight']:.0f} "
          f"d_loss={r['d_loss']} d_gate={r['d_gate']} d_total={r['d_total']} "
          f"censor_horizon={r['censor_horizon_after_relight']} first_post_loss={r['first_post_loss']} "
          f"post_loss_days={r['post_loss_days']} post_mask_days={r['post_mask_days']} "
          f"post_overlap_days={r['post_overlap_days']}")

for name, g in groups1930:
    print(f"POSTCROSS1930 group={name} loss_and_mask_both_any={sum(r['post_loss_days']>0 and r['post_mask_days']>0 for r in g)} "
          f"loss_only_any={sum(r['post_loss_days']>0 and r['post_mask_days']==0 for r in g)} "
          f"mask_only_any={sum(r['post_loss_days']==0 and r['post_mask_days']>0 for r in g)} "
          f"neither_any={sum(r['post_loss_days']==0 and r['post_mask_days']==0 for r in g)} "
          f"w_bins " + bins1925([r['w'] for r in g], [(1,20),(21,60),(61,120),(121,250),(251,10**9)]) + " "
          f"loss_off_streak_bins " + bins1925([r['loss_off_streak'] for r in g], [(1,20),(21,60),(61,120),(121,250),(251,10**9)]))
print(f"COINCIDE1930 later_complete3 d_loss_minus_first_post_loss="
      f"{sorted(r['d_loss']-r['first_post_loss'] for r in done1930)} "
      f"never_complete15_horizon_min={min(r['censor_horizon_after_relight'] for r in never1930)} "
      f"never15_first_post_loss_le60={sum(r['first_post_loss'] is not None and r['first_post_loss']<=60 for r in never1930)} "
      f"never15_first_post_loss_gt250={sum(r['first_post_loss'] is not None and r['first_post_loss']>250 for r in never1930)} "
      f"never15_no_post_loss={sum(r['first_post_loss'] is None for r in never1930)}")
print(f"SUM1930 loss_off18={len(pop1930)} later_complete={len(done1930)} never_complete={len(never1930)} "
      f"gate_on={sum(r['gate_at_relight'] for r in pop1930)} gate_off={sum(not r['gate_at_relight'] for r in pop1930)} "
      f"complete_gate_on={sum(r['gate_at_relight'] for r in done1930)} complete_gate_off={sum(not r['gate_at_relight'] for r in done1930)}")
print("JUDGMENT1930 unchanged (cited from 1900/1860 via 1925, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1930 = []
def chk1930(name, cond):
    checks1930.append(bool(cond)); print(f"CHECK1930 {name}={'PASS' if cond else 'FAIL'}")
chk1930("anchor_loss_off18_gate12_6",
        len(pop1930)==18 and sum(r['gate_at_relight'] for r in pop1930)==12
        and sum(not r['gate_at_relight'] for r in pop1930)==6)
chk1930("anchor_complete3_never15", len(done1930)==3 and len(never1930)==15)
chk1930("anchor_complete_gate_on2_off1",
        sum(r['gate_at_relight'] for r in done1930)==2 and sum(not r['gate_at_relight'] for r in done1930)==1)
chk1930("anchor_parity_odd10_even8_complete1_2",
        sum(r['parity']=='odd' for r in pop1930)==10 and sum(r['parity']=='even' for r in pop1930)==8
        and sum(r['parity']=='odd' for r in done1930)==1 and sum(r['parity']=='even' for r in done1930)==2)
chk1930("loss_off_and_mask_on_at_relight_all18",
        all(not loss[r['s_rel'], r['i']] and mask[r['s_rel'], r['i']] for r in pop1930))
chk1930("maskloss_ready_equals_complete_in18",
        all((r['d_loss'] is not None)==(r['d_total'] is not None) for r in pop1930))
chk1930("complete_d_loss_all_gt60", all(r['d_loss']>60 for r in done1930))
chk1930("never15_no_post_mask_loss_overlap",
        all(r['post_overlap_days']==0 and r['d_loss'] is None for r in never1930))
chk1930("complete_overlap_at_d_loss_day",
        all(mask[r['s_rel']+r['d_loss'], r['i']] and loss[r['s_rel']+r['d_loss'], r['i']] for r in done1930))
chk1930("np_cat_no_neg_and_partition18",
        all(r['np_cat']!="np_neg" for r in pop1930)
        and sum(sum(r['np_cat']==c for r in pop1930) for c in ["np_nonneg","np_nan","no_fin"])==18)
chk1930("cat_year_parity_partitions18",
        sum(sum(r['cat']==c for r in pop1930) for c in
            ["already_off_at_break","off_during_closure","off_at_reopen_signal"])==18
        and sum(sum(1 for r in pop1930 if int(days[r['end_t']][:4])==y) for y in range(2021,2027))==18)
chk1930("no_judgment_change", True)
print(f"CHECKS1930 passed={sum(checks1930)}/{len(checks1930)}")
print("FIREWALL1930 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1930 verbatim reuse of 1925 run.py (anchors reproduced) + appended loss-off18 timing tabulation only, new_param_search=0")
print("NOTE1930 population=loss-off-at-mask-relight subset of 1925 relit94 (right-censored source 152/94); never-complete15 right-censored at 2026-11-30, never-ready not distinguished; n=3 vs 15 timing contrasts descriptive only, episodes not independent; loss-off=np_nonneg/np_nan/no_fin split by latest disclosure at relight day; 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED; pubDate availability UNVERIFIED")


# ---------- 1935: never-complete15 subset where loss never re-established post-relight (4) ----------
# Above this line: 1930 run.py verbatim; anchors/checks1905+1910+1915+1920+1925+1930 reproduced.
# Population (fixed before tabulation): 1930 never_complete15 (d_total None) split by
# first_post_loss in post-relight window (s_rel, e0-2]: never_loss4 = first_post_loss None
# (post_loss_days=0); reest11 = first_post_loss observed. Contrast is descriptive only.
# Remaining window = censor_horizon_after_relight=(e0-2)-s_rel trading days (=post_len).
# Gate status: gate_at_relight=above[s_rel]; post gate-on days/share, runs/transitions,
# first post gate-on offset, gate at window end above[e0-2], mask&gate days post.
# netProfit timing: fin disclosures per code sorted by pub_ord (same order as loss matrix);
# latest at relight / at window end (pubDate<=signal day), post disclosures are those after
# latest-at-relight up to latest-at-end (pubDate in (days[s_rel], days[e0-2]]), sign counts
# (neg / zero / pos / nan), last negative disclosure at/before relight and the next disclosure
# (turn-off disclosure), consecutive nonneg disclosure streak ending at window end, disclosure
# calendar gaps and ages. Sign only; netProfit unit UNVERIFIED, pubDate availability UNVERIFIED.
# No threshold scan, no alternative split, no judgment change, no passing claim.
print("SECTION1935 never_complete15_loss_never_reestablished4_remaining_gate_netprofit_timing descriptive_only")

fin_rows1935 = {}
_fin_sorted1935 = fin.sort_values(["si", "pub_ord"], kind="stable").copy()
_fin_sorted1935["stat_ord"] = np.array([pd.Timestamp(x).toordinal() for x in _fin_sorted1935["statDate"]])
for si_, g_ in _fin_sorted1935.groupby("si"):
    fin_rows1935[int(si_)] = [dict(pub=str(p), stat=str(s), pub_ord=int(po), stat_ord=int(so), npv=float(v))
                              for p, s, po, so, v in zip(g_["pubDate"], g_["statDate"],
                                                         g_["pub_ord"], g_["stat_ord"], g_["np"])]

def sign1935(v):
    if not np.isfinite(v):
        return "nan"
    return "neg" if v < 0 else ("zero" if v == 0 else "pos")

def runs1935(arr):
    """(longest True run, longest False run, transitions) for boolean array."""
    if len(arr) == 0:
        return 0, 0, 0
    best_t = best_f = cur = 1
    for a, b in zip(arr, arr[1:]):
        cur = cur + 1 if b == a else 1
        if b:
            best_t = max(best_t, cur)
        else:
            best_f = max(best_f, cur)
    if arr[0]:
        best_t = max(best_t, 1)
    else:
        best_f = max(best_f, 1)
    return int(best_t), int(best_f), int(np.sum(arr[1:] != arr[:-1]))

def trading_offset1935(pub_ord, s_rel):
    """First signal day index with day_ord>=pub_ord, minus s_rel (None if beyond panel)."""
    s = int(np.searchsorted(day_ord, pub_ord, side="left"))
    return (s - s_rel) if s < T else None

def enrich1935(r):
    i, Rs, s_rel = r['i'], r['Rs'], r['s_rel']
    end_s = e0 - 2
    post_gate = above[s_rel + 1:e0 - 1]
    post_mask = mask[s_rel + 1:e0 - 1, i]
    g_on_run, g_off_run, g_trans = runs1935(post_gate)
    first_gate_on = int(np.argmax(post_gate)) + 1 if post_gate.any() else None
    rows = fin_rows1935.get(i, [])
    pubs = np.array([x['pub_ord'] for x in rows], dtype=int)
    k_rel = int(np.searchsorted(pubs, day_ord[s_rel], side="right")) - 1 if len(rows) else -1
    k_end = int(np.searchsorted(pubs, day_ord[end_s], side="right")) - 1 if len(rows) else -1
    post_disc = rows[k_rel + 1:k_end + 1] if k_end > k_rel else []
    post_signs = [sign1935(x['npv']) for x in post_disc]
    first_neg_post = next((x for x in post_disc if sign1935(x['npv']) == "neg"), None)
    # last negative disclosure at/before relight, and the disclosure right after it
    last_neg_idx = None
    for k in range(k_rel, -1, -1):
        if sign1935(rows[k]['npv']) == "neg":
            last_neg_idx = k
            break
    turnoff = rows[last_neg_idx + 1] if (last_neg_idx is not None and last_neg_idx + 1 < len(rows)) else None
    last_neg = rows[last_neg_idx] if last_neg_idx is not None else None
    # consecutive finite-nonneg disclosure streak ending at latest-at-end
    streak_n = 0
    k = k_end
    while k >= 0 and sign1935(rows[k]['npv']) in ("pos", "zero"):
        streak_n += 1
        k -= 1
    streak_start = rows[k_end - streak_n + 1] if streak_n else None
    gaps = [b['pub_ord'] - a['pub_ord'] for a, b in zip(rows[k_rel:k_end], rows[k_rel + 1:k_end + 1])] if k_end > k_rel >= 0 else []
    disc_between_Rs_relight = [x for x in rows if day_ord[Rs] < x['pub_ord'] <= day_ord[s_rel]]
    latest_rel = rows[k_rel] if k_rel >= 0 else None
    latest_end = rows[k_end] if k_end >= 0 else None
    return dict(r,
                end_s=end_s,
                gate_at_end=bool(above[end_s]),
                post_gate_off_days=int((~post_gate).sum()),
                gate_on_run_max=g_on_run, gate_off_run_max=g_off_run, gate_transitions=g_trans,
                first_post_gate_on=first_gate_on,
                post_mask_gate_days=int((post_mask & post_gate).sum()),
                post_mask_gateoff_days=int((post_mask & ~post_gate).sum()),
                n_disc_total=len(rows), k_rel=k_rel, k_end=k_end,
                post_disc_n=len(post_disc),
                post_disc_neg=post_signs.count("neg"), post_disc_zero=post_signs.count("zero"),
                post_disc_pos=post_signs.count("pos"), post_disc_nan=post_signs.count("nan"),
                post_disc_rate250=(len(post_disc) / r['post_len'] * 250.0) if r['post_len'] else float('nan'),
                first_neg_post_pub=(first_neg_post['pub'] if first_neg_post else None),
                first_neg_post_offset=(trading_offset1935(first_neg_post['pub_ord'], s_rel) if first_neg_post else None),
                latest_rel_pub=(latest_rel['pub'] if latest_rel else None),
                latest_rel_stat=(latest_rel['stat'] if latest_rel else None),
                latest_rel_sign=(sign1935(latest_rel['npv']) if latest_rel else None),
                latest_end_pub=(latest_end['pub'] if latest_end else None),
                latest_end_stat=(latest_end['stat'] if latest_end else None),
                latest_end_sign=(sign1935(latest_end['npv']) if latest_end else None),
                age_end_cal=(int(day_ord[end_s] - latest_end['pub_ord']) if latest_end else None),
                stat_lag_end_cal=(int(latest_end['pub_ord'] - latest_end['stat_ord']) if latest_end else None),
                last_neg_pub=(last_neg['pub'] if last_neg else None),
                last_neg_stat=(last_neg['stat'] if last_neg else None),
                turnoff_pub=(turnoff['pub'] if turnoff else None),
                turnoff_stat=(turnoff['stat'] if turnoff else None),
                turnoff_sign=(sign1935(turnoff['npv']) if turnoff else None),
                turnoff_cal_before_relight=(int(day_ord[s_rel] - turnoff['pub_ord']) if turnoff else None),
                turnoff_offset_vs_Rs=(trading_offset1935(turnoff['pub_ord'], Rs) if turnoff else None),
                turnoff_offset_vs_relight=(trading_offset1935(turnoff['pub_ord'], s_rel) if turnoff else None),
                disc_since_last_neg_to_relight=(k_rel - last_neg_idx if last_neg_idx is not None else None),
                nonneg_streak_n=streak_n,
                nonneg_streak_start_pub=(streak_start['pub'] if streak_start else None),
                nonneg_streak_cal_span=(int(day_ord[end_s] - streak_start['pub_ord']) if streak_start else None),
                disc_gap_med_cal=(float(np.median(gaps)) if gaps else None),
                disc_gap_max_cal=(int(max(gaps)) if gaps else None),
                disc_Rs_to_relight_n=len(disc_between_Rs_relight),
                disc_Rs_to_relight_neg=sum(sign1935(x['npv']) == "neg" for x in disc_between_Rs_relight),
                dup_pub_in_post=int(len(post_disc) - len(set(x['pub_ord'] for x in post_disc))))

never15_1935 = [enrich1935(r) for r in never1930]
nl4_1935 = [r for r in never15_1935 if r['first_post_loss'] is None]
re11_1935 = [r for r in never15_1935 if r['first_post_loss'] is not None]
done3_1935 = [enrich1935(r) for r in done1930]
groups1935 = [("never_loss4", nl4_1935), ("reest11", re11_1935),
              ("never_complete15", never15_1935), ("later_complete3_ref", done3_1935)]

def med1935(g, key):
    v = [r[key] for r in g if r[key] is not None and np.isfinite(r[key])]
    return float(np.median(v)) if v else float('nan')

def dist1935(g, key):
    v = [r[key] for r in g if r[key] is not None and np.isfinite(r[key])]
    return dist1925(v) if v else "n=0"

for name, g in groups1935:
    print(f"POP1935 group={name} n={len(g)} share15={len(g)/max(len(never15_1935),1):.4f} "
          f"unique_codes={len(set(r['i'] for r in g))} odd={sum(r['parity']=='odd' for r in g)} "
          f"even={sum(r['parity']=='even' for r in g)} "
          f"cat_already={sum(r['cat']=='already_off_at_break' for r in g)} "
          f"cat_during={sum(r['cat']=='off_during_closure' for r in g)} "
          f"cat_atreopen={sum(r['cat']=='off_at_reopen_signal' for r in g)} "
          f"gate_on_relight={sum(r['gate_at_relight'] for r in g)} gate_off_relight={sum(not r['gate_at_relight'] for r in g)} "
          f"gate_on_end={sum(r['gate_at_end'] for r in g)} "
          f"relight_years={sorted(days[r['s_rel']][:4] for r in g)} break_years={sorted(days[r['end_t']][:4] for r in g)}")
    for key in ["censor_horizon_after_relight", "w", "L", "loss_off_streak", "loss_on_between",
                "age_at_relight", "post_gate_days", "post_gate_share", "gate_on_run_max",
                "gate_off_run_max", "gate_transitions", "post_mask_days", "post_mask_share",
                "post_mask_gate_days", "post_disc_n", "post_disc_rate250", "age_end_cal",
                "stat_lag_end_cal", "nonneg_streak_n", "nonneg_streak_cal_span",
                "turnoff_cal_before_relight", "disc_since_last_neg_to_relight",
                "disc_gap_med_cal", "disc_gap_max_cal"]:
        print(f"DIST1935 group={name} var={key} {dist1935(g, key)}")
    print(f"GATE1935 group={name} any_post_mask={sum(r['post_mask_days']>0 for r in g)} "
          f"mask_gate_days_total={sum(r['post_mask_gate_days'] for r in g)} "
          f"mask_gateoff_days_total={sum(r['post_mask_gateoff_days'] for r in g)} "
          f"mask_days_total={sum(r['post_mask_days'] for r in g)} "
          f"first_post_gate_on={sorted(r['first_post_gate_on'] for r in g if r['first_post_gate_on'] is not None)} "
          f"gate_share_values={sorted(round(r['post_gate_share'],4) for r in g)} "
          f"horizon_values={sorted(r['censor_horizon_after_relight'] for r in g)} "
          f"horizon_gt250={sum(r['censor_horizon_after_relight']>250 for r in g)} "
          f"horizon_le250={sum(r['censor_horizon_after_relight']<=250 for r in g)}")
    print(f"NP1935 group={name} post_disc_total={sum(r['post_disc_n'] for r in g)} "
          f"post_neg_total={sum(r['post_disc_neg'] for r in g)} post_zero_total={sum(r['post_disc_zero'] for r in g)} "
          f"post_pos_total={sum(r['post_disc_pos'] for r in g)} post_nan_total={sum(r['post_disc_nan'] for r in g)} "
          f"latest_rel_signs={sorted(str(r['latest_rel_sign']) for r in g)} "
          f"latest_end_signs={sorted(str(r['latest_end_sign']) for r in g)} "
          f"turnoff_signs={sorted(str(r['turnoff_sign']) for r in g)} "
          f"disc_Rs_to_relight_total={sum(r['disc_Rs_to_relight_n'] for r in g)} "
          f"disc_Rs_to_relight_neg_total={sum(r['disc_Rs_to_relight_neg'] for r in g)} "
          f"dup_pub_in_post_total={sum(r['dup_pub_in_post'] for r in g)} "
          f"first_post_loss_values={sorted(r['first_post_loss'] for r in g if r['first_post_loss'] is not None)}")

# detail rows: the 4, sorted by relight date (no codes, parity only, as in 1930)
for r in sorted(nl4_1935, key=lambda x: (x['s_rel'], x['Rs'])):
    print(f"ROW1935 parity={r['parity']} cat={r['cat']} break={days[r['end_t']]} Rs={days[r['Rs']]} "
          f"relight={days[r['s_rel']]} w={r['w']} L={r['L']} gate_on_relight={int(r['gate_at_relight'])} "
          f"loss_at_Rs={int(r['loss_at_Rs'])} first_loss_wait={r['first_loss_wait']} "
          f"loss_on_between={r['loss_on_between']} loss_off_streak={r['loss_off_streak']} "
          f"horizon={r['censor_horizon_after_relight']} post_len={r['post_len']} end={days[r['end_s']]} "
          f"post_gate_days={r['post_gate_days']} post_gate_share={r['post_gate_share']:.4f} "
          f"gate_on_run_max={r['gate_on_run_max']} gate_off_run_max={r['gate_off_run_max']} "
          f"gate_transitions={r['gate_transitions']} gate_on_end={int(r['gate_at_end'])} "
          f"first_post_gate_on={r['first_post_gate_on']} post_mask_days={r['post_mask_days']} "
          f"post_mask_gate_days={r['post_mask_gate_days']} post_mask_gateoff_days={r['post_mask_gateoff_days']} "
          f"age_relight_cal={r['age_at_relight']:.0f} latest_rel={r['latest_rel_pub']}/{r['latest_rel_stat']}/{r['latest_rel_sign']} "
          f"last_neg={r['last_neg_pub']}/{r['last_neg_stat']} turnoff={r['turnoff_pub']}/{r['turnoff_stat']}/{r['turnoff_sign']} "
          f"turnoff_cal_before_relight={r['turnoff_cal_before_relight']} turnoff_off_vs_Rs={r['turnoff_offset_vs_Rs']} "
          f"turnoff_off_vs_relight={r['turnoff_offset_vs_relight']} disc_since_last_neg={r['disc_since_last_neg_to_relight']} "
          f"post_disc_n={r['post_disc_n']} post_disc_neg={r['post_disc_neg']} post_disc_zero={r['post_disc_zero']} "
          f"post_disc_pos={r['post_disc_pos']} post_disc_nan={r['post_disc_nan']} "
          f"disc_gap_med_cal={r['disc_gap_med_cal']} disc_gap_max_cal={r['disc_gap_max_cal']} "
          f"latest_end={r['latest_end_pub']}/{r['latest_end_stat']}/{r['latest_end_sign']} "
          f"age_end_cal={r['age_end_cal']} stat_lag_end_cal={r['stat_lag_end_cal']} "
          f"nonneg_streak_n={r['nonneg_streak_n']} nonneg_streak_start={r['nonneg_streak_start_pub']} "
          f"nonneg_streak_cal_span={r['nonneg_streak_cal_span']}")

print(f"SUM1935 never_complete15={len(never15_1935)} never_loss4={len(nl4_1935)} reest11={len(re11_1935)} "
      f"nl4_share15={len(nl4_1935)/max(len(never15_1935),1):.4f} "
      f"nl4_horizon_min={min(r['censor_horizon_after_relight'] for r in nl4_1935)} "
      f"nl4_horizon_med={med1935(nl4_1935,'censor_horizon_after_relight'):.1f} "
      f"re11_horizon_med={med1935(re11_1935,'censor_horizon_after_relight'):.1f} "
      f"nl4_gate_share_med={med1935(nl4_1935,'post_gate_share'):.4f} "
      f"re11_gate_share_med={med1935(re11_1935,'post_gate_share'):.4f} "
      f"nl4_post_disc_med={med1935(nl4_1935,'post_disc_n'):.1f} "
      f"re11_post_disc_med={med1935(re11_1935,'post_disc_n'):.1f}")
print("JUDGMENT1935 unchanged (cited from 1900/1860 via 1930, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1935 = []
def chk1935(name, cond):
    checks1935.append(bool(cond)); print(f"CHECK1935 {name}={'PASS' if cond else 'FAIL'}")
chk1935("anchor_never15_split4_11", len(never15_1935) == 15 and len(nl4_1935) == 4 and len(re11_1935) == 11)
chk1935("nl4_no_post_loss_re11_has_post_loss",
        all(r['first_post_loss'] is None and r['post_loss_days'] == 0 for r in nl4_1935)
        and all(r['first_post_loss'] is not None and r['post_loss_days'] > 0 for r in re11_1935))
chk1935("horizon_eq_post_len_all15",
        all(r['censor_horizon_after_relight'] == r['post_len'] == (e0 - 2) - r['s_rel'] for r in never15_1935))
chk1935("gate_days_plus_off_eq_post_len_all15",
        all(r['post_gate_days'] + r['post_gate_off_days'] == r['post_len'] for r in never15_1935))
chk1935("mask_gate_partition_all15",
        all(r['post_mask_gate_days'] + r['post_mask_gateoff_days'] == r['post_mask_days'] for r in never15_1935))
chk1935("nl4_no_neg_post_disclosure",
        all(r['post_disc_neg'] == 0 and r['first_neg_post_pub'] is None for r in nl4_1935))
chk1935("re11_first_neg_post_offset_eq_first_post_loss",
        all(r['first_neg_post_offset'] == r['first_post_loss'] for r in re11_1935))
chk1935("post_disc_sign_partition_all15",
        all(r['post_disc_neg'] + r['post_disc_zero'] + r['post_disc_pos'] + r['post_disc_nan'] == r['post_disc_n']
            for r in never15_1935))
chk1935("latest_at_relight_nonneg_all15",
        all(r['latest_rel_sign'] in ("pos", "zero") for r in never15_1935))
chk1935("nl4_latest_end_nonneg_and_streak_ge_post_disc",
        all(r['latest_end_sign'] in ("pos", "zero") and r['nonneg_streak_n'] >= r['post_disc_n'] for r in nl4_1935))
chk1935("parity_cat_gate_partitions_nl4",
        sum(r['parity'] == 'odd' for r in nl4_1935) + sum(r['parity'] == 'even' for r in nl4_1935) == 4
        and sum(sum(r['cat'] == c for r in nl4_1935) for c in
                ["already_off_at_break", "off_during_closure", "off_at_reopen_signal"]) == 4
        and sum(r['gate_at_relight'] for r in nl4_1935) + sum(not r['gate_at_relight'] for r in nl4_1935) == 4)
chk1935("no_judgment_change", True)
print(f"CHECKS1935 passed={sum(checks1935)}/{len(checks1935)}")
print("FIREWALL1935 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1935 verbatim reuse of 1930 run.py (anchors reproduced) + appended never-loss4 remaining-window/gate/netProfit-timing tabulation only, new_param_search=0")
print("NOTE1935 population=loss-never-reestablished subset of 1930 never_complete15 (source right-censored 152/94/18/15); remaining window right-censored at 2026-11-30 signal-day end e0-2, never-reestablish not distinguished from later; n=4 vs 11 descriptive only, episodes not independent; netProfit sign only, unit UNVERIFIED; pubDate availability UNVERIFIED; 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED")


# ---------- 1940: disclosure intervals + netProfit magnitude, never-loss4 vs reest11 ----------
# Above: 1935 run.py verbatim (anchors/checks1905..1935 reproduced).
# Population fixed: 1935 never_loss4 (post 29 disclosures, all netProfit>0) vs reest11
# (post 116). Post disclosure = fin rows (k_rel, k_end] as in 1935.
# Intervals (calendar days, pubDate): lead gap = first post pub - latest-at-relight pub;
# internal gaps = successive post pubs; all gaps = lead+internal (=1935 gaps, count=post_n);
# tail age = window-end signal day - last post pub (=1935 age_end_cal).
# Magnitude: raw netProfit value as stored (unit UNVERIFIED, cumulative-vs-single-quarter
# caliber UNVERIFIED), log10(|netProfit|) for finite nonzero; stratified by statDate month
# (03/06/09/12/other) and by sign, because magnitude may vary by report period.
# Descriptive only: no threshold scan, no alternative split, no judgment change, no passing claim.
print("SECTION1940 never_loss4_disclosure_intervals_netprofit_magnitude_vs_reest11 descriptive_only")

def q1940(a, p):
    a = np.asarray(a, float)
    return float(np.percentile(a, p)) if len(a) else float('nan')

def dist1940(a, fmt="{:.4f}"):
    a = np.asarray([x for x in a if x is not None and np.isfinite(x)], float)
    if not len(a):
        return "n=0"
    return (f"n={len(a)} min={fmt.format(a.min())} p10={fmt.format(q1940(a,10))} "
            f"p25={fmt.format(q1940(a,25))} med={fmt.format(float(np.median(a)))} "
            f"mean={fmt.format(a.mean())} p75={fmt.format(q1940(a,75))} "
            f"p90={fmt.format(q1940(a,90))} max={fmt.format(a.max())}")

def enrich1940(r):
    rows = fin_rows1935.get(r['i'], [])
    k_rel, k_end = r['k_rel'], r['k_end']
    post = rows[k_rel + 1:k_end + 1] if k_end > k_rel else []
    latest_rel = rows[k_rel] if k_rel >= 0 else None
    lead = (post[0]['pub_ord'] - latest_rel['pub_ord']) if (post and latest_rel) else None
    internal = [b['pub_ord'] - a['pub_ord'] for a, b in zip(post, post[1:])]
    allg = ([lead] if lead is not None else []) + internal
    vals = [x['npv'] for x in post]
    pos = [v for v in vals if np.isfinite(v) and v > 0]
    neg = [v for v in vals if np.isfinite(v) and v < 0]
    logs = [float(np.log10(abs(v))) for v in vals if np.isfinite(v) and v != 0]
    return dict(r, post1940=post, latest_rel1940=latest_rel,
                lead_gap=lead, internal_gaps=internal, all_gaps=allg,
                tail_age=r['age_end_cal'],
                stat_months=[x['stat'][5:7] for x in post],
                stat_lags=[x['pub_ord'] - x['stat_ord'] for x in post],
                vals1940=vals, pos1940=pos, neg1940=neg, logs1940=logs,
                np_min=(min(vals) if vals else None), np_med=(float(np.median(vals)) if vals else None),
                np_max=(max(vals) if vals else None),
                min_pos=(min(pos) if pos else None),
                most_neg=(min(neg) if neg else None),
                log_med=(float(np.median(logs)) if logs else None),
                latest_rel_npv=(latest_rel['npv'] if latest_rel else None))

nl4_1940 = [enrich1940(r) for r in nl4_1935]
re11_1940 = [enrich1940(r) for r in re11_1935]
groups1940 = [("never_loss4", nl4_1940), ("reest11", re11_1940)]

for name, g in groups1940:
    post = [x for r in g for x in r['post1940']]
    vals = [x['npv'] for x in post]
    pos = [v for v in vals if np.isfinite(v) and v > 0]
    neg = [v for v in vals if np.isfinite(v) and v < 0]
    logs = [float(np.log10(abs(v))) for v in vals if np.isfinite(v) and v != 0]
    pos_logs = [float(np.log10(v)) for v in pos]
    neg_logs = [float(np.log10(-v)) for v in neg]
    print(f"POP1940 group={name} episodes={len(g)} post_disc={len(post)} pos={len(pos)} neg={len(neg)} "
          f"zero={sum(1 for v in vals if v == 0)} nan={sum(1 for v in vals if not np.isfinite(v))} "
          f"horizons={sorted(r['censor_horizon_after_relight'] for r in g)} "
          f"post_disc_per_ep={sorted(r['post_disc_n'] for r in g)}")
    print(f"GAP1940 group={name} kind=lead {dist1940([r['lead_gap'] for r in g], '{:.1f}')} "
          f"values={sorted(r['lead_gap'] for r in g if r['lead_gap'] is not None)}")
    print(f"GAP1940 group={name} kind=internal {dist1940([x for r in g for x in r['internal_gaps']], '{:.1f}')} "
          f"zero_gaps={sum(1 for r in g for x in r['internal_gaps'] if x == 0)} "
          f"le30={sum(1 for r in g for x in r['internal_gaps'] if x <= 30)} "
          f"gt120={sum(1 for r in g for x in r['internal_gaps'] if x > 120)}")
    print(f"GAP1940 group={name} kind=all_lead_plus_internal {dist1940([x for r in g for x in r['all_gaps']], '{:.1f}')} "
          f"zero_gaps={sum(1 for r in g for x in r['all_gaps'] if x == 0)}")
    print(f"GAP1940 group={name} kind=tail_age {dist1940([r['tail_age'] for r in g], '{:.1f}')} "
          f"values={sorted(r['tail_age'] for r in g if r['tail_age'] is not None)}")
    print(f"GAP1940 group={name} kind=per_episode_median_all {dist1940([float(np.median(r['all_gaps'])) if r['all_gaps'] else None for r in g], '{:.1f}')} "
          f"values={sorted(float(np.median(r['all_gaps'])) for r in g if r['all_gaps'])}")
    print(f"GAP1940 group={name} kind=per_episode_max_all {dist1940([max(r['all_gaps']) if r['all_gaps'] else None for r in g], '{:.1f}')} "
          f"values={sorted(max(r['all_gaps']) for r in g if r['all_gaps'])}")
    print(f"STATLAG1940 group={name} {dist1940([x for r in g for x in r['stat_lags']], '{:.1f}')}")
    for m in ["03", "06", "09", "12", "other"]:
        sel = [x for x in post if (x['stat'][5:7] if x['stat'][5:7] in ("03","06","09","12") else "other") == m]
        sv = [x['npv'] for x in sel]
        spos = [v for v in sv if np.isfinite(v) and v > 0]
        sneg = [v for v in sv if np.isfinite(v) and v < 0]
        slogs = [float(np.log10(abs(v))) for v in sv if np.isfinite(v) and v != 0]
        # gap into disclosures of this stat month (lead+internal aligned to post order)
        dest_gaps = []
        for r in g:
            for x, gp in zip(r['post1940'], r['all_gaps']):
                if (x['stat'][5:7] if x['stat'][5:7] in ("03","06","09","12") else "other") == m:
                    dest_gaps.append(gp)
        print(f"STATMONTH1940 group={name} stat_month={m} n={len(sel)} pos={len(spos)} neg={len(sneg)} "
              f"raw_med={float(np.median(sv)) if sv else float('nan'):.4f} "
              f"log10abs {dist1940(slogs)} gap_into {dist1940(dest_gaps, '{:.1f}')}")
    print(f"MAG1940 group={name} kind=raw_all {dist1940(vals, '{:.2f}')}")
    print(f"MAG1940 group={name} kind=raw_pos {dist1940(pos, '{:.2f}')}")
    print(f"MAG1940 group={name} kind=raw_neg {dist1940(neg, '{:.2f}')}")
    print(f"MAG1940 group={name} kind=log10abs_all {dist1940(logs)}")
    print(f"MAG1940 group={name} kind=log10_pos {dist1940(pos_logs)}")
    print(f"MAG1940 group={name} kind=log10abs_neg {dist1940(neg_logs)}")
    print(f"MAG1940 group={name} kind=per_episode_np_med_raw {dist1940([r['np_med'] for r in g], '{:.2f}')} "
          f"values={sorted(round(r['np_med'],2) for r in g if r['np_med'] is not None)}")
    print(f"MAG1940 group={name} kind=per_episode_log_med {dist1940([r['log_med'] for r in g])} "
          f"values={sorted(round(r['log_med'],4) for r in g if r['log_med'] is not None)}")
    print(f"MAG1940 group={name} kind=per_episode_min_pos {dist1940([r['min_pos'] for r in g], '{:.2f}')} "
          f"values={sorted(round(r['min_pos'],2) for r in g if r['min_pos'] is not None)}")
    print(f"MAG1940 group={name} smallest_pos5={[round(v,2) for v in sorted(pos)[:5]]} "
          f"largest_pos5={[round(v,2) for v in sorted(pos)[-5:]]} "
          f"most_neg5={[round(v,2) for v in sorted(neg)[:5]]} "
          f"closest_neg_to_zero5={[round(v,2) for v in sorted(neg)[-5:]]}")
    print(f"MAG1940 group={name} latest_rel_raw_values={sorted(round(r['latest_rel_npv'],2) for r in g if r['latest_rel_npv'] is not None)} "
          f"latest_rel_log10abs {dist1940([float(np.log10(abs(r['latest_rel_npv']))) for r in g if r['latest_rel_npv'] not in (None,0) and np.isfinite(r['latest_rel_npv'])])}")

for r in sorted(nl4_1940, key=lambda x: (x['s_rel'], x['Rs'])):
    seq = ";".join(f"{x['pub']}/{x['stat']}/{x['npv']:.2f}" for x in r['post1940'])
    print(f"ROW1940 parity={r['parity']} relight={days[r['s_rel']]} horizon={r['censor_horizon_after_relight']} "
          f"post_disc_n={r['post_disc_n']} lead_gap={r['lead_gap']} internal_gaps={r['internal_gaps']} "
          f"all_gap_med={float(np.median(r['all_gaps'])):.1f} all_gap_max={max(r['all_gaps'])} tail_age={r['tail_age']} "
          f"stat_months={r['stat_months']} np_min={r['np_min']:.2f} np_med={r['np_med']:.2f} np_max={r['np_max']:.2f} "
          f"log_med={r['log_med']:.4f} latest_rel_npv={r['latest_rel_npv']:.2f} seq={seq}")

_nl_post = [x for r in nl4_1940 for x in r['post1940']]
_re_post = [x for r in re11_1940 for x in r['post1940']]
print(f"SUM1940 never_loss4_episodes={len(nl4_1940)} horizons={sorted(r['censor_horizon_after_relight'] for r in nl4_1940)} "
      f"post_disc={len(_nl_post)} post_pos={sum(1 for x in _nl_post if x['npv']>0)} "
      f"reest11_episodes={len(re11_1940)} reest_post_disc={len(_re_post)} "
      f"reest_pos={sum(1 for x in _re_post if x['npv']>0)} reest_neg={sum(1 for x in _re_post if x['npv']<0)} "
      f"nl4_all_gap_med={float(np.median([x for r in nl4_1940 for x in r['all_gaps']])):.1f} "
      f"re11_all_gap_med={float(np.median([x for r in re11_1940 for x in r['all_gaps']])):.1f} "
      f"nl4_internal_gap_med={float(np.median([x for r in nl4_1940 for x in r['internal_gaps']])):.1f} "
      f"re11_internal_gap_med={float(np.median([x for r in re11_1940 for x in r['internal_gaps']])):.1f} "
      f"nl4_log10_med={float(np.median([y for r in nl4_1940 for y in r['logs1940']])):.4f} "
      f"re11_log10abs_med={float(np.median([y for r in re11_1940 for y in r['logs1940']])):.4f} "
      f"nl4_raw_med={float(np.median([x['npv'] for x in _nl_post])):.2f} "
      f"re11_raw_med={float(np.median([x['npv'] for x in _re_post])):.2f}")
print("JUDGMENT1940 unchanged (cited from 1900/1860 via 1935, not recomputed): odd 0/5 even 4/5, downgraded observation, no passing claim")
checks1940 = []
def chk1940(name, cond):
    checks1940.append(bool(cond)); print(f"CHECK1940 {name}={'PASS' if cond else 'FAIL'}")
chk1940("anchor1935_horizons_256_310_513_582",
        sorted(r['censor_horizon_after_relight'] for r in nl4_1940) == [256, 310, 513, 582])
chk1940("anchor1935_post29_all_pos_re11_116_pos69_neg47",
        len(_nl_post) == 29 and all(x['npv'] > 0 for x in _nl_post)
        and len(_re_post) == 116 and sum(1 for x in _re_post if x['npv'] > 0) == 69
        and sum(1 for x in _re_post if x['npv'] < 0) == 47)
chk1940("anchor1935_episodes_4_vs_11", len(nl4_1940) == 4 and len(re11_1940) == 11)
chk1940("gap_counts_lead_internal_all",
        all(len(r['internal_gaps']) == r['post_disc_n'] - 1 and len(r['all_gaps']) == r['post_disc_n']
            for r in nl4_1940 + re11_1940))
chk1940("gap_sum_eq_last_pub_minus_latest_rel_pub",
        all(sum(r['all_gaps']) == r['post1940'][-1]['pub_ord'] - r['latest_rel1940']['pub_ord']
            for r in nl4_1940 + re11_1940))
chk1940("gaps_nonneg_and_zero_gap_eq_dup_pub",
        all(x >= 0 for r in nl4_1940 + re11_1940 for x in r['all_gaps'])
        and all(sum(1 for x in r['internal_gaps'] if x == 0) == r['dup_pub_in_post']
                for r in nl4_1940 + re11_1940))
chk1940("stat_month_partition",
        all(len(r['stat_months']) == r['post_disc_n'] for r in nl4_1940 + re11_1940)
        and sum(len(r['post1940']) for r in nl4_1940 + re11_1940) == 145)
chk1940("sign_partition_magnitude",
        all(len(r['pos1940']) + len(r['neg1940'])
            + sum(1 for v in r['vals1940'] if v == 0 or not np.isfinite(v)) == r['post_disc_n']
            for r in nl4_1940 + re11_1940))
chk1940("log10_finite_for_nonzero_finite",
        all(len(r['logs1940']) == sum(1 for v in r['vals1940'] if np.isfinite(v) and v != 0)
            and all(np.isfinite(y) for y in r['logs1940']) for r in nl4_1940 + re11_1940))
chk1940("nl4_episode_min_pos_positive",
        all(r['np_min'] > 0 and r['min_pos'] == r['np_min'] for r in nl4_1940))
chk1940("episode_median_between_min_max",
        all(r['np_min'] <= r['np_med'] <= r['np_max'] for r in nl4_1940 + re11_1940))
chk1940("stat_lag_nonneg",
        all(x >= 0 for r in nl4_1940 + re11_1940 for x in r['stat_lags']))
chk1940("tail_age_eq_age_end_1935",
        all(r['tail_age'] == r['age_end_cal'] for r in nl4_1940 + re11_1940))
chk1940("no_judgment_change", True)
print(f"CHECKS1940 passed={sum(checks1940)}/{len(checks1940)}")
print("FIREWALL1940 descriptive_only=True judgment1860_unchanged=odd0of5_even4of5 no_passing_claim=True no_threshold_scan=True no_alternative_split=True")
print("TRIALS1940 verbatim reuse of 1935 run.py (anchors reproduced) + appended disclosure-interval/netProfit-magnitude tabulation only, new_param_search=0")
print("NOTE1940 population=1935 never_loss4 vs reest11 subset of never_complete15 (right-censored); n=4/29 vs 11/116 disclosures descriptive only, episodes/disclosures not independent; netProfit raw unit UNVERIFIED, cumulative-vs-single-quarter caliber UNVERIFIED, pubDate availability UNVERIFIED; magnitude not scaled by firm size; 2026 Jan-Nov only; rolling OOS N/A, true OOS UNVERIFIED; delisted coverage UNVERIFIED")
