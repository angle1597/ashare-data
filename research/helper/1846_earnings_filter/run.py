"""1846 earnings no-loss filter incremental test on frozen 62 cold rule.
62 current (1765/1844 engine verbatim, flat cost, sealed-first -> pend
substitute) has NO earnings gate (mask=elig&pct(r20)>0.6&pct(amt20)<=0.2&
pct(off60)<=0.2). Two arms, same seeds rng(k,t):
  nofilter = current 62 (anchor med 0.25/0.5/1% = 2.9899/2.3442/1.4380)
  filter   = mask & ~loss[t-1], loss = latest fin_bs row with
             pubDate <= signal day t-1 has netProfit < 0 (YTD cumulative,
             23 prereg definition; no deducted-profit field exists).
             No fin record pubDate<=t-1 -> NOT excluded (missing != loss).
             Filter applies to candidate list only (incl. pend substitute,
             drawn from same list); elig/gate/hold/exit/cost unchanged.
Costs 0.25/0.5/1% flat, 0.5% primary, 30 seeds, 0 new params, no threshold
scan, no passing verdict (292, no split-half). Data ends 2026-11-30;
fin_bs pubDate max printed below. pubDate is disclosure date per 23 prereg;
whether pubDate is announcement date vs available-after-close is UNVERIFIED
-> using pubDate<=t-1 for entry t close gives >=1 trading day buffer only
if pubDate=t-1 disclosed after close (then still before t close buy)."""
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

def make_cands(mask_):
    c=[None]*T
    for t in range(s0,e0):
        if not above[t-1]: continue
        idx=np.where(mask_[t-1] & traded[t] & elig_b[t])[0]
        if len(idx): c[t]=idx
    return c
cands_nf = make_cands(mask); cands_f = make_cands(mask_f); cands_r = make_cands(elig_b)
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
    eq=np.zeros(e0-s0+1); att=blk=sub=entries=ntr=loss_entries=0; trade_r=[]
    for t in range(s0,e0+1):
        if hold>=0 and t>=exd and (traded[t,hold] and not dnS[t,hold] or t==e0):
            r=P[t,hold]/P[ent,hold]-1; cash*=(1+r-cost); ntr+=1; trade_r.append(r); hold=-1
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
    return eq,dict(att=att,blk=blk,sub=sub,entries=entries,ntr=ntr,trade_r=trade_r,loss_entries=loss_entries)

res={}
for mode,cands in [("nofilter",cands_nf),("filter",cands_f)]:
    for cost in [0.0025,0.005,0.01]:
        curves=[]; sts=[]
        for k in range(30):
            eq,st=run62(k,cost,cands); curves.append(eq); sts.append(st)
        curves=np.array(curves); o,fin_,mdd,w=curve_stats(f"62_{mode}_flat{cost}",curves,mret)
        print(f"FUNNEL1846 {mode} cost={cost} att_med={np.median([x['att'] for x in sts]):.0f} "
              f"entries_med={np.median([x['entries'] for x in sts]):.0f} trades_med={np.median([x['ntr'] for x in sts]):.0f} "
              f"blk_med={np.median([x['blk'] for x in sts]):.0f} loss_entries_med={np.median([x['loss_entries'] for x in sts]):.0f} "
              f"loss_entries_pooled={sum(x['loss_entries'] for x in sts)} entries_pooled={sum(x['entries'] for x in sts)}")
        res[(mode,cost)]=(o,fin_,mdd,sts,w)
ok=all(abs(res[("nofilter",c)][0]['med']-must)<0.00005 for c,must in [(0.0025,2.9899),(0.005,2.3442),(0.01,1.4380)])
print(f"ANCHOR1846 nofilter meds={[round(res[('nofilter',c)][0]['med'],4) for c in [0.0025,0.005,0.01]]} must=[2.9899,2.3442,1.4380] match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)

# random-elig control flat0.5 (same gate/hold/seeds, mask=elig, no earnings filter)
cur_r=[]; sts_r=[]
for k in range(30):
    eq,st=run62(k,0.005,cands_r); cur_r.append(eq); sts_r.append(st)
cur_r=np.array(cur_r); o_r,fin_r,mdd_r,w_r=curve_stats("CONTROL_rand_elig_flat0.005",cur_r,mret)
print(f"FUNNEL1846 control entries_med={np.median([x['entries'] for x in sts_r]):.0f}")
for mode in ["nofilter","filter"]:
    w=res[(mode,0.005)][4]
    tr=[stats.ttest_rel(w[k],w_r[k]).statistic for k in range(30)]
    ld=np.log(res[(mode,0.005)][1]/fin_r)
    print(f"RANDDIFF1846 {mode}_vs_rand wk_t_med={np.median(tr):.3f} wk_t_p10={np.percentile(tr,10):.3f} "
          f"paired_logdiff_med={np.median(ld):.4f} share_better={(ld>0).mean():.4f} rand_med={o_r['med']:.4f}")

for cost in [0.0025,0.005,0.01]:
    a=res[("nofilter",cost)]; b=res[("filter",cost)]
    pdiff=b[1]-a[1]; pratio=b[1]/a[1]; dmdd=b[2]-a[2]
    # weekly paired diff t: per seed t of (w_filter-w_nofilter), and pooled descriptive
    wt=[stats.ttest_rel(b[4][k],a[4][k]).statistic for k in range(30)]
    print(f"DIFF1846 filter-nofilter cost={cost} med_diff={b[0]['med']-a[0]['med']:.4f} med_ratio={b[0]['med']/a[0]['med']:.4f} "
          f"paired_diff_med={np.median(pdiff):.4f} paired_diff_p10={np.percentile(pdiff,10):.4f} paired_diff_p90={np.percentile(pdiff,90):.4f} "
          f"paired_ratio_med={np.median(pratio):.4f} frac_filter_gt={(pdiff>0).mean():.4f} frac_equal={(np.abs(pdiff)<1e-12).mean():.4f} "
          f"frac_filter_lt={(pdiff<0).mean():.4f} mdd_med_diff_pp={100*(b[0]['mdd_med']-a[0]['mdd_med']):.2f} "
          f"paired_mdd_diff_med_pp={100*np.median(dmdd):.2f} wk_t0_diff_med={b[0]['t0']-a[0]['t0']:.3f} "
          f"wk_tEW_diff_med={b[0]['te']-a[0]['te']:.3f} wk_paired_diff_t_med={np.median(wt):.3f} wk_paired_diff_t_p10={np.percentile(wt,10):.3f} "
          f"seg21_diff={b[0]['segs'][0]-a[0]['segs'][0]:.4f} seg24_diff={b[0]['segs'][1]-a[0]['segs'][1]:.4f} "
          f"yr_diffs="+" ".join(f"{2021+i}={b[0]['yrs'][i]-a[0]['yrs'][i]:+.4f}" for i in range(6)))
for mode in ["nofilter","filter"]:
    rr=np.array([r for st in res[(mode,0.005)][3] for r in st['trade_r']],float)
    print(f"TRADE1846 {mode} n_pooled={len(rr)} gross_mean={rr.mean():.4f} gross_med={np.median(rr):.4f} win={(rr>0).mean():.4f} min={rr.min():.4f} max={rr.max():.4f}")
print("TRIALS1846 arms=2 (nofilter/filter) x costs(0.25/0.5/1%)=6 cells x30 seeds + 1 random-elig control cell flat0.5; new_param_search=0; filter definition frozen from 23 prereg (netProfit<0, pubDate PIT, missing kept); no epsTTM arm, no threshold scan, no split-half, no passing verdict (292)")
print("NOTE1846 62 current rule has NO earnings gate, so nofilter arm is the anchor and filter arm is the addition (task wording add/remove mapped accordingly); arms share rng(k,t) shuffle until candidate lists/paths diverge; pooled trade/event rows overlap across seeds/days, not independent; netProfit is YTD cumulative (Q1 loss can flip by Q3 etc.), no deducted-profit field; fin_bs pubDate semantics (announcement vs availability) UNVERIFIED, survivorship of fin_bs coverage UNVERIFIED")
