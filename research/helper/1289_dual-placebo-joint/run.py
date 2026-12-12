#!/usr/bin/env python3
"""1289 dual-placebo joint/familywise correction. Analytic + Gaussian-copula MC.
Inputs are ONLY the published p-values/counts from 1285/1286 output.txt (copied below).
No backtest rerun. Assumptions stated in report.md."""
import math
import numpy as np
from scipy import stats

# --- copied verbatim from 1285/1286 output.txt ---
p1 = 0.0933          # 1285 pooled add-one p, 559/6000 >= A_med 2.4721, pctile 90.68
p1_seedmed = 0.1020  # 1285 per-seed empirical p median (sensitivity)
p2 = 0.2994          # 1286 add-one p, 149/500 >= np 2.1316, pctile 70.20
n1, k1 = 6000, 559
n2, k2 = 500, 149
print(f"INPUT1289 p1_stop_pooled={p1} ({k1}/{n1}) p1_seedmed={p1_seedmed} p2_npfilter={p2} ({k2}/{n2})")
print(f"MCSE1289 naive_binomial_se_p1={math.sqrt(p1*(1-p1)/n1):.4f} se_p2={math.sqrt(p2*(1-p2)/n2):.4f} (paths share one history/seeds -> effective n smaller, true se larger, unverified)")

def fisher(a, b):
    x = -2.0 * (math.log(a) + math.log(b))
    return x, stats.chi2.sf(x, 4)

def stouffer(a, b):
    z1, z2 = stats.norm.isf(a), stats.norm.isf(b)
    z = (z1 + z2) / math.sqrt(2.0)
    return z1, z2, z, stats.norm.sf(z)

for label, a in [("primary_pooled", p1), ("sensitivity_seedmed", p1_seedmed)]:
    x, pf = fisher(a, p2)
    z1, z2, z, ps = stouffer(a, p2)
    print(f"INDEP1289 {label} fisher_X2_df4={x:.4f} fisher_p={pf:.4f} stouffer_z1={z1:.4f} z2={z2:.4f} z_comb={z:.4f} stouffer_p={ps:.4f} product_p1p2={a*p2:.4f} (product is NOT a valid combined p)")

# Familywise correction for the family of 2 primary terminal-value tests (min-p / Tippett)
pmin, pmax = min(p1, p2), max(p1, p2)
print(f"FAMILY2_1289 pmin={pmin} bonferroni={min(1,2*pmin):.4f} sidak={1-(1-pmin)**2:.4f} holm_small={min(1,2*pmin):.4f} holm_large={max(min(1,2*pmin),pmax):.4f} bh_small={min(1,2*pmin):.4f} bh_large={pmax:.4f}")
print(f"FAMILY2_1289 indep_P_at_least_one_p_le_0.05={1-0.95**2:.4f} P_both_le_0.05={0.05**2:.4f} P_min_le_pmin={1-(1-pmin)**2:.4f}")
# sensitivity: larger families (located statistics / historical search) -- Bonferroni on pmin
for m in [2, 3, 5, 10, 19, 38, 100, 15000]:
    print(f"FAMILY_SENS1289 m={m} bonferroni_pmin={min(1,m*pmin):.4f} sidak_pmin={1-(1-pmin)**m:.4f} indep_P_at_least_one_le_0.05={1-0.95**m:.4f}")

# Gaussian-copula sensitivity over unknown correlation rho between the two test statistics.
# Null: (Z1,Z2) bivariate normal corr rho; p_i = sf(Z_i). MC tail of Fisher X and min-p.
rng = np.random.default_rng(1289000)
N = 400000
x_obs, _ = fisher(p1, p2)
z1o, z2o = stats.norm.isf(p1), stats.norm.isf(p2)
for rho in [-0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 0.9, 1.0]:
    if rho == 1.0:
        z = rng.standard_normal(N); z1 = z2 = z
    else:
        a = rng.standard_normal(N); b = rng.standard_normal(N)
        z1 = a; z2 = rho * a + math.sqrt(1 - rho * rho) * b
    pp1, pp2 = stats.norm.sf(z1), stats.norm.sf(z2)
    X = -2.0 * (np.log(np.clip(pp1, 1e-300, 1)) + np.log(np.clip(pp2, 1e-300, 1)))
    print(f"COPULA1289 rho={rho:+.2f} fisher_tail_p={np.mean(X >= x_obs):.4f} "
          f"P_minp_le_{pmin}={np.mean(np.minimum(pp1, pp2) <= pmin):.4f} "
          f"P_both_exceed_obs={np.mean((z1 >= z1o) & (z2 >= z2o)):.4f} "
          f"P_at_least_one_le_0.05={np.mean(np.minimum(pp1, pp2) <= 0.05):.4f} N={N} seed=1289000")
print("NOTE1289 rho is UNVERIFIED: marginal p-values alone cannot identify correlation; same 2021-2026 history, same anchor/maskA/gate/8-slot path and overlapping pick seeds imply rho != 0 plausibly >0, magnitude unverified. Fisher/Stouffer independence p are reference only, not valid joint p.")
print("NOTE1289 estimands differ: 1285 pooled single-path distribution (6000 paths, mixes pick seeds, descriptive) vs 1286 distribution of 30-seed medians (500 reps); nulls differ (random stop timing vs random candidate removal); 1285 placebo harsher (gate-open stopped days med 150.0 vs (a) 72.5) biases p1 downward. Combined p therefore descriptive only.")
print("TRIALS1289 trials=1 joint-correction family (2 primary tests pre-specified by task) + sensitivities; 0 new backtest, 0 search, frozen unchanged; hist ~15000 param-set selection bias not removed")
print("DONE1289")
