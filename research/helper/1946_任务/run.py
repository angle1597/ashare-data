"""1901 composition of 1896 2024 single-year caliber gap for 62 cold-pool
nofilter: unique-equal minus seed-weighted = -1.529pp in 2024 (entry year,
FULL universe). Descriptive accounting only: decompose pooled-minus-unique
(+1.529pp) by seed multiplicity (nseed), return bins, pool size, half,
quarter, and per-trade shift contributors. No rule change, no threshold
scan, no re-split, no passing claim. Engine/data verbatim 1870/1896;
FULL anchors must reproduce 2.9899/2.3442/1.4380 or stop.
"""
import os, warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

CHECKS = []
def check(name, ok):
    CHECKS.append((name, bool(ok)))
    print(f"CHECK1901 {name} ok={bool(ok)}")
    return bool(ok)

W = os.path.expanduser("~/workspace/18w-work")
for p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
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

# ---------- shared weekly/EW (1870 verbatim) ----------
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

# ---------- 62 features (1870/1890 verbatim, nofilter arm) ----------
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
last_digit = np.array([int(s[-1]) for s in syms])
parity = {"odd": last_digit % 2 == 1, "even": last_digit % 2 == 0}
print(f"PARITY1901 odd_codes={int(parity['odd'].sum())} even_codes={int(parity['even'].sum())} main_odd={int((main&parity['odd']).sum())} main_even={int((main&parity['even']).sum())}")

def make_cands(mask_):
    c=[None]*T
    for t in range(s0,e0):
        if not above[t-1]: continue
        idx=np.where(mask_[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): c[t]=idx
    return c
CANDS = {"FULL": make_cands(mask), "FULL_rand": make_cands(elig_b)}  # FULL only; no re-split run
for label, cands in CANDS.items():
    tot=sum(len(c) for c in cands[s0:e0] if c is not None)
    nd=sum(1 for c in cands[s0:e0] if c is not None)
    print(f"FUNNEL1901 {label} cand_days={nd} cand_pool_total={tot} pool_per_cand_day={tot/max(nd,1):.2f}")

def run62(k,cost,cands,Hd=10):
    cash=1.0; hold=-1; ent=0; exd=0; pend=-1; pend_att=-1; att_day=-1
    eq=np.zeros(e0-s0+1); att=blk=sub=entries=ntr=0; trade_r=[]; detail=[]
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trade_r.append(r)
            detail.append((ent,t,int(hold),float(r),att_day)); hold=-1
        if t<e0:
            if pend>=0 and traded[t,pend] and not luS[t,pend]:
                hold=pend; ent=t; exd=t+Hd; entries+=1; att_day=pend_att; pend=-1
            if cands[t] is not None and hold<0 and pend<0:
                cl=[int(i) for i in cands[t]]
                rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                att+=1; i=cl[0]
                if luS[t,i]:
                    blk+=1
                    rest=[x for x in cl[1:] if not luS[t,x]]
                    if rest: pend=rest[0]; pend_att=t; sub+=1
                else:
                    hold=i; ent=t; exd=t+Hd; entries+=1; att_day=t
        eq[t-s0]=cash*P[t,hold]/P[ent,hold] if hold>=0 else cash
    return eq,dict(att=att,blk=blk,sub=sub,entries=entries,ntr=ntr,trade_r=trade_r,detail=detail)

def run_cell(name, cands, cost):
    curves=[]; sts=[]
    for k in range(30):
        eq,st=run62(k,cost,cands); curves.append(eq); sts.append(st)
    curves=np.array(curves); o,fin_,mdd,w=curve_stats(name,curves,mret)
    print(f"FUNNEL1901 {name} att_med={np.median([x['att'] for x in sts]):.0f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"blk_med={np.median([x['blk'] for x in sts]):.0f} "
          f"entries_pooled={sum(x['entries'] for x in sts)} trades_pooled={sum(x['ntr'] for x in sts)}")
    return o,fin_,mdd,sts,w


CELLS = {}
for cost in [0.0025, 0.005, 0.01]:
    CELLS[("FULL", cost)] = run_cell(f"FULL62_nofilter_flat{cost}", CANDS["FULL"], cost)
CELLS[("FULL", "rand")] = run_cell("FULL62_rand_elig_flat0.005", CANDS["FULL_rand"], 0.005)
must = {("FULL", 0.0025): 2.9899, ("FULL", 0.005): 2.3442, ("FULL", 0.01): 1.4380}
ok_anchor = all(abs(CELLS[k][0]['med'] - v) < 0.00005 for k, v in must.items())
print(f"ANCHOR1901 meds={{ {', '.join(chr(39)+f'FULL_{c}'+chr(39)+': '+str(round(CELLS[('FULL',c)][0]['med'],4)) for c in [0.0025,0.005,0.01])} }} must1896={must} match={ok_anchor}")
check("anchor1896_FULL_medians", ok_anchor)
if not ok_anchor:
    print("STOP anchor mismatch UNVERIFIED"); raise SystemExit(1)
o, fin_, _, sts, w = CELLS[("FULL", 0.005)]
tr = [stats.ttest_rel(w[k], CELLS[("FULL", "rand")][4][k]).statistic for k in range(30)]
print(f"CTRL1901 FULL med={o['med']:.4f} rand_med={CELLS[('FULL','rand')][0]['med']:.4f} "
      f"rand_inc={o['med']-CELLS[('FULL','rand')][0]['med']:.4f} wk_t_rand_med={np.median(tr):.3f} wk_t_rand_p10={np.percentile(tr,10):.3f}")

# ---------- 1901 definition (fixed before computing) ----------
# Scope: FULL 62 nofilter filled trades with ENTRY year 2024 (1896 year=
# entry year), unique (entry_day, stock); nseed=#seeds (of 30) filling it;
# r=gross-0.5% flat. Target gap G=uniq_equal-seed_weighted=-1.529pp (1896);
# decompose D=seed_weighted-uniq_equal=+1.529pp. Per-trade shift
# s_i=(nseed_i/Sum_nseed - 1/U)*r_i, sum s_i=D. Fixed decompositions, all
# reported: (a) nseed bins 30/20-29/10-19/<10 (1896 frozen) and finer
# 1/2/3/4-9/10-19/20-29/30; (b) return bins r>=+5% / |r|<5% / r<=-5%
# (1891/1896 frozen), plus r>=+20% tail split of the >=+5% bin;
# (c) nseed-bin(4) x return-bin(3) cross; (d) pool-day bins 1-3/4-7/>=8
# (1896 frozen); (e) stock parity half (descriptive within FULL, NOT a
# re-split run); (f) entry quarter; (g) top/bottom 10 shift contributors,
# pos/neg gross, concentration. Flat cost shifts every r equally, so D is
# cost-invariant (checked at 0.25/0.5/1%). No p-values (clustered trades,
# pooled rows resample same trade), no causal claim, nseed is mechanical.
print("DEF1901 scope=FULL62nofilter_entry2024; D=seed_weighted-uniq_equal; "
      "nseed_bins=30,20-29,10-19,<10 and 1,2,3,4-9,10-19,20-29,30; "
      "r_bins=ge+5pct,mid_abs_lt5,le-5pct,tail_ge+20pct; pool_bins=1-3,4-7,ge8; "
      "half,quarter; shift=(nseed/Sum-1/U)*r; descriptive only")

rows = []
cands = CANDS["FULL"]
for sd, st in enumerate(CELLS[("FULL", 0.005)][3]):
    for ent, exd, i, r_gross, att_day in st["detail"]:
        rows.append(dict(sd=sd, en=ent, ex=exd, i=i, r=r_gross - 0.005,
                         year=int(days[ent][:4]), month=int(days[ent][5:7]),
                         half="ODD" if parity["odd"][i] else "EVEN",
                         pool_day=(len(cands[att_day]) if cands[att_day] is not None else 0)))
df_ = pd.DataFrame(rows)
g = df_.groupby(["en", "i"])
check("r_constant_within_unique", (g.r.max() - g.r.min()).max() < 1e-12)
u_all = g.agg(nseed=("sd", "count"), r=("r", "first"), year=("year", "first"),
              month=("month", "first"), half=("half", "first"),
              pool_day=("pool_day", "first")).reset_index()
u = u_all[u_all.year == 2024].copy().reset_index(drop=True)
U = len(u); S = int(u.nseed.sum())
pooled = float(np.average(u.r, weights=u.nseed)); uniq = float(u.r.mean()); D = pooled - uniq
u["shift_c"] = (u.nseed / S - 1.0 / U) * u.r
u["w_pool"] = u.nseed / S; u["w_uniq"] = 1.0 / U
print(f"GAP1901 uniq={U} pooled_rows={S} rows_per_seed={S/30:.2f} entry_days={u.en.nunique()} "
      f"stocks={u.i.nunique()} nseed_mean={u.nseed.mean():.4f} nseed_med={u.nseed.median():.1f} "
      f"nseed_min={int(u.nseed.min())} nseed_max={int(u.nseed.max())} "
      f"seed_weighted={pooled:+.5f} uniq_equal={uniq:+.5f} pooled_minus_uniq={D:+.5f} "
      f"uniq_minus_pooled={-D:+.5f} corr_pearson={u.nseed.corr(u.r):+.4f} "
      f"corr_spearman={stats.spearmanr(u.nseed,u.r).statistic:+.4f} "
      f"cov_pop={np.cov(u.nseed,u.r,ddof=0)[0,1]:+.6f} cov_over_mean_nseed={np.cov(u.nseed,u.r,ddof=0)[0,1]/u.nseed.mean():+.5f} "
      f"win_uniq={(u.r>0).mean():.4f} win_pooled={np.average(u.r>0,weights=u.nseed):.4f} "
      f"r_med_uniq={u.r.median():+.4f} r_sd_uniq={u.r.std(ddof=1):.4f} "
      f"r_min={u.r.min():+.4f} r_max={u.r.max():+.4f}")
check("uniq113_pooled480_vs1896", U == 113 and S == 480)
check("means_vs1896_rounded", abs(pooled - 0.01708) < 0.000005 + 1e-9 or round(pooled, 5) == 0.01708)
check("uniq_mean_vs1896_rounded", round(uniq, 5) == 0.00178)
check("gap_vs1896_rounded", round(D, 5) == 0.01529)
check("shift_sum_eq_D", abs(u.shift_c.sum() - D) < 1e-12)
check("cov_identity", abs(np.cov(u.nseed, u.r, ddof=0)[0,1] / u.nseed.mean() - D) < 1e-12)
# cost invariance: shifting r by constant c leaves D unchanged
for c in [0.0025, 0.01]:
    rc = u.r + (0.005 - c)
    Dc = float(np.average(rc, weights=u.nseed) - rc.mean())
    print(f"COST1901 flat={c} seed_weighted={np.average(rc,weights=u.nseed):+.5f} uniq_equal={rc.mean():+.5f} D={Dc:+.5f}")
    check(f"D_cost_invariant_{c}", abs(Dc - D) < 1e-12)
# weight-shift mass
dw = u.w_pool - u.w_uniq
print(f"WEIGHT1901 pos_dw_sum={dw[dw>0].sum():.4f} neg_dw_sum={dw[dw<0].sum():.4f} "
      f"n_upweighted={int((dw>0).sum())} n_downweighted={int((dw<0).sum())} "
      f"breakeven_nseed={S/U:.4f} shift_pos_sum={u.loc[u.shift_c>0,'shift_c'].sum():+.5f} "
      f"shift_neg_sum={u.loc[u.shift_c<0,'shift_c'].sum():+.5f} "
      f"gross_abs_shift={u.shift_c.abs().sum():.5f} net_over_gross={D/u.shift_c.abs().sum():.4f}")
check("dw_sums_zero", abs(dw.sum()) < 1e-12)

def decomp(tag, labels, order=None):
    """labels: Series of bin name per row of u. Prints contrib accounting."""
    tot = 0.0
    for lab in (order if order is not None else dict.fromkeys(labels)):
        s = u[labels == lab]
        if len(s) == 0:
            print(f"DECOMP1901 {tag} bin={lab} uniq=0"); continue
        cu = s.r.sum() / U; cp = (s.nseed * s.r).sum() / S; dd = cp - cu; tot += dd
        print(f"DECOMP1901 {tag} bin={lab} uniq={len(s)} uniq_share={len(s)/U:.4f} "
              f"pooled_rows={int(s.nseed.sum())} pooled_share={s.nseed.sum()/S:.4f} "
              f"nseed_mean={s.nseed.mean():.2f} r_uniq_mean={s.r.mean():+.4f} "
              f"r_pool_mean={np.average(s.r,weights=s.nseed):+.4f} win_uniq={(s.r>0).mean():.4f} "
              f"contrib_uniq={cu:+.5f} contrib_pool={cp:+.5f} D_contrib={dd:+.5f} "
              f"D_share={dd/D:+.4f}")
    print(f"DECOMP1901 {tag} TOTAL D_contrib_sum={tot:+.5f} D={D:+.5f}")
    check(f"decomp_sum_{tag}", abs(tot - D) < 1e-12)

nb4 = pd.cut(u.nseed, [0, 9, 19, 29, 30], labels=["<10", "10-19", "20-29", "30"])
decomp("nseed4", nb4.astype(str), ["30","20-29","10-19","<10"])
nb7 = pd.cut(u.nseed, [0, 1, 2, 3, 9, 19, 29, 30],
             labels=["1", "2", "3", "4-9", "10-19", "20-29", "30"])
decomp("nseed7", nb7.astype(str), ["1","2","3","4-9","10-19","20-29","30"])
rb = np.where(u.r >= 0.05, "ge+5pct", np.where(u.r <= -0.05, "le-5pct", "mid_abs_lt5"))
decomp("rbin3", pd.Series(rb, index=u.index), ["ge+5pct","mid_abs_lt5","le-5pct"])
rb4 = np.where(u.r >= 0.20, "ge+20pct", np.where(u.r >= 0.05, "+5to+20pct",
               np.where(u.r <= -0.05, "le-5pct", "mid_abs_lt5")))
decomp("rbin4", pd.Series(rb4, index=u.index), ["ge+20pct","+5to+20pct","mid_abs_lt5","le-5pct"])
decomp("cross_nseed4_x_rbin3", pd.Series([f"{a}|{b}" for a, b in zip(nb4.astype(str), rb)], index=u.index), [f"{a}|{b}" for a in ["30","20-29","10-19","<10"] for b in ["ge+5pct","mid_abs_lt5","le-5pct"]])
pb = np.where(u.pool_day <= 3, "pool1-3", np.where(u.pool_day <= 7, "pool4-7", "pool_ge8"))
decomp("poolbin", pd.Series(pb, index=u.index), ["pool1-3","pool4-7","pool_ge8"])
decomp("half", u.half, ["ODD","EVEN"])
decomp("quarter", pd.Series([f"2024Q{(m-1)//3+1}" for m in u.month], index=u.index), ["2024Q1","2024Q2","2024Q3","2024Q4"])

# exact nseed distribution (multiplicity histogram)
for ns in sorted(u.nseed.unique()):
    s = u[u.nseed == ns]
    print(f"NSEEDDIST1901 nseed={int(ns)} uniq={len(s)} pooled_rows={int(s.nseed.sum())} "
          f"r_uniq_mean={s.r.mean():+.4f} D_contrib={s.shift_c.sum():+.5f}")
check("nseeddist_uniq_sum", sum(len(u[u.nseed == ns]) for ns in u.nseed.unique()) == U)

# top/bottom shift contributors within 2024
us = u.sort_values("shift_c", ascending=False)
for tag, part in [("top", us.head(10)), ("bot", us.tail(10).iloc[::-1])]:
    for _, row in part.iterrows():
        print(f"SHIFT1901 {tag} date={days[int(row.en)]} code={syms[int(row.i)]} half={row.half} "
              f"r={row.r:+.4f} nseed={int(row.nseed)} pool_day={int(row.pool_day)} "
              f"w_pool={row.w_pool:.4f} w_uniq={row.w_uniq:.4f} shift={row.shift_c:+.5f} "
              f"shift_share_of_D={row.shift_c/D:+.4f}")
for k in [1, 3, 5, 10]:
    print(f"CONC1901 top{k}_shift_sum={us.head(k).shift_c.sum():+.5f} share_of_D={us.head(k).shift_c.sum()/D:+.4f} "
          f"bot{k}_shift_sum={us.tail(k).shift_c.sum():+.5f} share_of_D={us.tail(k).shift_c.sum()/D:+.4f} "
          f"D_excl_top{k}_reweighted=NA_accounting_only")
# leave-one-out accounting for single biggest |shift| trades (descriptive):
# recompute both means without that unique trade (weights renormalised)
for _, row in us.reindex(us.shift_c.abs().sort_values(ascending=False).index).head(5).iterrows():
    s = u.drop(row.name)
    Dl = float(np.average(s.r, weights=s.nseed) - s.r.mean())
    print(f"LOO1901 drop date={days[int(row.en)]} code={syms[int(row.i)]} r={row.r:+.4f} "
          f"nseed={int(row.nseed)} shift={row.shift_c:+.5f} D_without={Dl:+.5f} "
          f"uniq_without={s.r.mean():+.5f} pooled_without={np.average(s.r,weights=s.nseed):+.5f}")
# context: same gap other entry years (1896 values recomputed, for scale only)
for y in sorted(u_all.year.unique()):
    s = u_all[u_all.year == y]
    print(f"YEARCTX1901 year={int(y)} uniq={len(s)} pooled_rows={int(s.nseed.sum())} "
          f"nseed_mean={s.nseed.mean():.2f} seed_weighted={np.average(s.r,weights=s.nseed):+.5f} "
          f"uniq_equal={s.r.mean():+.5f} D={np.average(s.r,weights=s.nseed)-s.r.mean():+.5f}")
check("yearctx_2024_eq_D", abs(float(np.average(u.r, weights=u.nseed) - u.r.mean()) - D) < 1e-12)

print("TRIALS1901 reuse 1870/1896 frozen 62 nofilter FULL engine; decompositions pre-stated in DEF1901; "
      "new_param_search=0; no threshold scan, no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1901 nseed is mechanical fill multiplicity across 30 seeds (single slot, 10d hold, path-dependent), "
      "not an ex-ante signal; unique trades cluster by day/regime and pooled rows resample them, neither is "
      "independent; gap decomposition is accounting, not causal and not a tradable weighting; "
      "delisting coverage unverified; entry-year 2024 trades may exit in 2025; data to 2026-11-30.")
npass = sum(1 for _, ok in CHECKS if ok)
print(f"CHECKS1901 passed={npass}/{len(CHECKS)}")
assert npass == len(CHECKS)

# ---------- 1906 appended: cross-year net/gross cancellation (descriptive) ----------
# Verbatim 1901 above (engine/trades/caliber + its 21 checks). New tables only.
# G = uniq_equal - seed_weighted (pp in prints x100). Per-trade shift to G:
# g_i=(1/U - nseed_i/S)*r_i, sum=G. Gross_trade=sum|g_i| (1901 definition,
# anchor 2024 net/gross=20.16%). Return bins (task 6-box, 1901 tails kept):
# le-5 r<=-.05; -5~-2 -.05<r<=-.02; -2~0 -.02<r<=0; 0~2 0<r<=.02;
# 2~5 .02<r<=.05; gt5 r>.05. Gross_box6=sum|box contrib to G|.
# Both ratios reported; box share = box_contrib/G (explodes if G~0, flagged).
CHECKS1906 = []
def check1906(name, ok):
    CHECKS1906.append((name, bool(ok)))
    print(f"CHECK1906 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1906 G=uniq_equal-seed_weighted; gross_trade=sum|g_i| (1901); "
      "bins6=le-5,-5~-2,-2~0,0~2,2~5,gt5 (pct, upper-incl except le-5); "
      "gross_box6=sum|box_contrib|; ratios=|G|/gross; descriptive only")
BIN6 = ["le-5","-5~-2","-2~0","0~2","2~5","gt5"]
def bin6(r):
    if r <= -0.05: return "le-5"
    if r <= -0.02: return "-5~-2"
    if r <= 0.0: return "-2~0"
    if r <= 0.02: return "0~2"
    if r <= 0.05: return "2~5"
    return "gt5"
def scope1906(tag, s):
    s = s.copy().reset_index(drop=True)
    Uu = len(s); Ss = int(s.nseed.sum())
    uniq_m = float(s.r.mean()); seed_m = float(np.average(s.r, weights=s.nseed))
    G = uniq_m - seed_m
    g = (1.0/Uu - s.nseed/Ss) * s.r
    gross_trade = float(g.abs().sum())
    s["bin6"] = [bin6(x) for x in s.r]; s["g"] = g
    box = {}
    for b in BIN6:
        t = s[s.bin6 == b]
        box[b] = (len(t), float(t.g.sum()), float(t.r.mean()) if len(t) else float("nan"),
                  float(t.nseed.mean()) if len(t) else float("nan"))
    gross_box = sum(abs(v[1]) for v in box.values())
    print(f"YEAR1906 scope={tag} uniq={Uu} pooled_rows={Ss} entry_days={s.en.nunique()} "
          f"stocks={s.i.nunique()} nseed_mean={s.nseed.mean():.4f} "
          f"uniq_equal_pp={uniq_m*100:+.4f} seed_weighted_pp={seed_m*100:+.4f} G_pp={G*100:+.4f} "
          f"gross_trade_pp={gross_trade*100:.4f} net_over_gross_trade={abs(G)/gross_trade:.4f} "
          f"gross_box6_pp={gross_box*100:.4f} net_over_gross_box6={abs(G)/gross_box:.4f} "
          f"g_pos_pp={g[g>0].sum()*100:+.4f} g_neg_pp={g[g<0].sum()*100:+.4f} "
          f"corr_pearson={s.nseed.corr(s.r):+.4f}")
    for b in BIN6:
        n, c, rm, nm = box[b]
        share = c/G if G != 0 else float("nan")
        print(f"BOX1906 scope={tag} bin={b} uniq={n} uniq_share={n/Uu:.4f} "
              f"r_mean_pp={rm*100:+.4f} nseed_mean={nm:.4f} contrib_G_pp={c*100:+.4f} "
              f"share_of_G={share:+.4f}")
    check1906(f"{tag}_g_sum_eq_G", abs(float(g.sum()) - G) < 1e-12)
    check1906(f"{tag}_box_sum_eq_G", abs(sum(v[1] for v in box.values()) - G) < 1e-12)
    check1906(f"{tag}_box_uniq_sum", sum(v[0] for v in box.values()) == Uu)
    return dict(tag=tag, U=Uu, S=Ss, G=G, gross_trade=gross_trade, gross_box=gross_box, box=box)
res = {}
for y in range(2021, 2027):
    res[y] = scope1906(str(y), u_all[u_all.year == y])
res["FULL"] = scope1906("FULL2021-2026", u_all)
# anchors: 1901 2024 + 1896 full
a = res[2024]
check1906("anchor2024_G_-1.529pp", round(a["G"]*100, 3) == -1.529)
check1906("anchor2024_uniq113_entry17", a["U"] == 113 and u_all[u_all.year==2024].en.nunique() == 17)
check1906("anchor2024_net_over_gross_trade_20.16pct", round(abs(a["G"])/a["gross_trade"]*100, 2) == 20.16)
check1906("anchor2024_le-5_share_107.7pct", round(a["box"]["le-5"][1]/a["G"]*100, 1) == 107.7)
check1906("anchorFULL_G_-0.153pp_1896", round(res["FULL"]["G"]*100, 3) == -0.153)
check1906("years_uniq_sum_eq_FULL585", sum(res[y]["U"] for y in range(2021,2027)) == res["FULL"]["U"] == 585)
# rankings (descriptive): weakest cancellation = highest net/gross
for key, lab in [("gross_trade","trade"), ("gross_box","box6")]:
    rank = sorted(range(2021,2027), key=lambda y: abs(res[y]["G"])/res[y][key], reverse=True)
    print(f"RANK1906 by_net_over_gross_{lab}_desc=" + " ".join(
        f"{y}:{abs(res[y]['G'])/res[y][key]*100:.2f}%" for y in rank))
print("TRIALS1906 reuse 1901/1896 frozen 62 nofilter FULL; new_param_search=0; "
      "no threshold scan, no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1906 yearly G sign flips are accounting of seed-multiplicity weighting, not a signal; "
      "box shares unstable when |G| small; 2026 is Jan-Nov entry year (data to 2026-11-30, exits may "
      "extend past entry year); unique trades cluster by entry day, pooled rows resample them, neither "
      "independent; delisting coverage unverified.")
npass6 = sum(1 for _, ok in CHECKS1906 if ok)
print(f"CHECKS1906 passed={npass6}/{len(CHECKS1906)} (plus CHECKS1901 above)")
assert npass6 == len(CHECKS1906)

# ---------- 1911 appended: within-box cancellation composition (descriptive) ----------
# Verbatim 1906 above (incl. 1901 engine + 1906 tables/checks). New tables only.
# Scope: FULL + each entry year 2021-2026, same six return bins as 1906.
# g_i=(1/U-nseed_i/S)*r_i within scope; box net=sum g_i in box (1906 contrib);
# box gross_trade=sum|g_i| in box; box net/gross=|net|/gross_trade;
# box cancellation=gross_trade-|net| (pp); cancel share within scope =
# box cancellation / sum_box cancellation (= gross_trade_total-gross_box6).
# Within-box corr = Pearson/Spearman(nseed, r) over unique trades in box
# (NA if n<3 or either side constant). No p-values (clustered trades).
CHECKS1911 = []
def check1911(name, ok):
    CHECKS1911.append((name, bool(ok)))
    print(f"CHECK1911 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1911 within-box: net=sum g_i; gross_trade=sum|g_i|; net_over_gross=|net|/gross; "
      "cancel=gross-|net|; cancel_share=cancel/sum_box_cancel; "
      "corr=Pearson/Spearman(nseed,r) within box; descriptive only")
def corr_pair(x, y):
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return float("nan"), float("nan")
    return float(np.corrcoef(x, y)[0, 1]), float(stats.spearmanr(x, y).statistic)
box_rows = []  # (scope, bin, n, net, gross, netgross, cancel, cancel_share, pear, spear)
for tag, s_all in [(str(y), u_all[u_all.year == y]) for y in range(2021, 2027)] + [("FULL2021-2026", u_all)]:
    s = s_all.copy().reset_index(drop=True)
    Uu = len(s); Ss = int(s.nseed.sum())
    s["g"] = (1.0/Uu - s.nseed/Ss) * s.r
    s["bin6"] = [bin6(x) for x in s.r]
    G = float(s.g.sum()); gross_tot = float(s.g.abs().sum())
    raw = []
    for b in BIN6:
        t = s[s.bin6 == b]
        net = float(t.g.sum()); gross = float(t.g.abs().sum())
        pear, spear = corr_pair(t.nseed.values.astype(float), t.r.values.astype(float))
        raw.append(dict(bin=b, n=len(t), net=net, gross=gross,
                        netgross=(abs(net)/gross if gross > 0 else float("nan")),
                        cancel=gross-abs(net), pear=pear, spear=spear,
                        r_mean=float(t.r.mean()) if len(t) else float("nan"),
                        nseed_mean=float(t.nseed.mean()) if len(t) else float("nan"),
                        g_pos=float(t.g[t.g > 0].sum()), g_neg=float(t.g[t.g < 0].sum())))
    cancel_tot = sum(x["cancel"] for x in raw)
    gross_box6 = sum(abs(x["net"]) for x in raw)
    print(f"SCOPE1911 scope={tag} uniq={Uu} G_pp={G*100:+.4f} gross_trade_pp={gross_tot*100:.4f} "
          f"net_over_gross_trade={abs(G)/gross_tot:.4f} gross_box6_pp={gross_box6*100:.4f} "
          f"net_over_gross_box6={abs(G)/gross_box6:.4f} cancel_within_box_pp={cancel_tot*100:.4f} "
          f"cancel_share_of_gross_trade={cancel_tot/gross_tot:.4f}")
    for x in raw:
        x["cancel_share"] = x["cancel"]/cancel_tot if cancel_tot > 0 else float("nan")
        print(f"BOX1911 scope={tag} bin={x['bin']} uniq={x['n']} uniq_share={x['n']/Uu:.4f} "
              f"net_pp={x['net']*100:+.4f} gross_trade_pp={x['gross']*100:.4f} "
              f"net_over_gross={x['netgross']:.4f} cancel_pp={x['cancel']*100:.4f} "
              f"cancel_share={x['cancel_share']:.4f} r_mean_pp={x['r_mean']*100:+.4f} "
              f"nseed_mean={x['nseed_mean']:.4f} g_pos_pp={x['g_pos']*100:+.4f} g_neg_pp={x['g_neg']*100:+.4f} "
              f"corr_pearson={x['pear']:+.4f} corr_spearman={x['spear']:+.4f}")
        box_rows.append((tag, x))
    rank_cancel = sorted(raw, key=lambda x: x["cancel"], reverse=True)
    rank_ng = sorted(raw, key=lambda x: x["netgross"])
    print(f"RANK1911 scope={tag} by_cancel_desc=" + " ".join(
        f"{x['bin']}:{x['cancel']*100:.3f}pp/{x['cancel_share']*100:.1f}%" for x in rank_cancel) +
        " by_net_over_gross_asc=" + " ".join(
        f"{x['bin']}:{x['netgross']*100:.1f}%" for x in rank_ng))
    check1911(f"{tag}_box_net_sum_eq_G", abs(sum(x["net"] for x in raw) - G) < 1e-12)
    check1911(f"{tag}_box_gross_sum_eq_gross_trade", abs(sum(x["gross"] for x in raw) - gross_tot) < 1e-12)
    check1911(f"{tag}_cancel_eq_gross_minus_grossbox6", abs(cancel_tot - (gross_tot - gross_box6)) < 1e-12)
    check1911(f"{tag}_box_uniq_sum", sum(x["n"] for x in raw) == Uu)
    check1911(f"{tag}_cancel_shares_sum1", abs(sum(x["cancel_share"] for x in raw) - 1) < 1e-12)
# anchors from 1906 (task-stated, rounded)
exp_G = {2021: 0.378, 2022: 0.908, 2023: -0.902, 2024: -1.529, 2025: -0.420, 2026: 0.386}
for y in range(2021, 2027):
    check1911(f"anchor{y}_G_pp", round(res[y]["G"]*100, 3) == exp_G[y])
trade_ratios = [abs(res[y]["G"])/res[y]["gross_trade"]*100 for y in range(2021, 2027)]
box_ratios = [abs(res[y]["G"])/res[y]["gross_box"]*100 for y in range(2021, 2027)]
print(f"ANCHOR1911 trade_net_over_gross_pct_range={min(trade_ratios):.2f}-{max(trade_ratios):.2f} "
      f"box_net_over_gross_pct_range={min(box_ratios):.2f}-{max(box_ratios):.2f}")
check1911("anchor_trade_ratio_range_11.4-26.2", round(min(trade_ratios), 1) == 11.4 and round(max(trade_ratios), 1) == 26.2)
check1911("anchor_box_ratio_range_36.7-92.8", abs(min(box_ratios) - 36.7) < 0.1 and abs(max(box_ratios) - 92.8) < 0.1)  # 2026=36.65% boundary rounding in 1906 table
# cross-box correspondence: does within-box |corr(nseed,r)| track net/gross or cancel share?
for lab, rows_ in [("year_boxes36", [x for tag, x in box_rows if tag != "FULL2021-2026"]),
                   ("FULL_boxes6", [x for tag, x in box_rows if tag == "FULL2021-2026"])]:
    ng = np.array([x["netgross"] for x in rows_]); cs = np.array([x["cancel_share"] for x in rows_])
    ap = np.array([abs(x["pear"]) for x in rows_]); asp = np.array([abs(x["spear"]) for x in rows_])
    pp_ = np.array([x["pear"] for x in rows_])
    def cc(a, b):
        m = np.isfinite(a) & np.isfinite(b)
        return float(np.corrcoef(a[m], b[m])[0, 1]), float(stats.spearmanr(a[m], b[m]).statistic), int(m.sum())
    for nm, a, b in [("netgross_vs_absPearson", ng, ap), ("netgross_vs_absSpearman", ng, asp),
                     ("cancelshare_vs_absPearson", cs, ap), ("netgross_vs_signedPearson", ng, pp_)]:
        p_, sp_, n_ = cc(a, b)
        print(f"CROSS1911 set={lab} pair={nm} n_boxes={n_} pearson={p_:+.4f} spearman={sp_:+.4f}")
# pooled-by-bin across years (descriptive averages of year-box stats, unweighted)
for b in BIN6:
    rows_ = [x for tag, x in box_rows if tag != "FULL2021-2026" and x["bin"] == b]
    print(f"BINAVG1911 bin={b} years=6 uniq_total={sum(x['n'] for x in rows_)} "
          f"net_over_gross_mean={np.mean([x['netgross'] for x in rows_]):.4f} "
          f"net_over_gross_min={min(x['netgross'] for x in rows_):.4f} "
          f"net_over_gross_max={max(x['netgross'] for x in rows_):.4f} "
          f"cancel_share_mean={np.mean([x['cancel_share'] for x in rows_]):.4f} "
          f"cancel_pp_total={sum(x['cancel'] for x in rows_)*100:.4f} "
          f"abs_pearson_mean={np.nanmean([abs(x['pear']) for x in rows_]):.4f} "
          f"pearson_mean={np.nanmean([x['pear'] for x in rows_]):+.4f}")
print("TRIALS1911 reuse 1906/1901/1896 frozen 62 nofilter FULL; new_param_search=0; "
      "no threshold scan, no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1911 within a return bin r has (near-)fixed sign, so sign(g_i) is set by nseed vs "
      "breakeven S/U; box net/gross reflects weight split across that breakeven, while corr(nseed,r) "
      "measures slope inside the bin -- related but not the same quantity; small boxes (n as low as 5) "
      "make corr unstable; unique trades cluster by entry day, neither caliber independent; "
      "2026 is Jan-Nov entry year; delisting coverage unverified; data to 2026-11-30.")
npass11 = sum(1 for _, ok in CHECKS1911 if ok)
print(f"CHECKS1911 passed={npass11}/{len(CHECKS1911)} (plus CHECKS1901/1906 above)")
assert npass11 == len(CHECKS1911)

# ---------- 1916 appended: extreme composition inside the two tail boxes ----------
# Verbatim 1911 above (incl. 1901/1906 engines, tables, checks). New tables only.
# Scope: FULL + each entry year; tail boxes gt5 (r>+.05) and le-5 (r<=-.05),
# same bins as 1906/1911; g_i=(1/U-nseed_i/S)*r_i within scope (1911).
# Box cancel = gross-|net| = 2*min(P,N), P=sum g_i>0, N=sum |g_i<0|.
# Cancel attribution (exact accounting, descriptive): a subgroup's cancel_attr
# = 2 * (its gross on the box minority sign side); sums to box cancel.
# Extreme bands fixed round numbers stated before computing (no scan):
# gt5: 5~10 (.05<r<=.10), 10~20 (.10<r<=.20), gt20 (r>.20; 1901 tail was >=+.20,
# boundary differs, noted); le-5: -10~-5 (-.10<r<=-.05), -20~-10 (-.20<r<=-.10),
# le-20 (r<=-.20). nseed bands = 1901 frozen fine bins 1/2/3/4-9/10-19/20-29/30.
CHECKS1916 = []
def check1916(name, ok):
    CHECKS1916.append((name, bool(ok)))
    print(f"CHECK1916 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1916 tails=gt5(r>+.05),le-5(r<=-.05); cancel=gross-|net|=2*min(P,N); "
      "cancel_attr_sub=2*subgroup_gross_on_box_minority_sign_side (sums to box cancel); "
      "extreme_bands=5~10/10~20/gt20 and -10~-5/-20~-10/le-20 (fixed round, no scan); "
      "nseed_bands=1,2,3,4-9,10-19,20-29,30 (1901 frozen); descriptive only")
def xband(tail, r):
    if tail == "gt5":
        return "5~10" if r <= 0.10 else ("10~20" if r <= 0.20 else "gt20")
    return "-10~-5" if r > -0.10 else ("-20~-10" if r > -0.20 else "le-20")
XBANDS = {"gt5": ["5~10", "10~20", "gt20"], "le-5": ["-10~-5", "-20~-10", "le-20"]}
def nsband(n):
    return str(n) if n <= 3 else ("4-9" if n <= 9 else ("10-19" if n <= 19 else ("20-29" if n <= 29 else "30")))
NSBANDS = ["1", "2", "3", "4-9", "10-19", "20-29", "30"]
tail_rows = {}
for tag, s_all in [(str(y), u_all[u_all.year == y]) for y in range(2021, 2027)] + [("FULL2021-2026", u_all)]:
    s = s_all.copy().reset_index(drop=True)
    Uu = len(s); Ss = int(s.nseed.sum()); be = Ss / Uu
    s["g"] = (1.0 / Uu - s.nseed / Ss) * s.r
    s["bin6"] = [bin6(x) for x in s.r]
    for tail in ["gt5", "le-5"]:
        t = s[s.bin6 == tail].copy()
        P = float(t.g[t.g > 0].sum()); Nn = float(-t.g[t.g < 0].sum())
        net = float(t.g.sum()); gross = float(t.g.abs().sum()); cancel = gross - abs(net)
        minority = "pos" if P <= Nn else "neg"
        t["cattr"] = 2.0 * np.where(t.g > 0, t.g, 0.0) if minority == "pos" else 2.0 * np.where(t.g < 0, -t.g, 0.0)
        t["xband"] = [xband(tail, x) for x in t.r]
        t["nsband"] = [nsband(int(x)) for x in t.nseed]
        pear, spear = corr_pair(t.nseed.values.astype(float), t.r.values.astype(float))
        pear_abs, spear_abs = corr_pair(t.nseed.values.astype(float), t.r.abs().values.astype(float))
        print(f"TAIL1916 scope={tag} tail={tail} uniq={len(t)} uniq_share_scope={len(t)/Uu:.4f} "
              f"breakeven_nseed={be:.4f} n_nseed_above_be={int((t.nseed>be).sum())} n_below_be={int((t.nseed<be).sum())} "
              f"r_mean_pp={t.r.mean()*100:+.4f} r_med_pp={t.r.median()*100:+.4f} r_min_pp={t.r.min()*100:+.4f} r_max_pp={t.r.max()*100:+.4f} "
              f"nseed_mean={t.nseed.mean():.4f} nseed_med={t.nseed.median():.1f} nseed_min={int(t.nseed.min())} nseed_max={int(t.nseed.max())} "
              f"pooled_rows={int(t.nseed.sum())} net_pp={net*100:+.4f} gross_pp={gross*100:.4f} "
              f"g_pos_pp={P*100:+.4f} g_neg_pp={-Nn*100:+.4f} minority_side={minority} "
              f"cancel_pp={cancel*100:.4f} net_over_gross={abs(net)/gross:.4f} "
              f"corr_nseed_r_pearson={pear:+.4f} spearman={spear:+.4f} corr_nseed_absr_pearson={pear_abs:+.4f} spearman={spear_abs:+.4f}")
        check1916(f"{tag}_{tail}_cancel_eq_2minPN", abs(cancel - 2 * min(P, Nn)) < 1e-12)
        check1916(f"{tag}_{tail}_cattr_sum_eq_cancel", abs(float(t.cattr.sum()) - cancel) < 1e-12)
        for kind, col, bands in [("XBAND", "xband", XBANDS[tail]), ("NSBAND", "nsband", NSBANDS)]:
            tot_n = 0; tot_gross = 0.0; tot_cattr = 0.0
            for b in bands:
                q = t[t[col] == b]
                qnet = float(q.g.sum()); qgross = float(q.g.abs().sum()); qcattr = float(q.cattr.sum())
                tot_n += len(q); tot_gross += qgross; tot_cattr += qcattr
                print(f"{kind}1916 scope={tag} tail={tail} band={b} uniq={len(q)} "
                      f"uniq_share_tail={len(q)/len(t) if len(t) else float('nan'):.4f} "
                      f"r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} r_med_pp={q.r.median()*100 if len(q) else float('nan'):+.4f} "
                      f"r_extreme_pp={(q.r.max() if tail=='gt5' else q.r.min())*100 if len(q) else float('nan'):+.4f} "
                      f"nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} nseed_med={q.nseed.median() if len(q) else float('nan'):.1f} "
                      f"pooled_rows={int(q.nseed.sum())} net_pp={qnet*100:+.4f} gross_pp={qgross*100:.4f} "
                      f"gross_share_tail={qgross/gross if gross>0 else float('nan'):.4f} "
                      f"own_cancel_pp={(qgross-abs(qnet))*100:.4f} "
                      f"g_pos_pp={float(q.g[q.g>0].sum())*100:+.4f} g_neg_pp={float(q.g[q.g<0].sum())*100:+.4f} "
                      f"cancel_attr_pp={qcattr*100:.4f} cancel_attr_share={qcattr/cancel if cancel>0 else float('nan'):.4f}")
            check1916(f"{tag}_{tail}_{kind}_uniq_sum", tot_n == len(t))
            check1916(f"{tag}_{tail}_{kind}_gross_sum", abs(tot_gross - gross) < 1e-12)
            check1916(f"{tag}_{tail}_{kind}_cattr_sum", abs(tot_cattr - cancel) < 1e-12)
        # concentration by |g|
        tt = t.reindex(t.g.abs().sort_values(ascending=False).index)
        for k in [1, 3, 5, 10]:
            top = tt.head(k)
            print(f"CONC1916 scope={tag} tail={tail} top{k}_by_absg gross_share={float(top.g.abs().sum())/gross:.4f} "
                  f"cancel_attr_share={float(top.cattr.sum())/cancel if cancel>0 else float('nan'):.4f} "
                  f"net_pp={float(top.g.sum())*100:+.4f}")
        tail_rows[(tag, tail)] = t
# FULL cross: extreme band x coarse nseed (<10/10-19/20-29/30, 1901 frozen coarse)
for tail in ["gt5", "le-5"]:
    t = tail_rows[("FULL2021-2026", tail)].copy()
    gross = float(t.g.abs().sum()); cancel = float(t.cattr.sum())
    def coarse(n): return "<10" if n < 10 else ("10-19" if n <= 19 else ("20-29" if n <= 29 else "30"))
    t["coarse"] = [coarse(int(x)) for x in t.nseed]
    tot = 0
    for xb in XBANDS[tail]:
        for cb in ["<10", "10-19", "20-29", "30"]:
            q = t[(t.xband == xb) & (t.coarse == cb)]; tot += len(q)
            print(f"CROSS1916 tail={tail} xband={xb} nseed_coarse={cb} uniq={len(q)} "
                  f"r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} "
                  f"net_pp={float(q.g.sum())*100:+.4f} gross_pp={float(q.g.abs().sum())*100:.4f} "
                  f"gross_share={float(q.g.abs().sum())/gross:.4f} cancel_attr_pp={float(q.cattr.sum())*100:.4f} "
                  f"cancel_attr_share={float(q.cattr.sum())/cancel if cancel>0 else float('nan'):.4f}")
    check1916(f"FULL_{tail}_cross_uniq_sum", tot == len(t))
    tt = t.reindex(t.g.abs().sort_values(ascending=False).index).head(10)
    for _, row in tt.iterrows():
        print(f"TOP1916 tail={tail} date={days[int(row.en)]} code={syms[int(row.i)]} r_pp={row.r*100:+.4f} "
              f"nseed={int(row.nseed)} g_pp={row.g*100:+.4f} cancel_attr_pp={row.cattr*100:.4f} xband={row.xband}")
# anchors from 1911 report (rounded)
full_gt = tail_rows[("FULL2021-2026", "gt5")]; full_le = tail_rows[("FULL2021-2026", "le-5")]
check1916("anchor_FULL_gt5_uniq128_le5_uniq125", len(full_gt) == 128 and len(full_le) == 125)
b1911 = {(tag, x["bin"]): x for tag, x in box_rows}
check1916("anchor_FULL_gt5_cancel_share_46.9", round(b1911[("FULL2021-2026", "gt5")]["cancel_share"] * 100, 1) == 46.9)
check1916("anchor_FULL_le5_cancel_share_32.7", round(b1911[("FULL2021-2026", "le-5")]["cancel_share"] * 100, 1) == 32.7)
two_tail = [b1911[(str(y), "gt5")]["cancel_share"] + b1911[(str(y), "le-5")]["cancel_share"] for y in range(2021, 2027)]
print("TWOTAIL1916 yearly_cancel_share_pct=" + " ".join(f"{y}:{v*100:.1f}" for y, v in zip(range(2021, 2027), two_tail)))
check1916("anchor_two_tail_range_exact_67.7-92.6_1911rounded67.8", round(min(two_tail) * 100, 1) == 67.7 and round(max(two_tail) * 100, 1) == 92.6)  # 1911 text 67.8 = sum of rounded shares
print("TRIALS1916 reuse 1911/1906/1901/1896 frozen 62 nofilter FULL; new_param_search=0; "
      "extreme/nseed bands fixed round/frozen, no threshold scan, no re-split, no five-line verdict, "
      "no passing claim (292); descriptive only")
print("NOTE1916 cancel_attr is exact accounting by minority sign side, not causal contribution; "
      "removing a subgroup would change U/S/breakeven and all g_i; nseed is mechanical fill multiplicity; "
      "unique trades cluster by entry day, not independent, no p-values; 2026 is Jan-Nov entry year; "
      "delisting coverage unverified; data to 2026-11-30.")
npass16 = sum(1 for _, ok in CHECKS1916 if ok)
print(f"CHECKS1916 passed={npass16}/{len(CHECKS1916)} (plus CHECKS1901/1906/1911 above)")
assert npass16 == len(CHECKS1916)

# ---------- 1921 appended: high-multiplicity (nseed>=10) cancellation composition ----------
# Verbatim 1916 above (incl. 1901/1906/1911 engines, tables, checks). New tables only.
# Scope: FULL + each entry year; six return bins as 1906/1911; g_i=(1/U-nseed_i/S)*r_i
# within scope. Per-box cancel attribution generalised from 1916 tails to all six boxes:
# cattr_i = 2*|g_i| if sign(g_i) is its box minority sign side, else 0; sum over a box
# = box cancel (gross-|net|), sum over scope = 1911 within-box cancel total.
# High multiplicity = nseed>=10 (1916 cut, frozen, not scanned); within-high nseed bands
# 10-19/20-29/30 (1901 coarse). Return bands: bin6 primary; tail extreme bands (1916)
# for the gt5/le-5 high subset. Concentration: top-k shares of high cattr (and of scope
# total cancel), HHI/effective-N over high cattr shares, trades needed for 50/80% of high
# cattr, zero-cattr count, entry-day and stock grouping of high cattr. Descriptive only.
CHECKS1921 = []
def check1921(name, ok):
    CHECKS1921.append((name, bool(ok)))
    print(f"CHECK1921 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1921 high=nseed>=10 (1916 cut frozen, no scan); nsband_high=10-19,20-29,30 (1901 coarse); "
      "return_bands=bin6 le-5,-5~-2,-2~0,0~2,2~5,gt5 (1906) + tail extreme bands (1916); "
      "cattr_i=2*|g_i| if sign(g_i)=box minority side else 0 (1916 generalised to 6 boxes); "
      "concentration=topk/HHI/effN/zero-count/entry-day/stock shares of high cattr; descriptive only")
HIGH_BANDS = ["10-19", "20-29", "30"]
def high_band(n):
    return "10-19" if n <= 19 else ("20-29" if n <= 29 else "30")
def conc_stats(vals):
    v = np.sort(np.asarray(vals, dtype=float))[::-1]
    tot = float(v.sum())
    if tot <= 0 or len(v) == 0:
        return dict(tot=tot, top={k: float("nan") for k in [1, 3, 5, 10, 20]},
                    hhi=float("nan"), effn=float("nan"), n50=0, n80=0, npos=int((v > 0).sum()))
    shares = v / tot
    cum = np.cumsum(shares)
    return dict(tot=tot,
                top={k: float(v[:k].sum() / tot) for k in [1, 3, 5, 10, 20]},
                hhi=float((shares ** 2).sum()),
                effn=float(1.0 / (shares ** 2).sum()),
                n50=int(np.searchsorted(cum, 0.50) + 1),
                n80=int(np.searchsorted(cum, 0.80) + 1),
                npos=int((v > 0).sum()))
scope1921 = {}
for tag, s_all in [(str(y), u_all[u_all.year == y]) for y in range(2021, 2027)] + [("FULL2021-2026", u_all)]:
    s = s_all.copy().reset_index(drop=True)
    Uu = len(s); Ss = int(s.nseed.sum()); be = Ss / Uu
    s["g"] = (1.0 / Uu - s.nseed / Ss) * s.r
    s["bin6"] = [bin6(x) for x in s.r]
    s["cattr"] = 0.0; s["minority"] = ""
    box_cancel = {}
    for b in BIN6:
        idx = s.bin6 == b
        t = s[idx]
        P = float(t.g[t.g > 0].sum()); Nn = float(-t.g[t.g < 0].sum())
        minority = "pos" if P <= Nn else "neg"
        box_cancel[b] = float(t.g.abs().sum() - abs(t.g.sum()))
        s.loc[idx, "minority"] = minority
        s.loc[idx, "cattr"] = 2.0 * np.where(t.g > 0, t.g, 0.0) if minority == "pos" else 2.0 * np.where(t.g < 0, -t.g, 0.0)
    cancel_tot = float(s.cattr.sum()); gross_tot = float(s.g.abs().sum())
    hi = s[s.nseed >= 10].copy(); lo = s[s.nseed < 10].copy()
    hi["hband"] = [high_band(int(x)) for x in hi.nseed]
    cs = conc_stats(hi.cattr.values)
    cs_all = conc_stats(s.cattr.values)
    print(f"HIGH1921 scope={tag} uniq={Uu} pooled_rows={Ss} breakeven_nseed={be:.4f} "
          f"high_uniq={len(hi)} high_share_uniq={len(hi)/Uu:.4f} high_pooled_rows={int(hi.nseed.sum())} "
          f"high_share_pooled={hi.nseed.sum()/Ss:.4f} high_entry_days={hi.en.nunique()} high_stocks={hi.i.nunique()} "
          f"high_nseed_mean={hi.nseed.mean():.4f} high_nseed_med={hi.nseed.median():.1f} "
          f"high_r_mean_pp={hi.r.mean()*100:+.4f} high_r_med_pp={hi.r.median()*100:+.4f} "
          f"high_win={(hi.r>0).mean():.4f} low_r_mean_pp={lo.r.mean()*100:+.4f} "
          f"high_net_pp={float(hi.g.sum())*100:+.4f} high_gross_pp={float(hi.g.abs().sum())*100:.4f} "
          f"high_gross_share_scope={float(hi.g.abs().sum())/gross_tot:.4f} "
          f"scope_cancel_pp={cancel_tot*100:.4f} high_cattr_pp={float(hi.cattr.sum())*100:.4f} "
          f"high_cattr_share_scope_cancel={float(hi.cattr.sum())/cancel_tot:.4f} "
          f"low_cattr_share_scope_cancel={float(lo.cattr.sum())/cancel_tot:.4f} "
          f"high_cattr_pos={int((hi.cattr>0).sum())} high_cattr_zero={int((hi.cattr==0).sum())}")
    print(f"CONC1921 scope={tag} high_n={len(hi)} high_cattr_pos={cs['npos']} "
          + " ".join(f"top{k}_share_high_cattr={cs['top'][k]:.4f}" for k in [1, 3, 5, 10, 20]) + " "
          + " ".join(f"top{k}_share_scope_cancel={cs['top'][k]*float(hi.cattr.sum())/cancel_tot:.4f}" for k in [1, 5, 10])
          + f" hhi_high={cs['hhi']:.4f} effN_high={cs['effn']:.2f} n_for_50pct={cs['n50']} n_for_80pct={cs['n80']} "
          f"hhi_all={cs_all['hhi']:.4f} effN_all={cs_all['effn']:.2f} all_cattr_pos={cs_all['npos']}")
    # marginals: by return bin and by high nseed band
    for b in BIN6:
        q = hi[hi.bin6 == b]; qb = s[s.bin6 == b]
        print(f"RBAND1921 scope={tag} bin={b} minority={qb.minority.iloc[0] if len(qb) else 'NA'} "
              f"box_uniq={len(qb)} high_uniq={len(q)} high_share_of_box={len(q)/len(qb) if len(qb) else float('nan'):.4f} "
              f"high_share_of_high={len(q)/len(hi) if len(hi) else float('nan'):.4f} "
              f"r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} "
              f"net_pp={float(q.g.sum())*100:+.4f} gross_pp={float(q.g.abs().sum())*100:.4f} "
              f"cattr_pp={float(q.cattr.sum())*100:.4f} cattr_share_high={float(q.cattr.sum())/float(hi.cattr.sum()) if float(hi.cattr.sum())>0 else float('nan'):.4f} "
              f"cattr_share_box_cancel={float(q.cattr.sum())/box_cancel[b] if box_cancel[b]>0 else float('nan'):.4f} "
              f"cattr_pos={int((q.cattr>0).sum())}")
    for hb in HIGH_BANDS:
        q = hi[hi.hband == hb]
        print(f"NSBAND1921 scope={tag} band={hb} uniq={len(q)} share_of_high={len(q)/len(hi) if len(hi) else float('nan'):.4f} "
              f"pooled_rows={int(q.nseed.sum())} r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} "
              f"nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} net_pp={float(q.g.sum())*100:+.4f} "
              f"gross_pp={float(q.g.abs().sum())*100:.4f} cattr_pp={float(q.cattr.sum())*100:.4f} "
              f"cattr_share_high={float(q.cattr.sum())/float(hi.cattr.sum()) if float(hi.cattr.sum())>0 else float('nan'):.4f} "
              f"cattr_share_scope_cancel={float(q.cattr.sum())/cancel_tot:.4f} cattr_pos={int((q.cattr>0).sum())}")
    check1921(f"{tag}_cattr_sum_eq_scope_cancel", abs(cancel_tot - sum(box_cancel.values())) < 1e-12)
    check1921(f"{tag}_high_plus_low_uniq", len(hi) + len(lo) == Uu)
    check1921(f"{tag}_high_plus_low_cattr", abs(float(hi.cattr.sum() + lo.cattr.sum()) - cancel_tot) < 1e-12)
    check1921(f"{tag}_rband_high_uniq_sum", sum(len(hi[hi.bin6 == b]) for b in BIN6) == len(hi))
    check1921(f"{tag}_nsband_high_uniq_sum", sum(len(hi[hi.hband == hb]) for hb in HIGH_BANDS) == len(hi))
    check1921(f"{tag}_conc_top_monotone", cs["tot"] == 0 or cs['top'][1] <= cs['top'][3] <= cs['top'][5] <= cs['top'][10] <= cs['top'][20] <= 1.0 + 1e-12)
    scope1921[tag] = dict(s=s, hi=hi, cancel_tot=cancel_tot, box_cancel=box_cancel, cs=cs, be=be)
# FULL cross: return bin6 x high nseed band
full = scope1921["FULL2021-2026"]; hi = full["hi"]; cancel_tot = full["cancel_tot"]
hi_cattr = float(hi.cattr.sum())
tot_n = 0; tot_cattr = 0.0
for b in BIN6:
    for hb in HIGH_BANDS:
        q = hi[(hi.bin6 == b) & (hi.hband == hb)]; tot_n += len(q); tot_cattr += float(q.cattr.sum())
        print(f"CROSS1921 bin={b} nsband={hb} uniq={len(q)} share_of_high={len(q)/len(hi):.4f} "
              f"r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} r_med_pp={q.r.median()*100 if len(q) else float('nan'):+.4f} "
              f"nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} pooled_rows={int(q.nseed.sum())} "
              f"net_pp={float(q.g.sum())*100:+.4f} gross_pp={float(q.g.abs().sum())*100:.4f} "
              f"gross_share_high={float(q.g.abs().sum())/float(hi.g.abs().sum()):.4f} "
              f"cattr_pp={float(q.cattr.sum())*100:.4f} cattr_share_high={float(q.cattr.sum())/hi_cattr:.4f} "
              f"cattr_share_scope_cancel={float(q.cattr.sum())/cancel_tot:.4f} cattr_pos={int((q.cattr>0).sum())}")
check1921("FULL_cross_uniq_sum", tot_n == len(hi))
check1921("FULL_cross_cattr_sum", abs(tot_cattr - hi_cattr) < 1e-12)
# FULL tail extreme band x high nseed band (1916 bands, high subset only)
for tail in ["gt5", "le-5"]:
    t = hi[hi.bin6 == tail].copy()
    t["xband"] = [xband(tail, x) for x in t.r]
    tail_cattr_all = full["box_cancel"][tail]
    for xb in XBANDS[tail]:
        for hb in HIGH_BANDS:
            q = t[(t.xband == xb) & (t.hband == hb)]
            print(f"TAILCROSS1921 tail={tail} xband={xb} nsband={hb} uniq={len(q)} "
                  f"r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} "
                  f"net_pp={float(q.g.sum())*100:+.4f} gross_pp={float(q.g.abs().sum())*100:.4f} "
                  f"cattr_pp={float(q.cattr.sum())*100:.4f} cattr_share_tail_cancel={float(q.cattr.sum())/tail_cattr_all if tail_cattr_all>0 else float('nan'):.4f} "
                  f"cattr_share_high={float(q.cattr.sum())/hi_cattr:.4f}")
    print(f"TAILHIGH1921 tail={tail} high_uniq={len(t)} high_cattr_pp={float(t.cattr.sum())*100:.4f} "
          f"high_cattr_share_tail_cancel={float(t.cattr.sum())/tail_cattr_all:.4f} cattr_pos={int((t.cattr>0).sum())}")
# concentration grouping: entry day / stock (FULL high)
for col, lab in [("en", "entry_day"), ("i", "stock")]:
    grp = hi.groupby(col).cattr.sum().sort_values(ascending=False)
    grp_n = hi.groupby(col).size()
    print(f"GROUPCONC1921 by={lab} n_groups={len(grp)} groups_pos={int((grp>0).sum())} "
          + " ".join(f"top{k}_share_high_cattr={float(grp.head(k).sum())/hi_cattr:.4f}" for k in [1, 3, 5, 10])
          + f" max_group_cattr_pp={float(grp.iloc[0])*100:.4f} max_group_high_trades={int(grp_n.loc[grp.index[0]])}")
    check1921(f"FULL_group_{lab}_cattr_sum", abs(float(grp.sum()) - hi_cattr) < 1e-12)
# exact nseed values within high (FULL)
for ns in sorted(hi.nseed.unique()):
    q = hi[hi.nseed == ns]
    print(f"NSEEDEXACT1921 nseed={int(ns)} uniq={len(q)} pooled_rows={int(q.nseed.sum())} "
          f"r_mean_pp={q.r.mean()*100:+.4f} cattr_pp={float(q.cattr.sum())*100:.4f} "
          f"cattr_share_high={float(q.cattr.sum())/hi_cattr:.4f} cattr_pos={int((q.cattr>0).sum())}")
check1921("FULL_nseedexact_uniq_sum", sum(len(hi[hi.nseed == ns]) for ns in hi.nseed.unique()) == len(hi))
# top high cattr trades FULL
tt = hi.reindex(hi.cattr.sort_values(ascending=False).index).head(15)
cum = 0.0
for rank, (_, row) in enumerate(tt.iterrows(), 1):
    cum += float(row.cattr)
    print(f"TOP1921 rank={rank} date={days[int(row.en)]} code={syms[int(row.i)]} bin={row.bin6} r_pp={row.r*100:+.4f} "
          f"nseed={int(row.nseed)} g_pp={row.g*100:+.4f} cattr_pp={row.cattr*100:.4f} "
          f"cattr_share_high={row.cattr/hi_cattr:.4f} cum_share_high={cum/hi_cattr:.4f}")
# anchors from 1916 report (rounded): tail high counts/shares, totals
gt_hi = hi[hi.bin6 == "gt5"]; le_hi = hi[hi.bin6 == "le-5"]
check1921("anchor_FULL_uniq585", len(full["s"]) == 585)
check1921("anchor_FULL_tail_high_15_14", len(gt_hi) == 15 and len(le_hi) == 14)
check1921("anchor_FULL_gt5_high_cattr_share_75.4", round(float(gt_hi.cattr.sum()) / full["box_cancel"]["gt5"] * 100, 1) == 75.4)
check1921("anchor_FULL_le5_high_cattr_share_exact79.1_1916text79.0", round(float(le_hi.cattr.sum()) / full["box_cancel"]["le-5"] * 100, 1) == 79.1)  # exact 79.06%; 1916 text 79.0 understates by 0.1pp
print("TRIALS1921 reuse 1916/1911/1906/1901/1896 frozen 62 nofilter FULL; new_param_search=0; "
      "high cut/bands frozen from 1916/1901/1906, no threshold scan, no re-split, no five-line verdict, "
      "no passing claim (292); descriptive only")
print("NOTE1921 cattr is exact accounting by box minority sign side, not causal contribution; "
      "removing a subgroup would change U/S/breakeven/minority sides and all g_i; nseed is mechanical "
      "fill multiplicity; unique trades cluster by entry day, not independent, no p-values; "
      "2026 is Jan-Nov entry year; delisting coverage unverified; data to 2026-11-30.")
npass21 = sum(1 for _, ok in CHECKS1921 if ok)
print(f"CHECKS1921 passed={npass21}/{len(CHECKS1921)} (plus CHECKS1901/1906/1911/1916 above)")
assert npass21 == len(CHECKS1921)

# ---------- 1926 appended: yearly high-multiplicity flip composition ----------
# Verbatim 1921 above (incl. 1901/1906/1911/1916 engines, tables, checks).
# New tables only, descriptive. Question: per entry year, how do the high
# (nseed>=10, 1916/1921 frozen cut) shares (unique / pooled / cancellation
# attribution) line up against the two tail boxes' minority sign sides?
# Mechanics (1921): every scope breakeven S/U < 10, so for high trades
# sign(g_i) = -sign(r_i) always: gt5 high g<0, le-5 high g>0. A tail is
# "aligned" when its minority side equals the high g sign (gt5: neg;
# le-5: pos) -- then every high trade in it has cattr=2|g_i|>0; "flipped"
# (gt5: pos; le-5: neg) -- then every high trade in it has cattr=0 however
# large its gross. Same alignment definition extended to all six boxes
# (r<=0 boxes aligned iff minority=pos; r>0 boxes iff minority=neg) only
# to account for the non-tail residual of yearly high cattr. Alignment is
# an accounting label read off the same g_i that define cattr, not an
# independent predictor; no causal claim, no counterfactual flip (flipping
# the label alone would contradict cancel=2*min(P,N)). Flip distance of a
# box = |net| (pp): minority gross would have to grow by that much, all
# else fixed, for P=N -- stated as scale only, not a scenario.
CHECKS1926 = []
def check1926(name, ok):
    CHECKS1926.append((name, bool(ok)))
    print(f"CHECK1926 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1926 high=nseed>=10 (1921 frozen); aligned_tail=gt5 minority neg / le-5 minority pos "
      "(=high g sign, since breakeven<10 every scope); flipped=opposite minority; "
      "aligned6=r<=0 boxes minority pos, r>0 boxes minority neg; "
      "shares=high uniq/pooled/cattr shares per entry year + FULL; "
      "flip_distance_pp=|box net| scale only; descriptive only, alignment is accounting label not predictor")
ALIGNED_MINORITY = {"le-5": "pos", "-5~-2": "pos", "-2~0": "pos",
                    "0~2": "neg", "2~5": "neg", "gt5": "neg"}
year1926 = {}
for tag in [str(y) for y in range(2021, 2027)] + ["FULL2021-2026"]:
    sc = scope1921[tag]; s = sc["s"]; hi = sc["hi"]; cancel_tot = sc["cancel_tot"]
    Uu = len(s); Ss = int(s.nseed.sum())
    hi_cattr = float(hi.cattr.sum()); hi_gross = float(hi.g.abs().sum())
    rows = {}
    for b in BIN6:
        qb = s[s.bin6 == b]; q = hi[hi.bin6 == b]
        minority = str(qb.minority.iloc[0]) if len(qb) else "NA"
        aligned = minority == ALIGNED_MINORITY[b]
        P = float(qb.g[qb.g > 0].sum()); Nn = float(-qb.g[qb.g < 0].sum())
        rows[b] = dict(minority=minority, aligned=aligned, box_n=len(qb), hi_n=len(q),
                       box_net=float(qb.g.sum()), box_gross=float(qb.g.abs().sum()),
                       box_cancel=sc["box_cancel"][b], P=P, N=Nn,
                       hi_gross=float(q.g.abs().sum()), hi_cattr=float(q.cattr.sum()),
                       hi_net=float(q.g.sum()))
        print(f"BOX1926 scope={tag} bin={b} minority={minority} aligned={aligned} "
              f"box_uniq={len(qb)} high_uniq={len(q)} high_share_box={len(q)/len(qb) if len(qb) else float('nan'):.4f} "
              f"box_net_pp={rows[b]['box_net']*100:+.4f} box_gross_pp={rows[b]['box_gross']*100:.4f} "
              f"g_pos_pp={P*100:+.4f} g_neg_pp={-Nn*100:+.4f} minority_over_majority={min(P,Nn)/max(P,Nn) if max(P,Nn)>0 else float('nan'):.4f} "
              f"flip_distance_pp={abs(rows[b]['box_net'])*100:.4f} box_cancel_pp={rows[b]['box_cancel']*100:.4f} "
              f"high_gross_pp={rows[b]['hi_gross']*100:.4f} high_gross_share_box_gross={rows[b]['hi_gross']/rows[b]['box_gross'] if rows[b]['box_gross']>0 else float('nan'):.4f} "
              f"high_cattr_pp={rows[b]['hi_cattr']*100:.4f} "
              f"high_cattr_share_box_cancel={rows[b]['hi_cattr']/rows[b]['box_cancel'] if rows[b]['box_cancel']>0 else float('nan'):.4f} "
              f"high_cattr_share_scope_cancel={rows[b]['hi_cattr']/cancel_tot:.4f}")
    tails = ["gt5", "le-5"]; mid = [b for b in BIN6 if b not in tails]
    n_al_tail = sum(rows[b]["aligned"] for b in tails)
    n_al6 = sum(rows[b]["aligned"] for b in BIN6)
    hi_al_gross = sum(rows[b]["hi_gross"] for b in BIN6 if rows[b]["aligned"])
    hi_flip_gross = sum(rows[b]["hi_gross"] for b in BIN6 if not rows[b]["aligned"])
    tail_hi_cattr = sum(rows[b]["hi_cattr"] for b in tails)
    mid_hi_cattr = sum(rows[b]["hi_cattr"] for b in mid)
    tail_hi_n = sum(rows[b]["hi_n"] for b in tails)
    tail_hi_gross = sum(rows[b]["hi_gross"] for b in tails)
    print(f"YEAR1926 scope={tag} uniq={Uu} pooled_rows={Ss} breakeven_nseed={sc['be']:.4f} "
          f"high_uniq={len(hi)} high_share_uniq={len(hi)/Uu:.4f} high_pooled_rows={int(hi.nseed.sum())} "
          f"high_share_pooled={hi.nseed.sum()/Ss:.4f} scope_cancel_pp={cancel_tot*100:.4f} "
          f"high_gross_pp={hi_gross*100:.4f} high_gross_share_scope_gross={hi_gross/float(s.g.abs().sum()):.4f} "
          f"high_cattr_pp={hi_cattr*100:.4f} high_cattr_share_scope_cancel={hi_cattr/cancel_tot:.4f} "
          f"high_cattr_pos={int((hi.cattr>0).sum())} high_cattr_zero={int((hi.cattr==0).sum())} "
          f"gt5_minority={rows['gt5']['minority']} gt5_aligned={rows['gt5']['aligned']} gt5_high_uniq={rows['gt5']['hi_n']} "
          f"le5_minority={rows['le-5']['minority']} le5_aligned={rows['le-5']['aligned']} le5_high_uniq={rows['le-5']['hi_n']} "
          f"aligned_tails={n_al_tail}/2 aligned_boxes6={n_al6}/6 "
          f"tail_high_uniq={tail_hi_n} tail_high_share_of_high={tail_hi_n/len(hi) if len(hi) else float('nan'):.4f} "
          f"tail_high_gross_pp={tail_hi_gross*100:.4f} tail_high_cattr_pp={tail_hi_cattr*100:.4f} "
          f"tail_high_cattr_share_scope_cancel={tail_hi_cattr/cancel_tot:.4f} "
          f"tail_high_cattr_share_high_cattr={tail_hi_cattr/hi_cattr if hi_cattr>0 else float('nan'):.4f} "
          f"mid4_high_cattr_pp={mid_hi_cattr*100:.4f} mid4_high_cattr_share_scope_cancel={mid_hi_cattr/cancel_tot:.4f} "
          f"aligned6_high_gross_pp={hi_al_gross*100:.4f} flipped6_high_gross_pp={hi_flip_gross*100:.4f} "
          f"aligned6_share_high_gross={hi_al_gross/hi_gross if hi_gross>0 else float('nan'):.4f}")
    check1926(f"{tag}_breakeven_below10", sc["be"] < 10)
    check1926(f"{tag}_high_g_sign_eq_minus_r_sign",
              bool(((hi.g > 0) == (hi.r < 0)).all()) and bool((hi.r != 0).all()))
    check1926(f"{tag}_aligned_box_high_cattr_eq_2gross",
              all(abs(rows[b]["hi_cattr"] - 2 * rows[b]["hi_gross"]) < 1e-12 for b in BIN6 if rows[b]["aligned"]))
    check1926(f"{tag}_flipped_box_high_cattr_zero",
              all(rows[b]["hi_cattr"] == 0.0 for b in BIN6 if not rows[b]["aligned"]))
    check1926(f"{tag}_tail_plus_mid4_eq_high_cattr", abs(tail_hi_cattr + mid_hi_cattr - hi_cattr) < 1e-12)
    check1926(f"{tag}_aligned_plus_flipped_gross_eq_high_gross", abs(hi_al_gross + hi_flip_gross - hi_gross) < 1e-12)
    year1926[tag] = dict(rows=rows, hi_share_uniq=len(hi)/Uu, hi_share_pooled=float(hi.nseed.sum()/Ss),
                         hi_cattr_share=hi_cattr/cancel_tot, n_al_tail=n_al_tail, n_al6=n_al6,
                         tail_hi_cattr_share_scope=tail_hi_cattr/cancel_tot,
                         mid_hi_cattr_share_scope=mid_hi_cattr/cancel_tot)
# year-to-year transitions (entry years only; FULL is a re-normalised scope, not a year)
prev = None
for y in range(2021, 2027):
    cur = year1926[str(y)]
    if prev is not None:
        p = year1926[str(y - 1)]
        print(f"TRANS1926 {y-1}->{y} gt5_minority={p['rows']['gt5']['minority']}->{cur['rows']['gt5']['minority']} "
              f"gt5_flip={p['rows']['gt5']['minority'] != cur['rows']['gt5']['minority']} "
              f"le5_minority={p['rows']['le-5']['minority']}->{cur['rows']['le-5']['minority']} "
              f"le5_flip={p['rows']['le-5']['minority'] != cur['rows']['le-5']['minority']} "
              f"aligned_tails={p['n_al_tail']}->{cur['n_al_tail']} aligned_boxes6={p['n_al6']}->{cur['n_al6']} "
              f"d_high_share_uniq_pp={(cur['hi_share_uniq']-p['hi_share_uniq'])*100:+.2f} "
              f"d_high_share_pooled_pp={(cur['hi_share_pooled']-p['hi_share_pooled'])*100:+.2f} "
              f"d_high_cattr_share_pp={(cur['hi_cattr_share']-p['hi_cattr_share'])*100:+.2f}")
    prev = cur
# tail-year cell census + direction vs FULL
full_rows = year1926["FULL2021-2026"]["rows"]
cells = {"aligned_high_pos": 0, "aligned_high_zero": 0, "flipped_high_pos": 0, "flipped_high_zero": 0}
same_as_full = {"gt5": 0, "le-5": 0}
for y in range(2021, 2027):
    for b in ["gt5", "le-5"]:
        r = year1926[str(y)]["rows"][b]
        key = ("aligned" if r["aligned"] else "flipped") + ("_high_pos" if r["hi_n"] > 0 else "_high_zero")
        cells[key] += 1
        same_as_full[b] += int(r["minority"] == full_rows[b]["minority"])
print(f"CENSUS1926 tail_year_cells=12 aligned_high_pos={cells['aligned_high_pos']} aligned_high_zero={cells['aligned_high_zero']} "
      f"flipped_high_pos={cells['flipped_high_pos']} flipped_high_zero={cells['flipped_high_zero']} "
      f"gt5_years_same_minority_as_FULL={same_as_full['gt5']}/6 le5_years_same_minority_as_FULL={same_as_full['le-5']}/6 "
      f"years_both_tails_aligned={sum(year1926[str(y)]['n_al_tail']==2 for y in range(2021,2027))} "
      f"years_one_tail_aligned={sum(year1926[str(y)]['n_al_tail']==1 for y in range(2021,2027))} "
      f"years_no_tail_aligned={sum(year1926[str(y)]['n_al_tail']==0 for y in range(2021,2027))}")
check1926("census_cells_sum12", sum(cells.values()) == 12)
# descriptive association across the 6 entry years (n=6, no p-values; alignment
# is read off the same g_i, so this is bookkeeping co-movement, not evidence)
for lab, xs in [("aligned_tails", [year1926[str(y)]["n_al_tail"] for y in range(2021, 2027)]),
                ("aligned_boxes6", [year1926[str(y)]["n_al6"] for y in range(2021, 2027)]),
                ("high_share_uniq", [year1926[str(y)]["hi_share_uniq"] for y in range(2021, 2027)]),
                ("high_share_pooled", [year1926[str(y)]["hi_share_pooled"] for y in range(2021, 2027)])]:
    ys = [year1926[str(y)]["hi_cattr_share"] for y in range(2021, 2027)]
    print(f"ASSOC1926 n_years=6 x={lab} y=high_cattr_share_scope_cancel "
          f"pearson={float(np.corrcoef(xs, ys)[0,1]):+.4f} spearman={float(stats.spearmanr(xs, ys).statistic):+.4f}")
# anchors from 1921 report (rounded): yearly high cattr shares + tail minority sequence
exp_share = {2021: 94.45, 2022: 0.49, 2023: 3.45, 2024: 23.61, 2025: 15.94, 2026: 0.00}
for y in range(2021, 2027):
    check1926(f"anchor{y}_high_cattr_share", round(year1926[str(y)]["hi_cattr_share"] * 100, 2) == exp_share[y])
check1926("anchor_FULL_high_cattr_share_70.14", round(year1926["FULL2021-2026"]["hi_cattr_share"] * 100, 2) == 70.14)
exp_min = {"gt5": ["neg", "neg", "pos", "pos", "pos", "neg"],
           "le-5": ["pos", "neg", "neg", "pos", "pos", "neg"]}
for b in ["gt5", "le-5"]:
    check1926(f"anchor_{b}_minority_sequence",
              [year1926[str(y)]["rows"][b]["minority"] for y in range(2021, 2027)] == exp_min[b])
print("TRIALS1926 reuse 1921/1916/1911/1906/1901/1896 frozen 62 nofilter FULL; new_param_search=0; "
      "high cut/bins frozen, no threshold scan, no re-split, no five-line verdict, "
      "no passing claim (292); descriptive only")
print("NOTE1926 aligned/flipped is an accounting label derived from the same g_i as cattr "
      "(minority side vs mechanical high g sign), not an independent variable or causal driver; "
      "yearly scopes re-normalise weights within year, FULL re-normalises over 585, shares not additive; "
      "high counts per year are 6-17 and tail high counts 0-5, single trades move shares; "
      "unique trades cluster by entry day, not independent, no p-values; 2026 is Jan-Nov entry year; "
      "delisting coverage unverified; data to 2026-11-30.")
npass26 = sum(1 for _, ok in CHECKS1926 if ok)
print(f"CHECKS1926 passed={npass26}/{len(CHECKS1926)} (plus CHECKS1901/1906/1911/1916/1921 above)")
assert npass26 == len(CHECKS1926)

# ---------- 1931 appended: minority-side multiplicity composition of aligned config ----------
# Verbatim 1926 above (incl. 1901/1906/1911/1916/1921 engines, tables, checks).
# New tables only, descriptive. Question: is the full-period two-tail aligned
# configuration (1926: gt5 minority neg, le-5 minority pos) universal across
# entry years in terms of WHO sits on the minority side by multiplicity nseed?
# Mechanics: g_i=(1/U-nseed_i/S)*r_i, breakeven be=S/U<10 every scope.
# gt5 (r>0): g<0 iff nseed>be. le-5 (r<0): g>0 iff nseed>be. Hence an ALIGNED
# tail's minority side is exactly its nseed>be trades (high nseed>=10 plus the
# intermediate be<nseed<10), and a FLIPPED tail's minority side is exactly its
# nseed<be trades (therefore zero high by construction). Composition is read
# in frozen 1916 nseed bands 1/2/3/4-9/10-19/20-29/30 plus coarse <10 vs >=10
# (1921 high cut); no new cut, no scan. Minority gross = min(P,N); a subgroup's
# share of minority gross = its share of box cancel (cattr=2*minority gross).
# Alignment/minority are accounting labels from the same g_i, not predictors;
# FULL re-normalises over 585 and is not a seventh year / not independent of
# yearly scopes (yearly g_i use year-specific U/S/be, so a trade can switch
# side between scopes). No causal claim, no counterfactual, no p-values.
CHECKS1931 = []
def check1931(name, ok):
    CHECKS1931.append((name, bool(ok)))
    print(f"CHECK1931 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1931 aligned_tail=gt5 minority neg / le-5 minority pos (1926); "
      "minority_side=trades with sign(g)=box minority sign (g!=0); "
      "aligned minority == nseed>breakeven trades, flipped minority == nseed<breakeven trades; "
      "bands=1,2,3,4-9,10-19,20-29,30 (1916 frozen) + coarse low<10/high>=10 (1921 frozen); "
      "minority_gross=min(P,N), subgroup share of minority gross = share of box cancel; descriptive only")
cell1931 = {}
for tag in [str(y) for y in range(2021, 2027)] + ["FULL2021-2026"]:
    sc = scope1921[tag]; s = sc["s"]; be = sc["be"]; cancel_tot = sc["cancel_tot"]
    for tail in ["gt5", "le-5"]:
        t = s[s.bin6 == tail].copy()
        minority = str(t.minority.iloc[0])
        aligned = minority == ALIGNED_MINORITY[tail]
        m = t[((t.g > 0) if minority == "pos" else (t.g < 0))].copy()
        maj = t[((t.g < 0) if minority == "pos" else (t.g > 0))].copy()
        m["nsband"] = [nsband(int(x)) for x in m.nseed]
        P = float(t.g[t.g > 0].sum()); Nn = float(-t.g[t.g < 0].sum())
        gross_min = float(m.g.abs().sum()); gross_maj = float(maj.g.abs().sum())
        hi_m = m[m.nseed >= 10]; lo_m = m[m.nseed < 10]
        mid_m = m[(m.nseed > be) & (m.nseed < 10)]
        hi_maj = maj[maj.nseed >= 10]
        top = np.sort(m.g.abs().values)[::-1]
        def topshare(k):
            return float(top[:k].sum() / gross_min) if gross_min > 0 and len(top) else float("nan")
        print(f"CELL1931 scope={tag} tail={tail} aligned={aligned} minority={minority} breakeven={be:.4f} "
              f"box_uniq={len(t)} minority_uniq={len(m)} minority_share_box_uniq={len(m)/len(t):.4f} "
              f"majority_uniq={len(maj)} g_zero_uniq={int((t.g==0).sum())} "
              f"minority_gross_pp={gross_min*100:.4f} majority_gross_pp={gross_maj*100:.4f} "
              f"minority_over_majority={gross_min/gross_maj if gross_maj>0 else float('nan'):.4f} "
              f"box_cancel_pp={sc['box_cancel'][tail]*100:.4f} "
              f"minority_nseed_mean={m.nseed.mean() if len(m) else float('nan'):.4f} "
              f"minority_nseed_med={m.nseed.median() if len(m) else float('nan'):.1f} "
              f"minority_nseed_min={int(m.nseed.min()) if len(m) else -1} minority_nseed_max={int(m.nseed.max()) if len(m) else -1} "
              f"minority_pooled_rows={int(m.nseed.sum())} minority_pooled_share_box={m.nseed.sum()/t.nseed.sum():.4f} "
              f"minority_r_mean_pp={m.r.mean()*100 if len(m) else float('nan'):+.4f} "
              f"high_in_minority_uniq={len(hi_m)} high_share_minority_uniq={len(hi_m)/len(m) if len(m) else float('nan'):.4f} "
              f"high_gross_share_minority={float(hi_m.g.abs().sum())/gross_min if gross_min>0 else float('nan'):.4f} "
              f"high_gross_pp={float(hi_m.g.abs().sum())*100:.4f} "
              f"low_in_minority_uniq={len(lo_m)} low_gross_share_minority={float(lo_m.g.abs().sum())/gross_min if gross_min>0 else float('nan'):.4f} "
              f"mid_be_to_10_uniq={len(mid_m)} mid_gross_share_minority={float(mid_m.g.abs().sum())/gross_min if gross_min>0 else float('nan'):.4f} "
              f"high_in_majority_uniq={len(hi_maj)} high_majority_gross_pp={float(hi_maj.g.abs().sum())*100:.4f} "
              f"top1_share_minority_gross={topshare(1):.4f} top3_share_minority_gross={topshare(3):.4f} "
              f"top5_share_minority_gross={topshare(5):.4f}")
        tot_n = 0; tot_gross = 0.0
        for b in NSBANDS:
            q = m[m.nsband == b]; tot_n += len(q); tot_gross += float(q.g.abs().sum())
            print(f"BAND1931 scope={tag} tail={tail} aligned={aligned} nsband={b} uniq={len(q)} "
                  f"share_minority_uniq={len(q)/len(m) if len(m) else float('nan'):.4f} "
                  f"pooled_rows={int(q.nseed.sum())} nseed_mean={q.nseed.mean() if len(q) else float('nan'):.4f} "
                  f"r_mean_pp={q.r.mean()*100 if len(q) else float('nan'):+.4f} "
                  f"gross_pp={float(q.g.abs().sum())*100:.4f} "
                  f"gross_share_minority={float(q.g.abs().sum())/gross_min if gross_min>0 else float('nan'):.4f} "
                  f"cattr_pp={float(q.cattr.sum())*100:.4f} "
                  f"cattr_share_box_cancel={float(q.cattr.sum())/sc['box_cancel'][tail] if sc['box_cancel'][tail]>0 else float('nan'):.4f}")
        check1931(f"{tag}_{tail}_band_uniq_sum", tot_n == len(m))
        check1931(f"{tag}_{tail}_band_gross_sum", abs(tot_gross - gross_min) < 1e-12)
        check1931(f"{tag}_{tail}_minority_plus_majority_plus_zero_eq_box",
                  len(m) + len(maj) + int((t.g == 0).sum()) == len(t))
        check1931(f"{tag}_{tail}_minority_gross_eq_minPN", abs(gross_min - min(P, Nn)) < 1e-12)
        check1931(f"{tag}_{tail}_minority_cattr_eq_2gross_eq_box_cancel",
                  abs(float(m.cattr.sum()) - 2 * gross_min) < 1e-12
                  and abs(float(m.cattr.sum()) - sc["box_cancel"][tail]) < 1e-12)
        if aligned:
            check1931(f"{tag}_{tail}_aligned_minority_all_nseed_above_be", bool((m.nseed > be).all()))
            check1931(f"{tag}_{tail}_aligned_majority_no_high", len(hi_maj) == 0)
        else:
            check1931(f"{tag}_{tail}_flipped_minority_all_nseed_below_be", bool((m.nseed < be).all()))
            check1931(f"{tag}_{tail}_flipped_minority_no_high", len(hi_m) == 0)
        cell1931[(tag, tail)] = dict(aligned=aligned, minority=minority, m=m, box_n=len(t),
                                     gross_min=gross_min, gross_maj=gross_maj,
                                     hi_n=len(hi_m), hi_gross=float(hi_m.g.abs().sum()),
                                     lo_n=len(lo_m), lo_gross=float(lo_m.g.abs().sum()),
                                     mid_n=len(mid_m), mid_gross=float(mid_m.g.abs().sum()))
# per-scope two-tail minority combined + aligned-tails-only combined
scope1931 = {}
for tag in [str(y) for y in range(2021, 2027)] + ["FULL2021-2026"]:
    cells = [cell1931[(tag, "gt5")], cell1931[(tag, "le-5")]]
    al = [c for c in cells if c["aligned"]]
    for lab, cs in [("both_tails", cells), ("aligned_tails_only", al)]:
        n = sum(len(c["m"]) for c in cs); gr = sum(c["gross_min"] for c in cs)
        hi_n = sum(c["hi_n"] for c in cs); hi_gr = sum(c["hi_gross"] for c in cs)
        lo_n = sum(c["lo_n"] for c in cs); mid_n = sum(c["mid_n"] for c in cs)
        mid_gr = sum(c["mid_gross"] for c in cs)
        bands = {b: 0 for b in NSBANDS}; band_gr = {b: 0.0 for b in NSBANDS}
        for c in cs:
            for b in NSBANDS:
                q = c["m"][c["m"].nsband == b]; bands[b] += len(q); band_gr[b] += float(q.g.abs().sum())
        print(f"SCOPE1931 scope={tag} group={lab} n_tails={len(cs)} aligned_tails={sum(c['aligned'] for c in cells)}/2 "
              f"minority_uniq={n} minority_gross_pp={gr*100:.4f} "
              f"high_uniq={hi_n} high_share_minority_uniq={hi_n/n if n else float('nan'):.4f} "
              f"high_gross_share_minority={hi_gr/gr if gr>0 else float('nan'):.4f} "
              f"low_uniq={lo_n} mid_be_to_10_uniq={mid_n} "
              f"mid_gross_share_minority={mid_gr/gr if gr>0 else float('nan'):.4f} "
              + " ".join(f"band{b}_uniq={bands[b]}" for b in NSBANDS) + " "
              + " ".join(f"band{b}_gross_share={band_gr[b]/gr if gr>0 else float('nan'):.4f}" for b in NSBANDS))
        if lab == "both_tails":
            scope1931[tag] = dict(n=n, gross=gr, hi_n=hi_n, hi_gross=hi_gr,
                                  n_al=sum(c["aligned"] for c in cells))
    check1931(f"{tag}_scope_band_uniq_sum",
              sum(sum(len(c["m"][c["m"].nsband == b]) for b in NSBANDS) for c in cells)
              == sum(len(c["m"]) for c in cells))
# exact nseed distribution on minority side: FULL + 2021 (the two both-aligned scopes)
for tag in ["FULL2021-2026", "2021"]:
    for tail in ["gt5", "le-5"]:
        c = cell1931[(tag, tail)]; m = c["m"]
        for ns in sorted(m.nseed.unique()):
            q = m[m.nseed == ns]
            print(f"EXACT1931 scope={tag} tail={tail} aligned={c['aligned']} nseed={int(ns)} uniq={len(q)} "
                  f"share_minority_uniq={len(q)/len(m):.4f} pooled_rows={int(q.nseed.sum())} "
                  f"gross_pp={float(q.g.abs().sum())*100:.4f} "
                  f"gross_share_minority={float(q.g.abs().sum())/c['gross_min']:.4f}")
        check1931(f"{tag}_{tail}_exact_uniq_sum",
                  sum(len(m[m.nseed == ns]) for ns in m.nseed.unique()) == len(m))
# universality census over the 12 yearly tail cells (FULL excluded: not independent)
yr_cells = [(y, tail, cell1931[(str(y), tail)]) for y in range(2021, 2027) for tail in ["gt5", "le-5"]]
al_yr = [(y, t, c) for y, t, c in yr_cells if c["aligned"]]
fl_yr = [(y, t, c) for y, t, c in yr_cells if not c["aligned"]]
def rng(vals):
    v = np.asarray(vals, dtype=float)
    return f"min={v.min():.4f} med={np.median(v):.4f} max={v.max():.4f}" if len(v) else "NA"
print(f"CENSUS1931 yearly_tail_cells=12 aligned_cells={len(al_yr)} flipped_cells={len(fl_yr)} "
      f"aligned_cells_with_high={sum(c['hi_n']>0 for _,_,c in al_yr)} aligned_cells_high_zero={sum(c['hi_n']==0 for _,_,c in al_yr)} "
      f"flipped_cells_with_high={sum(c['hi_n']>0 for _,_,c in fl_yr)} "
      f"years_both_aligned={sum(scope1931[str(y)]['n_al']==2 for y in range(2021,2027))} "
      f"years_one_aligned={sum(scope1931[str(y)]['n_al']==1 for y in range(2021,2027))} "
      f"years_none_aligned={sum(scope1931[str(y)]['n_al']==0 for y in range(2021,2027))}")
print("ALIGNED_YEARLY1931 high_gross_share_minority " + rng([c["hi_gross"]/c["gross_min"] for _,_,c in al_yr])
      + " high_share_minority_uniq " + rng([c["hi_n"]/len(c["m"]) for _,_,c in al_yr])
      + " minority_share_box_uniq " + rng([len(c["m"])/c["box_n"] for _,_,c in al_yr]))
print("FLIPPED_YEARLY1931 high_gross_share_minority " + rng([c["hi_gross"]/c["gross_min"] for _,_,c in fl_yr])
      + " minority_nseed_max " + rng([float(c["m"].nseed.max()) for _,_,c in fl_yr])
      + " minority_share_box_uniq " + rng([len(c["m"])/c["box_n"] for _,_,c in fl_yr]))
for y, t, c in yr_cells:
    print(f"YEARCELL1931 year={y} tail={t} aligned={c['aligned']} minority_uniq={len(c['m'])} box_uniq={c['box_n']} "
          f"high_uniq={c['hi_n']} high_share_minority_uniq={c['hi_n']/len(c['m']):.4f} "
          f"high_gross_share_minority={c['hi_gross']/c['gross_min']:.4f} "
          f"mid_be_to_10_uniq={c['mid_n']} mid_gross_share_minority={c['mid_gross']/c['gross_min']:.4f}")
# anchors from 1926 report: aligned census + FULL tail high counts on minority side
check1931("anchor_yearly_aligned_cells_6_flipped_6", len(al_yr) == 6 and len(fl_yr) == 6)
check1931("anchor_FULL_both_aligned_2021_both_aligned",
          scope1931["FULL2021-2026"]["n_al"] == 2 and scope1931["2021"]["n_al"] == 2
          and sum(scope1931[str(y)]["n_al"] == 2 for y in range(2021, 2027)) == 1)
check1931("anchor_FULL_minority_high_gt5_15_le5_14",
          cell1931[("FULL2021-2026", "gt5")]["hi_n"] == 15
          and cell1931[("FULL2021-2026", "le-5")]["hi_n"] == 14)
check1931("anchor_2021_minority_high_gt5_2_le5_4",
          cell1931[("2021", "gt5")]["hi_n"] == 2 and cell1931[("2021", "le-5")]["hi_n"] == 4)
print("TRIALS1931 reuse 1926/1921/1916/1911/1906/1901/1896 frozen 62 nofilter FULL; new_param_search=0; "
      "high cut/bands frozen, no threshold scan, no re-split, no five-line verdict, "
      "no passing claim (292); descriptive only")
print("NOTE1931 minority/alignment are accounting labels from the same g_i as cattr, not predictors; "
      "aligned minority is mechanically nseed>breakeven and flipped minority nseed<breakeven, so high "
      "presence/absence on the minority side is an identity, only its share within the minority is "
      "descriptive content; yearly scopes re-normalise U/S/breakeven within year, FULL over 585, "
      "shares not additive and FULL not independent of years; tail minority counts are small, single "
      "trades move shares; unique trades cluster by entry day, not independent, no p-values; "
      "2026 is Jan-Nov entry year; delisting coverage unverified; data to 2026-11-30.")
npass31 = sum(1 for _, ok in CHECKS1931 if ok)
print(f"CHECKS1931 passed={npass31}/{len(CHECKS1931)} (plus CHECKS1901/1906/1911/1916/1921/1926 above)")
assert npass31 == len(CHECKS1931)

# ---------- 1936 appended: 2021 aligned-year minority 6 trades + be=9.1837 ----------
# Verbatim 1931 above (incl. 1901/1906/1911/1916/1921/1926 engines, tables,
# checks). New tables only, descriptive. Question: decompose (a) the 6 minority
# trades of 2021, the only both-tails-aligned entry year (1931: gt5 minority
# 2 + le-5 minority 4, all high nseed>=10), (b) where breakeven be=S/U=9.1837
# comes from, (c) why 2021 is the only such year. Mechanics (1931): within a
# scope g_i=(1/U-nseed_i/S)*r_i, be=S/U=mean nseed. gt5 (r>0): g<0 iff
# nseed>be; le-5 (r<0): g>0 iff nseed>be. Hence for BOTH tails, aligned
# (gt5 minority neg / le-5 minority pos) iff gross of nseed>be side <
# gross of nseed<be side in that tail, and the aligned minority is exactly
# the nseed>be side. Mid band be<nseed<10 contains an integer nseed iff
# be<9; if 9<=be<10 then nseed>be iff nseed>=10 exactly (minority=all high,
# mid empty by arithmetic). No new cut/scan/re-split; pool_day = candidate
# pool size on attempt day (1901); alignment/be are accounting quantities
# from the same g_i, not predictors; no causal claim, no p-values.
CHECKS1936 = []
def check1936(name, ok):
    CHECKS1936.append((name, bool(ok)))
    print(f"CHECK1936 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1936 scope2021 minority6=gt5 minority(neg)2+le-5 minority(pos)4 (1931); "
      "be=S/U=mean nseed within scope; aligned tail iff gross(nseed>be)<gross(nseed<be) "
      "in that tail (both tails); mid be<nseed<10 has integer iff be<9, 9<=be<10 => "
      "nseed>be iff nseed>=10; descriptive only")
year1936 = {}
for tag in [str(y) for y in range(2021, 2027)] + ["FULL2021-2026"]:
    sc = scope1921[tag]; s = sc["s"]; be = sc["be"]
    Uu = len(s); Ss = int(s.nseed.sum())
    pooled_rows = df_ if tag == "FULL2021-2026" else df_[df_.year == int(tag)]
    per_seed = pooled_rows.groupby("sd").size()
    cand_t = [t for t in range(s0, e0) if cands[t] is not None
              and (tag == "FULL2021-2026" or int(days[t][:4]) == int(tag))]
    pools = np.array([len(cands[t]) for t in cand_t], dtype=float)
    hi = s[s.nseed >= 10]
    mid_ints = [n for n in range(1, 10) if be < n < 10]
    print(f"BE1936 scope={tag} uniq_U={Uu} pooled_S={Ss} be_S_over_U={Ss/Uu:.4f} be_exact={Ss}/{Uu} "
          f"nseed_mean={s.nseed.mean():.4f} nseed_med={s.nseed.median():.1f} "
          f"nseed_min={int(s.nseed.min())} nseed_max={int(s.nseed.max())} "
          f"entries_per_seed_mean={Ss/30:.4f} per_seed_min={int(per_seed.min())} per_seed_max={int(per_seed.max())} "
          f"per_seed_dist=" + ",".join(f"{int(k)}:{int(v)}" for k, v in per_seed.value_counts().sort_index().items()) + " "
          f"entry_days={s.en.nunique()} uniq_per_entry_day={Uu/s.en.nunique():.4f} "
          f"max_uniq_same_entry_day={int(s.groupby('en').size().max())} stocks={s.i.nunique()} "
          f"uniq_per_pooled_row={Uu/Ss:.4f} high_uniq={len(hi)} high_share_uniq={len(hi)/Uu:.4f} "
          f"high_pooled_rows={int(hi.nseed.sum())} high_share_pooled={hi.nseed.sum()/Ss:.4f} "
          f"nseed1_uniq={int((s.nseed==1).sum())} nseed1_share_uniq={(s.nseed==1).mean():.4f} "
          f"above_be_uniq={int((s.nseed>be).sum())} below_be_uniq={int((s.nseed<be).sum())} "
          f"equal_be_uniq={int((s.nseed==be).sum())} mid_ints_be_to_10={mid_ints} "
          f"mid_uniq_scope={int(((s.nseed>be)&(s.nseed<10)).sum())}")
    print(f"POOL1936 scope={tag} cand_days={len(cand_t)} cand_pool_mean={pools.mean():.4f} "
          f"cand_pool_med={np.median(pools):.1f} cand_pool_min={int(pools.min())} cand_pool_max={int(pools.max())} "
          f"cand_pool_eq1_share={(pools==1).mean():.4f} cand_pool_le3_share={(pools<=3).mean():.4f} "
          f"cand_pool_ge8_share={(pools>=8).mean():.4f} "
          f"uniq_pool_day_mean={s.pool_day.mean():.4f} uniq_pool_day_med={s.pool_day.median():.1f} "
          f"uniq_pool_day_min={int(s.pool_day.min())} uniq_pool_day_max={int(s.pool_day.max())} "
          f"uniq_pool_le3_share={(s.pool_day<=3).mean():.4f} uniq_pool_ge8_share={(s.pool_day>=8).mean():.4f}")
    band_counts = {b: int(sum(nsband(int(x)) == b for x in s.nseed)) for b in NSBANDS}
    print(f"NSDIST1936 scope={tag} " + " ".join(f"band{b}_uniq={band_counts[b]}" for b in NSBANDS)
          + " " + " ".join(f"band{b}_share_uniq={band_counts[b]/Uu:.4f}" for b in NSBANDS))
    tails = {}
    for tail in ["gt5", "le-5"]:
        c = cell1931[(tag, tail)]; t = s[s.bin6 == tail]
        above = t[t.nseed > be]; below = t[t.nseed < be]
        g_above = float(above.g.abs().sum()); g_below = float(below.g.abs().sum())
        tails[tail] = dict(aligned=c["aligned"], ratio=g_above/g_below if g_below > 0 else float("nan"),
                           g_above=g_above, g_below=g_below, n_above=len(above), n_below=len(below))
        print(f"ALIGN1936 scope={tag} tail={tail} aligned={c['aligned']} minority={c['minority']} "
              f"box_uniq={len(t)} above_be_uniq={len(above)} above_be_gross_pp={g_above*100:.4f} "
              f"below_be_uniq={len(below)} below_be_gross_pp={g_below*100:.4f} "
              f"gross_ratio_above_over_below={g_above/g_below if g_below>0 else float('nan'):.4f} "
              f"gross_gap_below_minus_above_pp={(g_below-g_above)*100:+.4f} "
              f"minority_uniq={len(c['m'])} minority_gross_pp={c['gross_min']*100:.4f} "
              f"majority_gross_pp={c['gross_maj']*100:.4f} high_in_box_uniq={int((t.nseed>=10).sum())} "
              f"mid_in_box_uniq={int(((t.nseed>be)&(t.nseed<10)).sum())}")
        check1936(f"{tag}_{tail}_aligned_iff_above_gross_lt_below",
                  c["aligned"] == (g_above < g_below))
        check1936(f"{tag}_{tail}_above_plus_below_eq_box",
                  len(above) + len(below) + int((t.nseed == be).sum()) == len(t))
    year1936[tag] = dict(U=Uu, S=Ss, be=be, tails=tails,
                         n_al=sum(tails[t]["aligned"] for t in ["gt5", "le-5"]))
    check1936(f"{tag}_be_eq_S_over_U_eq_mean_nseed",
              abs(be - Ss/Uu) < 1e-12 and abs(be - float(s.nseed.mean())) < 1e-12)
    check1936(f"{tag}_per_seed_sum_eq_S", int(per_seed.sum()) == Ss and len(per_seed) == 30)
    check1936(f"{tag}_band_uniq_sum_eq_U", sum(band_counts.values()) == Uu)
# be ranking / exclusivity arithmetic
be_years = {y: year1936[str(y)]["be"] for y in range(2021, 2027)}
rank_be = sorted(be_years, key=lambda y: be_years[y], reverse=True)
print("BERANK1936 desc=" + " ".join(f"{y}:{be_years[y]:.4f}" for y in rank_be)
      + f" gap_2021_minus_next={be_years[2021]-be_years[rank_be[1]]:.4f} "
      f"ratio_2021_over_next={be_years[2021]/be_years[rank_be[1]]:.4f} "
      f"years_be_ge9={[y for y in range(2021,2027) if be_years[y]>=9]} "
      f"years_be_in_9_10={[y for y in range(2021,2027) if 9<=be_years[y]<10]} "
      f"years_both_tails_aligned={[y for y in range(2021,2027) if year1936[str(y)]['n_al']==2]}")
check1936("anchor_2021_be_9.1837_450_over_49",
          year1936["2021"]["U"] == 49 and year1936["2021"]["S"] == 450
          and round(year1936["2021"]["be"], 4) == 9.1837)
check1936("only_2021_be_ge9_and_both_aligned",
          [y for y in range(2021, 2027) if be_years[y] >= 9] == [2021]
          and [y for y in range(2021, 2027) if year1936[str(y)]["n_al"] == 2] == [2021])
# pure arithmetic margin of be>=9 in 2021 (not a counterfactual rerun)
U21, S21 = year1936["2021"]["U"], year1936["2021"]["S"]
print(f"BEMARGIN1936 scope=2021 be_ge9_iff_S_ge_9U 9U={9*U21} S_minus_9U={S21-9*U21} "
      f"max_U_at_S450_for_be_ge9={S21//9} min_S_at_U49_for_be_ge9={9*U21} "
      f"be_if_U_plus1_S_fixed_arith={S21/(U21+1):.4f} be_if_U_plus2_S_fixed_arith={S21/(U21+2):.4f} "
      f"note=pure_arithmetic_not_rerun")
# entry-day synchronisation across seeds (mechanical: single slot, 10d hold)
for tag in [str(y) for y in range(2021, 2027)] + ["FULL2021-2026"]:
    pr = df_ if tag == "FULL2021-2026" else df_[df_.year == int(tag)]
    day_sets = [set(g.en) for _, g in pr.groupby("sd")]
    inter = set.intersection(*day_sets); union = set.union(*day_sets)
    print(f"SYNC1936 scope={tag} entry_days_union={len(union)} entry_days_intersection_all30seeds={len(inter)} "
          f"entries_per_seed={len(pr)//30} union_over_per_seed={len(union)/(len(pr)//30):.4f} "
          f"all_seeds_same_entry_days={all(ds == day_sets[0] for ds in day_sets)}")
    if tag == "2021":
        check1936("2021_all_seeds_same_15_entry_days",
                  len(union) == 15 and len(inter) == 15
                  and all(ds == day_sets[0] for ds in day_sets))
# the 6 minority trades, one by one
s21 = scope1921["2021"]["s"]; be21 = year1936["2021"]["be"]
m6_parts = []
for tail in ["gt5", "le-5"]:
    m = cell1931[("2021", tail)]["m"].copy(); m["tailx"] = tail; m6_parts.append(m)
m6 = pd.concat(m6_parts).copy()
m6["absg"] = m6.g.abs()
gross6 = float(m6.absg.sum())
m6 = m6.sort_values(["tailx", "absg"], ascending=[True, False]).reset_index(drop=True)
for _, row in m6.iterrows():
    tail_gross = cell1931[("2021", row.tailx)]["gross_min"]
    print(f"TRADE1936 tail={row.tailx} date={days[int(row.en)]} code={syms[int(row.i)]} half={row.half} "
          f"month={int(row.month)} pool_day={int(row.pool_day)} r_pp={row.r*100:+.4f} abs_r_pp={abs(row.r)*100:.4f} "
          f"xband={xband(row.tailx, row.r)} nseed={int(row.nseed)} nsband={nsband(int(row.nseed))} "
          f"w_uniq_1_over_49={1.0/U21:.4f} w_pool_nseed_over_450={row.nseed/S21:.4f} "
          f"weight_dev_uniq_minus_pool={1.0/U21-row.nseed/S21:+.4f} g_pp={row.g*100:+.4f} "
          f"cattr_pp={row.cattr*100:.4f} gross_share_tail_minority={row.absg/tail_gross:.4f} "
          f"gross_share_combined6={row.absg/gross6:.4f}")
top6 = np.sort(m6.absg.values)[::-1] / gross6
hi21 = s21[s21.nseed >= 10]
tail21 = s21[s21.bin6.isin(["gt5", "le-5"])]
maj21 = tail21[~tail21.index.isin(m6.index)] if set(m6.index) <= set(tail21.index) else None
# majority = tail trades not in minority6, matched on (en,i)
keys6 = set(zip(m6.en, m6.i))
maj21 = tail21[[(en, i) not in keys6 for en, i in zip(tail21.en, tail21.i)]]
print(f"SIX1936 minority_uniq={len(m6)} gt5_uniq={int((m6.tailx=='gt5').sum())} le5_uniq={int((m6.tailx=='le-5').sum())} "
      f"entry_days={m6.en.nunique()} stocks={m6.i.nunique()} months={sorted(m6.month.unique().tolist())} "
      f"nseed_values={sorted(m6.nseed.astype(int).tolist(), reverse=True)} nseed_sum_pooled_rows={int(m6.nseed.sum())} "
      f"nseed_mean={m6.nseed.mean():.4f} nseed_med={m6.nseed.median():.1f} nseed_min={int(m6.nseed.min())} nseed_max={int(m6.nseed.max())} "
      f"pooled_share_S2021={m6.nseed.sum()/S21:.4f} pooled_share_tail_pooled={m6.nseed.sum()/tail21.nseed.sum():.4f} "
      f"share_high_uniq_2021={len(m6)/len(hi21):.4f} pooled_share_high_pooled_2021={m6.nseed.sum()/hi21.nseed.sum():.4f} "
      f"r_abs_mean_pp={m6.r.abs().mean()*100:.4f} r_abs_min_pp={m6.r.abs().min()*100:.4f} r_abs_max_pp={m6.r.abs().max()*100:.4f} "
      f"pool_day_values={sorted(m6.pool_day.astype(int).tolist())} pool_day_mean={m6.pool_day.mean():.4f} "
      f"gross_combined_pp={gross6*100:.4f} cattr_combined_pp={float(m6.cattr.sum())*100:.4f} "
      f"top1_share={top6[0]:.4f} top2_share={top6[:2].sum():.4f} top3_share={top6[:3].sum():.4f} "
      f"hhi={float((top6**2).sum()):.4f} effN={1.0/float((top6**2).sum()):.2f} "
      f"band10_19_uniq={int(((m6.nseed>=10)&(m6.nseed<=19)).sum())} band20_29_uniq={int(((m6.nseed>=20)&(m6.nseed<=29)).sum())} "
      f"band30_uniq={int((m6.nseed==30).sum())} mid_uniq={int(((m6.nseed>be21)&(m6.nseed<10)).sum())}")
for tail in ["gt5", "le-5"]:
    q = m6[m6.tailx == tail]
    print(f"SIXTAIL1936 tail={tail} uniq={len(q)} box_uniq={cell1931[('2021',tail)]['box_n']} "
          f"share_box_uniq={len(q)/cell1931[('2021',tail)]['box_n']:.4f} "
          f"r_mean_pp={q.r.mean()*100:+.4f} nseed_mean={q.nseed.mean():.4f} pooled_rows={int(q.nseed.sum())} "
          f"gross_pp={float(q.absg.sum())*100:.4f} gross_share_combined6={float(q.absg.sum())/gross6:.4f} "
          f"entry_days={q.en.nunique()} stocks={q.i.nunique()}")
print(f"MAJ1936 scope=2021 tails_uniq={len(tail21)} minority6_uniq={len(m6)} majority_uniq={len(maj21)} "
      f"majority_nseed_mean={maj21.nseed.mean():.4f} majority_nseed_med={maj21.nseed.median():.1f} "
      f"majority_nseed_min={int(maj21.nseed.min())} majority_nseed_max={int(maj21.nseed.max())} "
      f"majority_high_uniq={int((maj21.nseed>=10).sum())} majority_all_below_be={bool((maj21.nseed<be21).all())} "
      f"tail_high_uniq={int((tail21.nseed>=10).sum())} tail_mid_uniq={int(((tail21.nseed>be21)&(tail21.nseed<10)).sum())} "
      f"majority_gross_pp={float(maj21.g.abs().sum())*100:.4f} minority_gross_pp={gross6*100:.4f}")
check1936("anchor_six_2plus4_all_high", len(m6) == 6
          and int((m6.tailx == "gt5").sum()) == 2 and int((m6.tailx == "le-5").sum()) == 4
          and bool((m6.nseed >= 10).all()) and bool((m6.nseed > be21).all()))
check1936("six_bands_4_1_1_vs1931",
          int(((m6.nseed >= 10) & (m6.nseed <= 19)).sum()) == 4
          and int(((m6.nseed >= 20) & (m6.nseed <= 29)).sum()) == 1
          and int((m6.nseed == 30).sum()) == 1)
check1936("six_gross_eq_scope1931_2021",
          abs(gross6 - scope1931["2021"]["gross"]) < 1e-12
          and abs(float(m6.cattr.sum()) - 2 * gross6) < 1e-12)
check1936("six_plus_majority_eq_tails22",
          len(m6) + len(maj21) == len(tail21) == 22 and int((maj21.nseed >= 10).sum()) == 0)
check1936("six_each_g_eq_weightdev_times_r",
          bool(np.allclose(m6.g.values, (1.0/U21 - m6.nseed.values/S21) * m6.r.values, atol=1e-15)))
print("TRIALS1936 reuse 1931/1926/1921/1916/1911/1906/1901/1896 frozen 62 nofilter FULL; "
      "new_param_search=0; high cut/bands frozen, no threshold scan, no re-split, "
      "no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1936 be/alignment/minority are accounting quantities from the same g_i, not predictors; "
      "pool-size/entry-day patterns are descriptive association, counterfactual unverified; "
      "6 trades cluster by entry day and are not independent, no p-values; yearly scopes "
      "re-normalise U/S/be within year, FULL over 585, not additive; 2026 is Jan-Nov entry "
      "year; delisting coverage unverified; data to 2026-11-30.")
npass36 = sum(1 for _, ok in CHECKS1936 if ok)
print(f"CHECKS1936 passed={npass36}/{len(CHECKS1936)} (plus CHECKS1901/1906/1911/1916/1921/1926/1931 above)")
assert npass36 == len(CHECKS1936)

# ---------- 1941 appended: universality of the 1936 mid-band-no-integer fact ----------
# Verbatim 1936 above (incl. 1901/1906/1911/1916/1921/1926/1931 engines, tables,
# checks). New tables only, descriptive. Question: is "2021 be=450/49=9.1837 in
# [9,10), mid band (be,10) contains no integer, minority side 6 trades all high"
# (1936) universal across entry years? Per scope (each entry year + FULL):
# be=S/U=mean nseed; mid integers = {n integer: be<n<10}; mid trades =
# be<nseed<10; high = nseed>=10 (1921 frozen cut). Two sides kept distinct:
# (A) above-be side {nseed>be} -- the task's parenthetical "minority side";
# (B) sign-minority side per tail box (1931): aligned tail minority = above-be
# side, flipped tail minority = below-be side. Identity to verify in every
# scope/subset: above-be = mid disjoint-union high (nseed integer), hence
# high share = 1 - mid share in count, gross |g| and pooled rows alike.
# Mid-integer count = 9-floor(be) if be<9, else 0. If 9<=be<10 the mid set is
# empty by arithmetic and above-be == high exactly, for ANY scope; if be<9 a
# mid integer exists but mid trades may or may not be realised, so the high
# share is then an empirical quantity, not forced. If be>=10 mid is also
# empty and above-be is a subset of high, but above-be != high in general
# (no such scope here; stated for completeness, not tested on data).
# No new cut/scan/re-split; no causal claim, no p-values.
CHECKS1941 = []
def check1941(name, ok):
    CHECKS1941.append((name, bool(ok)))
    print(f"CHECK1941 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1941 be=S/U; mid_ints={n int: be<n<10} count=9-floor(be) if be<9 else 0; "
      "mid_trades=be<nseed<10; high=nseed>=10 (1921 frozen); above_be_side=nseed>be; "
      "identity above=mid disjoint-union high, high_share=1-mid_share (count/gross/pooled); "
      "9<=be<10 => mid empty and above==high for any scope; be<9 => mid integer exists, "
      "realised high share empirical; sign-minority (1931) = above if aligned, below if flipped; "
      "descriptive only")
import math
def keys_of(df):
    return set(zip(df.en.tolist(), df.i.tolist()))
def share(num, den):
    return float(num) / float(den) if den else float("nan")
rows1941 = {}
for tag in [str(y) for y in range(2021, 2027)] + ["FULL2021-2026"]:
    sc = scope1921[tag]; s = sc["s"]; be = sc["be"]
    Uu = len(s); Ss = int(s.nseed.sum())
    mid_ints = [n for n in range(1, 10) if be < n < 10]
    formula = (9 - math.floor(be)) if be < 9 else 0
    landing = "be<9" if be < 9 else ("9<=be<10" if be < 10 else "be>=10")
    print(f"BE1941 scope={tag} uniq_U={Uu} pooled_S={Ss} be={be:.4f} be_exact={Ss}/{Uu} "
          f"floor_be={math.floor(be)} landing={landing} mid_ints={mid_ints} "
          f"mid_int_count={len(mid_ints)} formula_count={formula} "
          f"above_be_uniq={int((s.nseed>be).sum())} below_be_uniq={int((s.nseed<be).sum())} "
          f"equal_be_uniq={int((s.nseed==be).sum())} high_uniq_scope={int((s.nseed>=10).sum())} "
          f"mid_uniq_scope={int(((s.nseed>be)&(s.nseed<10)).sum())}")
    check1941(f"{tag}_mid_int_count_formula", len(mid_ints) == formula)
    check1941(f"{tag}_mid_int_count_zero_iff_be_ge9", (len(mid_ints) == 0) == (be >= 9))
    subsets = [("ALL", s),
               ("TAILS", s[s.bin6.isin(["gt5", "le-5"])]),
               ("gt5", s[s.bin6 == "gt5"]),
               ("le-5", s[s.bin6 == "le-5"])]
    sub_res = {}
    for lab, t in subsets:
        above = t[t.nseed > be]
        mid = t[(t.nseed > be) & (t.nseed < 10)]
        high_above = above[above.nseed >= 10]
        high_all = t[t.nseed >= 10]
        g_above = float(above.g.abs().sum()); g_mid = float(mid.g.abs().sum())
        g_high = float(high_above.g.abs().sum())
        mid_dist = {int(n): int((mid.nseed == n).sum()) for n in sorted(mid.nseed.unique())}
        print(f"ABOVE1941 scope={tag} subset={lab} subset_uniq={len(t)} above_uniq={len(above)} "
              f"mid_uniq={len(mid)} high_in_above_uniq={len(high_above)} high_in_subset_uniq={len(high_all)} "
              f"high_share_above_uniq={share(len(high_above), len(above)):.4f} "
              f"mid_share_above_uniq={share(len(mid), len(above)):.4f} "
              f"above_gross_pp={g_above*100:.4f} mid_gross_pp={g_mid*100:.4f} high_gross_pp={g_high*100:.4f} "
              f"high_gross_share_above={share(g_high, g_above):.4f} mid_gross_share_above={share(g_mid, g_above):.4f} "
              f"above_pooled_rows={int(above.nseed.sum())} mid_pooled_rows={int(mid.nseed.sum())} "
              f"high_pooled_rows={int(high_above.nseed.sum())} "
              f"high_pooled_share_above={share(int(high_above.nseed.sum()), int(above.nseed.sum())):.4f} "
              f"mid_nseed_dist={mid_dist} mid_nseed_mean={mid.nseed.mean() if len(mid) else float('nan'):.4f} "
              f"high_nseed_mean={high_above.nseed.mean() if len(high_above) else float('nan'):.4f}")
        check1941(f"{tag}_{lab}_above_eq_mid_plus_high_count",
                  len(above) == len(mid) + len(high_above)
                  and keys_of(above) == keys_of(mid) | keys_of(high_above)
                  and not (keys_of(mid) & keys_of(high_above)))
        check1941(f"{tag}_{lab}_above_eq_mid_plus_high_gross_pooled",
                  abs(g_above - g_mid - g_high) < 1e-12
                  and int(above.nseed.sum()) == int(mid.nseed.sum()) + int(high_above.nseed.sum()))
        check1941(f"{tag}_{lab}_high_share_eq_1_minus_mid_share",
                  abs(share(len(high_above), len(above)) + share(len(mid), len(above)) - 1) < 1e-12
                  and abs(share(g_high, g_above) + share(g_mid, g_above) - 1) < 1e-12)
        sub_res[lab] = dict(n_above=len(above), n_mid=len(mid), n_high=len(high_above),
                            g_above=g_above, g_mid=g_mid, g_high=g_high,
                            hi_share_n=share(len(high_above), len(above)),
                            hi_share_g=share(g_high, g_above))
    check1941(f"{tag}_mid_trade_nseed_values_subset_mid_ints",
              set(int(x) for x in s[(s.nseed > be) & (s.nseed < 10)].nseed.unique()) <= set(mid_ints))
    check1941(f"{tag}_if_9le_be_lt10_above_eq_high_else_not_forced",
              (not (9 <= be < 10)) or
              (keys_of(s[s.nseed > be]) == keys_of(s[s.nseed >= 10])
               and int(((s.nseed > be) & (s.nseed < 10)).sum()) == 0))
    check1941(f"{tag}_be_lt10_high_subset_of_above",
              be >= 10 or keys_of(s[s.nseed >= 10]) <= keys_of(s[s.nseed > be]))
    # (B) sign-minority side per tail (1931 cells), kept distinct from above-be
    minor_res = {}
    for tail in ["gt5", "le-5"]:
        c = cell1931[(tag, tail)]; m = c["m"]; t = s[s.bin6 == tail]
        above = t[t.nseed > be]; below = t[t.nseed < be]
        m_high = m[m.nseed >= 10]; m_mid = m[(m.nseed > be) & (m.nseed < 10)]
        g_m = float(m.g.abs().sum()); g_mh = float(m_high.g.abs().sum())
        print(f"MINOR1941 scope={tag} tail={tail} aligned={c['aligned']} minority_sign={c['minority']} "
              f"minority_uniq={len(m)} minority_eq_above_be={keys_of(m) == keys_of(above)} "
              f"minority_eq_below_be={keys_of(m) == keys_of(below)} "
              f"high_in_minority_uniq={len(m_high)} mid_in_minority_uniq={len(m_mid)} "
              f"high_share_minority_uniq={share(len(m_high), len(m)):.4f} "
              f"minority_gross_pp={g_m*100:.4f} high_gross_share_minority={share(g_mh, g_m):.4f} "
              f"above_be_high_gross_share={sub_res[tail]['hi_share_g']:.4f}")
        if c["aligned"]:
            check1941(f"{tag}_{tail}_aligned_minority_eq_above_and_share_eq",
                      keys_of(m) == keys_of(above)
                      and abs(share(g_mh, g_m) - sub_res[tail]["hi_share_g"]) < 1e-12)
        else:
            check1941(f"{tag}_{tail}_flipped_minority_eq_below_and_no_high",
                      keys_of(m) == keys_of(below) and len(m_high) == 0 and len(m_mid) == 0)
        minor_res[tail] = dict(aligned=c["aligned"], n=len(m), n_high=len(m_high),
                               n_mid=len(m_mid), g=g_m, g_high=g_mh,
                               hi_share_n=share(len(m_high), len(m)),
                               hi_share_g=share(g_mh, g_m))
    for lab, tails in [("both_tails", ["gt5", "le-5"]),
                       ("aligned_tails_only", [t for t in ["gt5", "le-5"] if minor_res[t]["aligned"]])]:
        n = sum(minor_res[t]["n"] for t in tails)
        n_hi = sum(minor_res[t]["n_high"] for t in tails)
        n_mid = sum(minor_res[t]["n_mid"] for t in tails)
        g = sum(minor_res[t]["g"] for t in tails)
        g_hi = sum(minor_res[t]["g_high"] for t in tails)
        print(f"COMBINED1941 scope={tag} group={lab} n_tails={len(tails)} minority_uniq={n} "
              f"high_uniq={n_hi} mid_uniq={n_mid} high_share_minority_uniq={share(n_hi, n):.4f} "
              f"minority_gross_pp={g*100:.4f} high_gross_share_minority={share(g_hi, g):.4f}")
        if lab == "both_tails":
            minor_res["both"] = dict(n=n, n_high=n_hi, g=g, g_high=g_hi,
                                     hi_share_n=share(n_hi, n), hi_share_g=share(g_hi, g))
    rows1941[tag] = dict(be=be, U=Uu, S=Ss, mid_ints=mid_ints, landing=landing,
                         sub=sub_res, minor=minor_res)
# census over the 6 entry years (FULL excluded: not independent of years)
yrs = list(range(2021, 2027))
be_y = {y: rows1941[str(y)]["be"] for y in yrs}
midc_y = {y: len(rows1941[str(y)]["mid_ints"]) for y in yrs}
print("CENSUS1941 years_be_in_9_10=" + str([y for y in yrs if 9 <= be_y[y] < 10])
      + " years_be_lt9=" + str([y for y in yrs if be_y[y] < 9])
      + " years_be_ge10=" + str([y for y in yrs if be_y[y] >= 10])
      + " mid_int_count_by_year=" + str(midc_y)
      + f" FULL_be={rows1941['FULL2021-2026']['be']:.4f} FULL_mid_int_count={len(rows1941['FULL2021-2026']['mid_ints'])}")
for lab in ["ALL", "TAILS", "gt5", "le-5"]:
    hn = [rows1941[str(y)]["sub"][lab]["hi_share_n"] for y in yrs]
    hg = [rows1941[str(y)]["sub"][lab]["hi_share_g"] for y in yrs]
    print(f"RANGE1941 subset={lab} yearly_above_high_share_uniq_min={min(hn):.4f} med={np.median(hn):.4f} max={max(hn):.4f} "
          f"high_gross_share_min={min(hg):.4f} med={np.median(hg):.4f} max={max(hg):.4f} "
          f"years_share_uniq_eq1={[y for y, v in zip(yrs, hn) if v == 1.0]} "
          f"years_share_uniq_eq0={[y for y, v in zip(yrs, hn) if v == 0.0]}")
# yearly rows sorted by be: is the high share monotone in be / mid-int count?
for y in sorted(yrs, key=lambda y: be_y[y]):
    r = rows1941[str(y)]
    print(f"SORTBE1941 year={y} be={be_y[y]:.4f} mid_int_count={midc_y[y]} "
          f"TAILS_above_uniq={r['sub']['TAILS']['n_above']} mid_uniq={r['sub']['TAILS']['n_mid']} "
          f"high_uniq={r['sub']['TAILS']['n_high']} high_share_uniq={r['sub']['TAILS']['hi_share_n']:.4f} "
          f"high_gross_share={r['sub']['TAILS']['hi_share_g']:.4f} "
          f"ALL_high_share_uniq={r['sub']['ALL']['hi_share_n']:.4f} ALL_high_gross_share={r['sub']['ALL']['hi_share_g']:.4f} "
          f"both_tails_sign_minority_high_gross_share={r['minor']['both']['hi_share_g']:.4f}")
for lab in ["TAILS", "ALL"]:
    mc = np.array([midc_y[y] for y in yrs], dtype=float)
    for kind, key in [("uniq", "hi_share_n"), ("gross", "hi_share_g")]:
        hv = np.array([rows1941[str(y)]["sub"][lab][key] for y in yrs], dtype=float)
        print(f"CORR1941 subset={lab} kind={kind} n_years=6 mid_int_count_vs_high_share "
              f"pearson={np.corrcoef(mc, hv)[0,1]:+.4f} spearman={stats.spearmanr(mc, hv).statistic:+.4f} "
              f"note=6_years_step_function_of_be_descriptive_no_pvalue")
# same mid-int count, different realised shares (count alone does not fix share)
from collections import defaultdict
by_count = defaultdict(list)
for y in yrs:
    by_count[midc_y[y]].append(y)
for cnt in sorted(by_count):
    ys = by_count[cnt]
    print(f"SAMECOUNT1941 mid_int_count={cnt} years={ys} "
          + " ".join(f"{y}:TAILS_high_share_uniq={rows1941[str(y)]['sub']['TAILS']['hi_share_n']:.4f}"
                     f"/gross={rows1941[str(y)]['sub']['TAILS']['hi_share_g']:.4f}" for y in ys))
# tail-cell census: aligned vs flipped sign-minority high shares
al_cells = [(y, t) for y in yrs for t in ["gt5", "le-5"] if rows1941[str(y)]["minor"][t]["aligned"]]
fl_cells = [(y, t) for y in yrs for t in ["gt5", "le-5"] if not rows1941[str(y)]["minor"][t]["aligned"]]
print(f"CELL1941 yearly_tail_cells=12 aligned={len(al_cells)} flipped={len(fl_cells)} "
      f"aligned_cells={al_cells} flipped_cells={fl_cells}")
print("ALIGNED1941 sign_minority_high_gross_share " + " ".join(
    f"{y}{t}={rows1941[str(y)]['minor'][t]['hi_share_g']:.4f}" for y, t in al_cells)
    + " high_share_uniq " + " ".join(
    f"{y}{t}={rows1941[str(y)]['minor'][t]['hi_share_n']:.4f}" for y, t in al_cells))
print("FLIPPED1941 sign_minority_high_gross_share " + " ".join(
    f"{y}{t}={rows1941[str(y)]['minor'][t]['hi_share_g']:.4f}" for y, t in fl_cells))
# above-be tail cells with mid integers available: realised share can hit 0 / near 1
above_cells = [(y, t, rows1941[str(y)]["sub"][t]) for y in yrs for t in ["gt5", "le-5"]]
print("ABOVECELL1941 " + " ".join(
    f"{y}{t}:n={v['n_above']},mid={v['n_mid']},high={v['n_high']},"
    f"hi_n={v['hi_share_n']:.4f},hi_g={v['hi_share_g']:.4f}" for y, t, v in above_cells))
check1941("anchor_2021_be_9.1837_mid0_tails_above6_all_high",
          round(rows1941["2021"]["be"], 4) == 9.1837 and rows1941["2021"]["mid_ints"] == []
          and rows1941["2021"]["sub"]["TAILS"]["n_above"] == 6
          and rows1941["2021"]["sub"]["TAILS"]["n_high"] == 6
          and rows1941["2021"]["sub"]["TAILS"]["hi_share_g"] == 1.0)
check1941("only_2021_year_be_in_9_10", [y for y in yrs if 9 <= be_y[y] < 10] == [2021])
check1941("anchor_FULL_be_5.0256_mid_ints_6_7_8_9_tails_high_gross_0.7687",
          round(rows1941["FULL2021-2026"]["be"], 4) == 5.0256
          and rows1941["FULL2021-2026"]["mid_ints"] == [6, 7, 8, 9]
          and round(rows1941["FULL2021-2026"]["sub"]["TAILS"]["hi_share_g"], 4) == 0.7687)
check1941("flipped_cells_all_zero_high_aligned_cells_mixed",
          all(rows1941[str(y)]["minor"][t]["n_high"] == 0 for y, t in fl_cells)
          and any(rows1941[str(y)]["minor"][t]["hi_share_g"] == 0.0 for y, t in al_cells)
          and any(rows1941[str(y)]["minor"][t]["hi_share_g"] == 1.0 for y, t in al_cells))
check1941("same_mid_count_years_exist_with_different_shares",
          any(len(ys) > 1 and len({round(rows1941[str(y)]["sub"]["TAILS"]["hi_share_g"], 4)
                                   for y in ys}) > 1 for ys in by_count.values()))
print("TRIALS1941 reuse 1936/1931/1926/1921/1916/1911/1906/1901/1896 frozen 62 nofilter FULL; "
      "new_param_search=0; high cut frozen, no threshold scan, no re-split, "
      "no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1941 be/mid/high/alignment are accounting quantities from the same g_i and nseed, "
      "not predictors; the 9<=be<10 implication is arithmetic for any scope, its empirical "
      "landing is 1 of 6 entry years here; yearly scopes re-normalise U/S/be within year, "
      "FULL over 585 is not independent of years and shares are not additive; tail counts are "
      "small, single trades move shares; unique trades cluster by entry day, not independent, "
      "no p-values; 2026 is Jan-Nov entry year; delisting coverage unverified; data to 2026-11-30.")
npass41 = sum(1 for _, ok in CHECKS1941 if ok)
print(f"CHECKS1941 passed={npass41}/{len(CHECKS1941)} (plus CHECKS1901/1906/1911/1916/1921/1926/1931/1936 above)")
assert npass41 == len(CHECKS1941)

# ---------- 1946 appended: composition of the 1941 flipped-6 zero shares ----------
# Verbatim 1941 above (incl. all prior engines/tables/checks). New tables only,
# descriptive. Question: what are the 6 flipped yearly tail cells (sign-minority
# high share all 0.0000 in 1941) made of, and how does that relate to be and to
# the mid-band integers {n: be<n<10}? Flipped minority == below-be side
# {nseed<be} (1931/1941). If be<=10 then nseed<be implies nseed<10, so neither
# high (nseed>=10) nor mid (be<nseed<10) can sit in a flipped minority: the
# zero is forced by flipped+be<=10 alone, for ANY mid-integer count (including
# the hypothetical 9<=be<10, mid count 0, flipped cell -- none occurs here).
# Integers 1..9 split as below-be ints {1..floor(be)} (be non-integer here)
# plus mid ints {floor(be)+1..9}; counts sum to 9. So mid count only mirrors
# floor(be): larger mid count <=> lower be <=> smaller admissible nseed set
# for the flipped minority; it does not move the zero. Contrast: aligned cells
# with share 0 (2022 gt5, 2026 gt5) are above-be side realised as all-mid --
# empirical, not forced. No new cut/scan/re-split; no p-values.
CHECKS1946 = []
def check1946(name, ok):
    CHECKS1946.append((name, bool(ok)))
    print(f"CHECK1946 {name} ok={bool(ok)}")
    return bool(ok)
print("DEF1946 flipped_minority={nseed<be} (1931/1941); be<=10 => nseed<be<10+ "
      "=> high(nseed>=10) and mid(be<nseed<10) both empty in flipped minority, "
      "high share forced 0 for any mid_int_count; below_ints={1..floor(be)} "
      "(be non-integer), mid_ints={floor(be)+1..9}, counts sum to 9; "
      "aligned zero cells are above-be all-mid, empirical not forced; descriptive only")
fl1946 = [(y, t) for y in yrs for t in ["gt5", "le-5"]
          if not rows1941[str(y)]["minor"][t]["aligned"]]
al1946 = [(y, t) for y in yrs for t in ["gt5", "le-5"]
          if rows1941[str(y)]["minor"][t]["aligned"]]
print(f"CENSUS1946 yearly_tail_cells=12 flipped={len(fl1946)} aligned={len(al1946)} "
      f"flipped_cells={fl1946} aligned_cells={al1946}")
tot_min_n = tot_box_high = tot_maj_high = 0
for y, tail in fl1946:
    tag = str(y); sc = scope1921[tag]; s = sc["s"]; be = sc["be"]
    c = cell1931[(tag, tail)]; m = c["m"]; t = s[s.bin6 == tail]
    above = t[t.nseed > be]; below = t[t.nseed < be]
    maj = t[~t.index.isin(m.index)]
    mid_ints = rows1941[tag]["mid_ints"]
    below_ints = [n for n in range(1, 10) if n < be]
    dist = {int(n): (int((m.nseed == n).sum()),
                      float(m[m.nseed == n].g.abs().sum()) / float(m.g.abs().sum()))
            for n in sorted(m.nseed.unique())}
    maj_mid = maj[(maj.nseed > be) & (maj.nseed < 10)]
    maj_high = maj[maj.nseed >= 10]
    box_high = t[t.nseed >= 10]
    g_m = float(m.g.abs().sum()); g_maj = float(maj.g.abs().sum())
    print(f"FLIP1946 year={y} tail={tail} be={be:.4f} floor_be={math.floor(be)} "
          f"below_ints={below_ints} below_int_count={len(below_ints)} "
          f"mid_ints={mid_ints} mid_int_count={len(mid_ints)} "
          f"below_plus_mid={len(below_ints)+len(mid_ints)} "
          f"box_uniq={len(t)} minority_uniq={len(m)} minority_share_box={len(m)/len(t):.4f} "
          f"minority_gross_pp={g_m*100:.4f} minority_over_majority_gross={g_m/g_maj:.4f} "
          f"minority_nseed_mean={m.nseed.mean():.4f} med={m.nseed.median():.1f} "
          f"min={int(m.nseed.min())} max={int(m.nseed.max())} max_le_floor_be={int(m.nseed.max())<=math.floor(be)} "
          f"minority_pooled_rows={int(m.nseed.sum())} minority_r_mean_pp={m.r.mean()*100:+.4f} "
          f"high_in_minority={int((m.nseed>=10).sum())} mid_in_minority={int(((m.nseed>be)&(m.nseed<10)).sum())} "
          f"high_share_minority_uniq=0.0000 high_gross_share_minority=0.0000 "
          f"majority_uniq={len(maj)} majority_mid_uniq={len(maj_mid)} majority_high_uniq={len(maj_high)} "
          f"box_high_uniq={len(box_high)} majority_high_gross_share_majority="
          f"{float(maj_high.g.abs().sum())/g_maj:.4f} above_be_high_gross_share="
          f"{rows1941[tag]['sub'][tail]['hi_share_g']:.4f}")
    print(f"FLIPDIST1946 year={y} tail={tail} nseed_dist_count_grossshare=" +
          " ".join(f"{n}:{cnt}/{shr:.4f}" for n, (cnt, shr) in dist.items()) +
          f" dist_count_sum={sum(v[0] for v in dist.values())} "
          f"dist_gross_share_sum={sum(v[1] for v in dist.values()):.4f}")
    check1946(f"{y}_{tail}_flipped_minority_eq_below_be", keys_of(m) == keys_of(below))
    check1946(f"{y}_{tail}_be_le10_forces_no_high_no_mid",
              be <= 10 and int((m.nseed >= 10).sum()) == 0
              and int(((m.nseed > be) & (m.nseed < 10)).sum()) == 0
              and bool((m.nseed < 10).all()))
    check1946(f"{y}_{tail}_below_plus_mid_int_count_eq9",
              len(below_ints) + len(mid_ints) == 9
              and below_ints == list(range(1, math.floor(be) + 1))
              and mid_ints == list(range(math.floor(be) + 1, 10)))
    check1946(f"{y}_{tail}_minority_nseed_values_subset_below_ints",
              set(int(v) for v in m.nseed.unique()) <= set(below_ints)
              and int(m.nseed.max()) <= math.floor(be))
    check1946(f"{y}_{tail}_dist_sums_to_minority",
              sum(v[0] for v in dist.values()) == len(m)
              and abs(sum(v[1] for v in dist.values()) - 1.0) < 1e-12)
    check1946(f"{y}_{tail}_majority_eq_above_be_all_box_high_there",
              keys_of(maj) == keys_of(above)
              and len(maj_high) == len(box_high) and len(box_high) > 0
              and len(maj) == len(maj_mid) + len(maj_high))
    tot_min_n += len(m); tot_box_high += len(box_high); tot_maj_high += len(maj_high)
print(f"FLIPTOT1946 flipped_cells={len(fl1946)} minority_uniq_sum={tot_min_n} "
      f"high_in_flipped_minorities_sum=0 box_high_uniq_sum={tot_box_high} "
      f"majority_high_uniq_sum={tot_maj_high} "
      f"mid_int_counts={[len(rows1941[str(y)]['mid_ints']) for y, _ in fl1946]} "
      f"be_values={[round(rows1941[str(y)]['be'], 4) for y, _ in fl1946]} "
      f"note=counts summed across years only; yearly gross pp re-normalised, not additive")
# aligned contrast: zero share there is all-mid above-be side, not forced
for y, tail in al1946:
    tag = str(y); be = scope1921[tag]["be"]; c = cell1931[(tag, tail)]; m = c["m"]
    print(f"ALIGN1946 year={y} tail={tail} be={be:.4f} mid_int_count={len(rows1941[tag]['mid_ints'])} "
          f"minority_uniq={len(m)} mid_in_minority={int(((m.nseed>be)&(m.nseed<10)).sum())} "
          f"high_in_minority={int((m.nseed>=10).sum())} "
          f"high_gross_share_minority={rows1941[tag]['minor'][tail]['hi_share_g']:.4f}")
al_zero = [(y, t) for y, t in al1946 if rows1941[str(y)]["minor"][t]["n_high"] == 0]
print(f"ALIGNZERO1946 aligned_zero_high_cells={al_zero} "
      f"flipped_zero_high_cells={len(fl1946)}/6 total_zero_high_yearly_cells={len(al_zero)+len(fl1946)}/12")
check1946("flipped_six_anchor_cells",
          fl1946 == [(2022, "le-5"), (2023, "gt5"), (2023, "le-5"),
                     (2024, "gt5"), (2025, "gt5"), (2026, "le-5")])
check1946("flipped_mid_counts_span_4_5_6_none_zero",
          sorted({len(rows1941[str(y)]["mid_ints"]) for y, _ in fl1946}) == [4, 5, 6])
check1946("no_flipped_cell_in_be_9_10_2021_both_aligned",
          all(not (9 <= rows1941[str(y)]["be"] < 10) for y, _ in fl1946)
          and all(rows1941["2021"]["minor"][t]["aligned"] for t in ["gt5", "le-5"]))
check1946("aligned_zero_cells_are_2022gt5_2026gt5_all_mid",
          al_zero == [(2022, "gt5"), (2026, "gt5")]
          and all(rows1941[str(y)]["minor"][t]["n_mid"] == rows1941[str(y)]["minor"][t]["n"]
                  for y, t in al_zero))
check1946("all_flipped_box_high_sits_on_majority",
          tot_maj_high == tot_box_high and tot_box_high == 20 and tot_min_n == 73)
check1946("be_noninteger_all_years_below_ints_eq_floor",
          all(abs(rows1941[str(y)]["be"] - round(rows1941[str(y)]["be"])) > 1e-9 for y in yrs))
print("TRIALS1946 reuse 1941/1936/1931/1926/1921/1916/1911/1906/1901/1896 frozen 62 "
      "nofilter FULL; new_param_search=0; high cut frozen, no threshold scan, no re-split, "
      "no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1946 flipped/be/mid/high are accounting quantities from the same g_i and nseed, "
      "not predictors; zero share is arithmetic given flipped and be<=10, independent of "
      "mid-integer count; the 9<=be<10 flipped case is hypothetical here (2021 both tails "
      "aligned) and its zero would follow from the same inequality, unverified empirically; "
      "be>10 flipped minority could contain high, no such scope, unverified; yearly scopes "
      "re-normalise U/S/be, gross pp not additive across years; tail counts small, unique "
      "trades cluster by entry day, not independent, no p-values; 2026 Jan-Nov entry year; "
      "delisting coverage unverified; data to 2026-11-30.")
npass46 = sum(1 for _, ok in CHECKS1946 if ok)
print(f"CHECKS1946 passed={npass46}/{len(CHECKS1946)} (plus CHECKS1901/1906/1911/1916/1921/1926/1931/1936/1941 above)")
assert npass46 == len(CHECKS1946)
