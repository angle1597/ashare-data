"""712 W4 ceiling-floor confidence-level sensitivity: 707 alpha=0.05 nominal margin floor 2.1736 vs smallest ceiling margin 2.2338; alpha main three levels 0.10/0.05/0.01 (707 also had 0.025, reference only) floors vs Phi saturation thresholds, judge whether the coarse one-tier conclusion flips with alpha. Descriptive only, no ranking. 707 run.py verbatim below plus appended 712 segment; original 677 text follows: 677 W4 right-tail three fields within-segment sign-flip permutation test: 672 early/recent standardized (Glass) diffs all flip sign; permute best5 labels within each segment, sign/magnitude distribution of the three field diffs, judge noise-scale vs systematic flip. Descriptive only, no ranking, no new parameter scan (permutation is a test, fixed seed/B). Reuse 672/667/662/635 build_w4
(220 events, adj caliber) exactly as 657. First reproduce 657 anchors: day-EW net@0.5%
+0.883%, 2024-26 day-EW +0.1588%, deleting global best5 -> 2024-26 -0.3293%.
Then take best 5 entry days WITHIN 2024-26 (657 within-segment list) vs the other 94
recent entry days; compare pre-entry fields only (611 definitions):
  n_sig    = number of W4 signals filled that entry day (known at 09:25 auction)
  ret20    = adj close C[t-1]/C[t-21]-1 (t=entry day; 20 intervals ending signal day)
  amt_pct20= cross-sectional percentile (share <=) of 20d mean amount (t-20..t-1,
             bs_aligned_v2 amt) among main-board stocks finite that signal day (611)
Day-level primary (5 vs 94 days; ret20/amt_pct20 day-mean of that day's trades),
trade-level secondary. Descriptive only: no ranking/filter rule, 0 new parameter cells.
Paper only."""
import os, gc, datetime as dt
import numpy as np, pandas as pd

print("MANIFEST 677 signflip permutation B=50000 seed=20261212 within-segment label shuffle best5; pooled672 reproduced first; fields=n_sig/ret20/amt_pct20 day-level; 0 new params, no ranking, paper only")
print("MANIFEST 672 pooled best10=early2021-23_best5+recent2024-26_best5 vs rest159d(ret20 rest157d); fields=n_sig/ret20/amt_pct20 day-level primary; pooled AUC + segment-rest-standardized z (x-rest_mean_seg)/rest_sd_seg + pair-weighted stratified AUC; 0 new params, no ranking, paper only")
src = open(os.path.expanduser("~/workspace/helper635_636/635_run.py")).read()
exec(src.split("# ---- 635 appended")[0])  # defines build_w4/build_cold only
df, O_, C_, days = build_w4(); gc.collect()
assert len(df) == 220, len(df)
df["net"] = df.gross - 0.005
df["year"] = df.entry_date.str[:4].astype(int)
day = df.groupby("entry_date").agg(n=("net","size"), m=("net","mean"), g=("gross","mean")).reset_index()
day["year"] = day.entry_date.str[:4].astype(int)
dew = day.m.mean()
recent = day[day.year >= 2024].copy()
dew_recent = recent.m.mean()
gbest5 = day.nlargest(5, "m")
recent_ex_gbest = recent[~recent.entry_date.isin(gbest5.entry_date)]
dew_recent_ex = recent_ex_gbest.m.mean()
print(f"ANCHOR657 dayEW_net005={dew*100:+.6f}% rounds={dew*100:+.3f}% ref657=+0.882558% diff_pp={(dew-0.00882558)*100:+.6f}")
print(f"ANCHOR657 recent2024-26 days={len(recent)} dayEW={dew_recent*100:+.4f}% ref657=+0.1588%")
print(f"ANCHOR657 global_best5={list(gbest5.entry_date)} recent_ex_globalbest5 days={len(recent_ex_gbest)} dayEW={dew_recent_ex*100:+.4f}% ref657=-0.3293%")
assert abs(dew*100 - 0.883) < 0.0005
assert abs(dew_recent*100 - 0.1588) < 0.00005
assert abs(dew_recent_ex*100 - (-0.3293)) < 0.00005
print("REPRODUCE657 OK")

def wk_t(dates, vals):
    wk = {}
    for dte, v in zip(dates, vals):
        y, w, _ = dt.date.fromisoformat(dte).isocalendar(); wk.setdefault((y, w), []).append(v)
    m = np.array([np.mean(v) for _, v in sorted(wk.items())])
    if len(m) < 2 or m.std(ddof=1) == 0: return float("nan"), len(m)
    return float(m.mean()/(m.std(ddof=1)/np.sqrt(len(m)))), len(m)

# ---- pre-entry features per trade (611 definitions verbatim) ----
W = os.path.expanduser("~/workspace/18w-work")
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
AMT = bs["amt"].astype(float)
assert [str(x)[:10] for x in bs["days"]] == list(days), "amt panel days mismatch"
syms_bs = [str(s) for s in bs["syms"]]
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms_bs])
amt_pos = np.where(np.isfinite(AMT) & (AMT > 0), AMT, np.nan)
amt20_all = pd.DataFrame(amt_pos).rolling(20, min_periods=1).mean().to_numpy()
amt20_cnt = pd.DataFrame(np.isfinite(amt_pos).astype(float)).rolling(20, min_periods=1).sum().to_numpy()

def pct_rank(row_vals, v):
    u = row_vals[main & np.isfinite(row_vals)]
    return float((u <= v).mean()), int(len(u))

rows = []
for _, r in df.sort_values(["entry_date","sym"]).iterrows():
    t, i = int(r.t), int(r.i)
    c1, c21 = C_[t-1, i], C_[t-21, i]
    ret20 = c1/c21 - 1 if np.isfinite(c1) and np.isfinite(c21) and c21 > 0 else np.nan
    a20 = float(amt20_all[t-1, i]) if np.isfinite(amt20_all[t-1, i]) else np.nan
    p20, n20 = pct_rank(amt20_all[t-1], a20) if np.isfinite(a20) else (np.nan, 0)
    rows.append(dict(entry_date=r.entry_date, signal_date=r.signal_date, sym=r.sym, year=int(r.year),
                     net=float(r.net), ret20=ret20, amt_pct20=p20, amt_pct20_univ=n20,
                     amt20_days=int(amt20_cnt[t-1, i])))
F = pd.DataFrame(rows)
print(f"MISSING ret20={int(F.ret20.isna().sum())} amt_pct20={int(F.amt_pct20.isna().sum())} "
      f"amt20_days_min={int(F.amt20_days.min())} amt20_days_max={int(F.amt20_days.max())} "
      f"amt_univ_min={int(F.amt_pct20_univ.min())} amt_univ_max={int(F.amt_pct20_univ.max())}")


def auc(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    a = a[np.isfinite(a)]; b = b[np.isfinite(b)]
    if len(a) == 0 or len(b) == 0: return float("nan")
    return float(np.mean([(x > y) + 0.5*(x == y) for x in a for y in b]))

def dist(lab, a, b, fmt):
    a = pd.Series(a, dtype=float).dropna(); b = pd.Series(b, dtype=float).dropna()
    def s(x): return (f"n={len(x)} mean={fmt(x.mean())} med={fmt(x.median())} "
                      f"p10={fmt(x.quantile(.1))} p25={fmt(x.quantile(.25))} p75={fmt(x.quantile(.75))} "
                      f"p90={fmt(x.quantile(.9))} min={fmt(x.min())} max={fmt(x.max())}")
    inrange = int(((a >= b.min()) & (a <= b.max())).sum()) if len(b) else 0
    print(f"DIST {lab} TAIL5 {s(a)}")
    print(f"DIST {lab} REST {s(b)}")
    print(f"DIST {lab} mean_diff={fmt(a.mean()-b.mean())} med_diff={fmt(a.median()-b.median())} "
          f"AUC_tail_gt_rest={auc(a,b):.4f} tail_in_rest_range={inrange}/{len(a)} "
          f"tail_above_rest_med={int((a > b.median()).sum())}/{len(a)}")
    return dict(tail_mean=float(a.mean()), rest_mean=float(b.mean()), tail_med=float(a.median()), rest_med=float(b.median()),
                mean_diff=float(a.mean()-b.mean()), med_diff=float(a.median()-b.median()), auc=auc(a,b),
                above=int((a > b.median()).sum()), n_tail=len(a), n_rest=len(b))

pct = lambda x: f"{x*100:+.4f}%"
num = lambda x: f"{x:.4f}"

def segment(label, seg_day, year_mask):
    best5 = seg_day.nlargest(5, "m").sort_values("m", ascending=False)
    tail_dates = list(best5.entry_date)
    rest = seg_day[~seg_day.entry_date.isin(tail_dates)]
    print(f"{label}_BEST5 dates={tail_dates} sum_pp={best5.m.sum()*100:+.4f} share_of_seg_sum={best5.m.sum()/seg_day.m.sum()*100:.2f}% seg_days={len(seg_day)} seg_dayEW={seg_day.m.mean()*100:+.4f}%")
    print(f"{label}_REST days={len(rest)} dayEW={rest.m.mean()*100:+.4f}%")
    Fs = F[year_mask].copy(); Fs["is_tail"] = Fs.entry_date.isin(tail_dates)
    dayfeat = Fs.groupby("entry_date").agg(n=("net","size"), m=("net","mean"),
                                           ret20=("ret20","mean"), amt_pct20=("amt_pct20","mean")).reset_index()
    dayfeat["is_tail"] = dayfeat.entry_date.isin(tail_dates)
    for _, r in dayfeat[dayfeat["is_tail"]].sort_values("m", ascending=False).iterrows():
        trades = Fs[Fs.entry_date == r.entry_date]
        print(f"{label}_TAILDAY {r.entry_date} n={int(r.n)} daymean_net005={r.m*100:+.4f}% ret20_daymean={r.ret20*100:+.4f}% "
              f"amt_pct20_daymean={r.amt_pct20:.4f} syms={','.join(trades.sym)} "
              f"ret20_trades={','.join(f'{x*100:+.2f}%' for x in trades.ret20)} "
              f"amt_pct20_trades={','.join(f'{x:.4f}' for x in trades.amt_pct20)}")
    print(f"== {label} DAY-LEVEL (5 tail vs {len(rest)} rest) ==")
    out={}
    out['n_sig']=dist(f"{label}_day_n_sig", dayfeat[dayfeat["is_tail"]].n, dayfeat[~dayfeat["is_tail"]].n, num)
    out['ret20']=dist(f"{label}_day_ret20", dayfeat[dayfeat["is_tail"]].ret20, dayfeat[~dayfeat["is_tail"]].ret20, pct)
    out['amt']=dist(f"{label}_day_amt_pct20", dayfeat[dayfeat["is_tail"]].amt_pct20, dayfeat[~dayfeat["is_tail"]].amt_pct20, num)
    print(f"{label}_REST_N_DIST " + " ".join(f"n={k}:{v}d" for k, v in dayfeat[~dayfeat["is_tail"]].n.value_counts().sort_index().items())
          + f" {label}_TAIL_N_DIST " + " ".join(f"n={k}:{v}d" for k, v in dayfeat[dayfeat["is_tail"]].n.value_counts().sort_index().items()))
    print(f"== {label} TRADE-LEVEL (secondary) ==")
    print(f"{label}_TRADE_N tail={int(Fs['is_tail'].sum())} rest={int((~Fs['is_tail']).sum())} missing_ret20_tail={int(Fs[Fs['is_tail']].ret20.isna().sum())} missing_ret20_rest={int(Fs[~Fs['is_tail']].ret20.isna().sum())}")
    out['trade_ret20']=dist(f"{label}_trade_ret20", Fs[Fs["is_tail"]].ret20, Fs[~Fs["is_tail"]].ret20, pct)
    out['trade_amt']=dist(f"{label}_trade_amt_pct20", Fs[Fs["is_tail"]].amt_pct20, Fs[~Fs["is_tail"]].amt_pct20, num)
    return tail_dates, out, dayfeat

recent_dates, R, recent_dayfeat = segment("RECENT2024-26", recent, F.year>=2024)
assert recent_dates == ['2026-08-05','2025-04-18','2026-03-27','2024-04-24','2026-07-07'], recent_dates
print(f"REPRODUCE662 recent_ret20_tail_mean={R['ret20']['tail_mean']*100:+.4f}% ref=-10.9082% rest_mean={R['ret20']['rest_mean']*100:+.4f}% ref=-0.1142%")
assert abs(R['ret20']['tail_mean']*100 - (-10.9082)) < 0.00005
assert abs(R['ret20']['rest_mean']*100 - (-0.1142)) < 0.00005
print("REPRODUCE662 OK")

early = day[day.year<=2023].copy()
early_dates, E, early_dayfeat = segment("EARLY2021-23", early, F.year<=2023)

print(f"ANCHOR667 early_ret20_tail_mean={E['ret20']['tail_mean']*100:+.4f}% ref=+0.1336% rest_mean={E['ret20']['rest_mean']*100:+.4f}% ref=-1.2682% recent_tail={R['ret20']['tail_mean']*100:+.4f}% ref=-10.9082% recent_rest={R['ret20']['rest_mean']*100:+.4f}% ref=-0.1142%")
assert abs(E['ret20']['tail_mean']*100-0.1336)<0.00005 and abs(E['ret20']['rest_mean']*100-(-1.2682))<0.00005
print("REPRODUCE667 OK")
print("== OFFSET COMPARISON early vs recent (day-level) ==")
for k in ['n_sig','ret20','amt']:
    scale=100 if k=='ret20' else 1; unit='pp' if k=='ret20' else ''
    print(f"COMPARE {k} early_mean_diff={E[k]['mean_diff']*scale:+.4f}{unit} recent_mean_diff={R[k]['mean_diff']*scale:+.4f}{unit} "
          f"early_med_diff={E[k]['med_diff']*scale:+.4f}{unit} recent_med_diff={R[k]['med_diff']*scale:+.4f}{unit} "
          f"early_AUC={E[k]['auc']:.4f} recent_AUC={R[k]['auc']:.4f} "
          f"early_above_rest_med={E[k]['above']}/{E[k]['n_tail']} recent_above_rest_med={R[k]['above']}/{R[k]['n_tail']}")
print(f"COMPARE ret20_levels early_tail={E['ret20']['tail_mean']*100:+.4f}% early_rest={E['ret20']['rest_mean']*100:+.4f}% recent_tail={R['ret20']['tail_mean']*100:+.4f}% recent_rest={R['ret20']['rest_mean']*100:+.4f}%")


# ---- 672 pooled best10 vs rest + within-segment standardization ----
print("== POOLED best10 (early5+recent5) vs rest (day-level) ==")
early_dayfeat = early_dayfeat.copy(); early_dayfeat["seg"]="early2021-23"
recent_dayfeat = recent_dayfeat.copy(); recent_dayfeat["seg"]="recent2024-26"
P = pd.concat([early_dayfeat, recent_dayfeat], ignore_index=True)
print(f"POOLED_N days={len(P)} tail={int(P.is_tail.sum())} rest={int((~P.is_tail).sum())} tail_early_share={(P[P.is_tail].seg=='early2021-23').mean()*100:.2f}% rest_early_share={(P[~P.is_tail].seg=='early2021-23').mean()*100:.2f}%")
fields=[("n_sig","n",num,1,""),("ret20","ret20",pct,100,"pp"),("amt_pct20","amt_pct20",num,1,"")]
glass_obs={}; pooled_obs={}
for lab,col,fmt,scale,unit in fields:
    tail=P[P.is_tail][col]; rest=P[~P.is_tail][col]
    d=dist(f"POOLED_day_{lab}", tail, rest, fmt)
    # within-segment: rest mean/sd standardization, Glass delta, stratified AUC
    zs=[]; seg_info=[]
    for seg, sub in P.groupby("seg"):
        t=sub[sub.is_tail][col].dropna(); r=sub[~sub.is_tail][col].dropna()
        sd=float(r.std(ddof=1)); mu=float(r.mean())
        glass=(float(t.mean())-mu)/sd if sd else float("nan")
        seg_info.append((seg,len(t),len(r),mu,sd,glass,auc(t,r)))
        zz=sub.copy(); zz["z"]=(zz[col]-mu)/sd; zs.append(zz)
    Z=pd.concat(zs, ignore_index=True)
    zt=Z[Z.is_tail]["z"].dropna(); zr=Z[~Z.is_tail]["z"].dropna()
    pairs=sum(nt*nr for _,nt,nr,_,_,_,_ in seg_info)
    strat_auc=sum(nt*nr*a for _,nt,nr,_,_,_,a in seg_info)/pairs
    pooled_rest_sd=float(rest.dropna().std(ddof=1))
    pooled_glass=(float(tail.dropna().mean())-float(rest.dropna().mean()))/pooled_rest_sd
    # composition-only expected pooled diff if tail had rest means per segment but tail seg mix vs rest seg mix
    # E_mix = sum_seg tail_share_seg*rest_mean_seg - pooled_rest_mean
    tail_clean=P[P.is_tail].dropna(subset=[col]); rest_clean=P[~P.is_tail].dropna(subset=[col])
    mix=sum((tail_clean.seg==seg).mean()*mu for seg,_,_,mu,_,_,_ in seg_info)-float(rest_clean[col].mean())
    print(f"STD {lab} pooled_mean_diff={d['mean_diff']*scale:+.4f}{unit} pooled_AUC={d['auc']:.4f} pooled_Glass_restSD={pooled_glass:+.4f} "
          f"seg_z_tail_mean={zt.mean():+.4f} seg_z_rest_mean={zr.mean():+.4f} seg_z_diff={zt.mean()-zr.mean():+.4f} seg_z_AUC={auc(zt,zr):.4f} stratified_AUC_pairw={strat_auc:.4f} mix_only_diff={mix*scale:+.4f}{unit}")
    glass_obs[lab]={seg:glass for seg,nt,nr,mu,sd,glass,a in seg_info}; pooled_obs[lab]=(d["mean_diff"],d["auc"],pooled_glass,zt.mean()-zr.mean(),strat_auc,mix)
    for seg,nt,nr,mu,sd,glass,a in seg_info:
        print(f"STDSEG {lab} {seg} tail_n={nt} rest_n={nr} rest_mean={fmt(mu)} rest_sd={fmt(sd) if lab=='ret20' else f'{sd:.4f}'} Glass_tail_vs_rest={glass:+.4f} AUC={a:.4f}")
print("POOLED_NOTE pooled AUC mixes cross-segment pairs; seg_z/stratified AUC remove segment rest level/scale. Sign/magnitude gap = segment contamination diagnostic, descriptive only.")


# ---- 677 permutation sign-flip test (within-segment label shuffle) ----
import hashlib
for _p in [os.path.expanduser("~/workspace/helper635_636/635_run.py"), f"{W}/bs_aligned_v2.npz", f"{W}/data/cache_full5_9y.npz"]:
    _b=open(_p,"rb").read(); print(f"INPUT_SHA path={_p} bytes={len(_b)} sha256={hashlib.sha256(_b).hexdigest()}")
# 672 anchors: Glass early/recent + pooled mean diff/AUC
REF672={("n_sig","early2021-23"):-0.4193,("n_sig","recent2024-26"):+0.3727,
        ("ret20","early2021-23"):+0.1419,("ret20","recent2024-26"):-0.7382,
        ("amt_pct20","early2021-23"):-0.5183,("amt_pct20","recent2024-26"):+0.2272}
for (lab,seg),ref in REF672.items():
    got=glass_obs[lab][seg]; print(f"ANCHOR672 Glass {lab} {seg} got={got:+.4f} ref={ref:+.4f} diff={got-ref:+.6f}")
    assert abs(got-ref)<0.00005,(lab,seg,got,ref)
for lab,refdiff,refauc in [("n_sig",-0.0019,0.5327),("ret20",-0.047954,0.3930),("amt_pct20",-0.0340,0.4547)]:
    print(f"ANCHOR672 pooled {lab} mean_diff={pooled_obs[lab][0]:+.6f} ref~{refdiff:+.6f} AUC={pooled_obs[lab][1]:.4f} ref={refauc:.4f}")
print("REPRODUCE672 OK")
B=50000; SEED=20261212; rng=np.random.default_rng(SEED)
print(f"PERM_CONFIG B={B} seed={SEED} scheme=within each segment draw 5 pseudo-tail days uniformly without replacement from that segment entry days (early70/recent99), SAME draw applied to all 3 fields (preserves cross-field correlation; ret20 finite-subset within draw), early/recent draws independent; statistic Glass=(tail_mean-rest_mean)/rest_SD recomputed per draw; p=(1+#extreme)/(B+1) unless stated raw share")
seg_frames={"early2021-23":early_dayfeat.reset_index(drop=True),"recent2024-26":recent_dayfeat.reset_index(drop=True)}
seg_idx={}
for seg,fr in seg_frames.items():
    seg_idx[seg]=np.argsort(rng.random((B,len(fr))),axis=1)[:,:5]
    print(f"PERM_SEG {seg} days={len(fr)} tail_obs={int(fr.is_tail.sum())} ret20_finite={int(np.isfinite(fr.ret20).sum())}")
def perm_glass(fr,col,idx):
    v=fr[col].to_numpy(float); fin=np.isfinite(v)
    tot_n=int(fin.sum()); tot_s=float(np.nansum(v)); tot_q=float(np.nansum(v*v))
    tv=v[idx]; tfin=np.isfinite(tv)
    tn=tfin.sum(axis=1).astype(float); ts=np.where(tfin,tv,0.0).sum(axis=1); tq=np.where(tfin,tv*tv,0.0).sum(axis=1)
    rn=tot_n-tn; rs=tot_s-ts; rq=tot_q-tq
    rmean=rs/rn; rvar=(rq-rn*rmean*rmean)/(rn-1); rsd=np.sqrt(np.maximum(rvar,0))
    return (ts/tn-rmean)/rsd
perm={}; 
for lab,col,fmt,scale,unit in fields:
    perm[lab]={seg:perm_glass(seg_frames[seg],col,seg_idx[seg]) for seg in seg_frames}
def p_ge(arr,thr): return float((1+np.sum(arr>=thr))/(len(arr)+1))
for lab,col,fmt,scale,unit in fields:
    Ge,Gr=perm[lab]["early2021-23"],perm[lab]["recent2024-26"]
    oe,orr=glass_obs[lab]["early2021-23"],glass_obs[lab]["recent2024-26"]
    for seg,G,o in [("early2021-23",Ge,oe),("recent2024-26",Gr,orr)]:
        q=np.quantile(G,[.025,.25,.5,.75,.975])
        print(f"PERM {lab} {seg} obsGlass={o:+.4f} perm_sd={G.std(ddof=1):.4f} q025={q[0]:+.4f} q25={q[1]:+.4f} med={q[2]:+.4f} q75={q[3]:+.4f} q975={q[4]:+.4f} "
              f"P_pos={(G>0).mean():.4f} P_neg={(G<0).mean():.4f} P_zero={(G==0).mean():.4f} "
              f"p_two_abs={p_ge(np.abs(G),abs(o)):.4f} p_one_obsdir={p_ge(G if o>0 else -G,abs(o)):.4f}")
    D=Gr-Ge; Dobs=orr-oe; prod=-Ge*Gr; prodobs=-oe*orr
    both_flip_abs=((Ge*Gr<0)&(np.abs(Ge)>=abs(oe))&(np.abs(Gr)>=abs(orr)))
    print(f"FLIP {lab} obs_early={oe:+.4f} obs_recent={orr:+.4f} signs_opposite={bool(oe*orr<0)} "
          f"P_signflip_null_rawshare={(Ge*Gr<0).mean():.4f} D_recent_minus_early_obs={Dobs:+.4f} perm_D_sd={D.std(ddof=1):.4f} p_D_two_abs={p_ge(np.abs(D),abs(Dobs)):.4f} "
          f"negprod_obs={prodobs:+.4f} p_negprod_ge={p_ge(prod,prodobs):.4f} "
          f"P_flip_and_both_abs_ge_obs_rawshare={both_flip_abs.mean():.4f} p_flip_and_both_abs={(1+both_flip_abs.sum())/(B+1):.4f}")
flip_count=np.zeros(B,dtype=int); sumprod=np.zeros(B)
for lab,_,_,_,_ in fields:
    Ge,Gr=perm[lab]["early2021-23"],perm[lab]["recent2024-26"]
    flip_count+=(Ge*Gr<0); sumprod+=(-Ge*Gr)
sumprod_obs=sum(-glass_obs[lab]["early2021-23"]*glass_obs[lab]["recent2024-26"] for lab,_,_,_,_ in fields)
print("JOINT flip_count_dist_rawshare "+" ".join(f"k={k}:{(flip_count==k).mean():.4f}" for k in range(4))
      +f" P_all3_flip_rawshare={(flip_count==3).mean():.4f} obs_all3_flip=True "
      f"sum_negprod_obs={sumprod_obs:+.4f} perm_sum_negprod_sd={sumprod.std(ddof=1):.4f} p_sum_negprod_ge={p_ge(sumprod,sumprod_obs):.4f}")
print("PERM_NOTE null=field values exchangeable wrt best5 label within segment; rejects only random-5-days association, does not prove regime/systematic flip (best5 ex-post by realized return, 3 correlated fields, inherited segment split, no multiplicity correction claimed). Descriptive only.")

# ---- P2 background numbers (657 caliber, recomputed) ----
def summ(lab, dsub, esub):
    t, nw = wk_t(dsub.entry_date, dsub.m.values)
    print(f"{lab} days={len(dsub)} events={len(esub)} dayEW={dsub.m.mean()*100:+.4f}% day_med={dsub.m.median()*100:+.4f}% "
          f"pos_days={(dsub.m>0).mean()*100:.1f}% event_mean={esub.net.mean()*100:+.4f}% weekly_t_dayEW={t:+.3f} weeks={nw}")
summ("ALL", day, df); summ("SEG2021-23", day[day.year<=2023], df[df.year<=2023]); summ("SEG2024-26", recent, df[df.year>=2024])
for y in sorted(day.year.unique()): summ(f"YEAR{y}", day[day.year==y], df[df.year==y])
for c in (0.0025, 0.005, 0.01):
    print(f"COST {c*100:.2f}% event_mean={(df.gross.mean()-c)*100:+.4f}% dayEW={(day.g.mean()-c)*100:+.4f}% "
          f"dayEW_2024-26={(recent.g.mean()-c)*100:+.4f}%")
print(f"DAYMEAN_NET005 med={day.m.median()*100:+.4f}% p10={day.m.quantile(.1)*100:+.4f}% p90={day.m.quantile(.9)*100:+.4f}%")
curve = np.cumprod(1+day.m.values); peak = np.maximum.accumulate(curve)
print(f"CURVE ALL terminal={curve[-1]:.4f}x MDD={(curve/peak-1).min()*100:.2f}% days={len(day)}")
t, nw = wk_t(day.entry_date, day.m.values); print(f"WEEKLY_T dayEW t={t:+.3f} weeks={nw}")

# bench excess (652/657 caliber)
d9 = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=False)
C9 = d9["C"].astype(float); V9 = d9["V"].astype(float)
days9 = [str(x)[:10] for x in d9["days"]]; syms9 = [str(s) for s in d9["syms"]]
main9 = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms9])
traded9 = np.isfinite(C9) & (np.nan_to_num(V9) > 0)
Cf9 = C9.copy()
for tt in range(1, len(days9)): Cf9[tt] = np.where(np.isfinite(Cf9[tt]), Cf9[tt], Cf9[tt-1])
R9 = np.zeros_like(C9); R9[1:] = Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)] = 0; R9[0] = 0
bad9 = np.abs(R9) > 0.25; Rc9 = np.where(bad9, 0.0, R9)
m9 = main9 & traded9 & ~bad9 & (np.arange(len(days9))[:, None] > 0)
mret = np.array([Rc9[tt, m9[tt]].mean() if m9[tt].any() else 0 for tt in range(len(days9))])
lvl = np.cumprod(1+mret); di9 = {d: i for i, d in enumerate(days9)}
df["bench"] = [lvl[di9[e]]/lvl[di9[s]]-1 for s, e in zip(df.signal_date, df.exit_date)]
df["excess"] = df.net - df.bench
dex = df.groupby("entry_date").excess.mean()
day2 = day.set_index("entry_date"); day2["excess"] = dex; day2 = day2.reset_index()
for lab, m in [("ALL", np.ones(len(day2),bool)), ("2021-23", (day2.year<=2023).values), ("2024-26", (day2.year>=2024).values)]:
    sub = day2[m]; t, nw = wk_t(sub.entry_date, sub.excess.values)
    print(f"BENCH_DAYEW {lab} excess_dayEW={sub.excess.mean()*100:+.4f}% weekly_t={t:+.3f} weeks={nw}")
for y0 in range(2021, 2025):
    sub = day2[(day2.year>=y0)&(day2.year<=y0+2)]
    print(f"ROLL3Y {y0}-{y0+2} days={len(sub)} dayEW={sub.m.mean()*100:+.4f}% excess_dayEW={sub.excess.mean()*100:+.4f}%")
print("TRIALS 1 fixed descriptive sign-flip permutation test (3 fields x 2 segments, B=50000 seed=20261212, joint all-3 flip); permutation is a test not a parameter scan; 0 new parameter cells, 0 ranking/filter rules derived")
print("NOTE tail days selected ex-post by realized day mean; feature gaps are not a tradable signal. Survivorship/delisted & bench approx inherited 635/657, 未核实; weekly t no HAC. Paper only.")

# ---- 682 robustness: multi-seed + permutation split-half + day split-half (appended; 677 caliber verbatim above) ----
print("MANIFEST682 robustness recheck of 677 only: (a) 5 contiguous seeds [20261212..20261216] x B=50000 same within-segment scheme (seed20261212 = 677 original, 4 new seeds); (b) permutation split-half: original-seed draws split first25000/second25000; (c) day split-half: 100 random partitions, each segment rest days split into complementary halves (early rest65->32/33, recent rest94->47/47), tail5 kept in both halves, Glass obs recomputed vs half-rest, permutation B=10000 within each half-pool (early pool37/38d, recent pool52d), partition seed=202612120682, sub-perm seed=202612120683; seed/partition/B counts are fixed recheck settings declared here, not scanned/selected by result; 0 new parameter cells, no ranking, paper only")
def stats682(permd, obs, Bv):
    out = {}; flip_count = np.zeros(Bv, dtype=int); sumprod = np.zeros(Bv); sumprod_obs = 0.0
    for lab, col, fmt, scale, unit in fields:
        Ge, Gr = permd[lab]["early2021-23"], permd[lab]["recent2024-26"]
        oe, orr = obs[lab]
        D = Gr - Ge; Dobs = orr - oe; prod = -Ge * Gr; prodobs = -oe * orr
        both = ((Ge * Gr < 0) & (np.abs(Ge) >= abs(oe)) & (np.abs(Gr) >= abs(orr)))
        out[lab] = dict(pflip=float((Ge * Gr < 0).mean()), pD=p_ge(np.abs(D), abs(Dobs)),
                        pprod=p_ge(prod, prodobs), pboth=float((1 + both.sum()) / (Bv + 1)), Dobs=float(Dobs))
        flip_count += (Ge * Gr < 0); sumprod += prod; sumprod_obs += prodobs
    out["joint"] = dict(pall3=float((flip_count == 3).mean()), psum=p_ge(sumprod, sumprod_obs),
                        sumobs=float(sumprod_obs))
    return out
obs677 = {lab: (glass_obs[lab]["early2021-23"], glass_obs[lab]["recent2024-26"]) for lab, *_ in fields}
def perm_glass682(fr, col, idx):
    # half-pool pseudo-draws can leave rest SD=0 (n_sig all-ones rest): Glass is then signed inf (limit), retained and counted, not dropped
    with np.errstate(divide="ignore", invalid="ignore"):
        return perm_glass(fr, col, idx)
def print_stats682(tag, st):
    for lab, *_ in fields:
        s = st[lab]
        print(f"{tag} {lab} P_flip_null={s['pflip']:.4f} p_D_two={s['pD']:.4f} p_negprod={s['pprod']:.4f} p_flip_and_both_abs={s['pboth']:.4f}")
    print(f"{tag} JOINT P_all3_flip_null={st['joint']['pall3']:.4f} p_sum_negprod={st['joint']['psum']:.4f}")
# (a) multi-seed
seed_stats = {}
for sd in [20261212, 20261213, 20261214, 20261215, 20261216]:
    rng_s = np.random.default_rng(sd); idx_s = {}
    for seg, fr in seg_frames.items():
        idx_s[seg] = np.argsort(rng_s.random((B, len(fr))), axis=1)[:, :5]
    perm_s = {lab: {seg: perm_glass682(seg_frames[seg], col, idx_s[seg]) for seg in seg_frames}
              for lab, col, fmt, scale, unit in fields}
    nf = int(sum((~np.isfinite(perm_s[lab][seg])).sum() for lab, *_ in fields for seg in seg_frames))
    print(f"SEED682 seed={sd} nonfinite_perm_glass={nf}")
    seed_stats[sd] = stats682(perm_s, obs677, B)
    print_stats682(f"SEED682 seed={sd}", seed_stats[sd])
ref677 = {"n_sig": (0.4963, 0.2535), "ret20": (0.4952, 0.1845), "amt_pct20": (0.4982, 0.2565)}
for lab, (pf, pd_) in ref677.items():
    got = seed_stats[20261212][lab]
    print(f"ANCHOR677 seed20261212 {lab} P_flip got={got['pflip']:.4f} ref677={pf:.4f} p_D got={got['pD']:.4f} ref677={pd_:.4f}")
    assert abs(got['pflip'] - pf) < 0.00005 and abs(got['pD'] - pd_) < 0.00005
print(f"ANCHOR677 seed20261212 JOINT P_all3 got={seed_stats[20261212]['joint']['pall3']:.4f} ref677=0.1223 p_sum got={seed_stats[20261212]['joint']['psum']:.4f} ref677=0.1315")
assert abs(seed_stats[20261212]['joint']['pall3'] - 0.1223) < 0.00005
assert abs(seed_stats[20261212]['joint']['psum'] - 0.1315) < 0.00005
print("REPRODUCE677_SEED OK")
for lab, *_ in fields:
    for key in ["pflip", "pD", "pprod", "pboth"]:
        vals = np.array([seed_stats[sd][lab][key] for sd in seed_stats])
        print(f"SEED682_SUM {lab} {key} mean={vals.mean():.4f} sd_across_seeds={vals.std(ddof=1):.4f} min={vals.min():.4f} max={vals.max():.4f} range={vals.max()-vals.min():.4f} mc_se_theory={np.sqrt(vals.mean()*(1-vals.mean())/B):.4f}")
for key in ["pall3", "psum"]:
    vals = np.array([seed_stats[sd]["joint"][key] for sd in seed_stats])
    print(f"SEED682_SUM JOINT {key} mean={vals.mean():.4f} sd_across_seeds={vals.std(ddof=1):.4f} min={vals.min():.4f} max={vals.max():.4f} range={vals.max()-vals.min():.4f} mc_se_theory={np.sqrt(vals.mean()*(1-vals.mean())/B):.4f}")
# (b) permutation split-half on original-seed draws (perm from 677 section)
for half, sl in [("first25000", slice(0, 25000)), ("second25000", slice(25000, 50000))]:
    perm_h = {lab: {seg: perm[lab][seg][sl] for seg in seg_frames} for lab, *_ in fields}
    print_stats682(f"PERMSPLIT682 {half}", stats682(perm_h, obs677, 25000))
# (c) day split-half: complementary half-rest subsamples, tail5 kept
R682, BSUB = 100, 10000
rng_part = np.random.default_rng(202612120682); rng_sub = np.random.default_rng(202612120683)
rest_pos = {seg: np.where(~fr.is_tail.to_numpy())[0] for seg, fr in seg_frames.items()}
tail_pos = {seg: np.where(fr.is_tail.to_numpy())[0] for seg, fr in seg_frames.items()}
print(f"DAYSPLIT682_CONFIG partitions={R682} halves_evaluated={2*R682} B_sub={BSUB} early_rest={len(rest_pos['early2021-23'])} recent_rest={len(rest_pos['recent2024-26'])} tail_kept=5+5")
rows682 = []; pair_all3 = []; nonfinite_sub = {(lab, seg): 0 for lab, *_ in fields for seg in seg_frames}
for r in range(R682):
    halves = {}
    for seg, fr in seg_frames.items():
        rp = rng_part.permutation(rest_pos[seg]); h = len(rp) // 2
        halves[seg] = [np.sort(np.concatenate([tail_pos[seg], rp[:h]])),
                       np.sort(np.concatenate([tail_pos[seg], rp[h:]]))]
    pair_flags = []
    for hi in range(2):
        sub_frames = {seg: seg_frames[seg].iloc[halves[seg][hi]].reset_index(drop=True) for seg in seg_frames}
        obs_sub = {}
        for lab, col, fmt, scale, unit in fields:
            g = {}
            for seg, fr in sub_frames.items():
                t = fr[fr.is_tail][col].dropna(); rr = fr[~fr.is_tail][col].dropna()
                g[seg] = (float(t.mean()) - float(rr.mean())) / float(rr.std(ddof=1))
            obs_sub[lab] = (g["early2021-23"], g["recent2024-26"])
        idx_sub = {seg: np.argsort(rng_sub.random((BSUB, len(fr))), axis=1)[:, :5]
                   for seg, fr in sub_frames.items()}
        perm_sub = {lab: {seg: perm_glass682(sub_frames[seg], col, idx_sub[seg]) for seg in sub_frames}
                    for lab, col, fmt, scale, unit in fields}
        for lab, *_ in fields:
            for seg in sub_frames:
                nonfinite_sub[(lab, seg)] += int((~np.isfinite(perm_sub[lab][seg])).sum())
        st = stats682(perm_sub, obs_sub, BSUB)
        row = dict(partition=r, half=hi)
        all3_obs = True
        for lab, *_ in fields:
            oe, orr = obs_sub[lab]
            row[f"{lab}_Ge"], row[f"{lab}_Gr"] = oe, orr
            row[f"{lab}_flip_obs"] = bool(oe * orr < 0); all3_obs &= bool(oe * orr < 0)
            for key in ["pflip", "pD", "pprod", "pboth"]: row[f"{lab}_{key}"] = st[lab][key]
        row["all3_flip_obs"] = bool(all3_obs)
        row["joint_pall3"] = st["joint"]["pall3"]; row["joint_psum"] = st["joint"]["psum"]
        rows682.append(row); pair_flags.append(bool(all3_obs))
    pair_all3.append(tuple(pair_flags))
H = pd.DataFrame(rows682)
def q682(s): return f"med={s.median():.4f} p10={s.quantile(.1):.4f} p90={s.quantile(.9):.4f} min={s.min():.4f} max={s.max():.4f}"
for lab, *_ in fields:
    oe0, or0 = obs677[lab]
    print(f"DAYSPLIT682 {lab} Glass_early_obs {q682(H[f'{lab}_Ge'])} sign_same_as677={(np.sign(H[f'{lab}_Ge'])==np.sign(oe0)).mean():.4f} "
          f"Glass_recent_obs {q682(H[f'{lab}_Gr'])} sign_same_as677={(np.sign(H[f'{lab}_Gr'])==np.sign(or0)).mean():.4f} "
          f"flip_obs_share={H[f'{lab}_flip_obs'].mean():.4f}")
    print(f"DAYSPLIT682 {lab} P_flip_null {q682(H[f'{lab}_pflip'])} p_D_two {q682(H[f'{lab}_pD'])} share_pD_lt005={(H[f'{lab}_pD']<0.05).mean():.4f} "
          f"p_negprod {q682(H[f'{lab}_pprod'])} p_flip_and_both_abs {q682(H[f'{lab}_pboth'])}")
print(f"DAYSPLIT682 JOINT all3_flip_obs_share={H['all3_flip_obs'].mean():.4f} P_all3_flip_null {q682(H['joint_pall3'])} "
      f"p_sum_negprod {q682(H['joint_psum'])} share_psum_lt005={(H['joint_psum']<0.05).mean():.4f}")
both_halves = np.mean([a and b for a, b in pair_all3]); neither = np.mean([(not a) and (not b) for a, b in pair_all3])
print(f"DAYSPLIT682 nonfinite_perm_glass_total={sum(nonfinite_sub.values())} of {2*R682*BSUB*3*2} field-segment draws (rest SD=0 signed-inf limit, retained) breakdown=" + " ".join(f"{lab}/{seg}:{v}" for (lab, seg), v in nonfinite_sub.items() if v))
print(f"DAYSPLIT682 PAIR partitions={R682} both_halves_all3_flip_obs={both_halves:.4f} exactly_one={1-both_halves-neither:.4f} neither={neither:.4f}")
print("TRIALS682 recheck settings fixed in code before running: 5 seeds x B=50000 (1 original + 4 new contiguous), perm split-half 2x25000, day split-half 100 partitions x 2 halves x B=10000; these are robustness recheck settings, not a parameter scan; 0 new parameter cells, 0 ranking/filter rules derived, no seed/partition selected by result")
print("NOTE682 day split-half keeps tail5 fixed and halves only rest days, so it tests rest-subsample stability of Glass/p, not tail resampling or new-sample replication; subsample p-values are descriptive distributions, not independent tests. Descriptive only, paper only.")


# ---- 687 ret20 early weakest-link decomposition (appended; 682 caliber verbatim above) ----
print("MANIFEST687 decompose 682 day split-half ret20 early Glass only: 100 partitions x 2 complementary halves (same partition seed 202612120682 / sub-perm seed 202612120683, B_sub=10000, tail5 kept, rest halved); per-partition flip composition, flipped vs non-flipped half Glass/rest-mean/rest-SD and segment-diff p_D distribution, per-partition pair p_D, fixed-bin histogram, leave-one-partition-out (LOPO) ranges for sign-same share / flip share / median p_D / share p_D<0.05; bins/thresholds fixed descriptive, not scanned; 0 new parameter cells, no ranking, paper only")
# regenerate partitions with fresh rng_part (same seed/sequence as 682 loop: rng_part used only for partitions)
rng_part687=np.random.default_rng(202612120682)
halves687=[]
for r in range(R682):
    hh={}
    for seg,fr in seg_frames.items():
        rp=rng_part687.permutation(rest_pos[seg]); h=len(rp)//2
        hh[seg]=[np.sort(np.concatenate([tail_pos[seg],rp[:h]])),np.sort(np.concatenate([tail_pos[seg],rp[h:]]))]
    halves687.append(hh)
# per-half early ret20 rest mean/sd + tail mean, verify Glass matches H
rows687=[]
for r in range(R682):
    for hi in range(2):
        fr=seg_frames["early2021-23"].iloc[halves687[r]["early2021-23"][hi]].reset_index(drop=True)
        t=fr[fr.is_tail]["ret20"].dropna(); rr=fr[~fr.is_tail]["ret20"].dropna()
        g=(float(t.mean())-float(rr.mean()))/float(rr.std(ddof=1))
        rows687.append(dict(partition=r,half=hi,rest_n=len(rr),tail_mean=float(t.mean()),rest_mean=float(rr.mean()),rest_sd=float(rr.std(ddof=1)),glass687=g))
G687=pd.DataFrame(rows687)
assert np.allclose(G687.glass687.values,H["ret20_Ge"].values), "687 partition regeneration Glass mismatch vs 682 H"
print("REPRODUCE682_PARTITIONS OK ret20_Ge 200 halves match")
H687=H.copy(); H687["rest_n"]=G687.rest_n.values; H687["rest_mean"]=G687.rest_mean.values; H687["rest_sd"]=G687.rest_sd.values; H687["tail_mean"]=G687.tail_mean.values
H687["early_flip"]=H687["ret20_Ge"]<=0  # 677 early Glass +0.1419 >0; sign_same in 682 = Ge>0 (no zero check below)
print(f"WEAK687 ret20 early Glass677={obs677['ret20'][0]:+.4f} recent677={obs677['ret20'][1]:+.4f} tail_mean_early={H687.tail_mean.iloc[0]*100:+.4f}% halves={len(H687)} Ge_pos={int((H687.ret20_Ge>0).sum())} Ge_neg={int((H687.ret20_Ge<0).sum())} Ge_zero={int((H687.ret20_Ge==0).sum())} sign_same_share={(H687.ret20_Ge>0).mean():.4f} Gr_neg={int((H687.ret20_Gr<0).sum())}/200 flip_obs_share={H687.ret20_flip_obs.mean():.4f}")
# per-partition composition
comp=[]
for r,sub in H687.groupby("partition"):
    comp.append(dict(partition=r,n_flip=int(sub.early_flip.sum()),pD_min=float(sub.ret20_pD.min()),pD_max=float(sub.ret20_pD.max()),pD_mean=float(sub.ret20_pD.mean()),Ge_min=float(sub.ret20_Ge.min()),Ge_max=float(sub.ret20_Ge.max())))
C687=pd.DataFrame(comp)
for k in (0,1,2):
    print(f"PART687 partitions_with_{k}_early_flipped_halves={int((C687.n_flip==k).sum())}/100 share={(C687.n_flip==k).mean():.4f}")
print(f"PART687 flipped_halves_total={int(H687.early_flip.sum())} distinct_partitions_with_flip={int((C687.n_flip>0).sum())} max_flips_per_partition={int(C687.n_flip.max())} flipped_by_halfsize rest32={int(H687[H687.rest_n==32].early_flip.sum())}/{int((H687.rest_n==32).sum())} rest33={int(H687[H687.rest_n==33].early_flip.sum())}/{int((H687.rest_n==33).sum())}")
print(f"PART687 flipped_by_halfindex half0={int(H687[H687.half==0].early_flip.sum())}/100 half1={int(H687[H687.half==1].early_flip.sum())}/100")
# algebraic bound check: complementary half rest means weighted avg vs tail mean
wavg=[]
for r,sub in H687.groupby("partition"):
    wavg.append(float((sub.rest_mean*sub.rest_n).sum()/sub.rest_n.sum()))
wavg=np.array(wavg)
print(f"PART687 complementary_rest_mean_weighted_avg min={wavg.min()*100:+.4f}% max={wavg.max()*100:+.4f}% tail_mean={H687.tail_mean.iloc[0]*100:+.4f}% both_halves_rest_mean_above_tail_partitions={int(sum(1 for r,sub in H687.groupby('partition') if (sub.rest_mean>sub.tail_mean).all()))}")
# flipped vs non-flipped distributions
def q687(s,scale=1,unit=""):
    return f"n={len(s)} med={s.median()*scale:+.4f}{unit} p10={s.quantile(.1)*scale:+.4f}{unit} p90={s.quantile(.9)*scale:+.4f}{unit} min={s.min()*scale:+.4f}{unit} max={s.max()*scale:+.4f}{unit} mean={s.mean()*scale:+.4f}{unit}"
for lab,mask in [("flipped_Ge_le0",H687.early_flip),("nonflipped_Ge_gt0",~H687.early_flip)]:
    sub=H687[mask]
    print(f"HALF687 {lab} Glass_early {q687(sub.ret20_Ge)}")
    print(f"HALF687 {lab} rest_mean_ret20 {q687(sub.rest_mean,100,'%')} rest_sd_ret20 {q687(sub.rest_sd,100,'%')}")
    print(f"HALF687 {lab} Glass_recent {q687(sub.ret20_Gr)} D_recent_minus_early {q687(sub.ret20_Gr-sub.ret20_Ge)}")
    print(f"HALF687 {lab} p_D {q687(sub.ret20_pD)} share_pD_lt005={(sub.ret20_pD<0.05).mean():.4f} share_pD_lt010={(sub.ret20_pD<0.10).mean():.4f} share_pD_lt020={(sub.ret20_pD<0.20).mean():.4f}")
    print(f"HALF687 {lab} p_negprod {q687(sub.ret20_pprod)} p_flip_and_both_abs {q687(sub.ret20_pboth)}")
print(f"ALL687 p_D {q687(H687.ret20_pD)} share_pD_lt005={(H687.ret20_pD<0.05).mean():.4f} share_pD_lt010={(H687.ret20_pD<0.10).mean():.4f} share_pD_lt020={(H687.ret20_pD<0.20).mean():.4f} share_pD_ge050={(H687.ret20_pD>=0.50).mean():.4f}")
# fixed-bin histogram p_D overall and flipped
bins=[(0,0.05),(0.05,0.10),(0.10,0.20),(0.20,0.30),(0.30,0.50),(0.50,1.0001)]
for lab,sub in [("all200",H687),("flipped",H687[H687.early_flip]),("nonflipped",H687[~H687.early_flip])]:
    counts=[int(((sub.ret20_pD>=a)&(sub.ret20_pD<b)).sum()) for a,b in bins]
    print(f"HIST687 p_D {lab} bins[0,.05,.10,.20,.30,.50,1] counts={counts} shares={[round(c/len(sub),4) if len(sub) else None for c in counts]}")
# per-partition pair p_D concentration
print(f"PAIR687 pD_min_per_partition {q687(C687.pD_min)} partitions_both_halves_pD_lt005={int((C687.pD_max<0.05).sum())} exactly_one_half_pD_lt005={int(((C687.pD_min<0.05)&(C687.pD_max>=0.05)).sum())} neither={int((C687.pD_min>=0.05).sum())}")
print(f"PAIR687 partitions_both_halves_pD_lt010={int((C687.pD_max<0.10).sum())} exactly_one_half_pD_lt010={int(((C687.pD_min<0.10)&(C687.pD_max>=0.10)).sum())} neither_lt010={int((C687.pD_min>=0.10).sum())} partitions_pD_mean_lt010={int((C687.pD_mean<0.10).sum())}")
low=H687.nsmallest(10,"ret20_pD")
print("LOWP687 10_smallest_pD_halves " + "; ".join(f"part{int(r.partition)}_half{int(r.half)}_pD={r.ret20_pD:.4f}_Ge={r.ret20_Ge:+.4f}_Gr={r.ret20_Gr:+.4f}_flip={bool(r.early_flip)}" for r in low.itertuples()))
print(f"LOWP687 distinct_partitions_in_10_smallest_pD={low.partition.nunique()} flipped_among_10_smallest={int(low.early_flip.sum())}")
# LOPO jackknife over 100 partitions
def summ687(sub):
    return dict(sign_same=float((sub.ret20_Ge>0).mean()),flip_share=float(sub.ret20_flip_obs.mean()),med_pD=float(sub.ret20_pD.median()),share_pD_lt005=float((sub.ret20_pD<0.05).mean()),med_Ge=float(sub.ret20_Ge.median()))
full687=summ687(H687)
lopo=[]
for r in range(100):
    s=summ687(H687[H687.partition!=r]); s["partition"]=r; lopo.append(s)
L687=pd.DataFrame(lopo)
for key in ["sign_same","flip_share","med_pD","share_pD_lt005","med_Ge"]:
    print(f"LOPO687 {key} full={full687[key]:.4f} lopo_min={L687[key].min():.4f} lopo_max={L687[key].max():.4f} max_abs_change={float((L687[key]-full687[key]).abs().max()):.4f}")
# correlation descriptive (Spearman via ranks) Ge vs pD, |D| vs pD
def spear687(a,b):
    return float(pd.Series(a).rank().corr(pd.Series(b).rank()))
print(f"CORR687 spearman_Ge_vs_pD={spear687(H687.ret20_Ge,H687.ret20_pD):+.4f} spearman_absD_vs_pD={spear687((H687.ret20_Gr-H687.ret20_Ge).abs(),H687.ret20_pD):+.4f} spearman_rest_mean_vs_Ge={spear687(H687.rest_mean,H687.ret20_Ge):+.4f}")
print("TRIALS687 fixed decomposition of 682 split-half only: 100 partitions/200 halves/B_sub=10000 inherited, fixed p bins and 0.05/0.10/0.20 descriptive cutoffs, LOPO 100 deletions; 0 new parameter cells, 0 ranking/filter rules, no partition selected by result")
print("NOTE687 halves within a partition are complementary and partitions overlap; flipped/nonflipped and p distributions are descriptive, not independent tests; tail5 fixed, rest halved only. Descriptive only, paper only.")

# ---- 692 Glass magnitude vs split-half same-sign share, all 3 fields x 2 segments (appended; 687 caliber verbatim above) ----
import math
print("MANIFEST692 all 6 field-segment cells (3 fields x early/recent) from 682 day split-half H (100 partitions x 2 halves, tail5 kept, rest halved, seeds/B inherited): per-cell |Glass677| vs same-sign share over 200 halves, half-Glass spread, |Glass|/half-SD margin, normal-approx predicted same-sign Phi(|half mean|/half SD) descriptive, fixed |Glass| bins [0,.2,.4,.6,inf), Pearson/Spearman across 6 cells, concordant pairs, leave-one-cell-out correlation range, per-field min|Glass| vs flip_obs share (3 fields); bins fixed descriptive, not scanned; 0 new parameter cells, no ranking, paper only")
cells692=[]
for lab,col,fmt,scale,unit in fields:
    for seg,idx in [("early2021-23",0),("recent2024-26",1)]:
        g677=float(obs677[lab][idx])
        half=H[f"{lab}_Ge" if idx==0 else f"{lab}_Gr"].astype(float)
        same=float((np.sign(half)==np.sign(g677)).mean())
        flip_half=float((np.sign(half)!=np.sign(g677)).mean())
        zero=int((half==0).sum())
        hsd=float(half.std(ddof=1)); hmean=float(half.mean()); hmed=float(half.median())
        margin=abs(g677)/hsd if hsd>0 else float("nan")
        margin_med=abs(hmed)/hsd if hsd>0 else float("nan")
        phi=lambda z:0.5*(1+math.erf(z/math.sqrt(2)))
        pred=phi(abs(hmean)/hsd) if hsd>0 else float("nan")
        cells692.append(dict(field=lab,seg=seg,glass=g677,absglass=abs(g677),same=same,flip_half=flip_half,
                             half_mean=hmean,half_med=hmed,half_sd=hsd,half_p10=float(half.quantile(.1)),
                             half_p90=float(half.quantile(.9)),half_min=float(half.min()),half_max=float(half.max()),
                             margin=margin,margin_med=margin_med,pred_same=pred,zero=zero,
                             closest_to_zero=float(half.iloc[np.argmin(np.abs(half.values))])))
        c=cells692[-1]
        print(f"CELL692 {lab} {seg} Glass677={g677:+.4f} absGlass={abs(g677):.4f} same_sign_share={same:.4f} flip_half_share={flip_half:.4f} zero_halves={zero} "
              f"halfGlass mean={hmean:+.4f} med={hmed:+.4f} sd={hsd:.4f} p10={c['half_p10']:+.4f} p90={c['half_p90']:+.4f} min={c['half_min']:+.4f} max={c['half_max']:+.4f} closest_to_zero={c['closest_to_zero']:+.4f} "
              f"margin_absGlass_over_halfSD={margin:.4f} margin_absMed_over_halfSD={margin_med:.4f} pred_same_normal={pred:.4f} obs_minus_pred={same-pred:+.4f}")
# anchors vs 682/687 printed sign_same
REF692={("n_sig","early2021-23"):( -0.4193,1.0000),("n_sig","recent2024-26"):(0.3727,1.0000),
        ("ret20","early2021-23"):(0.1419,0.8700),("ret20","recent2024-26"):(-0.7382,1.0000),
        ("amt_pct20","early2021-23"):(-0.5183,1.0000),("amt_pct20","recent2024-26"):(0.2272,0.9850)}
for c in cells692:
    rg,rs=REF692[(c["field"],c["seg"])]
    assert abs(c["glass"]-rg)<0.00005 and abs(c["same"]-rs)<0.00005,(c,rg,rs)
print("REPRODUCE682_CELLS OK 6 cells Glass/same_sign match 682")
C692=pd.DataFrame(cells692).sort_values("absglass").reset_index(drop=True)
print("ORDER692 by_absGlass_ascending "+" ; ".join(f"{r.field}/{r.seg} abs={r.absglass:.4f} same={r.same:.4f} margin={r.margin:.4f}" for r in C692.itertuples()))
print(f"GAP692 smallest_absGlass={C692.absglass.iloc[0]:.4f} ({C692.field.iloc[0]}/{C692.seg.iloc[0]}) second={C692.absglass.iloc[1]:.4f} ratio_smallest_over_second={C692.absglass.iloc[0]/C692.absglass.iloc[1]:.4f} "
      f"same_smallest={C692.same.iloc[0]:.4f} same_second={C692.same.iloc[1]:.4f} same_gap={C692.same.iloc[1]-C692.same.iloc[0]:.4f} ceiling_cells_same_eq_1={int((C692.same==1).sum())}/6")
def corr692(a,b):
    a=pd.Series(np.asarray(a,float)); b=pd.Series(np.asarray(b,float))
    return float(a.corr(b)), float(a.rank().corr(b.rank()))
for xlab,xcol in [("absGlass","absglass"),("margin_absGlass_over_halfSD","margin"),("pred_same_normal","pred_same")]:
    pe,sp=corr692(C692[xcol],C692["same"])
    print(f"CORR692 {xlab}_vs_same_sign n_cells=6 pearson={pe:+.4f} spearman={sp:+.4f}")
    # leave-one-cell-out
    loo=[]
    for i in range(len(C692)):
        sub=C692.drop(index=i); loo.append(corr692(sub[xcol],sub["same"]))
    print(f"CORR692_LOCO {xlab} pearson_range=[{min(x[0] for x in loo):+.4f},{max(x[0] for x in loo):+.4f}] spearman_range=[{min(x[1] for x in loo):+.4f},{max(x[1] for x in loo):+.4f}] "
          f"drop_ret20_early_pearson={loo[int(C692[(C692.field=='ret20')&(C692.seg=='early2021-23')].index[0])][0]:+.4f} drop_ret20_early_spearman={loo[int(C692[(C692.field=='ret20')&(C692.seg=='early2021-23')].index[0])][1]:+.4f}")
# concordant pairs on absGlass vs same
pairs692=[]
for i in range(len(C692)):
    for j in range(i+1,len(C692)):
        da=C692.absglass.iloc[j]-C692.absglass.iloc[i]; ds=C692.same.iloc[j]-C692.same.iloc[i]
        pairs692.append((da,ds))
print(f"PAIRS692 total={len(pairs692)} larger_absGlass_same_ge={sum(1 for da,ds in pairs692 if ds>=0)} larger_absGlass_same_gt={sum(1 for da,ds in pairs692 if ds>0)} "
      f"larger_absGlass_same_eq={sum(1 for da,ds in pairs692 if ds==0)} larger_absGlass_same_lt_discordant={sum(1 for da,ds in pairs692 if ds<0)}")
# fixed bins
for lo,hi in [(0,0.2),(0.2,0.4),(0.4,0.6),(0.6,float("inf"))]:
    sub=C692[(C692.absglass>=lo)&(C692.absglass<hi)]
    if len(sub):
        print(f"BIN692 absGlass[{lo:.1f},{'inf' if hi==float('inf') else f'{hi:.1f}'}) cells={len(sub)} mean_same={sub.same.mean():.4f} min_same={sub.same.min():.4f} max_same={sub.same.max():.4f} "
              f"members="+",".join(f"{r.field}/{r.seg}:{r.absglass:.4f}->{r.same:.4f}" for r in sub.itertuples()))
    else:
        print(f"BIN692 absGlass[{lo:.1f},{hi}) cells=0 mean_same=NA")
# per-field min absGlass vs flip_obs share (682)
for lab,col,fmt,scale,unit in fields:
    sub=C692[C692.field==lab]; mn=sub.loc[sub.absglass.idxmin()]
    flip_obs=float(H[f"{lab}_flip_obs"].mean())
    print(f"FIELD692 {lab} min_absGlass={mn.absglass:.4f} at {mn.seg} same_there={mn.same:.4f} other_same={sub[sub.seg!=mn.seg].same.iloc[0]:.4f} flip_obs_share={flip_obs:.4f}")
pe3,sp3=corr692([C692[C692.field==lab].absglass.min() for lab,_,_,_,_ in fields],
                 [float(H[f"{lab}_flip_obs"].mean()) for lab,_,_,_,_ in fields])
print(f"CORR692 perfield_min_absGlass_vs_flip_obs n_fields=3 pearson={pe3:+.4f} spearman={sp3:+.4f} (3 points, descriptive only)")
# half-SD range: is noise scale comparable across cells?
print(f"HALFSD692 min={C692.half_sd.min():.4f} max={C692.half_sd.max():.4f} ratio_max_min={C692.half_sd.max()/C692.half_sd.min():.4f} "
      f"ret20_early_halfSD={float(C692[(C692.field=='ret20')&(C692.seg=='early2021-23')].half_sd.iloc[0]):.4f} amt_recent_halfSD={float(C692[(C692.field=='amt_pct20')&(C692.seg=='recent2024-26')].half_sd.iloc[0]):.4f}")
print(f"PRED692 mean_abs_obs_minus_pred_same={float((C692.same-C692.pred_same).abs().mean()):.4f} max_abs={float((C692.same-C692.pred_same).abs().max()):.4f}")
print("TRIALS692 fixed descriptive cross-cell comparison only: 6 cells inherited from 682, fixed absGlass bins [0,.2,.4,.6,inf), Pearson/Spearman/LOCO on 6 cells, normal-approx prediction from half mean/SD; 0 new parameter cells, 0 ranking/filter rules, no cell/bin selected by result")
print("NOTE692 6 cells are not independent (same 100 partitions, 3 correlated fields, 2 segments, tail5 fixed, rest halved only); 4/6 cells at same_sign ceiling 1.0000 so correlation is ceiling-compressed and descriptive, not a fitted law or significance claim. Descriptive only, paper only.")

# ---- 697 W4 Glass margin vs same-sign calibration: Phi(margin) vs observed (appended; 692 caliber verbatim above) ----
from statistics import NormalDist as _ND697
_nd697=_ND697()
print("MANIFEST697 calibrate 692 6 cells only: margin=|Glass677|/halfSD (692 def), margin_mean=|half mean|/halfSD, margin_med=|half med|/halfSD; "
      "normal-approx predicted same-sign Phi(margin) primary, Phi(margin_mean)=692 pred_same and Phi(margin_med) as caliber variants; "
      "per-cell obs-minus-pred error, expected vs observed flip halves out of 200, nominal binomial SE/z (descriptive, halves dependent), "
      "implied margin Phi^-1(same) for non-ceiling cells and resolution bound for ceiling cells, margin-order pairs, Pearson/Spearman+LOCO, "
      "OLS same~Phi(margin) descriptive, fixed Phi reference grid; 0 new parameter cells, no ranking/filter, paper only")
# reproduce 692 core numbers before any 697 claim
_order692=[f"{r.field}/{r.seg}:{r.same:.4f}" for r in C692.itertuples()]
_exp692=["ret20/early2021-23:0.8700","amt_pct20/recent2024-26:0.9850","n_sig/recent2024-26:1.0000",
         "n_sig/early2021-23:1.0000","amt_pct20/early2021-23:1.0000","ret20/recent2024-26:1.0000"]
_pe692,_sp692=corr692(C692["absglass"],C692["same"])
assert _order692==_exp692,_order692
assert abs(_sp692-0.8452)<0.00005,_sp692
print(f"REPRODUCE692_CORE OK absGlass-ascending same_sign 0.8700/0.9850/1.0000x4 spearman={_sp692:+.4f} pearson={_pe692:+.4f}")
C697=C692.copy()
C697["margin_mean"]=C697.half_mean.abs()/C697.half_sd
C697["phi_margin"]=[_nd697.cdf(float(m)) for m in C697.margin]
C697["phi_margin_mean"]=[_nd697.cdf(float(m)) for m in C697.margin_mean]
C697["phi_margin_med"]=[_nd697.cdf(float(m)) for m in C697.margin_med]
assert float((C697.phi_margin_mean-C697.pred_same).abs().max())<1e-9
C697["err_margin"]=C697.same-C697.phi_margin
C697["err_mean"]=C697.same-C697.phi_margin_mean
C697["err_med"]=C697.same-C697.phi_margin_med
C697["flips_obs"]=((1-C697.same)*200).round().astype(int)
C697["flips_exp_margin"]=200*(1-C697.phi_margin)
C697["binom_se_nominal"]=np.sqrt(C697.phi_margin*(1-C697.phi_margin)/200)
C697["z_nominal"]=C697.err_margin/C697.binom_se_nominal.replace(0,np.nan)
C697["skew_proxy_mean_minus_med_over_sd"]=(C697.half_mean-C697.half_med)/C697.half_sd
C697=C697.sort_values("margin").reset_index(drop=True)
print("ORDER697 by_margin_ascending "+" ; ".join(f"{r.field}/{r.seg} margin={r.margin:.4f} same={r.same:.4f} Phi(margin)={r.phi_margin:.4f}" for r in C697.itertuples()))
for r in C697.itertuples():
    if r.same<1:
        _impl=f"implied_margin_PhiInv_same={_nd697.inv_cdf(float(r.same)):.4f} margin_minus_implied={r.margin-_nd697.inv_cdf(float(r.same)):+.4f}"
    else:
        _impl=f"implied_margin=censored_ceiling resolution_next_observable=0.9950 PhiInv={_nd697.inv_cdf(0.995):.4f}"
    _z="NA" if not np.isfinite(r.z_nominal) else f"{r.z_nominal:+.4f}"
    print(f"CAL697 {r.field} {r.seg} absGlass={r.absglass:.4f} halfSD={r.half_sd:.4f} margin={r.margin:.4f} margin_mean={r.margin_mean:.4f} margin_med={r.margin_med:.4f} "
          f"same_obs={r.same:.4f} Phi_margin={r.phi_margin:.4f} err_obs_minus_Phi_margin={r.err_margin:+.4f} abs_err={abs(r.err_margin):.4f} err_in_halves={r.err_margin*200:+.4f} "
          f"Phi_margin_mean={r.phi_margin_mean:.4f} err_mean={r.err_mean:+.4f} Phi_margin_med={r.phi_margin_med:.4f} err_med={r.err_med:+.4f} "
          f"flips_obs={int(r.flips_obs)}/200 flips_exp_Phi_margin={r.flips_exp_margin:.4f} flips_obs_minus_exp={r.flips_obs-r.flips_exp_margin:+.4f} "
          f"binom_se_nominal={r.binom_se_nominal:.4f} z_nominal={_z} skew_proxy={r.skew_proxy_mean_minus_med_over_sd:+.4f} {_impl}")
def _errsum697(lab,sub):
    for ecol,plab in [("err_margin","Phi(margin)"),("err_mean","Phi(margin_mean)"),("err_med","Phi(margin_med)")] :
        e=sub[ecol]
        print(f"ERR697 {lab} {plab} n_cells={len(sub)} mean_signed={e.mean():+.4f} MAE={e.abs().mean():.4f} RMSE={float(np.sqrt((e**2).mean())):.4f} "
              f"max_abs={e.abs().max():.4f} max_abs_cell={sub.loc[e.abs().idxmax(),'field']}/{sub.loc[e.abs().idxmax(),'seg']} "
              f"MAE_in_halves={e.abs().mean()*200:.4f} max_abs_in_halves={e.abs().max()*200:.4f}")
_errsum697("all6",C697)
_errsum697("non_ceiling_same_lt_1",C697[C697.same<1])
_errsum697("ceiling_same_eq_1",C697[C697.same==1])
print(f"RESOL697 same_sign_granularity_one_half={1/200:.4f} non_ceiling_cells={int((C697.same<1).sum())}/6 ceiling_cells={int((C697.same==1).sum())}/6 "
      f"margin_range={C697.margin.min():.4f}..{C697.margin.max():.4f} ceiling_margin_range={C697[C697.same==1].margin.min():.4f}..{C697[C697.same==1].margin.max():.4f} "
      f"ceiling_Phi_margin_range={C697[C697.same==1].phi_margin.min():.4f}..{C697[C697.same==1].phi_margin.max():.4f}")
# margin-order pairs (one known discordance from 692: amt recent vs n_sig recent)
_pairs697=[]
for i in range(len(C697)):
    for j in range(i+1,len(C697)):
        _pairs697.append((C697.margin.iloc[j]-C697.margin.iloc[i],C697.same.iloc[j]-C697.same.iloc[i],
                          f"{C697.field.iloc[i]}/{C697.seg.iloc[i]}",f"{C697.field.iloc[j]}/{C697.seg.iloc[j]}"))
_disc697=[p for p in _pairs697 if p[1]<0]
print(f"PAIRS697 margin_vs_same total={len(_pairs697)} larger_margin_same_ge={sum(1 for p in _pairs697 if p[1]>=0)} gt={sum(1 for p in _pairs697 if p[1]>0)} "
      f"eq={sum(1 for p in _pairs697 if p[1]==0)} discordant_lt={len(_disc697)} discordant_pairs={';'.join(f'{p[2]}->{p[3]} dmargin={p[0]:+.4f} dsame={p[1]:+.4f}' for p in _disc697) if _disc697 else 'none'}")
for _xlab,_xcol in [("margin","margin"),("Phi_margin","phi_margin"),("absGlass","absglass")]:
    _pe,_sp=corr692(C697[_xcol],C697["same"])
    _loo=[corr692(C697.drop(index=i)[_xcol],C697.drop(index=i)["same"]) for i in range(len(C697))]
    print(f"CORR697 {_xlab}_vs_same n_cells=6 pearson={_pe:+.4f} spearman={_sp:+.4f} "
          f"LOCO_pearson_range=[{min(x[0] for x in _loo):+.4f},{max(x[0] for x in _loo):+.4f}] LOCO_spearman_range=[{min(x[1] for x in _loo):+.4f},{max(x[1] for x in _loo):+.4f}]")
# descriptive OLS same ~ Phi(margin): calibration line would be intercept 0 slope 1 if exact
_x=C697.phi_margin.to_numpy(float); _y=C697.same.to_numpy(float)
_slope,_intercept=np.polyfit(_x,_y,1)
print(f"OLS697 same_on_Phi_margin n_cells=6 intercept={_intercept:+.4f} slope={_slope:+.4f} (exact calibration=0/+1; descriptive, ceiling-compressed, in-sample)")
print("GRID697 Phi_reference "+" ".join(f"margin={m:.1f}:Phi={_nd697.cdf(m):.4f}" for m in [0.0,0.5,1.0,1.5,2.0,2.5,3.0,4.0,6.0]))
print("TRIALS697 fixed descriptive calibration only: 6 cells inherited from 692/682, 3 margin calibers (Glass677/half-mean/half-med over halfSD), "
      "Phi normal approx, nominal binomial SE, implied-margin inversion, pairs/corr/LOCO/OLS on 6 cells, fixed Phi grid; 0 new parameter cells, 0 ranking/filter rules, no cell/caliber selected by result")
print("NOTE697 Phi(margin) is in-sample: margin uses the same 200 halves' SD (and full-sample Glass677), so small errors check distributional shape/consistency, "
      "not out-of-sample prediction; halves within/across partitions are dependent so nominal binomial SE/z understates uncertainty; 4/6 ceiling cells saturate Phi and cannot "
      "distinguish large margins; only 2 non-ceiling cells anchor the curve. Descriptive only, paper only, no ranking.")

# ---- 702 W4 margin mid-segment anchor gap: half-sample margin density in 1.5-2.0 + Phi prediction uncertainty band (appended; 697 caliber verbatim above) ----
print("MANIFEST702 anchor-gap description only: 6 cells/200 halves per cell inherited from 697/692/682 (no redraw); cell margin=|Glass677|/halfSD (692 def); "
      "half standardized signed distance s=sign(Glass677)*halfGlass/halfSD (s>0 iff same-sign, units of halfSD; under 697 normal approx s~N(margin,1)); "
      "fixed s bins (-inf,0),[0,0.5),[0.5,1),[1,1.5),[1.5,2),[2,2.5),[2.5,inf) (697 Phi grid edges, declared before run); "
      "Phi uncertainty at fixed margins 1.5/1.75/2.0 (1.75=gap midpoint): nominal binomial SE over 200 halves, 697 calibration MAE/max-abs envelope, "
      "margin-caliber offset range (margin_mean/margin_med minus margin over 6 cells) mapped through Phi, linear-interpolation contrast between nearest anchors; "
      "0 new parameter cells, 0 ranking/filter rules, no bin/margin selected by result, paper only")
# reproduce 697 core numbers before any 702 claim
_r697=C697.iloc[0]
_mae697=float(C697.err_margin.abs().mean()); _max697=float(C697.err_margin.abs().max())
_ceil697=int((C697.same==1).sum())
assert (_r697.field,_r697.seg)==("ret20","early2021-23"),(_r697.field,_r697.seg)
assert abs(_r697.margin-1.1188)<0.00005 and abs(_r697.phi_margin-0.8684)<0.00005 and abs(_r697.same-0.8700)<0.00005
assert abs(_mae697-0.0033)<0.00005 and _ceil697==4,(_mae697,_ceil697)
print(f"REPRODUCE697_CORE OK margin_min_cell=ret20/early2021-23 margin={_r697.margin:.4f} Phi={_r697.phi_margin:.4f} same_obs={_r697.same:.4f} "
      f"MAE_Phi_margin_all6={_mae697:.4f} max_abs_err={_max697:.4f} ceiling_cells={_ceil697}/6")
# anchor gap geometry (cell margins only)
_margins702=sorted(float(m) for m in C697.margin)
print("ANCHORS702 cell_margins_sorted="+" ".join(f"{m:.4f}" for m in _margins702)+
      f" cells_in_1.5_2.0={sum(1 for m in _margins702 if 1.5<=m<=2.0)}/6 cells_below_1.5={sum(1 for m in _margins702 if m<1.5)}/6 cells_above_2.0={sum(1 for m in _margins702 if m>2.0)}/6")
for _i in range(len(_margins702)-1):
    _a,_b=_margins702[_i],_margins702[_i+1]
    print(f"GAP702 consecutive_margins {_a:.4f}->{_b:.4f} width={_b-_a:.4f} Phi_span={_nd697.cdf(_a):.4f}->{_nd697.cdf(_b):.4f} dPhi={_nd697.cdf(_b)-_nd697.cdf(_a):.4f}")
print(f"GAP702 mid_segment_1.5_2.0 Phi_1.5={_nd697.cdf(1.5):.4f} Phi_1.75={_nd697.cdf(1.75):.4f} Phi_2.0={_nd697.cdf(2.0):.4f} "
      f"Phi_width_1.5_to_2.0={_nd697.cdf(2.0)-_nd697.cdf(1.5):.4f} flip_prob_1.5={1-_nd697.cdf(1.5):.4f} flip_prob_2.0={1-_nd697.cdf(2.0):.4f} "
      f"flip_ratio_1.5_over_2.0={(1-_nd697.cdf(1.5))/(1-_nd697.cdf(2.0)):.4f}")
# half-sample standardized signed distance distribution per cell + pooled
_bins702=[(float("-inf"),0.0),(0.0,0.5),(0.5,1.0),(1.0,1.5),(1.5,2.0),(2.0,2.5),(2.5,float("inf"))]
_binlab702=["(-inf,0)","[0,0.5)","[0.5,1)","[1,1.5)","[1.5,2)","[2,2.5)","[2.5,inf)"]
_pool702=[]; _pool_exp702=np.zeros(len(_bins702))
for _r in C697.itertuples():
    _half=H[f"{_r.field}_Ge" if _r.seg=="early2021-23" else f"{_r.field}_Gr"].astype(float).to_numpy()
    _s=np.sign(_r.glass)*_half/_r.half_sd
    _pool702.append(_s)
    _counts=[int(((_s>=a)&(_s<b)).sum()) for a,b in _bins702]
    _exp=[200*(_nd697.cdf(b-_r.margin)-_nd697.cdf(a-_r.margin)) if np.isfinite(a) and np.isfinite(b)
          else 200*(_nd697.cdf(b-_r.margin) if not np.isfinite(a) else 1-_nd697.cdf(a-_r.margin)) for a,b in _bins702]
    _pool_exp702+=np.array(_exp)
    _mid=int(((_s>=1.5)&(_s<2.0)).sum()); _mid_exp=200*(_nd697.cdf(2.0-_r.margin)-_nd697.cdf(1.5-_r.margin))
    _umid=int(((np.abs(_s)>=1.5)&(np.abs(_s)<2.0)).sum())
    print(f"HALFDENS702 {_r.field} {_r.seg} margin={_r.margin:.4f} same_obs={_r.same:.4f} s_mean={_s.mean():+.4f} s_sd={_s.std(ddof=1):.4f} "
          f"s_med={np.median(_s):+.4f} counts="+" ".join(f"{l}:{c}" for l,c in zip(_binlab702,_counts))+
          f" mid_1.5_2.0_count={_mid}/200 mid_share={_mid/200:.4f} mid_density_per_unit={_mid/200/0.5:.4f} "
          f"mid_expected_normal_N_margin_1={_mid_exp:.4f} mid_obs_minus_exp={_mid-_mid_exp:+.4f} unsigned_abs_s_mid_count={_umid}/200")
_pool702=np.concatenate(_pool702)
_pcounts=[int(((_pool702>=a)&(_pool702<b)).sum()) for a,b in _bins702]
print(f"HALFDENS702 pooled_6cells_x200halves n={len(_pool702)} (dependent: same 100 partitions, 3 correlated fields x 2 segments; descriptive pool, not 1200 independent draws) "
      f"counts="+" ".join(f"{l}:{c}" for l,c in zip(_binlab702,_pcounts))+
      " shares="+" ".join(f"{l}:{c/len(_pool702):.4f}" for l,c in zip(_binlab702,_pcounts))+
      " expected_normal_sum="+" ".join(f"{l}:{e:.4f}" for l,e in zip(_binlab702,_pool_exp702)))
_pmid=int(((_pool702>=1.5)&(_pool702<2.0)).sum())
print(f"HALFDENS702 pooled_mid_1.5_2.0 count={_pmid}/{len(_pool702)} share={_pmid/len(_pool702):.4f} density_per_unit={_pmid/len(_pool702)/0.5:.4f} "
      f"expected_normal={_pool_exp702[4]:.4f} obs_minus_exp={_pmid-_pool_exp702[4]:+.4f} "
      f"adjacent_density_[1,1.5)={_pcounts[3]/len(_pool702)/0.5:.4f} [2,2.5)={_pcounts[5]/len(_pool702)/0.5:.4f}")
# Phi prediction uncertainty band at fixed mid-segment margins
_dmean702=(C697.margin_mean-C697.margin); _dmed702=(C697.margin_med-C697.margin)
print(f"CALIBER702 margin_mean_minus_margin range=[{_dmean702.min():+.4f},{_dmean702.max():+.4f}] margin_med_minus_margin range=[{_dmed702.min():+.4f},{_dmed702.max():+.4f}] "
      f"all_caliber_offsets range=[{min(_dmean702.min(),_dmed702.min()):+.4f},{max(_dmean702.max(),_dmed702.max()):+.4f}]")
# linear interpolation contrasts: nearest anchors (incl. ceiling) and non-ceiling anchors only
_lo=C697.iloc[0]; _hi=C697.iloc[1]; _nc=C697[C697.same<1].sort_values("margin")
_nc_lo,_nc_hi=_nc.iloc[0],_nc.iloc[1]
for _m in [1.5,1.75,2.0]:
    _p=_nd697.cdf(_m); _se=float(np.sqrt(_p*(1-_p)/200))
    _lin=float(_lo.same+(_hi.same-_lo.same)*(_m-_lo.margin)/(_hi.margin-_lo.margin))
    _lin_nc=float(_nc_lo.same+(_nc_hi.same-_nc_lo.same)*(_m-_nc_lo.margin)/(_nc_hi.margin-_nc_lo.margin))
    _off_lo=float(min(_dmean702.min(),_dmed702.min())); _off_hi=float(max(_dmean702.max(),_dmed702.max()))
    print(f"PHIBAND702 margin={_m:.2f} Phi={_p:.4f} flip_prob={1-_p:.4f} expected_flips_per200={200*(1-_p):.4f} "
          f"nominal_binom_SE200={_se:.4f} nominal_pm1SE=[{_p-_se:.4f},{_p+_se:.4f}] nominal_pm1.96SE=[{_p-1.96*_se:.4f},{_p+1.96*_se:.4f}] width_1.96SE={2*1.96*_se:.4f} "
          f"implied_margin_from_nominal_band=[{_nd697.inv_cdf(max(_p-1.96*_se,1e-9)):.4f},{_nd697.inv_cdf(min(_p+1.96*_se,1-1e-9)):.4f}] "
          f"calib_MAE_envelope=[{_p-_mae697:.4f},{_p+_mae697:.4f}] calib_maxabs_envelope=[{_p-_max697:.4f},{_p+_max697:.4f}] "
          f"caliber_offset_Phi_range=[{_nd697.cdf(_m+_off_lo):.4f},{_nd697.cdf(_m+_off_hi):.4f}] "
          f"linear_interp_nearest_anchors={_lin:.4f} Phi_minus_linear={_p-_lin:+.4f} linear_interp_non_ceiling_anchors={_lin_nc:.4f} Phi_minus_linear_nc={_p-_lin_nc:+.4f}")
print(f"ANCHOR702 nearest_below margin={_lo.margin:.4f} same={_lo.same:.4f} ({_lo.field}/{_lo.seg}); nearest_above margin={_hi.margin:.4f} same={_hi.same:.4f} ({_hi.field}/{_hi.seg}, ceiling-censored); "
      f"non_ceiling_above margin={_nc_hi.margin:.4f} same={_nc_hi.same:.4f} ({_nc_hi.field}/{_nc_hi.seg}); gap_width_nearest={_hi.margin-_lo.margin:.4f} gap_width_non_ceiling={_nc_hi.margin-_nc_lo.margin:.4f}")
print("TRIALS702 fixed descriptive gap analysis only: 6 cells/1200 half-values inherited, fixed s bins from 697 grid, fixed margins 1.5/1.75/2.0, "
      "nominal binomial + 697 calibration envelope + caliber-offset range + linear-interpolation contrast; 0 new parameter cells, 0 ranking/filter rules, nothing selected by result")
print("NOTE702 half s values inside 1.5-2.0 are within-cell spread around existing anchors, NOT new calibration anchors: same-sign is the s>0 aggregate of a cell whose margin sits outside the gap, "
      "so mid-band half density cannot verify Phi(margin) for a hypothetical cell with margin in 1.5-2.0. Nominal binomial band assumes 200 independent halves and understates uncertainty "
      "(complementary/overlapping partitions); calibration envelope is the 697 in-sample error range, not a confidence interval. Descriptive only, paper only, no ranking.")

# ---- 707 W4 ceiling-censoring margin floor: what 200/200 same-sign can and cannot say (appended; 702 caliber verbatim above) ----
import math as _math707
print("MANIFEST707 ceiling-censoring description only: 6 cells/200 halves per cell inherited from 702/697/692/682 (no redraw); "
      "ceiling cells = same_sign 200/200 (4/6); nominal independent-half binomial lower bounds for true same-sign prob p given 200/200 "
      "at fixed one-sided alpha 0.10/0.05/0.025/0.01 (Clopper-Pearson p_L=alpha^(1/200), margin floor=Phi^-1(p_L)); "
      "P(0 flips in 200 | margin)=Phi(margin)^200 on fixed margin grid [1.1188 anchor,1.5,1.75,2.0,2.2338 anchor,2.3339 anchor,2.5758 resolution,3.0,3.7497 anchor,6.0638 anchor,6.1435 anchor]; "
      "Phi saturation thresholds Phi>=0.99/0.995/0.999/0.9999; per-ceiling-cell dPhi/dmargin=phi(margin), nominal Bernoulli Fisher info for margin "
      "I200=200*phi^2/(Phi*(1-Phi)) and implied SE_margin=1/sqrt(I200); MAE decomposition ceiling vs non-ceiling and 702 midpoint nominal width vs MAE envelope; "
      "uncensored within-cell s=sign(Glass677)*halfGlass/halfSD min/p05/p25 for ceiling cells (sign count censored, s distribution not); "
      "0 new parameter cells, 0 ranking/filter rules, alpha/grid/thresholds fixed descriptive, paper only")
# reproduce 702 core before any 707 claim
_p175=_nd697.cdf(1.75); _se175=float(np.sqrt(_p175*(1-_p175)/200)); _w175=2*1.96*_se175
assert abs(_w175-0.0544)<0.00005,_w175
assert abs(2*_mae697-0.0065)<0.0001,(2*_mae697)
_ceil707=C697[C697.same==1].sort_values("margin").reset_index(drop=True)
_nonc707=C697[C697.same<1].sort_values("margin").reset_index(drop=True)
assert len(_ceil707)==4 and len(_nonc707)==2
print(f"REPRODUCE702_CORE OK midpoint_margin=1.75 Phi={_p175:.4f} nominal_width_1.96SE={_w175:.4f} MAE697={_mae697:.4f} MAE_envelope_width_2MAE={2*_mae697:.4f} "
      f"width_ratio_nominal_over_MAEenv={_w175/(2*_mae697):.4f} ceiling_cells=4/6 ceiling_margins="+" ".join(f"{m:.4f}" for m in _ceil707.margin))
def _tail707(m): return 0.5*_math707.erfc(m/_math707.sqrt(2))
def _phi707(m): return _math707.exp(-m*m/2)/_math707.sqrt(2*_math707.pi)
# nominal lower bounds from 200/200 alone (sign count only; margin point estimate not used)
for _a in [0.10,0.05,0.025,0.01]:
    _pl=_a**(1/200)
    print(f"FLOOR707 alpha_one_sided={_a:.3f} obs=200/200 nominal_CP_p_lower={_pl:.4f} flip_prob_upper={1-_pl:.4f} margin_floor_PhiInv={_nd697.inv_cdf(_pl):.4f} "
          f"(nominal independent halves; dependent halves => true floor lower, magnitude unverified)")
print(f"FLOOR707 resolution_next_observable=0.9950 margin_PhiInv={_nd697.inv_cdf(0.995):.4f} rule_of_three_flip_upper={3/200:.4f} p_lower={1-3/200:.4f} margin_floor_PhiInv={_nd697.inv_cdf(1-3/200):.4f}")
# P(ceiling | margin) on fixed grid: how discriminating is 200/200 across margins
for _m in [1.1188,1.5,1.75,2.0,2.2338,2.3339,2.5758,3.0,3.7497,6.0638,6.1435]:
    _p=1-_tail707(_m)
    print(f"PCEIL707 margin={_m:.4f} Phi={_p:.6f} flip_prob={_tail707(_m):.6f} expected_flips_per200={200*_tail707(_m):.4f} P_zero_flips_200_nominal={_p**200:.6f} phi_density_dPhi_dmargin={_phi707(_m):.6g}")
# saturation thresholds and where ceiling cells sit
for _q in [0.99,0.995,0.999,0.9999]:
    _mq=_nd697.inv_cdf(_q)
    print(f"SAT707 Phi>={_q:.4f} margin_threshold={_mq:.4f} ceiling_cells_at_or_above={int((_ceil707.margin>=_mq).sum())}/4 all_cells_at_or_above={int((C697.margin>=_mq).sum())}/6")
# per-ceiling-cell: censored sign count vs uncensored s distribution + Fisher info saturation
for _r in _ceil707.itertuples():
    _half=H[f"{_r.field}_Ge" if _r.seg=="early2021-23" else f"{_r.field}_Gr"].astype(float).to_numpy()
    _s=np.sign(_r.glass)*_half/_r.half_sd
    _p=1-_tail707(float(_r.margin)); _dens=_phi707(float(_r.margin))
    _i200=200*_dens*_dens/(_p*_tail707(float(_r.margin)))
    print(f"CEIL707 {_r.field} {_r.seg} margin={_r.margin:.4f} margin_mean={_r.margin_mean:.4f} margin_med={_r.margin_med:.4f} same_obs=1.0000 flips_obs=0/200 "
          f"Phi_margin={_p:.6f} err_obs_minus_Phi={1-_p:+.6f} expected_flips_per200={200*_tail707(float(_r.margin)):.4f} P_zero_flips_nominal={_p**200:.6f} "
          f"dPhi_dmargin={_dens:.6g} margin_step_for_dPhi_0.0050={0.0050/_dens:.4g} FisherI200_nominal={_i200:.6g} implied_SE_margin_nominal={1/_math707.sqrt(_i200):.4g} "
          f"s_min={_s.min():+.4f} s_p05={np.quantile(_s,0.05):+.4f} s_p25={np.quantile(_s,0.25):+.4f} s_med={np.median(_s):+.4f}")
# non-ceiling contrast for Fisher / derivative (same formulas, descriptive)
for _r in _nonc707.itertuples():
    _p=1-_tail707(float(_r.margin)); _dens=_phi707(float(_r.margin))
    _i200=200*_dens*_dens/(_p*_tail707(float(_r.margin)))
    print(f"NONCEIL707 {_r.field} {_r.seg} margin={_r.margin:.4f} same_obs={_r.same:.4f} Phi_margin={_p:.6f} err_obs_minus_Phi={_r.same-_p:+.6f} "
          f"dPhi_dmargin={_dens:.6g} margin_step_for_dPhi_0.0050={0.0050/_dens:.4g} FisherI200_nominal={_i200:.6g} implied_SE_margin_nominal={1/_math707.sqrt(_i200):.4g}")
_p175d=_phi707(1.75); _i175=200*_p175d*_p175d/(_p175*(1-_p175))
print(f"MID707 margin=1.7500 Phi={_p175:.4f} nominal_width_1.96SE={_w175:.4f} MAE_envelope_width={2*_mae697:.4f} ratio={_w175/(2*_mae697):.4f} "
      f"dPhi_dmargin={_p175d:.6f} FisherI200_nominal={_i175:.4f} implied_SE_margin_nominal={1/_math707.sqrt(_i175):.4f} "
      f"P_zero_flips_if_margin_1.75={_p175**200:.6f}")
# MAE decomposition: ceiling error is mechanically 1-Phi(margin), capped by saturation
_absall=C697.err_margin.abs(); _absceil=_ceil707.err_margin.abs(); _absnonc=_nonc707.err_margin.abs()
print(f"MAE707 all6_MAE={_absall.mean():.4f} sum_abs_err={_absall.sum():.4f} ceiling4_MAE={_absceil.mean():.4f} ceiling_sum_abs_err={_absceil.sum():.4f} "
      f"ceiling_share_of_sum={_absceil.sum()/_absall.sum():.4f} non_ceiling2_MAE={_absnonc.mean():.4f} non_ceiling_sum_abs_err={_absnonc.sum():.4f} "
      f"max_abs_cell={C697.loc[_absall.idxmax(),'field']}/{C697.loc[_absall.idxmax(),'seg']} max_abs={_absall.max():.4f} max_share_of_sum={_absall.max()/_absall.sum():.4f} "
      f"ceiling_Phi_range={1-_tail707(float(_ceil707.margin.min())):.6f}..{1-_tail707(float(_ceil707.margin.max())):.6f} ceiling_Phi_span={(1-_tail707(float(_ceil707.margin.max())))-(1-_tail707(float(_ceil707.margin.min()))):.6f} "
      f"ceiling_margin_span={_ceil707.margin.max()-_ceil707.margin.min():.4f} top3_ceiling_Phi_span={(1-_tail707(float(_ceil707.margin.max())))-(1-_tail707(float(_ceil707.margin.iloc[1]))):.6f}")
print(f"INFO707 ceiling_sign_count_distinguishes: nominal_alpha0.05_margin_floor={_nd697.inv_cdf(0.05**(1/200)):.4f} vs smallest_ceiling_margin={_ceil707.margin.min():.4f} "
      f"vs largest_ceiling_margin={_ceil707.margin.max():.4f}; P_zero_flips ratio largest_over_smallest_ceiling={(1-_tail707(float(_ceil707.margin.max())))**200/(1-_tail707(float(_ceil707.margin.min())))**200:.4f} "
      f"ratio_margin3.7497_over_6.1435={(1-_tail707(3.7497))**200/(1-_tail707(6.1435))**200:.4f}")
print("TRIALS707 fixed descriptive censoring analysis only: 4 ceiling + 2 non-ceiling cells inherited, fixed alpha 0.10/0.05/0.025/0.01, fixed margin grid from 697/702 anchors, "
      "fixed Phi saturation thresholds, nominal binomial/Fisher formulas; 0 new parameter cells, 0 ranking/filter rules, nothing selected by result")
print("NOTE707 nominal bounds/SE/Fisher assume 200 independent halves and Phi(margin) true; halves are complementary within partitions and overlapping across partitions, "
      "margin and same-sign come from the same 200 halves (in-sample), so true floors are lower and true SEs larger by an unverified factor. "
      "Ceiling censors only the sign count: margin point estimate and s distribution remain observed, but same-sign=1.0000 alone cannot rank or separate saturated margins. "
      "Descriptive only, paper only, no ranking.")
print("DONE")

# ---- 712 W4 ceiling-floor alpha sensitivity: does the coarse one-tier conclusion flip with alpha (appended; 707 caliber verbatim above) ----
print("MANIFEST712 alpha-sensitivity description only: ceiling 200/200 inherited from 707 (4/6 ceiling cells, smallest ceiling margin anchor, no redraw); "
      "main three one-sided alpha levels fixed 0.10/0.05/0.01 (707 also computed 0.025, printed here as reference only, not in main table); "
      "nominal independent-half floor p_L=alpha^(1/200), margin_floor=Phi^-1(p_L); contrast each floor vs smallest ceiling margin and vs Phi saturation "
      "threshold margins for Phi>=0.99/0.995/0.999/0.9999 (707 caliber); P(0 flips in 200 | margin)=Phi(margin)^200 at floor (=alpha by construction), "
      "at smallest ceiling margin and at saturation thresholds; critical alpha Phi(margin)^200 needed for floor to reach a given margin; "
      "0 new parameter cells, 0 ranking/filter rules, alpha levels fixed descriptive, paper only")
_min712=float(_ceil707.margin.min()); _max712=float(_ceil707.margin.max())
_sat712=[(q,float(_nd697.inv_cdf(q))) for q in [0.99,0.995,0.999,0.9999]]
_anchor712=float(_nd697.inv_cdf(0.05**(1/200)))
assert abs(_anchor712-2.1736)<0.00005,_anchor712
assert abs(_min712-2.2338)<0.00005,_min712
print(f"REPRODUCE707_FLOOR OK alpha=0.050 margin_floor={_anchor712:.4f} ref707=2.1736 smallest_ceiling_margin={_min712:.4f} ref707=2.2338 "
      f"largest_ceiling_margin={_max712:.4f} ceiling_margins="+" ".join(f"{m:.4f}" for m in _ceil707.margin)+
      " saturation_thresholds="+" ".join(f"Phi>={q:.4f}:margin>={mq:.4f}" for q,mq in _sat712))
_floors712={}
for _a in [0.10,0.05,0.01]:
    _pl=_a**(1/200); _fl=float(_nd697.inv_cdf(_pl)); _floors712[_a]=_fl
    _pceil_min=(1-_tail707(_min712))**200
    print(f"FLOOR712 alpha_one_sided={_a:.3f} confidence_one_sided={1-_a:.2f} obs=200/200 nominal_CP_p_lower={_pl:.4f} flip_prob_upper={1-_pl:.4f} "
          f"margin_floor_PhiInv={_fl:.4f} Phi_at_floor={_pl:.4f} P_zero_flips_at_floor_nominal={_pl**200:.4f} "
          f"floor_minus_smallest_ceiling_{_min712:.4f}={_fl-_min712:+.4f} floor_below_smallest_ceiling={_fl<_min712} "
          f"P_zero_flips_at_smallest_ceiling_nominal={_pceil_min:.6f} smallest_ceiling_rejected_at_this_alpha={_pceil_min<_a} "
          f"floor_minus_largest_ceiling_{_max712:.4f}={_fl-_max712:+.4f} "
          +" ".join(f"floor_minus_sat_Phi{q:.4f}_margin{mq:.4f}={_fl-mq:+.4f}" for q,mq in _sat712)+
          f" floor_in_Phi_ge_0.99_zone={_fl>=_sat712[0][1]} floor_in_Phi_ge_0.9999_zone={_fl>=_sat712[3][1]} "
          f"(nominal independent halves; dependent halves => true floor lower, magnitude unverified)")
# 707's fourth level, reference only (not part of the 712 main three-level table)
_a=0.025; _pl=_a**(1/200); _fl=float(_nd697.inv_cdf(_pl))
print(f"FLOOR712_REF707 alpha_one_sided={_a:.3f} nominal_CP_p_lower={_pl:.4f} margin_floor_PhiInv={_fl:.4f} "
      f"floor_minus_smallest_ceiling={_fl-_min712:+.4f} P_zero_flips_at_floor_nominal={_pl**200:.4f} (reference only, not main table)")
# saturation thresholds: P(ceiling) there, and critical alpha that would be needed for the floor to reach each landmark
for _lab,_m in [("smallest_ceiling",_min712)]+[(f"sat_Phi>={q:.4f}",mq) for q,mq in _sat712]+[(f"ceiling_margin_{float(m):.4f}",float(m)) for m in _ceil707.margin.iloc[1:]]:
    _p=1-_tail707(_m); _pz=_p**200
    print(f"LANDMARK712 {_lab} margin={_m:.4f} Phi={_p:.6f} P_zero_flips_200_nominal={_pz:.6f} "
          f"critical_alpha_for_floor_to_reach_this_margin={_pz:.6f} implied_one_sided_confidence={1-_pz:.6f}")
_span712=_floors712[0.10]-_floors712[0.01]
print(f"SPAN712 main_three_floors alpha0.10={_floors712[0.10]:.4f} alpha0.05={_floors712[0.05]:.4f} alpha0.01={_floors712[0.01]:.4f} "
      f"span_alpha0.10_minus_alpha0.01={_span712:.4f} all_floors_below_Phi0.99_threshold_{_sat712[0][1]:.4f}={all(f<_sat712[0][1] for f in _floors712.values())} "
      f"all_floors_below_Phi0.9999_threshold_{_sat712[3][1]:.4f}={all(f<_sat712[3][1] for f in _floors712.values())} "
      f"min_gap_floor_to_Phi0.9999_threshold={_sat712[3][1]-max(_floors712.values()):.4f} "
      f"floor_vs_smallest_ceiling_sign_by_alpha="+" ".join(f"alpha{a:.2f}:{'above' if f>_min712 else 'below'}" for a,f in _floors712.items())+
      f" P_zero_flips_ratio_largest_over_smallest_ceiling={(1-_tail707(_max712))**200/(1-_tail707(_min712))**200:.4f} "
      f"ratio_margin3.7497_over_6.1435={(1-_tail707(3.7497))**200/(1-_tail707(6.1435))**200:.4f} (likelihood ratios alpha-independent)")
print("TRIALS712 fixed descriptive alpha-sensitivity only: main alpha 0.10/0.05/0.01 fixed before running (0.025 reference from 707), "
      "landmarks = smallest/largest ceiling margins + 707 Phi saturation thresholds, nominal binomial formulas; "
      "0 new parameter cells, 0 ranking/filter rules, no alpha selected by result")
print("NOTE712 nominal floors assume 200 independent halves and Phi(margin) true; halves are complementary within partitions and overlapping across partitions, "
      "so true floors are lower than every nominal floor here by an unverified amount, at every alpha. Alpha moves only the nominal floor label; "
      "it does not change the ceiling likelihood ratios among saturated margins. Descriptive only, paper only, no ranking.")
print("DONE712")

# ---- 717 W4 critical alpha vs 6 cell margins: per-cell critical alpha, ceiling vs non-ceiling (appended; 712 caliber verbatim above) ----
import math as _math717
print("MANIFEST717 critical-alpha distribution description only: 6 cells/200 halves per cell inherited from 712/707/697/692/682 (no redraw); "
      "per-cell critical alpha alpha_crit=Phi(margin)^200 (712 definition: nominal P(0 flips in 200 | margin), equivalently the one-sided alpha at which the "
      "200/200 nominal margin floor Phi^-1(alpha^(1/200)) exactly reaches that cell margin; floor above cell margin iff alpha>alpha_crit); "
      "main three alpha levels inherited fixed 0.10/0.05/0.01 from 712, floors inherited; per-cell floor-minus-margin signs at the three levels, "
      "alpha_crit interval counts vs the three levels, ceiling (same=200/200, 4/6) vs non-ceiling (2/6) contrast; for non-ceiling cells alpha_crit is the "
      "hypothetical P(200/200|margin)/floor-crossing point only, NOT a rejection threshold for their observed flip count; "
      "0 new parameter cells, 0 ranking/filter rules, nothing selected by result, paper only")
# anchors vs 712 before any 717 claim
_ref_margins717=[1.1188,2.2338,2.3339,3.7497,6.0638,6.1435]
_margins717=[float(m) for m in C697.margin]
assert len(_margins717)==6
for _m,_ref in zip(_margins717,_ref_margins717):
    assert abs(_m-_ref)<0.00005,(_m,_ref)
assert abs(_floors712[0.10]-2.2752)<0.00005 and abs(_floors712[0.05]-2.1736)<0.00005 and abs(_floors712[0.01]-1.9998)<0.00005
_alpha_min_ceil717=(1-_tail707(_min712))**200
assert abs(_alpha_min_ceil717-0.076862)<0.0000005,_alpha_min_ceil717
assert abs((1-_tail707(3.7497))**200-0.982452)<0.00005
print(f"REPRODUCE712_CRIT OK smallest_ceiling_margin={_min712:.4f} alpha_crit={_alpha_min_ceil717:.6f} ref712=0.076862 "
      f"floors712 alpha0.10={_floors712[0.10]:.4f} alpha0.05={_floors712[0.05]:.4f} alpha0.01={_floors712[0.01]:.4f} "
      f"cell_margins="+" ".join(f"{m:.4f}" for m in _margins717))
_rows717=[]
for _r in C697.itertuples():  # C697 already margin-ascending (697 caliber); order is descriptive, not a ranking rule
    _m=float(_r.margin); _tail=_tail707(_m); _p=1-_tail; _ac=_p**200
    _signs717={_a:(_floors712[_a]-_m) for _a in [0.10,0.05,0.01]}
    _above717=[_a for _a,_d in _signs717.items() if _d>0]
    _flip_main717=0<len(_above717)<3
    if _ac<0.01: _band717="alpha_crit<0.01"
    elif _ac<0.05: _band717="0.01<=alpha_crit<0.05"
    elif _ac<0.10: _band717="0.05<=alpha_crit<0.10"
    else: _band717="alpha_crit>=0.10"
    _nearest717=min([0.10,0.05,0.01],key=lambda _a:abs(_math717.log10(_ac/_a)) if _ac>0 else 1e99)
    _rows717.append(dict(field=_r.field,seg=_r.seg,margin=_m,same=float(_r.same),flips_obs=int(round((1-float(_r.same))*200)),
                         ceiling=bool(float(_r.same)==1.0),phi=_p,flip_prob=_tail,alpha_crit=_ac,band=_band717,
                         signs=_signs717,flip_main=_flip_main717,nearest_alpha=_nearest717))
    print(f"CELL717 {_r.field} {_r.seg} ceiling={bool(float(_r.same)==1.0)} margin={_m:.4f} same_obs={float(_r.same):.4f} flips_obs={int(round((1-float(_r.same))*200))}/200 "
          f"Phi={_p:.6f} flip_prob={_tail:.6g} expected_flips_per200={200*_tail:.4f} alpha_crit_Phi_pow200={_ac:.6g} alpha_crit_6dp={_ac:.6f} "
          f"log10_alpha_crit={_math717.log10(_ac) if _ac>0 else float('-inf'):+.4f} one_minus_alpha_crit={1-_ac:.6g} implied_confidence_1_minus_alpha_crit={1-_ac:.6f} "
          f"band={_band717} nearest_main_alpha={_nearest717:.2f} alpha_crit_over_nearest={_ac/_nearest717:.4g} "
          +" ".join(f"floor_alpha{_a:.2f}_minus_margin={_signs717[_a]:+.4f}" for _a in [0.10,0.05,0.01])
          +f" floor_above_at_alphas={_above717 if _above717 else 'none'} flip_within_main_three={_flip_main717}")
# distribution over 6 cells: interval counts vs inherited main three alphas
_bands717=["alpha_crit<0.01","0.01<=alpha_crit<0.05","0.05<=alpha_crit<0.10","alpha_crit>=0.10"]
for _b in _bands717:
    _mem717=[_x for _x in _rows717 if _x["band"]==_b]
    print(f"BAND717 {_b} cells={len(_mem717)}/6 members="+(",".join(f"{_x['field']}/{_x['seg']}:margin{_x['margin']:.4f}:alpha_crit{_x['alpha_crit']:.6g}:ceiling={_x['ceiling']}" for _x in _mem717) if _mem717 else "none"))
_in_main717=[_x for _x in _rows717 if 0.01<=_x["alpha_crit"]<=0.10]
_flip717=[_x for _x in _rows717 if _x["flip_main"]]
print(f"DIST717 alpha_crit_sorted="+" ".join(f"{_x['alpha_crit']:.6g}" for _x in sorted(_rows717,key=lambda _x:_x['alpha_crit']))
      +f" cells_alpha_crit_in_[0.01,0.10]={len(_in_main717)}/6 cells_flip_within_main_three={len(_flip717)}/6 "
      f"flip_cells="+(",".join(f"{_x['field']}/{_x['seg']}" for _x in _flip717) if _flip717 else "none")
      +f" cells_floor_above_margin_at_alpha0.10={sum(1 for _x in _rows717 if _x['signs'][0.10]>0)}/6 "
      f"at_alpha0.05={sum(1 for _x in _rows717 if _x['signs'][0.05]>0)}/6 at_alpha0.01={sum(1 for _x in _rows717 if _x['signs'][0.01]>0)}/6 "
      f"crossings_between_alpha0.10_and_0.05={sum(1 for _x in _rows717 if 0.05<_x['alpha_crit']<0.10)} "
      f"crossings_between_alpha0.05_and_0.01={sum(1 for _x in _rows717 if 0.01<_x['alpha_crit']<0.05)}")
# ceiling vs non-ceiling contrast
for _lab717,_sub717 in [("ceiling_same200of200",[_x for _x in _rows717 if _x["ceiling"]]),
                        ("non_ceiling",[_x for _x in _rows717 if not _x["ceiling"]])]:
    _acs717=sorted(_x["alpha_crit"] for _x in _sub717)
    _med717=float(np.median(_acs717))
    print(f"GROUP717 {_lab717} cells={len(_sub717)}/6 margins="+" ".join(f"{_x['margin']:.4f}" for _x in _sub717)
          +" alpha_crit="+" ".join(f"{_a:.6g}" for _a in _acs717)
          +f" alpha_crit_min={min(_acs717):.6g} alpha_crit_median={_med717:.6g} alpha_crit_max={max(_acs717):.6g} "
          f"cells_in_[0.01,0.10]={sum(1 for _a in _acs717 if 0.01<=_a<=0.10)}/{len(_sub717)} "
          f"cells_flip_within_main_three={sum(1 for _x in _sub717 if _x['flip_main'])}/{len(_sub717)} "
          f"members="+",".join(f"{_x['field']}/{_x['seg']}" for _x in _sub717))
# adjacent gaps in margin order (inherited order): how isolated is the 0.076862 crossing
for _i717 in range(len(_rows717)-1):
    _a717,_b717=_rows717[_i717],_rows717[_i717+1]
    _ratio717=_b717["alpha_crit"]/_a717["alpha_crit"] if _a717["alpha_crit"]>0 else float("inf")
    print(f"GAP717 {_a717['field']}/{_a717['seg']}->{_b717['field']}/{_b717['seg']} margin {_a717['margin']:.4f}->{_b717['margin']:.4f} dmargin={_b717['margin']-_a717['margin']:+.4f} "
          f"alpha_crit {_a717['alpha_crit']:.6g}->{_b717['alpha_crit']:.6g} dalpha_crit={_b717['alpha_crit']-_a717['alpha_crit']:+.6g} ratio={_ratio717:.6g} "
          f"ceiling {_a717['ceiling']}->{_b717['ceiling']}")
# nearest neighbours of the 712 critical alpha in alpha space, and distance to main-three boundaries
_others717=[_x for _x in _rows717 if not (_x["field"]=="n_sig" and _x["seg"]=="recent2024-26")]
_below717=[_x for _x in _others717 if _x["alpha_crit"]<_alpha_min_ceil717]
_above717=[_x for _x in _others717 if _x["alpha_crit"]>_alpha_min_ceil717]
_nb717=max(_below717,key=lambda _x:_x["alpha_crit"]) if _below717 else None
_na717=min(_above717,key=lambda _x:_x["alpha_crit"]) if _above717 else None
print(f"NEIGH717 alpha_crit712={_alpha_min_ceil717:.6f} (n_sig/recent2024-26 margin={_min712:.4f} ceiling=True) "
      f"nearest_below={(_nb717['field']+'/'+_nb717['seg']+':alpha_crit'+format(_nb717['alpha_crit'],'.6g')+':margin'+format(_nb717['margin'],'.4f')+':ceiling='+str(_nb717['ceiling'])) if _nb717 else 'none'} "
      f"nearest_above={(_na717['field']+'/'+_na717['seg']+':alpha_crit'+format(_na717['alpha_crit'],'.6g')+':margin'+format(_na717['margin'],'.4f')+':ceiling='+str(_na717['ceiling'])) if _na717 else 'none'} "
      f"ratio_nearest_above_over_712={_na717['alpha_crit']/_alpha_min_ceil717:.4f} ratio_712_over_nearest_below={_alpha_min_ceil717/_nb717['alpha_crit']:.6g} "
      f"alpha_crit712_over_0.05={_alpha_min_ceil717/0.05:.4f} 0.10_over_alpha_crit712={0.10/_alpha_min_ceil717:.4f} "
      f"dist_to_0.10={0.10-_alpha_min_ceil717:.6f} dist_to_0.05={_alpha_min_ceil717-0.05:.6f}")
# monotonicity tautology check: alpha_crit order = margin order by construction, ceiling status is not monotone in margin
_mono717=all(_rows717[_i717]["alpha_crit"]<=_rows717[_i717+1]["alpha_crit"] for _i717 in range(len(_rows717)-1))
print(f"MONO717 alpha_crit_nondecreasing_in_margin_order={_mono717} (by construction Phi(margin)^200; descriptive identity, not evidence) "
      f"ceiling_pattern_in_margin_order="+" ".join(f"{_x['field']}/{_x['seg']}:{'ceiling' if _x['ceiling'] else 'non_ceiling'}" for _x in _rows717)
      +f" non_ceiling_margin_above_smallest_ceiling={any((not _x['ceiling']) and _x['margin']>_min712 for _x in _rows717)} "
      f"cells_with_alpha_crit_gt_0.90={sum(1 for _x in _rows717 if _x['alpha_crit']>0.90)}/6 "
      f"cells_with_alpha_crit_lt_0.001={sum(1 for _x in _rows717 if _x['alpha_crit']<0.001)}/6")
print("TRIALS717 fixed descriptive critical-alpha distribution only: 6 cells inherited, alpha_crit=Phi(margin)^200 (712 definition), "
      "main alpha 0.10/0.05/0.01 and floors inherited from 712, interval counts vs those levels, ceiling/non-ceiling contrast, adjacent gaps; "
      "0 new parameter cells, 0 ranking/filter rules, no cell/alpha selected by result")
print("NOTE717 alpha_crit is nominal: assumes 200 independent halves and Phi(margin) true; halves are complementary within partitions and overlapping "
      "across partitions, margin and same-sign come from the same 200 halves (in-sample), so true crossing alphas are unverified and the nominal floor is "
      "an upper label at every alpha. For non-ceiling cells alpha_crit is only the hypothetical P(200/200|margin)/floor-crossing point, not a test of "
      "their observed flips. Every cell has a mathematical crossing somewhere in alpha in (0,1) by monotonicity; the question answered here is only "
      "whether a crossing falls inside the inherited main-three range. Descriptive only, paper only, no ranking.")
print("DONE717")

# ---- 722 W4 second critical cell margin distance: amt_pct20/recent alpha_crit=0.139518 vs floor-band upper edge and smallest ceiling cell (appended; 717 caliber verbatim above) ----
import math as _math722
print("MANIFEST722 second-critical-cell distance description only: 6 cells/200 halves, margins, alpha_crit=Phi(margin)^200, main alpha 0.10/0.05/0.01 and floors "
      "2.2752/2.1736/1.9998 inherited from 717/712 (no redraw); focus cell fixed by 717 finding = non-ceiling amt_pct20/recent2024-26 (margin 2.3339, alpha_crit 0.139518, "
      "nearest alpha_crit above main-three upper alpha 0.10); distances in margin space to floor-band [1.9998,2.2752] upper edge, in alpha space to 0.10, and vs smallest "
      "ceiling cell n_sig/recent2024-26 (margin 2.2338, alpha_crit 0.076862, inside band); margin shift that would put focus alpha_crit exactly at 0.10/0.05 (=floors, identity), "
      "local sensitivity d(alpha_crit)/d(margin)=200*Phi^199*phi(margin); fragility judged descriptively by these distances only; "
      "0 new parameter cells, 0 ranking/filter rules, nothing selected by result, paper only")
_foc722=[_x for _x in _rows717 if _x["field"]=="amt_pct20" and _x["seg"]=="recent2024-26"][0]
_min722=[_x for _x in _rows717 if _x["field"]=="n_sig" and _x["seg"]=="recent2024-26"][0]
# anchors vs 717 before any 722 claim
assert abs(_foc722["margin"]-2.3339)<0.00005 and abs(_foc722["alpha_crit"]-0.139518)<0.0000005 and _foc722["ceiling"]==False and _foc722["flips_obs"]==3
assert abs(_min722["margin"]-2.2338)<0.00005 and abs(_min722["alpha_crit"]-0.076862)<0.0000005 and _min722["ceiling"]==True
assert abs(_floors712[0.10]-2.2752)<0.00005 and abs(_floors712[0.05]-2.1736)<0.00005 and abs(_floors712[0.01]-1.9998)<0.00005
assert _foc722["alpha_crit"]==min(_x["alpha_crit"] for _x in _rows717 if _x["alpha_crit"]>0.10)
print(f"REPRODUCE717_SECOND OK focus=amt_pct20/recent2024-26 ceiling=False flips_obs=3/200 margin={_foc722['margin']:.4f} alpha_crit={_foc722['alpha_crit']:.6f} ref717=0.139518 "
      f"smallest_ceiling=n_sig/recent2024-26 margin={_min722['margin']:.4f} alpha_crit={_min722['alpha_crit']:.6f} ref717=0.076862 "
      f"floor_band=[{_floors712[0.01]:.4f},{_floors712[0.10]:.4f}] band_width={_floors712[0.10]-_floors712[0.01]:.4f}")
_bandw722=_floors712[0.10]-_floors712[0.01]
# margin-space distances: focus above upper edge, smallest ceiling below upper edge (inside band)
_d_foc_up722=_foc722["margin"]-_floors712[0.10]
_d_min_up722=_floors712[0.10]-_min722["margin"]
_d_min_low722=_min722["margin"]-_floors712[0.01]
_d_foc_low722=_foc722["margin"]-_floors712[0.01]
_gap722=_foc722["margin"]-_min722["margin"]
print(f"MARGIN722 focus_margin={_foc722['margin']:.4f} minus_band_upper_{_floors712[0.10]:.4f}={_d_foc_up722:+.4f} focus_above_upper_by={_d_foc_up722:.4f} "
      f"as_frac_of_band_width_{_bandw722:.4f}={_d_foc_up722/_bandw722:.4f} as_frac_of_focus_margin={_d_foc_up722/_foc722['margin']:.4f} "
      f"focus_minus_band_lower_{_floors712[0.01]:.4f}={_d_foc_low722:+.4f} focus_minus_floor_alpha0.05={_foc722['margin']-_floors712[0.05]:+.4f}")
print(f"MARGIN722 smallest_ceiling_margin={_min722['margin']:.4f} band_upper_minus_it={_d_min_up722:.4f} as_frac_of_band_width={_d_min_up722/_bandw722:.4f} "
      f"it_minus_band_lower={_d_min_low722:.4f} as_frac_of_band_width={_d_min_low722/_bandw722:.4f} position_in_band_from_lower_frac={_d_min_low722/_bandw722:.4f} "
      f"focus_minus_smallest_ceiling_margin={_gap722:+.4f} gap_as_frac_of_band_width={_gap722/_bandw722:.4f} "
      f"ratio_focus_over_upper_to_ceiling_under_upper={_d_foc_up722/_d_min_up722:.4f} sum_of_two_edge_distances={_d_foc_up722+_d_min_up722:.4f} (equals gap by construction)")
# alpha-space distances
print(f"ALPHA722 focus_alpha_crit={_foc722['alpha_crit']:.6f} minus_main_upper_0.10={_foc722['alpha_crit']-0.10:+.6f} ratio_over_0.10={_foc722['alpha_crit']/0.10:.4f} "
      f"log10_ratio_over_0.10={_math722.log10(_foc722['alpha_crit']/0.10):+.4f} implied_confidence={1-_foc722['alpha_crit']:.6f} vs_main_upper_confidence=0.90 diff={0.90-(1-_foc722['alpha_crit']):+.6f}")
print(f"ALPHA722 smallest_ceiling_alpha_crit={_min722['alpha_crit']:.6f} 0.10_minus_it={0.10-_min722['alpha_crit']:.6f} ratio_0.10_over_it={0.10/_min722['alpha_crit']:.4f} "
      f"it_minus_0.05={_min722['alpha_crit']-0.05:.6f} focus_over_smallest_ceiling_alpha_crit={_foc722['alpha_crit']/_min722['alpha_crit']:.4f} "
      f"focus_minus_smallest_ceiling_alpha_crit={_foc722['alpha_crit']-_min722['alpha_crit']:+.6f} main_alpha_range_width=0.09 "
      f"focus_excess_over_0.10_as_frac_of_range={(_foc722['alpha_crit']-0.10)/0.09:.4f} ceiling_dist_to_0.10_as_frac_of_range={(0.10-_min722['alpha_crit'])/0.09:.4f}")
# identity shifts: margin at which alpha_crit equals a main alpha is exactly that alpha floor
for _a722 in [0.10,0.05,0.01]:
    print(f"SHIFT722 alpha_crit={_a722:.2f} requires margin=floor={_floors712[_a722]:.4f} focus_shift_needed={_floors712[_a722]-_foc722['margin']:+.4f} "
          f"({(_floors712[_a722]-_foc722['margin'])/_foc722['margin']*100:+.2f}% of focus margin) smallest_ceiling_shift_to_same={_floors712[_a722]-_min722['margin']:+.4f} "
          f"check_Phi_pow200_at_floor={(1-_tail707(_floors712[_a722]))**200:.6f}")
# local sensitivity at focus and smallest ceiling (analytic derivative, no new parameter)
for _lab722,_x722 in [("focus_amt_pct20_recent",_foc722),("smallest_ceiling_n_sig_recent",_min722)]:
    _phi722=_math722.exp(-0.5*_x722["margin"]**2)/_math722.sqrt(2*_math722.pi)
    _deriv722=200*(_x722["phi"]**199)*_phi722
    print(f"SENS722 {_lab722} margin={_x722['margin']:.4f} Phi={_x722['phi']:.6f} phi={_phi722:.6f} flip_prob={_x722['flip_prob']:.6g} expected_flips_per200={200*_x722['flip_prob']:.4f} "
          f"flips_obs={_x722['flips_obs']}/200 d_alpha_crit_d_margin={_deriv722:.4f} alpha_crit_change_per_0.01_margin={_deriv722*0.01:.6f} "
          f"margin_change_for_alpha_crit_0.01_linear_approx={0.01/_deriv722:.4f} elasticity_dln_alpha_crit_dln_margin={_deriv722*_x722['margin']/_x722['alpha_crit']:.4f}")
# all 6 cells distance to band (descriptive context: how many near the upper edge)
for _x722 in _rows717:
    if _x722["margin"]>_floors712[0.10]: _pos722=f"above_upper_by_{_x722['margin']-_floors712[0.10]:.4f}"
    elif _x722["margin"]<_floors712[0.01]: _pos722=f"below_lower_by_{_floors712[0.01]-_x722['margin']:.4f}"
    else: _pos722=f"inside_band_dist_to_upper_{_floors712[0.10]-_x722['margin']:.4f}_dist_to_lower_{_x722['margin']-_floors712[0.01]:.4f}"
    print(f"BAND722 {_x722['field']}/{_x722['seg']} ceiling={_x722['ceiling']} margin={_x722['margin']:.4f} alpha_crit={_x722['alpha_crit']:.6g} {_pos722} "
          f"dist_to_nearest_band_edge={min(abs(_x722['margin']-_floors712[0.10]),abs(_x722['margin']-_floors712[0.01])):.4f}")
_near722=[_x for _x in _rows717 if min(abs(_x["margin"]-_floors712[0.10]),abs(_x["margin"]-_floors712[0.01]))<=_d_foc_up722+1e-12]
print(f"NEAR722 cells_within_focus_edge_distance_{_d_foc_up722:.4f}_of_a_band_edge={len(_near722)}/6 members="+",".join(f"{_x['field']}/{_x['seg']}" for _x in _near722)
      +f" cells_inside_band={sum(1 for _x in _rows717 if _floors712[0.01]<=_x['margin']<=_floors712[0.10])}/6 "
      f"cells_above_band={sum(1 for _x in _rows717 if _x['margin']>_floors712[0.10])}/6 cells_below_band={sum(1 for _x in _rows717 if _x['margin']<_floors712[0.01])}/6 "
      f"next_above_focus_margin_gap={sorted(_x['margin'] for _x in _rows717)[3]-_foc722['margin']:.4f} (to amt_pct20/early 3.7497) "
      f"focus_is_nearest_above_band={_foc722['margin']==min(_x['margin'] for _x in _rows717 if _x['margin']>_floors712[0.10])}")
print("TRIALS722 fixed descriptive distance measurement only: focus cell and smallest ceiling cell fixed by 717, band/floors/alpha levels inherited from 717/712, "
      "distances/ratios/identity shifts/analytic derivative only; 0 new parameter cells, 0 ranking/filter rules, no threshold selected by result")
print("NOTE722 alpha_crit and floors are nominal (200 independent halves, Phi(margin) true); halves complementary/overlapping, margin and same-sign same 200 halves in-sample, "
      "true crossing unverified. Focus cell is non-ceiling (3/200 flips): its alpha_crit is hypothetical P(200/200|margin)/floor-crossing point, not a test of observed flips. "
      "Distance smallness is stated in inherited band/alpha units only; no sampling-error scale for margin is estimated here, so fragility to data perturbation is unverified. "
      "Descriptive only, paper only, no ranking.")
print("DONE722")

# ---- 727 W4 critical-alpha relaxation ladder: flip count C(A)=#{0.01<=alpha_crit<=A} for A in [0.01,0.20] (appended; 722 caliber verbatim above) ----
import math as _math727
print("MANIFEST727 alpha-relaxation ladder description only: 6 cells/200 halves, margins and alpha_crit=Phi(margin)^200 inherited from 722/717 (no redraw); "
      "lower alpha bound fixed at inherited 0.01, upper bound A scanned descriptively on a fixed grid A=0.01,0.02,...,0.20 (20 grid points, step 0.01, declared here before running) "
      "plus the 2 exact in-range jump points (the alpha_crit values inside [0.01,0.20]); flip/crossing count C(A)=#{cells: 0.01<=alpha_crit<=A} (equality included, so C jumps AT a cell alpha_crit), "
      "contrasted with floor-above count N_above(A)=#{cells: alpha_crit<A} (strict, floor above margin iff A>alpha_crit; includes the ret20/early cell with alpha_crit<0.01, so N_above=C+1 on this grid); "
      "6-cell alpha_crit order, plateau intervals/widths of C, distances from inherited main upper A=0.10 to the neighbouring jumps, and gap to the next alpha_crit above 0.20; "
      "this is a descriptive scan of a step function, not parameter mining: no alpha is selected by result, 0 new parameter cells, 0 ranking/filter rules, paper only")
_sorted727=sorted(_rows717,key=lambda _x:_x["alpha_crit"])
def _C727(_A727): return sum(1 for _x in _rows717 if 0.01<=_x["alpha_crit"]<=_A727)
def _N727(_A727): return sum(1 for _x in _rows717 if _x["alpha_crit"]<_A727)
# anchors vs 722/717 before any 727 claim
assert abs(_foc722["alpha_crit"]-0.139518)<0.0000005 and abs(_min722["alpha_crit"]-0.076862)<0.0000005
assert _C727(0.10)==1 and _C727(0.20)==2 and _C727(0.01)==0 and _C727(0.05)==0
assert _C727(_min722["alpha_crit"])==1 and _C727(_foc722["alpha_crit"])==2
assert _N727(0.10)==2 and _N727(0.05)==1 and _N727(0.01)==1
print(f"REPRODUCE722_LADDER OK alpha_crit_sorted="+" ".join(f"{_x['alpha_crit']:.6g}" for _x in _sorted727)
      +f" C(0.01)={_C727(0.01)}/6 C(0.05)={_C727(0.05)}/6 C(0.10)={_C727(0.10)}/6 C(0.20)={_C727(0.20)}/6 "
      f"N_above(0.01)={_N727(0.01)}/6 N_above(0.05)={_N727(0.05)}/6 N_above(0.10)={_N727(0.10)}/6 (717 floor-above counts reproduced)")
# 6-cell critical-alpha order (descriptive order only, not a ranking rule)
for _i727,_x727 in enumerate(_sorted727):
    _in727=0.01<=_x727["alpha_crit"]<=0.20
    print(f"ORDER727 rank_by_alpha_crit={_i727+1}/6 {_x727['field']}/{_x727['seg']} ceiling={_x727['ceiling']} flips_obs={_x727['flips_obs']}/200 "
          f"margin={_x727['margin']:.4f} alpha_crit={_x727['alpha_crit']:.6g} log10_alpha_crit={_math727.log10(_x727['alpha_crit']):+.4f} "
          f"in_[0.01,0.20]={_in727} C_at_this_alpha_crit={_C727(_x727['alpha_crit'])}/6")
_in727=[_x for _x in _sorted727 if 0.01<=_x["alpha_crit"]<=0.20]
_below727=[_x for _x in _sorted727 if _x["alpha_crit"]<0.01]
_above727=[_x for _x in _sorted727 if _x["alpha_crit"]>0.20]
print(f"RANGE727 cells_alpha_crit_in_[0.01,0.20]={len(_in727)}/6 members="+",".join(f"{_x['field']}/{_x['seg']}:{_x['alpha_crit']:.6f}" for _x in _in727)
      +f" cells_below_0.01={len(_below727)}/6 ("+",".join(f"{_x['field']}/{_x['seg']}:{_x['alpha_crit']:.6g}" for _x in _below727)+")"
      +f" cells_above_0.20={len(_above727)}/6 next_above_0.20={_above727[0]['field']}/{_above727[0]['seg']}:alpha_crit={_above727[0]['alpha_crit']:.6f} "
      f"gap_from_0.20={_above727[0]['alpha_crit']-0.20:+.6f} gap_from_last_jump_{_in727[-1]['alpha_crit']:.6f}={_above727[0]['alpha_crit']-_in727[-1]['alpha_crit']:+.6f} "
      f"ratio_next_over_last_jump={_above727[0]['alpha_crit']/_in727[-1]['alpha_crit']:.4f}")
# exact jumps and plateaus of C(A) on [0.01,0.20]
_jumps727=[_x["alpha_crit"] for _x in _in727]
_edges727=[0.01]+_jumps727+[0.20]
for _x727 in _in727:
    _a727=_x727["alpha_crit"]
    print(f"JUMP727 at_A={_a727:.6f} cell={_x727['field']}/{_x727['seg']} ceiling={_x727['ceiling']} margin={_x727['margin']:.4f} "
          f"C_left_limit={_C727(_a727*(1-1e-12))}/6 C_at_jump={_C727(_a727)}/6 N_above_at_jump_strict={_N727(_a727)}/6 "
          f"floor_margin_at_jump_PhiInv={float(_nd697.inv_cdf(_a727**(1/200))):.4f} (equals cell margin by construction)")
for _k727 in range(len(_jumps727)+1):
    _lo727=_edges727[_k727]; _hi727=_edges727[_k727+1]
    _lab727=f"[{_lo727:.6f},{_hi727:.6f})" if _k727<len(_jumps727) else f"[{_lo727:.6f},{_hi727:.6f}]"
    print(f"PLATEAU727 C={_k727}/6 for_A_in_{_lab727} width={_hi727-_lo727:.6f} frac_of_[0.01,0.20]_width_0.19={(_hi727-_lo727)/0.19:.4f}")
# fixed descriptive grid: 20 points, step 0.01
_grid727=[round(0.01*_i727,10) for _i727 in range(1,21)]
assert len(_grid727)==20 and _grid727[0]==0.01 and _grid727[-1]==0.20
for _A727 in _grid727:
    _mem727=[_x for _x in _in727 if _x["alpha_crit"]<=_A727]
    print(f"GRID727 A={_A727:.2f} C_cross_[0.01,A]={_C727(_A727)}/6 N_above_strict={_N727(_A727)}/6 "
          f"floor_margin_PhiInv={float(_nd697.inv_cdf(_A727**(1/200))):.4f} crossed_members="
          +(",".join(f"{_x['field']}/{_x['seg']}" for _x in _mem727) if _mem727 else "none"))
for _k727 in range(3):
    _pts727=[_A727 for _A727 in _grid727 if _C727(_A727)==_k727]
    print(f"GRIDSUM727 C={_k727}/6 grid_points={len(_pts727)}/20 A_values="+",".join(f"{_A727:.2f}" for _A727 in _pts727))
# sensitivity of the single-cell (C=1) conclusion to the choice of upper alpha, anchored at inherited main upper 0.10
_lo_jump727,_hi_jump727=_jumps727[0],_jumps727[1]
print(f"SENS727 single_cell_plateau=[{_lo_jump727:.6f},{_hi_jump727:.6f}) width={_hi_jump727-_lo_jump727:.6f} "
      f"width_frac_of_main_range_[0.01,0.10]_width_0.09={(_hi_jump727-_lo_jump727)/0.09:.4f} width_frac_of_extended_[0.01,0.20]_width_0.19={(_hi_jump727-_lo_jump727)/0.19:.4f} "
      f"main_upper_0.10_position_in_plateau_from_lower_jump={(0.10-_lo_jump727)/(_hi_jump727-_lo_jump727):.4f} "
      f"dist_0.10_down_to_C0_jump={0.10-_lo_jump727:.6f} dist_0.10_up_to_C2_jump={_hi_jump727-0.10:.6f} "
      f"ratio_up_dist_over_down_dist={(_hi_jump727-0.10)/(0.10-_lo_jump727):.4f} "
      f"relax_0.10_to_0.20_width=0.100000 first_jump_after={_hi_jump727-0.10:.6f} frac_of_relaxation={(_hi_jump727-0.10)/0.10:.4f} "
      f"no_jump_tail_[{_hi_jump727:.6f},0.20]_width={0.20-_hi_jump727:.6f} C_at_0.20={_C727(0.20)}/6 "
      f"tighten_0.10_to_0.01_width=0.090000 C_drops_to_0_below_A={_lo_jump727:.6f} after_tightening_by_more_than={0.10-_lo_jump727:.6f}")
print(f"CONTRAST727 main_[0.01,0.10] C=1/6 (717) vs extended_[0.01,0.20] C=2/6 added_cell=amt_pct20/recent2024-26 ceiling=False flips_obs=3/200 alpha_crit={_foc722['alpha_crit']:.6f} "
      f"upper_bound_doubled_0.10_to_0.20=True range_width_0.09_to_0.19_ratio={0.19/0.09:.4f} cells_added_by_extension=1 "
      f"next_cell_after_extension_alpha_crit={_above727[0]['alpha_crit']:.6f} ({_above727[0]['field']}/{_above727[0]['seg']}) would_need_A>={_above727[0]['alpha_crit']:.6f} "
      f"floor_margin_at_A0.10={float(_nd697.inv_cdf(0.10**(1/200))):.4f} at_A0.20={float(_nd697.inv_cdf(0.20**(1/200))):.4f} "
      f"lower_bound_0.01_dist_to_first_jump={_lo_jump727-0.01:.6f} lower_bound_to_below_cell_alpha_crit_ratio={0.01/_below727[0]['alpha_crit']:.6g}")
print("TRIALS727 descriptive alpha-ladder scan only: fixed grid A=0.01..0.20 step 0.01 (20 points) + 2 exact in-range jump points, lower bound 0.01 and 6 cells/alpha_crit inherited from 722/717, "
      "plateau/jump arithmetic only; grid points are a description of one step function, not parameter trials: 0 new parameter mining, 0 ranking/filter rules, no alpha selected by result")
print("NOTE727 alpha_crit is nominal (200 independent halves, Phi(margin) true); halves complementary/overlapping, margin and same-sign same 200 halves in-sample, true jump positions unverified. "
      "The cell added by relaxing past 0.139518 is non-ceiling (3/200 flips): its alpha_crit is the hypothetical P(200/200|margin)/floor-crossing point, not a test of observed flips. "
      "C(A) counts crossings inside [0.01,A] and is not the floor-above count N_above(A) (differs by the below-0.01 cell). Margin sampling-error scale not estimated, so jump positions under data perturbation unverified. "
      "Descriptive only, paper only, no ranking.")
print("DONE727")
