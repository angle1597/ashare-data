#!/usr/bin/env python3
"""428: W4 cross-sectional placebo.
For each W4 signal (421 frozen definition), draw same-day non-limit-up (t-1)
main-board stocks matched on t-1 price band and size proxy, compare event
mean/t. Size proxy = amt[t-1]/close[t-1] (true float market cap 未核实;
proxy is traded-share-volume-like, labelled as proxy, not market cap).
Arm A: no low-open requirement. Arm B: placebo must also open in
[0.96,0.97] of prev close on t (same low-open band as W4).
Primary caliper: price ratio within x1.5, proxy ratio within x3 (log-symmetric);
sensitivity caliper x2/x5. Calipers chosen from pool-size inspection only,
before seeing placebo returns. Arm B signals with empty pool are dropped and
W4 comparison uses the same matched subset (coverage printed).
Return: buy t open, sell en+1 close deferred while no price / sealed
limit-down proxy, exactly 421 arm A. B=5000 reps, 1 placebo per signal per
rep, with replacement across signals. Paper only. No .pkl read."""
import os, hashlib, math, time
import numpy as np, pandas as pd
t0 = time.time(); W = os.path.expanduser("~/workspace/18w-work")
B = int(os.environ.get("B", "5000")); SEED = 428000
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT = bs["amt"].astype(float)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept=panel_as_given amt_in_bs_panel=True true_float_mcap=未核实 proxy=amt/close")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
s0 = di["2021-01-04"]; e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW entry {days[s0]}..{days[e0-1]} data_cutoff={days[-1]}")
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
    PROXY = AMT / np.where(Cf > 0, Cf, np.nan)

stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_096_097"], 0)
sig = []  # (t, idx)
for t in range(max(2, s0), e0):
    a = LU[t-1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        op = O[t, cand] / Cf[t-1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]; stages["open_band_096_097"] += int(len(keep))
        sig += [(t, int(j)) for j in keep]
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items()) +
      f" signal_days={len(set(t for t,_ in sig))} signals={len(sig)}")
print("SIGNALS_BY_YEAR " + str({y: sum(1 for t, _ in sig if yrs[t] == y) for y in range(2021, 2027)}))

def entry_returns(t):
    """421 arm A return for every stock entering at t open; nan if no valid exit."""
    idx = np.arange(N); buy = O[t]
    d0 = np.full(N, t+1, dtype=int)
    for _ in range(T):
        xc = np.minimum(d0, T-1)
        bad = (d0 < T) & (~np.isfinite(O[xc, idx]) | ~np.isfinite(C[xc, idx]))
        if not bad.any(): break
        d0 = np.where(bad, d0+1, d0)
    x = d0.copy()
    for _ in range(T):
        xc = np.minimum(x, T-1)
        bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
        if not bad.any(): break
        x = np.where(bad, x+1, x)
    xc = np.minimum(x, T-1); sell = C[xc, idx]
    ok = (x < T) & (x > t) & np.isfinite(buy) & (buy > 0) & np.isfinite(sell) & (sell > 0)
    return np.where(ok, sell/np.where(buy > 0, buy, np.nan) - 1, np.nan), x

RET = {t: entry_returns(t)[0] for t in sorted(set(t for t, _ in sig))}
w4 = np.array([RET[t][j] for t, j in sig]); sig_t = np.array([t for t, _ in sig])
assert np.isfinite(w4).all()
def tstat(v, cost=0.005):
    net = v - cost
    return net.mean() / (net.std(ddof=1) / math.sqrt(len(net)))
print(f"W4_EVENT n={len(w4)} mean_gross={w4.mean():+.4f} median_gross={np.median(w4):+.4f} "
      f"win_gross={np.mean(w4>0):.3f} net05_mean={w4.mean()-0.005:+.4f} t_net05={tstat(w4):.2f} "
      f"t_gross={tstat(w4,0):.2f} net025_mean={w4.mean()-0.0025:+.4f} net10_mean={w4.mean()-0.01:+.4f} "
      + " ".join(f"{y}:mean={w4[yrs[sig_t]==y].mean():+.4f}(n={int((yrs[sig_t]==y).sum())})" for y in range(2021, 2027)))

def pools(low_open, pc, mc):
    out = []; base_sizes = []; dpr = []; dpx = []
    for t, j in sig:
        base = (main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & ~LU[t-1]
                & np.isfinite(O[t]) & (O[t] > 0) & np.isfinite(AMT[t-1]) & (AMT[t-1] > 0)
                & np.isfinite(RET[t]))
        if low_open:
            op = O[t] / Cf[t-1]; base &= (op >= 0.96) & (op <= 0.97)
        cand = np.where(base)[0]; base_sizes.append(len(cand))
        lp = np.log(Cf[t-1, cand] / Cf[t-1, j]); lm = np.log(PROXY[t-1, cand] / PROXY[t-1, j])
        keep = (np.abs(lp) <= math.log(pc)) & (np.abs(lm) <= math.log(mc))
        out.append(RET[t][cand[keep]])
        dpr.extend(np.abs(lp[keep]).tolist()); dpx.extend(np.abs(lm[keep]).tolist())
    return out, np.array(base_sizes), np.array(dpr), np.array(dpx)

def run_arm(label, low_open, pc, mc):
    pl, base_sizes, dpr, dpx = pools(low_open, pc, mc)
    sizes = np.array([len(p) for p in pl]); matched = sizes > 0
    obs = w4[matched]; obs_t = sig_t[matched]
    print(f"ARM {label} caliper_price_x{pc} caliper_proxy_x{mc} low_open={low_open} "
          f"base_pool med={np.median(base_sizes):.0f} min={base_sizes.min()} "
          f"matched_pool med={np.median(sizes[matched]):.0f} p10={np.percentile(sizes[matched],10):.0f} "
          f"min={sizes[matched].min()} coverage={matched.sum()}/{len(sig)} "
          f"match_|log_price_ratio| med={np.median(dpr):.3f} p90={np.percentile(dpr,90):.3f} "
          f"|log_proxy_ratio| med={np.median(dpx):.3f} p90={np.percentile(dpx,90):.3f}")
    rng = np.random.default_rng(SEED + (1 if low_open else 0) + (10 if pc > 1.5 else 0))
    draws = np.empty((B, int(matched.sum())))
    for i, p in enumerate([p for p, m in zip(pl, matched) if m]):
        draws[:, i] = p[rng.integers(len(p), size=B)]
    pm = draws.mean(axis=1)                       # placebo gross mean per rep
    pt = (pm - 0.005) / (draws.std(axis=1, ddof=1) / math.sqrt(draws.shape[1]))
    om, ot = obs.mean(), tstat(obs)
    p_mean = (1 + int((pm >= om).sum())) / (B + 1)
    p_t = (1 + int((pt >= ot).sum())) / (B + 1)
    print(f"PLACEBO {label} B={B} n_per_rep={draws.shape[1]} obs_mean_gross={om:+.4f} obs_net05={om-0.005:+.4f} obs_t_net05={ot:.2f} "
          f"placebo_mean_gross mean={pm.mean():+.4f} med={np.median(pm):+.4f} p5={np.percentile(pm,5):+.4f} p95={np.percentile(pm,95):+.4f} p975={np.percentile(pm,97.5):+.4f} "
          f"obs_percentile={100*np.mean(pm<om):.1f} p_one_sided={p_mean:.4f} "
          f"diff_obs_minus_placebo_med={np.median(om-pm):+.4f} "
          f"placebo_t_net05 med={np.median(pt):.2f} p95={np.percentile(pt,95):.2f} obs_t_percentile={100*np.mean(pt<ot):.1f} p_t={p_t:.4f}")
    for lab, m in (("2021-23", yrs[obs_t] <= 2023), ("2024-26", yrs[obs_t] >= 2024)):
        sm = draws[:, m].mean(axis=1)
        print(f"PLACEBO_SEG {label} {lab} n={int(m.sum())} obs_mean_gross={obs[m].mean():+.4f} "
              f"placebo_mean med={np.median(sm):+.4f} p5={np.percentile(sm,5):+.4f} p95={np.percentile(sm,95):+.4f} "
              f"obs_percentile={100*np.mean(sm<obs[m].mean()):.1f} p={(1+int((sm>=obs[m].mean()).sum()))/(B+1):.4f}")
    return pm

run_arm("A_no_lowopen", False, 1.5, 3.0)
run_arm("B_same_lowopen", True, 1.5, 3.0)
run_arm("A_no_lowopen_sens", False, 2.0, 5.0)
run_arm("B_same_lowopen_sens", True, 2.0, 5.0)
print(f"TRIALS 2 arms x 2 calipers = 4 cells, B={B} each, seed={SEED}; calipers picked on pool sizes only, before placebo returns; no parameter search on returns")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE true float market cap 未核实: proxy=amt[t-1]/close[t-1] (traded-volume-like), not market cap; "
      "matching on same day + price + proxy only (no rp60/sector matching); placebo excludes t-1 limit-up, "
      "main-board/non-ST t-1/price>=3; arm B coverage<247, W4 subset compared; draws with replacement across "
      "signals, same-day correlation not modelled, event t optimistic; auction fill/slippage at 0.96-0.97 band 未核实; "
      "exit deferral no-price/sealed-LD proxy as 421. Paper only.")
