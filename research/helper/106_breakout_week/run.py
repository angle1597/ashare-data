#!/usr/bin/env python3
"""HELPER_TODO #106 breakout-week common features, matched-strength control.

PRE-DECLARED (fixed before running):
 Question: among stocks already strong last week, what distinguishes those
  entering this week's top-30 weekly gainers (breakout week) from same-week
  equally-strong controls that do not?
 Weeks: ISO calendar weeks of trading days in panel. Weekly return =
  Cf[week-end]/Cf[prev week-end]-1 (coarse-adjusted close).
 Universe for week w ranking: elig at t0=prev week-end (helper-74/86 caliber:
  main board 600/601/603/605/000/001/002/003, traded, nhist>=120, Cf>=3,
  real PIT non-ST, no |ret|>25% prior 61d, amt20>0, r20/off60 finite)
  AND traded at week w end. Includes delisted names while listed.
 PRIMARY: prior-strong = prior-week (w-1) return cross-sectional pct>=0.90
  among week w-1 universe. Case = prior-strong AND rank<=30 in week w.
  Control = prior-strong AND rank>30 in week w (same week, same prior
  strength band). Breakout weeks 2021-01-04..2026-11-30 (week start in range,
  week end <=2026-11-30).
 Features ALL measured at/before t0 (last trading day before breakout week),
  NO lookahead, except feat 7 flagged concurrent-descriptive:
  1 ind_leader_prior: another stock of same industry was in prior-week top30
    (industry = Sina 48-sector CURRENT snapshot 2026-12-11 from helper-71,
     NOT point-in-time, delisted absent -> PIT 未核实, proxy only)
    + ind_prior_ret_exself (mean prior-week return of industry peers)
  2 consec_strong: consecutive weeks up to w-1 with weekly pct>=0.90 (>=1 by constr.)
  3 turn20: mean turnover % prior 20 trading days to t0 (turn_aligned_v2)
  4 off60: Cf[t0]/max High prior 60d -1
  5 log_amt20: log10 mean daily amount (yuan, bs amt; fallback Cf*V*100) 20d
  6 log_floatcap: log10 median20(amt*100/turn) float-cap proxy yuan;
    total market cap NOT in data -> 未核实, float proxy only
  7 first_lu_week_CONCURRENT: sealed limit-up during week w AND none in prior
    20 trading days. Uses breakout-week data -> descriptive only, excluded
    from predictive claims / primary family.
  Matching check (not a feature claim): prior_ret, prior_pct.
 Stats: pooled AUC (case=1) + mean/median diff; inference by WEEK-level AUC
  (per-week case-vs-control AUC, weeks with >=2 cases & >=10 controls),
  one-sample t vs 0.5 across weeks (cluster-robust by construction).
  Segments 2021-23 / 2024-26 by breakout-week start year; yearly AUC.
  Primary family = 6 pre-features x (full+2 segments) = 18 tests,
  Bonferroni alpha=0.05/18. ind_prior_ret is secondary (same construct as 1).
 Sensitivities (exploratory, counted): prior pct>=0.95 / >=0.80;
  case top20 / top50; prior_ret>=10% absolute. 5 definitions x 6 feats.
 Rolling OOS: logistic L2 (lambda=1.0 on standardized 6 pre-features,
  Newton) train prior 3y, test next year 2024/2025/2026, AUC vs 0.5 and
  vs best single feature chosen in train.
 Regime (H-f): weekly-AUC split by breakout-week main-board equal-weight
  return >0 vs <=0 (concurrent regime label, descriptive).
 Mechanism: continuation needs fresh marginal buyers: sector attention
  spillover (industry leader already lit), persistent informed accumulation
  (consec strong, already-active turnover), low overhang (near 60d high =
  few trapped sellers) vs exhaustion (consec too long / far above base).
  Failure regime: market-wide panic/liquidity weeks where top30 is beta
  lottery; and late-cycle blow-off where prior strength mean-reverts.
 This is a FEATURE study: top30 is known only after week ends, no entry/
  exit/cost/terminal is defined -> P2 tradable cells N/A (stated in report).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz +
 turn_aligned_v2.npz; sina_industry_members.csv in this dir.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
tn = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)
assert list(tn["days"]) == days and list(tn["syms"]) == syms
TURN = tn["turn"].astype(float)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]} turn_finite={np.isfinite(TURN).mean():.4f}")

ind_df = pd.read_csv(os.path.join(OUT, "sina_industry_members.csv"), dtype=str)
ind_df = ind_df[ind_df.sector_name != "次新股"].drop_duplicates("code")
code2ind = dict(zip(ind_df.code, ind_df.sector_name))
IND = [code2ind.get(s[-6:]) for s in syms]
print(f"INDUSTRY sina_snapshot rows={len(ind_df)} sectors={ind_df.sector_name.nunique()} "
      f"panel_known={sum(x is not None for x in IND)}/{N} PIT=UNVERIFIED")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(np.isfinite(AMT_BS) & (AMT_BS > 0), AMT_BS,
               np.where(traded, Cf*np.nan_to_num(V)*100.0, 0.0))
amt20 = rsum(np.where(traded, AMT, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
turn20 = rsum(np.nan_to_num(TURN), 20)/20
turn_cnt = rsum(np.isfinite(TURN).astype(float), 20)
turn20 = np.where(turn_cnt >= 10, turn20*20/np.maximum(turn_cnt,1), np.nan)
lu20 = rsum(luS.astype(float), 20)
# float cap proxy daily then median20 (sampled only at week ends -> compute on demand rows)
FCAP = np.where(np.isfinite(TURN) & (TURN > 0) & (AMT > 0), AMT*100.0/np.maximum(TURN,1e-9), np.nan)

# ---------- weeks ----------
wk_key = []
for ds in days:
    y, w, _ = dt.date.fromisoformat(ds).isocalendar(); wk_key.append((y, w))
weeks = []  # (start_idx, end_idx, label)
i = 0
while i < T:
    j = i
    while j+1 < T and wk_key[j+1] == wk_key[i]: j += 1
    weeks.append((i, j, f"{wk_key[i][0]}W{wk_key[i][1]:02d}")); i = j+1
NW = len(weeks)
print(f"WEEKS total={NW} first={weeks[0]} {days[weeks[0][0]]}..{days[weeks[0][1]]} last={weeks[-1]} {days[weeks[-1][0]]}..{days[weeks[-1][1]]}")

# weekly return / pct / rank per week (universe: elig at prev week end & traded at end)
wret = np.full((NW, N), np.nan); wpct = np.full((NW, N), np.nan); wrank = np.full((NW, N), np.nan)
wuniv = np.zeros((NW, N), bool)
for wi in range(1, NW):
    t0 = weeks[wi-1][1]; te = weeks[wi][1]
    u = elig[t0] & traded[te]
    wuniv[wi] = u
    wr = Cf[te]/Cf[t0]-1
    wret[wi, u] = wr[u]
    idx = np.where(u)[0]
    order = np.argsort(-wr[idx])  # descending
    ranks = np.empty(len(idx)); ranks[order] = np.arange(1, len(idx)+1)
    wrank[wi, idx] = ranks
    wpct[wi, idx] = 1.0 - (ranks-0.5)/len(idx)
# market week return (equal weight universe)
mkt_w = np.array([np.nanmean(wret[wi]) if np.isfinite(wret[wi]).any() else np.nan for wi in range(NW)])

def build(prior_pct_thr=0.90, topk=30, prior_abs=None):
    rows = []
    for wi in range(2, NW):
        ws, we, lab = weeks[wi]
        if days[ws] < "2021-01-04" or days[we] > "2026-11-30": continue
        t0 = weeks[wi-1][1]
        if prior_abs is not None:
            strong = wuniv[wi-1] & (wret[wi-1] >= prior_abs)
        else:
            strong = wuniv[wi-1] & (wpct[wi-1] >= prior_pct_thr)
        pool = strong & wuniv[wi]  # ranked this week too
        idx = np.where(pool)[0]
        if len(idx) == 0: continue
        # consec strong weeks ending wi-1
        consec = np.ones(N)
        for back in range(wi-2, max(wi-12, 0)-1, -1):
            m = (wpct[back] >= 0.90)
            consec = np.where(m & (consec == wi-1-back), consec+1, consec)
        # industry leader prior week top30 (ex-self) + peer mean prior ret
        top_prior = set(np.where(wrank[wi-1] <= 30)[0].tolist())
        ind_top_count = {}
        for j in top_prior:
            if IND[j]: ind_top_count[IND[j]] = ind_top_count.get(IND[j], 0)+1
        # peer sums
        peer_sum, peer_cnt = {}, {}
        pu = np.where(wuniv[wi-1])[0]
        for j in pu:
            if IND[j] and np.isfinite(wret[wi-1, j]):
                peer_sum[IND[j]] = peer_sum.get(IND[j], 0.0)+wret[wi-1, j]
                peer_cnt[IND[j]] = peer_cnt.get(IND[j], 0)+1
        fcap_med = np.nanmedian(FCAP[max(0,t0-19):t0+1], axis=0)
        lu_week = luS[ws:we+1].any(axis=0)
        for j in idx:
            ind = IND[j]
            rows.append(dict(
                week=lab, week_start=days[ws], week_end=days[we], t0=days[t0],
                year=int(days[ws][:4]), code=syms[j][-6:], case=int(wrank[wi, j] <= topk),
                rank_w=float(wrank[wi, j]), ret_w=float(wret[wi, j]),
                prior_ret=float(wret[wi-1, j]), prior_pct=float(wpct[wi-1, j]),
                ind_leader_prior=(float(ind_top_count.get(ind,0) - (1 if j in top_prior else 0) >= 1)
                                  if ind else np.nan),
                ind_prior_ret_exself=((peer_sum[ind]-wret[wi-1,j])/(peer_cnt[ind]-1)
                                      if ind and peer_cnt.get(ind,0) > 1 else np.nan),
                consec_strong=float(consec[j]),
                turn20=float(turn20[t0, j]) if np.isfinite(turn20[t0, j]) else np.nan,
                off60=float(off60[t0, j]),
                log_amt20=float(np.log10(amt20[t0, j])) if amt20[t0, j] > 0 else np.nan,
                log_floatcap=float(np.log10(fcap_med[j])) if np.isfinite(fcap_med[j]) and fcap_med[j] > 0 else np.nan,
                lu_prior20=float(lu20[t0, j]),
                first_lu_week_CONCURRENT=float(bool(lu_week[j]) and lu20[t0, j] == 0),
                any_lu_week_CONCURRENT=float(bool(lu_week[j])),
                mkt_w=float(mkt_w[wi]),
            ))
    return pd.DataFrame(rows)

FEATS_PRE = ["ind_leader_prior","consec_strong","turn20","off60","log_amt20","log_floatcap"]
FEATS_ALL = FEATS_PRE + ["ind_prior_ret_exself","first_lu_week_CONCURRENT","prior_ret","prior_pct"]

def auc_of(score, y):
    ok = np.isfinite(score)
    sc, yy = np.asarray(score)[ok], np.asarray(y)[ok]
    n1 = int(yy.sum()); n0 = len(yy)-n1
    if n1 == 0 or n0 == 0: return np.nan
    rk = stats.rankdata(sc)
    return float((rk[yy==1].sum() - n1*(n1+1)/2)/(n1*n0))

def feat_stats(df, feat):
    y = df.case.values; x = df[feat].values.astype(float)
    a = auc_of(x, y)
    # week-level AUC
    waucs = []
    for _, g in df.groupby("week"):
        if g.case.sum() >= 2 and (1-g.case).sum() >= 10:
            wa = auc_of(g[feat].values.astype(float), g.case.values)
            if np.isfinite(wa): waucs.append(wa)
    waucs = np.array(waucs)
    if len(waucs) >= 10:
        tstat, pval = stats.ttest_1samp(waucs, 0.5)
    else:
        tstat, pval = np.nan, np.nan
    xc, xk = x[(y==1) & np.isfinite(x)], x[(y==0) & np.isfinite(x)]
    return dict(feat=feat, n_case=int(len(xc)), n_ctrl=int(len(xk)),
                mean_case=float(np.mean(xc)) if len(xc) else None,
                mean_ctrl=float(np.mean(xk)) if len(xk) else None,
                med_case=float(np.median(xc)) if len(xc) else None,
                med_ctrl=float(np.median(xk)) if len(xk) else None,
                auc=round(a,4) if np.isfinite(a) else None,
                week_auc_mean=round(float(np.mean(waucs)),4) if len(waucs) else None,
                week_auc_n=int(len(waucs)),
                week_t=round(float(tstat),3) if np.isfinite(tstat) else None,
                week_p=float(pval) if np.isfinite(pval) else None)

df = build()
print(f"PRIMARY pool rows={len(df)} cases={int(df.case.sum())} controls={int((1-df.case).sum())} "
      f"weeks={df.week.nunique()} base_rate={df.case.mean():.4f}")
print(f"FUNNEL weeks_in_range={df.week.nunique()} cases_per_week mean={df.groupby('week').case.sum().mean():.2f} "
      f"median={df.groupby('week').case.sum().median():.1f} pool_per_week mean={len(df)/df.week.nunique():.1f}")
for lab, sub in [("ALL", df), ("2021-23", df[df.year<=2023]), ("2024-26", df[df.year>=2024])]:
    print(f"SEG {lab}: rows={len(sub)} cases={int(sub.case.sum())} weeks={sub.week.nunique()} base_rate={sub.case.mean():.4f}")
for y in range(2021, 2027):
    sub = df[df.year==y]
    print(f"YEAR {y}: rows={len(sub)} cases={int(sub.case.sum())} weeks={sub.week.nunique()} base_rate={sub.case.mean():.4f} "
          f"case_ret_w_med={sub[sub.case==1].ret_w.median():.4f} ctrl_ret_w_med={sub[sub.case==0].ret_w.median():.4f}")
print(f"COVERAGE ind_known={df.ind_leader_prior.notna().mean():.4f} floatcap={df.log_floatcap.notna().mean():.4f} "
      f"turn20={df.turn20.notna().mean():.4f} (case ind_known={df[df.case==1].ind_leader_prior.notna().mean():.4f})")
print(f"BONFERRONI primary_family=18 alpha={0.05/18:.5f}")

results = {}
for lab, sub in [("ALL", df), ("2021-23", df[df.year<=2023]), ("2024-26", df[df.year>=2024])]:
    results[lab] = {}
    for f in FEATS_ALL:
        st = feat_stats(sub, f); results[lab][f] = st
        print(f"FEAT {lab} {f}: auc={st['auc']} week_auc={st['week_auc_mean']}(n={st['week_auc_n']},t={st['week_t']},p={st['week_p']:.3g}) "
              f"mean_case={st['mean_case']:.4f} mean_ctrl={st['mean_ctrl']:.4f} med_case={st['med_case']:.4f} med_ctrl={st['med_ctrl']:.4f} "
              f"n={st['n_case']}/{st['n_ctrl']}" if st['week_p'] is not None else f"FEAT {lab} {f}: {st}")

# yearly AUC (pre feats)
for f in FEATS_PRE + ["first_lu_week_CONCURRENT"]:
    line = " ".join(f"{y}:{auc_of(df[df.year==y][f].values, df[df.year==y].case.values):.3f}" for y in range(2021,2027))
    print(f"YEARLY-AUC {f}: {line}")

# regime split
for lab, sub in [("mkt_up", df[df.mkt_w>0]), ("mkt_down", df[df.mkt_w<=0])]:
    print(f"REGIME {lab}: weeks={sub.week.nunique()} rows={len(sub)} base_rate={sub.case.mean():.4f} " +
          " ".join(f"{f}={auc_of(sub[f].values, sub.case.values):.3f}" for f in FEATS_PRE))

# sensitivities
sens = {}
for lab, kw in [("prior95", dict(prior_pct_thr=0.95)), ("prior80", dict(prior_pct_thr=0.80)),
                ("top20", dict(topk=20)), ("top50", dict(topk=50)),
                ("prior_abs10", dict(prior_abs=0.10))]:
    sdf = build(**kw); sens[lab] = dict(rows=int(len(sdf)), cases=int(sdf.case.sum()),
                                       base_rate=round(float(sdf.case.mean()),4),
                                       auc={f: round(auc_of(sdf[f].values, sdf.case.values),4) for f in FEATS_PRE})
    print(f"SENS {lab}: rows={len(sdf)} cases={int(sdf.case.sum())} base_rate={sdf.case.mean():.4f} " +
          " ".join(f"{f}={sens[lab]['auc'][f]}" for f in FEATS_PRE))

# rolling OOS logistic (Newton, L2)
def fit_logit(X, y, lam=1.0):
    mu, sd = np.nanmean(X,0), np.nanstd(X,0); sd[sd==0]=1
    Z = np.where(np.isfinite(X), (X-mu)/sd, 0.0)
    Z = np.column_stack([np.ones(len(Z)), Z]); w = np.zeros(Z.shape[1])
    for _ in range(50):
        p = 1/(1+np.exp(-Z@w)); g = Z.T@(p-y) + lam*np.r_[0, w[1:]]
        Wd = p*(1-p); Hm = Z.T@(Z*Wd[:,None]) + lam*np.diag(np.r_[0, np.ones(len(w)-1)])
        step = np.linalg.solve(Hm, g); w -= step
        if np.max(np.abs(step)) < 1e-8: break
    return w, mu, sd
def pred_logit(model, X):
    w, mu, sd = model
    Z = np.where(np.isfinite(X), (X-mu)/sd, 0.0)
    return 1/(1+np.exp(-(np.column_stack([np.ones(len(Z)), Z])@w)))
oos = {}
for ty in (2024, 2025, 2026):
    tr = df[(df.year>=ty-3) & (df.year<ty)]; te = df[df.year==ty]
    model = fit_logit(tr[FEATS_PRE].values.astype(float), tr.case.values.astype(float))
    pa = auc_of(pred_logit(model, te[FEATS_PRE].values.astype(float)), te.case.values)
    train_aucs = {f: auc_of(tr[f].values, tr.case.values) for f in FEATS_PRE}
    best = max(train_aucs, key=lambda f: abs(train_aucs[f]-0.5))
    ba = auc_of(te[best].values, te.case.values)
    if train_aucs[best] < 0.5: ba = 1-ba
    oos[str(ty)] = dict(train_rows=int(len(tr)), test_rows=int(len(te)), test_cases=int(te.case.sum()),
                        logit_auc=round(float(pa),4), best_single=best,
                        best_single_train_auc=round(float(train_aucs[best]),4),
                        best_single_test_auc_dir=round(float(ba),4),
                        coef={f: round(float(c),4) for f,c in zip(FEATS_PRE, model[0][1:])})
    print(f"OOS test{ty}: train={len(tr)} test={len(te)} cases={int(te.case.sum())} logit_auc={pa:.4f} "
          f"best_single={best}(train {train_aucs[best]:.4f} -> test-dir {ba:.4f}) coef={oos[str(ty)]['coef']}")

# incremental value beyond prior strength (matching is band-only, cases were
# stronger within band: prior_pct AUC printed above) -- stratified AUC within
# prior_pct bins + OOS logit prior-only vs prior+6feats. Added because the
# matching check showed residual strength imbalance; counted in trials.
bins = [0.90,0.92,0.94,0.96,0.98,1.01]
df["prior_bin"] = pd.cut(df.prior_pct, bins, include_lowest=True)
incr = {}
for f in FEATS_PRE:
    num = den = 0.0
    for _, g in df.groupby("prior_bin", observed=True):
        gg = g[np.isfinite(g[f])]
        n1, n0 = int(gg.case.sum()), int((1-gg.case).sum())
        if n1 and n0:
            num += auc_of(gg[f].values, gg.case.values)*n1*n0; den += n1*n0
    incr[f] = round(float(num/den),4)
    print(f"INCR stratified-by-prior_pct AUC {f}: {incr[f]} (pooled {results['ALL'][f]['auc']})")
for lab, sub in [("2021-23", df[df.year<=2023]), ("2024-26", df[df.year>=2024])]:
    out = []
    for f in FEATS_PRE:
        num = den = 0.0
        for _, g in sub.groupby("prior_bin", observed=True):
            gg = g[np.isfinite(g[f])]; n1, n0 = int(gg.case.sum()), int((1-gg.case).sum())
            if n1 and n0: num += auc_of(gg[f].values, gg.case.values)*n1*n0; den += n1*n0
        out.append(f"{f}={num/den:.4f}")
    print(f"INCR-SEG {lab}: " + " ".join(out))
oos_incr = {}
for ty in (2024, 2025, 2026):
    tr = df[(df.year>=ty-3) & (df.year<ty)]; te = df[df.year==ty]
    m1 = fit_logit(tr[["prior_pct"]].values.astype(float), tr.case.values.astype(float))
    a1 = auc_of(pred_logit(m1, te[["prior_pct"]].values.astype(float)), te.case.values)
    cols = ["prior_pct"]+FEATS_PRE
    m2 = fit_logit(tr[cols].values.astype(float), tr.case.values.astype(float))
    a2 = auc_of(pred_logit(m2, te[cols].values.astype(float)), te.case.values)
    oos_incr[str(ty)] = dict(prior_only_auc=round(float(a1),4), prior_plus6_auc=round(float(a2),4))
    print(f"OOS-INCR test{ty}: prior_pct_only={a1:.4f} prior+6feats={a2:.4f} delta={a2-a1:+.4f}")

# examples best/worst case ret_w, and controls that nearly made it
ex = pd.concat([df[df.case==1].nlargest(10,"ret_w"), df[df.case==1].nsmallest(10,"ret_w"),
                df[df.case==0].nsmallest(10,"rank_w")])
ex.to_csv(os.path.join(OUT,"examples.csv"), index=False)
df.to_csv(os.path.join(OUT,"events.csv"), index=False)
summary = pd.DataFrame([dict(segment=lab, **st) for lab in results for st in results[lab].values()])
summary.to_csv(os.path.join(OUT,"summary.csv"), index=False)
json.dump(dict(primary=dict(rows=int(len(df)), cases=int(df.case.sum()),
                            controls=int((1-df.case).sum()), weeks=int(df.week.nunique()),
                            base_rate=round(float(df.case.mean()),4)),
               results=results, sens=sens, oos=oos, incr_stratified_auc=incr, oos_incr=oos_incr,
               bonferroni_alpha=0.05/18, trials="primary 18 (6 feats x 3 windows); sens 5 defs x 6 feats=30 exploratory; OOS 3"),
          open(os.path.join(OUT,"results.json"),"w"), ensure_ascii=False, indent=1, default=str)
print("DONE events.csv summary.csv examples.csv results.json")
