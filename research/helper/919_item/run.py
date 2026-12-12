#!/usr/bin/env python3
"""919: 2026-02 monthly epsTTM removal-share rank among all months + yearly-max month composition (from 914). Orig 909: 904 k>=4 flip days (8d) per-day gate/k_pre/removal-reason composition (estimate only, no rule change).

Question (891 K2): formal_candidates_n counted before or after epsTTM<0 filter
changes exhaustion-day classification (866 G2: exhaustion day = formal_candidates_n==0,
ratio>=0.50 downgrades). Flip day = pre_eps_n>0 and post_eps_n==0.
This script estimates flip frequency from existing candidate-pool records:
518/526 engine mask (verbatim elig/mask/gate construction) + fin_bs epsTTM PIT grid
(pubDate<=signal day, latest; epsTTM<0 removed, no record kept; 877 D2 wording).
formal_candidates_n is taken as the pre-gate mask count per signal day (866 G2 '门前');
that identification is an assumption, flagged in report (entry-day feasibility recheck
is NOT in formal count here). trials=0, no return simulation, paper only.
Anchors vs 526: mask cells by year, gate-open clean candidates 5760, eps-kept 3574.
"""
import os, hashlib
import numpy as np, pandas as pd
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/fin_bs.csv.gz"):
    print(f"MANIFEST {os.path.basename(f)} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} numpy={np.__version__}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = (elig & (pr > 0.6)) & (elig & (pa <= 0.2)) & (elig & (po <= 0.2))
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
sig = np.arange(S, E)  # signal days s, entry s+1<=E (526 convention)

# ---- epsTTM PIT grid (526 grid() verbatim, epsTTM only) ----
fin = pd.read_csv(f"{W}/data/fin_bs.csv.gz", dtype=str, keep_default_na=False)
fin["code6"] = fin["code"].str.replace(".", "", regex=False).str[-6:]
codes = {s[-6:]: i for i, s in enumerate(syms)}
fin["si"] = fin["code6"].map(codes)
fin = fin[fin["si"].notna()].copy()
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
def grid(field):
    dord = np.array([pd.Timestamp(x).toordinal() for x in fin["pubDate"]])
    sord = np.array([pd.Timestamp(x).toordinal() for x in fin["statDate"]])
    eff = np.searchsorted(day_ord, dord, side="left")
    si = fin["si"].to_numpy(dtype=int); val = fin[field].to_numpy(dtype=float)
    ok = eff < T
    eff, si, val, sord = eff[ok], si[ok], val[ok], sord[ok]
    order = np.lexsort((sord, eff))
    g = np.full((T, N), np.nan); has = np.zeros((T, N), bool)
    g[eff[order], si[order]] = val[order]; has[eff[order], si[order]] = True
    for t in range(1, T):
        miss = ~has[t]; g[t, miss] = g[t-1, miss]; has[t, miss] = has[t-1, miss]
    return g
EPS = grid("epsTTM")
keep = (EPS >= 0) | (~np.isfinite(EPS))  # epsTTM<0 removed, no record kept

pre = mask[sig].sum(1).astype(int)
post = (mask[sig] & keep[sig]).sum(1).astype(int)
removed = pre - post
flip = (pre > 0) & (post == 0)
exh_pre = pre == 0; exh_post = post == 0
yrs = np.array([int(days[s][:4]) for s in sig])
gate = above[sig]
print(f"WINDOW signal_days {days[sig[0]]}..{days[sig[-1]]} n={len(sig)} gate_open={int(gate.sum())}")
# anchors vs 526
print(f"ANCHOR mask_cells_total={int(pre.sum())} by_year=" +
      "/".join(str(int(pre[yrs == y].sum())) for y in range(2021, 2027)) +
      " orig526=728/1445/1200/2783/1360/909 total8425")
clean = sum(int((mask[s] & traded[s+1] & ~luS[s+1]).sum()) for s in sig if above[s])
clean_eps = sum(int((mask[s] & keep[s] & traded[s+1] & ~luS[s+1]).sum()) for s in sig if above[s])
print(f"ANCHOR gate_open_clean_candidates={clean} orig526=5760 eps_kept={clean_eps} orig526=3574")
eps_neg_share = float((EPS[sig][mask[sig]] < 0).mean())
eps_miss_share = float((~np.isfinite(EPS[sig][mask[sig]])).mean())
print(f"EPS mask_cells={int(pre.sum())} removed={int(removed.sum())} removed_share={removed.sum()/pre.sum():.4f} "
      f"eps_neg_share={eps_neg_share:.4f} eps_missing_share={eps_miss_share:.4f}")

def summ(tag, idx):
    n = len(idx); f = int(flip[idx].sum())
    print(f"{tag} days={n} pre_mean={pre[idx].mean():.3f} pre_med={np.median(pre[idx]):.1f} post_mean={post[idx].mean():.3f} "
          f"exh_pre={int(exh_pre[idx].sum())} ratio_pre={exh_pre[idx].mean():.4f} "
          f"exh_post={int(exh_post[idx].sum())} ratio_post={exh_post[idx].mean():.4f} "
          f"flip_days={f} flip_freq={f/n:.4f} flip_per_60d={f/n*60:.2f}")
summ("ALL", np.arange(len(sig)))
summ("SEG 2021-23", np.where(yrs <= 2023)[0])
summ("SEG 2024-26", np.where(yrs >= 2024)[0])
for y in range(2021, 2027):
    summ(f"YEAR {y}", np.where(yrs == y)[0])
summ("GATE_OPEN", np.where(gate)[0])
summ("GATE_CLOSED", np.where(~gate)[0])
for k in range(0, 7):
    idx = np.where(pre == k)[0]
    if len(idx):
        print(f"PRE_N k={k} days={len(idx)} share={len(idx)/len(sig):.4f} flip_days={int(flip[idx].sum())} "
              f"flip_given_k={flip[idx].mean():.4f}")
idx = np.where(pre >= 7)[0]
print(f"PRE_N k>=7 days={len(idx)} share={len(idx)/len(sig):.4f} flip_days={int(flip[idx].sum())} flip_given_k={flip[idx].mean():.4f}")
fd = [days[sig[i]] for i in np.where(flip)[0]]
print(f"FLIP_DATES n={len(fd)} first={fd[:5]} last={fd[-5:] if fd else []}")
# independence-model cross-check (assumption-labelled): P(all pre removed)=q^pre, q=removed share
q = removed.sum() / pre.sum()
exp_flip = float(sum(q**int(k) for k in pre if k > 0))
print(f"MODEL independence q={q:.4f} expected_flip_days={exp_flip:.1f} expected_freq={exp_flip/len(sig):.4f} actual={int(flip.sum())}")
# rolling 99-length windows: does counting order flip the >=0.50 downgrade verdict?
for L_ in (60, 63):
    rp = np.convolve(exh_pre.astype(float), np.ones(L_), "valid") / L_
    rq = np.convolve(exh_post.astype(float), np.ones(L_), "valid") / L_
    verdict_flip = int(((rp >= 0.5) != (rq >= 0.5)).sum())
    print(f"ROLL L={L_} windows={len(rp)} ratio_pre_max={rp.max():.4f} ratio_post_max={rq.max():.4f} "
          f"windows_pre_ge50={int((rp >= 0.5).sum())} windows_post_ge50={int((rq >= 0.5).sum())} "
          f"verdict_flip_windows={verdict_flip} verdict_flip_share={verdict_flip/len(rp):.4f} "
          f"mean_ratio_gap={(rq-rp).mean():.4f} max_ratio_gap={(rq-rp).max():.4f}")
    vf=np.where((rp>=0.5)!=(rq>=0.5))[0]
    print(f"ROLL L={L_} verdict_flip_window_starts={[days[sig[i]] for i in vf]} "
          f"ratio_pre_at_flip={[round(float(rp[i]),4) for i in vf]} ratio_post_at_flip={[round(float(rq[i]),4) for i in vf]} "
          f"max_ratio_window_start={days[sig[int(np.argmax(rq))]]}")


# ---- 919 additions: monthly epsTTM removal share, 2026-02 rank, yearly-max composition ----
# Definition identical to 914: per signal day pre=mask candidates, removed=pre-post where
# post keeps epsTTM>=0 or missing; monthly removed_share = sum(removed)/sum(pre) over the
# month's signal days (candidate-weighted, NOT mean of daily shares). Months with pre=0 have
# undefined share and are excluded from ranking (counted separately). Estimate only, trials=0.
from collections import Counter, OrderedDict
ym_of = [days[s][:7] for s in sig]
months = list(OrderedDict.fromkeys(ym_of))  # chronological, signal-window months only
rows = []
for ym in months:
    idx = np.array([j for j, x in enumerate(ym_of) if x == ym])
    cand = int(pre[idx].sum()); rem = int(removed[idx].sum()); pst = int(post[idx].sum())
    share = rem / cand if cand else float("nan")
    # composition: distinct codes / repeats / eps of removed & kept, over candidate slots
    cc = Counter(); eps_neg = []; eps_kept = []; n_miss = 0
    for i in idx:
        c = np.where(mask[sig[i]])[0]; e = EPS[sig[i], c]
        cc.update(syms[x][-6:] for x in c)
        eps_neg.extend(e[np.isfinite(e) & (e < 0)].tolist())
        eps_kept.extend(e[np.isfinite(e) & (e >= 0)].tolist())
        n_miss += int((~np.isfinite(e)).sum())
    assert len(eps_neg) == rem and len(eps_kept) + n_miss == pst and sum(cc.values()) == cand
    rows.append(dict(ym=ym, year=int(ym[:4]), idx=idx, days=len(idx),
                     first=days[sig[idx[0]]], last=days[sig[idx[-1]]],
                     cand=cand, rem=rem, post=pst, share=share,
                     flip=int(flip[idx].sum()), flip_share=float(flip[idx].mean()),
                     gate_open=int(gate[idx].sum()), exh_pre=int(exh_pre[idx].sum()),
                     exh_post=int(exh_post[idx].sum()),
                     k_mean=float(pre[idx].mean()), k_med=float(np.median(pre[idx])),
                     k_max=int(pre[idx].max()), distinct=len(cc),
                     repeat_ge2=sum(1 for v in cc.values() if v >= 2),
                     max_repeat=max(cc.values()) if cc else 0,
                     top=",".join(f"{k}:{v}" for k, v in cc.most_common(5)),
                     kept_miss=n_miss, kept_nonneg=len(eps_kept),
                     eps_neg_med=float(np.median(eps_neg)) if eps_neg else float("nan"),
                     eps_neg_min=float(np.min(eps_neg)) if eps_neg else float("nan")))
valid = [r for r in rows if r["cand"] > 0]
zero = [r for r in rows if r["cand"] == 0]
ranked = sorted(valid, key=lambda r: (-r["share"], r["ym"]))
for pos, r in enumerate(ranked, 1):
    r["rank"] = 1 + sum(1 for x in valid if x["share"] > r["share"])  # competition rank, ties share rank
    r["pos"] = pos
feb = next(r for r in rows if r["ym"] == "2026-02")
# anchor vs 914: Feb 14d, flip 7, cand 109, removed 98, share 0.8991, nonflip share 0.8333
nf = feb["idx"][~flip[feb["idx"]]]
print(f"ANCHOR914 feb_days={feb['days']} expect=14 feb_flip={feb['flip']} expect=7 feb_cand={feb['cand']} expect=109 "
      f"feb_removed={feb['rem']} expect=98 feb_share={feb['share']:.4f} expect=0.8991 "
      f"feb_nonflip_share={removed[nf].sum()/pre[nf].sum():.4f} expect=0.8333")
print(f"MONTHS919 signal_months={len(rows)} {rows[0]['ym']}..{rows[-1]['ym']} valid_cand_gt0={len(valid)} "
      f"zero_cand_months={len(zero)} zero_list={[r['ym'] for r in zero]} "
      f"total_cand={sum(r['cand'] for r in rows)} total_removed={sum(r['rem'] for r in rows)} "
      f"pooled_share={sum(r['rem'] for r in rows)/sum(r['cand'] for r in rows):.4f}")
shares = np.array([r["share"] for r in valid])
print(f"DIST919 monthly_share n={len(valid)} min={shares.min():.4f} p10={np.percentile(shares,10):.4f} "
      f"p25={np.percentile(shares,25):.4f} med={np.median(shares):.4f} mean_unweighted={shares.mean():.4f} "
      f"p75={np.percentile(shares,75):.4f} p90={np.percentile(shares,90):.4f} p95={np.percentile(shares,95):.4f} max={shares.max():.4f}")
print(f"RANK919 ym=2026-02 share={feb['share']:.4f} rank={feb['rank']}/{len(valid)} pos={feb['pos']} "
      f"months_above={sum(1 for r in valid if r['share']>feb['share'])} months_tied={sum(1 for r in valid if r['share']==feb['share'])-1} "
      f"months_below={sum(1 for r in valid if r['share']<feb['share'])} "
      f"pctile_below_or_equal={float((shares<=feb['share']).mean()):.4f} cand={feb['cand']} removed={feb['rem']} "
      f"flip={feb['flip']}/{feb['days']} flip_share={feb['flip_share']:.4f}")
# flip-share rank as secondary descriptive (same months)
frank = 1 + sum(1 for r in valid if r["flip_share"] > feb["flip_share"])
print(f"RANK919_FLIP ym=2026-02 flip_share={feb['flip_share']:.4f} rank={frank}/{len(valid)} "
      f"months_above={sum(1 for r in valid if r['flip_share']>feb['flip_share'])}")
for r in ranked[:15]:
    print(f"TOP919 pos={r['pos']} rank={r['rank']} ym={r['ym']} share={r['share']:.4f} cand={r['cand']} removed={r['rem']} "
          f"post={r['post']} days={r['days']} {r['first']}..{r['last']} flip={r['flip']} flip_share={r['flip_share']:.4f} "
          f"gate_open={r['gate_open']} k_mean={r['k_mean']:.3f} k_med={r['k_med']:.1f} k_max={r['k_max']} distinct={r['distinct']}")
if len(ranked) > 1:
    r2 = ranked[1] if ranked[0]["ym"] == "2026-02" else ranked[0]
    print(f"GAP919 feb_share={feb['share']:.4f} next_month={r2['ym']} next_share={r2['share']:.4f} "
          f"gap_pp={(feb['share']-r2['share'])*100:.2f} next_cand={r2['cand']} next_removed={r2['rem']} "
          f"ratio={feb['share']/r2['share']:.4f}" if r2["share"] else "GAP919 next_share=0")
# robustness to small-candidate months: pre-set descriptive floors (not a search, trials=0)
for floor in (1, 10, 20, 50, 100):
    sub = [r for r in valid if r["cand"] >= floor]
    rk = 1 + sum(1 for r in sub if r["share"] > feb["share"]) if feb["cand"] >= floor else -1
    top = max(sub, key=lambda r: r["share"]) if sub else None
    print(f"THRESH919 cand_floor={floor} months={len(sub)} feb_in={int(feb['cand']>=floor)} feb_rank={rk} "
          f"top_ym={top['ym'] if top else 'none'} top_share={top['share']:.4f}" if top else f"THRESH919 cand_floor={floor} months=0")
# neighbours of 2026-02 in time
pos_feb = months.index("2026-02")
for j in range(max(0, pos_feb-2), min(len(rows), pos_feb+3)):
    r = rows[j]
    print(f"NEIGH919 ym={r['ym']} share={r['share']:.4f} rank={r.get('rank','na')}/{len(valid)} cand={r['cand']} "
          f"removed={r['rem']} days={r['days']} flip={r['flip']} flip_share={r['flip_share']:.4f}")
# yearly highest month composition (+ runner-up for gap); 2026 is Jan-Nov signal window only
for y in range(2021, 2027):
    yr = [r for r in valid if r["year"] == y]
    yr_sorted = sorted(yr, key=lambda r: (-r["share"], r["ym"]))
    top, second = yr_sorted[0], (yr_sorted[1] if len(yr_sorted) > 1 else None)
    y_cand = sum(r["cand"] for r in yr); y_rem = sum(r["rem"] for r in yr)
    print(f"YEARMAX919 year={y} months={len(yr)} pooled_share={y_rem/y_cand:.4f} year_cand={y_cand} year_removed={y_rem} "
          f"max_ym={top['ym']} max_share={top['share']:.4f} max_global_rank={top['rank']}/{len(valid)} "
          f"second_ym={second['ym'] if second else 'none'} second_share={second['share']:.4f} "
          f"gap_pp={(top['share']-second['share'])*100:.2f}" if second else f"YEARMAX919 year={y} only_one_month")
    print(f"YEARMAX_COMP919 ym={top['ym']} days={top['days']} {top['first']}..{top['last']} cand={top['cand']} removed={top['rem']} "
          f"post={top['post']} share={top['share']:.4f} flip={top['flip']} flip_share={top['flip_share']:.4f} "
          f"gate_open={top['gate_open']}/{top['days']} exh_pre={top['exh_pre']} exh_post={top['exh_post']} "
          f"k_mean={top['k_mean']:.3f} k_med={top['k_med']:.1f} k_max={top['k_max']} "
          f"distinct={top['distinct']} repeat_ge2={top['repeat_ge2']} max_repeat={top['max_repeat']} top5={top['top']} "
          f"kept_miss={top['kept_miss']} kept_nonneg={top['kept_nonneg']} "
          f"eps_neg_med={top['eps_neg_med']:.4f} eps_neg_min={top['eps_neg_min']:.4f}")
# February each year (same calendar month, descriptive seasonality check)
for r in rows:
    if r["ym"].endswith("-02"):
        print(f"FEB919 ym={r['ym']} days={r['days']} cand={r['cand']} removed={r['rem']} "
              + (f"share={r['share']:.4f} rank={r['rank']}/{len(valid)} " if r["cand"] else "share=na rank=na ")
              + f"flip={r['flip']} flip_share={r['flip_share']:.4f} gate_open={r['gate_open']} distinct={r['distinct']}")
# full monthly table (chronological) for audit
for r in rows:
    print(f"MONTH919 ym={r['ym']} days={r['days']} cand={r['cand']} removed={r['rem']} post={r['post']} "
          f"share={r['share']:.4f}" if r["cand"] else f"MONTH919 ym={r['ym']} days={r['days']} cand=0 removed=0 post=0 share=na",
          f"rank={r.get('rank','na')} flip={r['flip']} flip_share={r['flip_share']:.4f} gate_open={r['gate_open']} "
          f"k_mean={r['k_mean']:.3f} distinct={r['distinct']}")
print("DONE trials=0 estimate_only=1 rule_change=none paper_only=1 no_pass_candidate=1")
