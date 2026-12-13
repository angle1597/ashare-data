"""1896 cross-strategy counterpart of 1891: seed-multiplicity (nseed) vs
per-trade return correlation and unique-equal vs seed-weighted mean gap for
the 62 cold-pool strategy (nofilter arm), all filled trades, compared with
1891's W4 near-zero result. Descriptive only: no rule change, no threshold
scan, no alternative split (code-last-digit parity), no passing claim.
Engine/data verbatim from 1870/1890 (62 cold rules, gate/elig lagged t-1,
entry t close, hold 10d, single slot, 30 seeds rng=(k,t) shuffle);
anchors must reproduce 1870 medians or stop: FULL 2.9899/2.3442/1.4380,
ODD 2.7659/2.1846/1.3604, EVEN 2.4380/1.9323/1.2116 (flat costs).
W4 reference numbers are quoted from 1891 report/output (not recomputed).
"""
import os, warnings, hashlib
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

CHECKS = []
def check(name, ok):
    CHECKS.append((name, bool(ok)))
    print(f"CHECK1896 {name} ok={bool(ok)}")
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
print(f"PARITY1896 odd_codes={int(parity['odd'].sum())} even_codes={int(parity['even'].sum())} main_odd={int((main&parity['odd']).sum())} main_even={int((main&parity['even']).sum())}")

def make_cands(mask_):
    c=[None]*T
    for t in range(s0,e0):
        if not above[t-1]: continue
        idx=np.where(mask_[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): c[t]=idx
    return c
CANDS = {"FULL": make_cands(mask), "FULL_rand": make_cands(elig_b)}
for h in ["odd","even"]:
    CANDS[h.upper()] = make_cands(mask & parity[h][None,:])
    CANDS[h.upper()+"_rand"] = make_cands(elig_b & parity[h][None,:])
for label, cands in CANDS.items():
    tot=sum(len(c) for c in cands[s0:e0] if c is not None)
    nd=sum(1 for c in cands[s0:e0] if c is not None)
    print(f"FUNNEL1896 {label} cand_days={nd} cand_pool_total={tot} pool_per_cand_day={tot/max(nd,1):.2f}")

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
    print(f"FUNNEL1896 {name} att_med={np.median([x['att'] for x in sts]):.0f} "
          f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
          f"blk_med={np.median([x['blk'] for x in sts]):.0f} "
          f"entries_pooled={sum(x['entries'] for x in sts)} trades_pooled={sum(x['ntr'] for x in sts)}")
    return o,fin_,mdd,sts,w

CELLS = {}
for uname in ["FULL","ODD","EVEN"]:
    for cost in [0.0025,0.005,0.01]:
        CELLS[(uname,cost)] = run_cell(f"{uname}62_nofilter_flat{cost}", CANDS[uname], cost)
    CELLS[(uname,"rand")] = run_cell(f"{uname}62_rand_elig_flat0.005", CANDS[uname+"_rand"], 0.005)

must = {("FULL",0.0025):2.9899,("FULL",0.005):2.3442,("FULL",0.01):1.4380,
        ("ODD",0.0025):2.7659,("ODD",0.005):2.1846,("ODD",0.01):1.3604,
        ("EVEN",0.0025):2.4380,("EVEN",0.005):1.9323,("EVEN",0.01):1.2116}
ok_anchor = all(abs(CELLS[k][0]['med']-v)<0.00005 for k,v in must.items())
print(f"ANCHOR1896 meds={ {f'{u}_{c}':round(CELLS[(u,c)][0]['med'],4) for u in ['FULL','ODD','EVEN'] for c in [0.0025,0.005,0.01]} } must1870={must} match={ok_anchor}")
check("anchor1870_medians", ok_anchor)
if not ok_anchor:
    print("STOP anchor mismatch UNVERIFIED"); raise SystemExit(1)

for uname in ["FULL","ODD","EVEN"]:
    o,fin_,_,sts,w = CELLS[(uname,0.005)]
    tr=[stats.ttest_rel(w[k],CELLS[(uname,"rand")][4][k]).statistic for k in range(30)]
    print(f"CTRL1896 {uname} med={o['med']:.4f} rand_med={CELLS[(uname,'rand')][0]['med']:.4f} "
          f"rand_inc={o['med']-CELLS[(uname,'rand')][0]['med']:.4f} wk_t_rand_med={np.median(tr):.3f} wk_t_rand_p10={np.percentile(tr,10):.3f}")

# ---------- 1896 definition (fixed before computing, mirrors 1891) ----------
# Scope: FULL/ODD/EVEN all filled trades (unique (entry_day, stock) within
# universe; nseed = # of 30 seeds filling it; r = gross - 0.5% flat;
# constant cost does not change corr or mean gap). Subgroups within FULL:
# stock parity half, segment 2021-23/2024-26, entry year, entry-day
# candidate-pool size bins 1-3/4-7/>=8 (fixed from 1870 funnel mean 7.83),
# plus parity x segment four cells. nseed bins 30/20-29/10-19/<10 and
# extreme r>=+5%/r<=-5% frozen from 1891. seed-weighted = pooled-row mean
# (sum nseed*r/sum nseed); unique-equal = each unique trade once; identity
# pooled-unique = cov_pop(nseed,r)/mean(nseed) checked per cell.
# Pearson+Spearman, logc corr, OLS slope per +10 seeds descriptive only
# (unique trades cluster by day/regime, pooled rows resample same trade;
# not independent, no p-values, no causal claim). logc = log1p(r) here
# (62 has no lot fraction f; r already net of flat cost).
print("DEF1896 scopes=FULL/ODD/EVEN_FILLED_62nofilter; subgroups_FULL=half,segment2021-23/2024-26,year,poolbin1-3/4-7/ge8; "
      "nseed_bins=30,20-29,10-19,<10; extreme=r>=+5pct/r<=-5pct; r_net_flat0.5pct; descriptive only")

def uniq_filled(uname):
    rows = []
    cands = CANDS[uname]
    for sd, st in enumerate(CELLS[(uname,0.005)][3]):
        for ent, exd, i, r_gross, att_day in st["detail"]:
            r = r_gross - 0.005
            rows.append(dict(sd=sd, en=ent, ex=exd, i=i, r=r,
                             logc=float(np.log1p(r)),
                             year=int(days[ent][:4]),
                             half="ODD" if parity["odd"][i] else "EVEN",
                             pool_day=(len(cands[att_day]) if cands[att_day] is not None else 0)))
    df_ = pd.DataFrame(rows)
    g = df_.groupby(["en","i"])
    check(f"{uname}_r_constant_within_unique", (g.r.max()-g.r.min()).max() < 1e-12)
    check(f"{uname}_ex_constant_within_unique", (g.ex.max()-g.ex.min()).max() == 0)
    u = g.agg(nseed=("sd","count"), r=("r","first"), logc=("logc","first"),
              year=("year","first"), half=("half","first"),
              pool_day=("pool_day","first")).reset_index()
    seed_means = df_.groupby("sd").r.mean()
    return df_, u, seed_means

def describe(label, u, pooled_rows=None, seed_means=None):
    if len(u) == 0:
        print(f"SCOPE1896 {label} uniq=0"); return None
    npool = int(u.nseed.sum()) if pooled_rows is None else int(pooled_rows)
    assert npool == int(u.nseed.sum())
    pooled = float(np.average(u.r, weights=u.nseed)); uniq = float(u.r.mean())
    pooled_logc = float(np.average(u.logc, weights=u.nseed)); uniq_logc = float(u.logc.mean())
    cov_term = float(np.cov(u.nseed, u.r, ddof=0)[0,1] / u.nseed.mean())
    pear = float(u.nseed.corr(u.r)) if u.nseed.nunique()>1 else float("nan")
    spear = float(stats.spearmanr(u.nseed, u.r).statistic) if u.nseed.nunique()>1 else float("nan")
    pear_logc = float(u.nseed.corr(u.logc)) if u.nseed.nunique()>1 else float("nan")
    slope10 = float(np.cov(u.nseed,u.r,ddof=0)[0,1]/np.var(u.nseed)*10) if np.var(u.nseed)>0 else float("nan")
    extra = ""
    if seed_means is not None:
        extra = f" mean_of_seed_means={seed_means.mean():+.5f} seed_mean_min={seed_means.min():+.5f} seed_mean_max={seed_means.max():+.5f}"
    print(f"SCOPE1896 {label} uniq={len(u)} pooled_rows={npool} rows_per_seed={npool/30:.2f} "
          f"nseed_mean={u.nseed.mean():.2f} nseed_med={u.nseed.median():.1f} nseed_min={int(u.nseed.min())} nseed_max={int(u.nseed.max())} "
          f"nseed30_uniq={int((u.nseed==30).sum())} nseed30_share_uniq={(u.nseed==30).mean():.4f} "
          f"nseed30_share_pooled={u.loc[u.nseed==30,'nseed'].sum()/npool:.4f} "
          f"seed_weighted_mean={pooled:+.5f} uniq_equal_mean={uniq:+.5f} pooled_minus_uniq={pooled-uniq:+.5f} "
          f"uniq_minus_pooled={uniq-pooled:+.5f} cov_identity_resid={cov_term-(pooled-uniq):+.2e} "
          f"corr_pearson={pear:+.4f} corr_spearman={spear:+.4f} corr_pearson_logc={pear_logc:+.4f} "
          f"slope_r_per_plus10seeds={slope10:+.5f} "
          f"logc_seed_weighted={pooled_logc:+.5f} logc_uniq_equal={uniq_logc:+.5f} logc_pooled_minus_uniq={pooled_logc-uniq_logc:+.5f} "
          f"win_uniq={(u.r>0).mean():.4f} win_pooled={np.average(u.r>0, weights=u.nseed):.4f} "
          f"r_med_uniq={u.r.median():+.4f} r_sd_uniq={u.r.std(ddof=1):.4f}" + extra)
    check(f"cov_identity_{label}", abs(cov_term-(pooled-uniq)) < 1e-12)
    return dict(pooled=pooled, uniq=uniq, pear=pear, spear=spear)

U = {}
for uname in ["FULL","ODD","EVEN"]:
    df_, u, sm = uniq_filled(uname)
    U[uname] = u
    check(f"{uname}_pooled_eq_trades", len(df_) == sum(x['ntr'] for x in CELLS[(uname,0.005)][3]))
    describe(f"{uname}_FILLED", u, pooled_rows=len(df_), seed_means=sm)
    for blo,bhi,blab in [(30,30,"30"),(20,29,"20-29"),(10,19,"10-19"),(1,9,"<10")]:
        s = u[(u.nseed>=blo)&(u.nseed<=bhi)]
        if len(s)==0:
            print(f"NSEED1896 {uname}_FILLED bin={blab} uniq=0"); continue
        print(f"NSEED1896 {uname}_FILLED bin={blab} uniq={len(s)} uniq_share={len(s)/len(u):.4f} "
              f"pooled_rows={int(s.nseed.sum())} pooled_share={s.nseed.sum()/u.nseed.sum():.4f} "
              f"r_uniq_mean={s.r.mean():+.4f} r_pool_mean={np.average(s.r,weights=s.nseed):+.4f} "
              f"win_uniq={(s.r>0).mean():.4f} nseed_mean={s.nseed.mean():.2f}")
    for tag, mask_ in [("ge_p5",u.r>=0.05),("le_m5",u.r<=-0.05),("mid_abs_lt5",u.r.abs()<0.05)]:
        s = u[mask_]
        print(f"EXT1896 {uname}_FILLED {tag} uniq={len(s)} uniq_share={len(s)/len(u):.4f} "
              f"pooled_rows={int(s.nseed.sum())} pooled_share={s.nseed.sum()/u.nseed.sum():.4f} "
              f"r_uniq_mean={s.r.mean() if len(s) else float('nan'):+.4f} "
              f"nseed_mean={s.nseed.mean() if len(s) else float('nan'):.2f} "
              f"contrib_uniq={s.r.sum()/len(u):+.5f} contrib_pool={(s.nseed*s.r).sum()/u.nseed.sum():+.5f}")

# W4 reference from 1891 (quoted, not recomputed)
print("REF1891 W4_FULL uniq=198 pooled_rows=4500 nseed_mean=22.73 seed_weighted_mean=+0.01008 uniq_equal_mean=+0.01041 "
      "uniq_minus_pooled=+0.00033 corr_pearson=-0.0123 corr_spearman=+0.0154")
print("REF1891 W4_ODD uniq=113 corr_pearson=+0.0059 corr_spearman=+0.0518 uniq_minus_pooled=-0.00012")
print("REF1891 W4_EVEN uniq=99 corr_pearson=+0.0463 corr_spearman=+0.0242 uniq_minus_pooled=-0.00081")

# subgroups within FULL (fixed list, all reported)
uf = U["FULL"].copy()
uf["segment"] = np.where(uf.year<=2023, "2021-23", "2024-26")
uf["pool_bin"] = np.where(uf.pool_day<=3, "pool1-3", np.where(uf.pool_day<=7, "pool4-7", "pool_ge8"))
for key in ["half","segment","year","pool_bin"]:
    for gval in sorted(uf[key].unique(), key=str):
        describe(f"FULL_FILLED_{key}={gval}", uf[uf[key]==gval])
for half in ["ODD","EVEN"]:
    for seg in ["2021-23","2024-26"]:
        describe(f"FULL_FILLED_half={half}_segment={seg}", uf[(uf.half==half)&(uf.segment==seg)])

cells = []
for key in ["half","segment","year","pool_bin"]:
    for gval in sorted(uf[key].unique(), key=str):
        s = uf[uf[key]==gval]
        if len(s)>2 and s.nseed.nunique()>1:
            cells.append((f"{key}={gval}", float(s.nseed.corr(s.r)),
                          float(np.average(s.r,weights=s.nseed)-s.r.mean())))
pos = sum(1 for _,c,_ in cells if c>0); neg = sum(1 for _,c,_ in cells if c<0)
print(f"SIGN1896 FULL_subgroup_cells={len(cells)} corr_pos={pos} corr_neg={neg} "
      f"pooled_minus_uniq_pos={sum(1 for _,_,dd in cells if dd>0)} pooled_minus_uniq_neg={sum(1 for _,_,dd in cells if dd<0)} "
      f"cells=" + " ".join(f"{k}:{c:+.4f}/{dd:+.5f}" for k,c,dd in cells))

# top/bottom shift contributors FULL: (w_pool-w_uniq)*r
uf["shift_contrib"] = (uf.nseed/uf.nseed.sum() - 1.0/len(uf)) * uf.r
us = uf.sort_values("shift_contrib", ascending=False)
for tag, part in [("top",us.head(5)),("bot",us.tail(5).iloc[::-1])]:
    for _, row in part.iterrows():
        print(f"SHIFT1896 FULL_FILLED {tag} date={days[int(row.en)]} code={syms[int(row.i)]} year={int(row.year)} "
              f"half={row.half} r={row.r:+.4f} nseed={int(row.nseed)} pool_day={int(row.pool_day)} "
              f"shift_contrib={row.shift_contrib:+.5f}")
print(f"SHIFT1896 FULL_FILLED top5_sum={us.head(5).shift_contrib.sum():+.5f} bot5_sum={us.tail(5).shift_contrib.sum():+.5f} "
      f"pos_sum={uf.loc[uf.shift_contrib>0,'shift_contrib'].sum():+.5f} neg_sum={uf.loc[uf.shift_contrib<0,'shift_contrib'].sum():+.5f} "
      f"total_pooled_minus_uniq={uf.shift_contrib.sum():+.5f}")
check("shift_total_eq_pooled_minus_uniq",
      abs(uf.shift_contrib.sum() - (np.average(uf.r,weights=uf.nseed)-uf.r.mean())) < 1e-12)

print("TRIALS1896 reuse 1870/1890 frozen 62 nofilter engine; scopes/subgroups/bins pre-stated above; "
      "new_param_search=0; no threshold scan, no re-split, no five-line verdict, no passing claim (292); descriptive only")
print("NOTE1896 nseed is mechanical fill multiplicity across 30 seeds (single slot, 10d hold, path-dependent), "
      "not an ex-ante signal; unique trades cluster by day/regime and pooled rows resample them, neither is "
      "independent; corr/mean-gap are accounting descriptions, not causal and not a tradable weighting; "
      "delisting coverage unverified; 2026 is Jan-Nov (data to 2026-11-30); W4 numbers quoted from 1891.")
npass = sum(1 for _,ok in CHECKS if ok)
print(f"CHECKS1896 passed={npass}/{len(CHECKS)}")
assert npass == len(CHECKS)
