#!/usr/bin/env python3
"""909: 904 k>=4 flip days (8d) per-day gate/k_pre/removal-reason composition (estimate only, no rule change).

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

# ---- 909 additions: k>=4 flip days (8d) per-day composition ----
# k_pre=pre (before epsTTM<0 filter), k_post=post (after). Flip: k_pre>0, k_post==0.
# Removal reason partition per candidate (904/899 keep rule): epsTTM<0 removed;
# epsTTM>=0 kept; epsTTM missing (no PIT record) kept. Categories are exhaustive,
# so reason_other=0 by construction; any finer cause (why epsTTM<0) is NOT in data -> unverified.
vals, cnts = np.unique(pre[flip], return_counts=True)
k1 = int((pre[flip] == 1).sum()); kge4_flip = flip & (pre >= 4)
print(f"ANCHOR909 flip_days={int(flip.sum())} expect904=91 k1_flip={k1} expect904=64 "
      f"flip_gate_open={int((flip & gate).sum())} flip_gate_closed={int((flip & ~gate).sum())} expect904=48/43 "
      f"kge4_flip_days={int(kge4_flip.sum())} expect904=8")
print("FLIP_KPRE_EXACT " + " ".join(f"k={int(v)}:{int(c)}" for v, c in zip(vals, cnts)))
sel = np.where(kge4_flip)[0]
tot_cand = tot_neg = tot_miss = tot_nonneg = 0
all_eps = []
for i in sel:
    s = sig[i]; cand = np.where(mask[s])[0]; eps = EPS[s, cand]
    n_neg = int((np.isfinite(eps) & (eps < 0)).sum())
    n_miss = int((~np.isfinite(eps)).sum())
    n_nonneg = int((np.isfinite(eps) & (eps >= 0)).sum())
    n_other = int(len(cand) - n_neg - n_miss - n_nonneg)
    assert len(cand) == int(pre[i]) and n_neg == int(removed[i]) and n_miss + n_nonneg == int(post[i])
    tot_cand += len(cand); tot_neg += n_neg; tot_miss += n_miss; tot_nonneg += n_nonneg
    all_eps.extend(eps[np.isfinite(eps)].tolist())
    print(f"DAY909 date={days[s]} gate={'open' if gate[i] else 'closed'} k_pre={int(pre[i])} k_post={int(post[i])} "
          f"removed={int(removed[i])} reason_epsTTM_neg={n_neg} reason_eps_missing_kept={n_miss} "
          f"reason_eps_nonneg_kept={n_nonneg} reason_other={n_other} "
          f"eps_min={np.nanmin(eps):.4f} eps_med={np.nanmedian(eps):.4f} eps_max={np.nanmax(eps):.4f} "
          f"codes={','.join(syms[c][-6:] for c in cand)}")
all_eps = np.array(all_eps)
print(f"SUM909 days={len(sel)} gate_open={int(gate[sel].sum())} gate_closed={int((~gate[sel]).sum())} "
      f"share_of_flip91={len(sel)/int(flip.sum()):.4f} share_of_signal1430={len(sel)/len(sig):.4f} "
      f"k_pre_min={int(pre[sel].min())} k_pre_max={int(pre[sel].max())} k_pre_mean={pre[sel].mean():.3f} "
      f"k_pre_med={np.median(pre[sel]):.1f} total_candidates={tot_cand} "
      f"reason_epsTTM_neg={tot_neg} reason_eps_missing_kept={tot_miss} reason_eps_nonneg_kept={tot_nonneg} "
      f"reason_other={tot_cand - tot_neg - tot_miss - tot_nonneg}")
v2, c2 = np.unique(pre[sel], return_counts=True)
print("SUM909_KEXACT " + " ".join(f"k={int(v)}:{int(c)}" for v, c in zip(v2, c2)))
for y in range(2021, 2027):
    yy = sel[yrs[sel] == y]
    print(f"SUM909_YEAR {y} days={len(yy)} gate_open={int(gate[yy].sum()) if len(yy) else 0} "
          f"gate_closed={int((~gate[yy]).sum()) if len(yy) else 0} candidates={int(pre[yy].sum()) if len(yy) else 0}")
print(f"SUM909_EPS n={len(all_eps)} min={all_eps.min():.4f} p25={np.percentile(all_eps,25):.4f} "
      f"med={np.median(all_eps):.4f} p75={np.percentile(all_eps,75):.4f} max={all_eps.max():.4f} mean={all_eps.mean():.4f}")
den = int((pre >= 4).sum())
print(f"SUM909_DENOM kge4_signal_days={den} kge4_flip={len(sel)} flip_given_kge4={len(sel)/den:.4f} "
      f"klt4_flip={int((flip & (pre < 4)).sum())} klt4_signal_days={int((pre < 4).sum())} "
      f"flip_given_klt4_pos={int((flip & (pre < 4)).sum())/int(((pre < 4) & (pre > 0)).sum()):.4f} "
      f"klt4_pos_days={int(((pre < 4) & (pre > 0)).sum())}")
from collections import Counter
cc = Counter()
for i in sel:
    cc.update(syms[c][-6:] for c in np.where(mask[sig[i]])[0])
print(f"SUM909_CODES slots={sum(cc.values())} distinct={len(cc)} repeat_ge2={sum(1 for v in cc.values() if v>=2)} "
      f"max_repeat={max(cc.values())} top=" + ",".join(f"{k}:{v}" for k, v in cc.most_common(8)))
print(f"CHECK909 all_removed_epsTTM_neg={tot_neg == tot_cand} all_kpost_zero={bool((post[sel] == 0).all())} "
      f"finer_cause_why_eps_neg=unverified")
print("DONE trials=0 estimate_only=1 rule_change=none paper_only=1 no_pass_candidate=1")
