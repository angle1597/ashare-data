"""677 W4 right-tail three fields within-segment sign-flip permutation test: 672 early/recent standardized (Glass) diffs all flip sign; permute best5 labels within each segment, sign/magnitude distribution of the three field diffs, judge noise-scale vs systematic flip. Descriptive only, no ranking, no new parameter scan (permutation is a test, fixed seed/B). Reuse 672/667/662/635 build_w4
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
print("DONE")
