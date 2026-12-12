#!/usr/bin/env python3
"""838 t=2 misread slope horizon-decay composition (descriptive only).

Reuses 833/828 formulas and inputs exactly (no new sample):
  W4   mu0=0.00348 sd0=0.04660 ; COLD mu0=0.00223 sd0=0.02773
  weeks0=303, s=mu0/sd0, r=s_COLD/s_W4 ~= 1.0769
  min_f(s,N)  = (2*sqrt(303+52N)/s - 303)/(52N)
  max_g2(s,N) = ((s*(303+52N)/2)^2 - 303)/(52N), max_g=sqrt(max_g2)

833 slope at the adverse threshold, per +1pp of delta (signed):
  slope = sign * (d bound/d ln s) * (d ln s_pert/d delta) / 100
  sign = +1 perturbing COLD, -1 perturbing W4
  d min_f/d ln s = -2*sqrt(W)/(52N*s),        W = 303+52N
  d max_g/d ln s = ((s*W/2)^2)/(52N*g) = A/sqrt(52N*(A-303)), A=(s*W/2)^2
  d ln s_pert/d delta = +1/(1+delta) (mu) or -1/(1+delta) (sd)
At the threshold s_pert = s_other (=: s*) and 1/(1+delta_adv) is
r (the -7.14% group) or 1/r (the +7.69% group), independent of N.
Hence every horizon-decay ratio of |slope| equals the decay ratio of
|d bound/d ln s| alone; the end (mu/sd) only rescales the level.

This item: decay ratios 10y/5y, 20y/10y, 20y/5y for all
2 strategies x 2 ends x 2 boundaries, the min_f-vs-max_g slope
difference/ratio per year, exact factor decomposition of the decay,
and the continuous-N crossover where |max_g slope| = |min_f slope|
(formula reading only). Slopes are cross-checked cell by cell against
the 833 published table. Descriptive only, no new candidate.
"""
import math

WEEKS0 = 303
STRAT = {
    "W4":   {"mu0": 0.00348, "sd0": 0.04660},
    "COLD": {"mu0": 0.00223, "sd0": 0.02773},
}
YEARS = [5, 10, 20]
for d in STRAT.values():
    d["s"] = d["mu0"] / d["sd0"]
R = STRAT["COLD"]["s"] / STRAT["W4"]["s"]
OTHER = {"COLD": "W4", "W4": "COLD"}

# 833 published slope_per_pp_delta (signed), for cell-by-cell check.
S833 = {
    (5, "COLD", "mu", "min_f"): -0.02632, (5, "COLD", "mu", "max_g"): +0.02504,
    (5, "COLD", "sd", "min_f"): +0.02270, (5, "COLD", "sd", "max_g"): -0.02159,
    (5, "W4", "mu", "min_f"): +0.02108,   (5, "W4", "mu", "max_g"): -0.02039,
    (5, "W4", "sd", "min_f"): -0.02444,   (5, "W4", "sd", "max_g"): +0.02365,
    (10, "COLD", "mu", "min_f"): -0.01591, (10, "COLD", "mu", "max_g"): +0.01761,
    (10, "COLD", "sd", "min_f"): +0.01372, (10, "COLD", "sd", "max_g"): -0.01519,
    (10, "W4", "mu", "min_f"): +0.01274,   (10, "W4", "mu", "max_g"): -0.01585,
    (10, "W4", "sd", "min_f"): -0.01478,   (10, "W4", "sd", "max_g"): +0.01837,
    (20, "COLD", "mu", "min_f"): -0.01016, (20, "COLD", "mu", "max_g"): +0.01786,
    (20, "COLD", "sd", "min_f"): +0.00876, (20, "COLD", "sd", "max_g"): -0.01540,
    (20, "W4", "mu", "min_f"): +0.00814,   (20, "W4", "mu", "max_g"): -0.01643,
    (20, "W4", "sd", "min_f"): -0.00944,   (20, "W4", "sd", "max_g"): +0.01905,
}


def db_dlns_abs(s, n, bound):
    """|d bound/d ln s| at s (n may be continuous for crossover)."""
    w = WEEKS0 + 52 * n
    if bound == "min_f":
        return 2.0 * math.sqrt(w) / (52 * n * s)
    a = (s * w / 2.0) ** 2
    return a / math.sqrt(52 * n * (a - WEEKS0))


def delta_adv(name, end):
    factor = STRAT[OTHER[name]]["s"] / STRAT[name]["s"]  # COLD 1/r, W4 r
    return (factor - 1.0) if end == "mu" else (1.0 / factor - 1.0)


def slope_pp(name, end, n, bound):
    """Signed 833 slope per +1pp delta at the adverse threshold."""
    s_star = STRAT[OTHER[name]]["s"]
    db = db_dlns_abs(s_star, n, bound)
    if bound == "min_f":
        db = -db
    dlns = (1.0 if end == "mu" else -1.0) / (1.0 + delta_adv(name, end))
    sign = 1.0 if name == "COLD" else -1.0
    return sign * db * dlns / 100.0


def main():
    trials = 0
    for name, d in STRAT.items():
        print(f"BASE838 {name} mu0={d['mu0']:.5f} sd0={d['sd0']:.5f} "
              f"s={d['s']:.5f} weeks0={WEEKS0}")
    print(f"RATIO838 r={R:.4f} 1/r={1/R:.4f} r^2={R**2:.4f} 1/r^2={1/R**2:.4f}")

    mag = {}  # (name,end,bound) -> {N: |slope_pp|}
    max_check = 0.0
    for name in ("COLD", "W4"):
        for end in ("mu", "sd"):
            d_adv = delta_adv(name, end)
            factor = 1.0 / (1.0 + d_adv)  # r or 1/r, N-independent
            for bound in ("min_f", "max_g"):
                mag[(name, end, bound)] = {}
                for n in YEARS:
                    sl = slope_pp(name, end, n, bound)
                    mag[(name, end, bound)][n] = abs(sl)
                    chk = abs(round(sl, 5) - S833[(n, name, end, bound)])
                    max_check = max(max_check, chk)
                    trials += 1
                    print(f"SLOPE838 N={n}y perturb={name} end={end} bound={bound} "
                          f"delta_adv={100*d_adv:+.2f}% s_star={STRAT[OTHER[name]]['s']:.5f} "
                          f"abs_db_dlns={db_dlns_abs(STRAT[OTHER[name]]['s'], n, bound):.4f} "
                          f"delta_factor={factor:.4f} "
                          f"slope_per_pp={sl:+.5f} abs_slope_per_pp={abs(sl):.5f} "
                          f"check_vs_833={chk:.1e}")
    print(f"CHECK838 max_abs_diff_vs_833_published_rounded={max_check:.1e} "
          f"cells={trials}")

    # Decay ratios per series (each step is a horizon doubling).
    decay = {}
    for (name, end, bound), m in mag.items():
        d1, d2, d3 = m[10] / m[5], m[20] / m[10], m[20] / m[5]
        decay[(name, end, bound)] = (d1, d2, d3)
        print(f"DECAY838 perturb={name} end={end} bound={bound} "
              f"abs_slope_5y={m[5]:.5f} 10y={m[10]:.5f} 20y={m[20]:.5f} "
              f"ratio_10_over_5={d1:.4f} ({100*(d1-1):+.1f}%) "
              f"ratio_20_over_10={d2:.4f} ({100*(d2-1):+.1f}%) "
              f"ratio_20_over_5={d3:.4f} ({100*(d3-1):+.1f}%)")

    # Collapse check: decay depends only on (bound) for min_f and only
    # on (perturbed strategy, bound) for max_g; end never matters.
    groups = {
        "min_f_all4": [decay[k] for k in decay if k[2] == "min_f"],
        "max_g_COLD": [decay[k] for k in decay if k[2] == "max_g" and k[0] == "COLD"],
        "max_g_W4": [decay[k] for k in decay if k[2] == "max_g" and k[0] == "W4"],
    }
    for gname, rows in groups.items():
        spread = max(max(r[i] for r in rows) - min(r[i] for r in rows)
                     for i in range(3))
        print(f"COLLAPSE838 group={gname} series={len(rows)} "
              f"max_spread_of_decay_ratios={spread:.2e}")

    # Exact factor decomposition of |d bound/d ln s| decay.
    for name in ("COLD", "W4"):
        s_star = STRAT[OTHER[name]]["s"]
        for n1, n2 in ((5, 10), (10, 20), (5, 20)):
            w1, w2 = WEEKS0 + 52 * n1, WEEKS0 + 52 * n2
            a1, a2 = (s_star * w1 / 2) ** 2, (s_star * w2 / 2) ** 2
            f_min = math.sqrt(w2 / w1) * (n1 / n2)
            f_max = (a2 / a1) * math.sqrt(n1 * (a1 - WEEKS0)
                                          / (n2 * (a2 - WEEKS0)))
            print(f"FACTOR838 perturb={name} s_star={s_star:.5f} "
                  f"{n1}y_to_{n2}y W {w1}->{w2} A {a1:.1f}->{a2:.1f} "
                  f"min_f_factor=sqrt(W2/W1)*(N1/N2)="
                  f"{math.sqrt(w2/w1):.4f}*{n1/n2:.4f}={f_min:.4f} "
                  f"max_g_factor=(A2/A1)*sqrt(N1(A1-303)/(N2(A2-303)))="
                  f"{a2/a1:.4f}*{math.sqrt(n1*(a1-WEEKS0)/(n2*(a2-WEEKS0))):.4f}"
                  f"={f_max:.4f}")

    # min_f vs max_g within same strategy/end/year (end cancels in ratio).
    for name in ("COLD", "W4"):
        for end in ("mu", "sd"):
            for n in YEARS:
                lo = mag[(name, end, "min_f")][n]
                hi = mag[(name, end, "max_g")][n]
                print(f"BOUND838 N={n}y perturb={name} end={end} "
                      f"abs_slope_min_f={lo:.5f} abs_slope_max_g={hi:.5f} "
                      f"max_g_minus_min_f={hi-lo:+.5f} "
                      f"max_g_over_min_f={hi/lo:.4f}")

    # Level rescaling by end (same strategy/bound/year): mu/sd ratio.
    for name in ("COLD", "W4"):
        for bound in ("min_f", "max_g"):
            ratios = [mag[(name, "mu", bound)][n] / mag[(name, "sd", bound)][n]
                      for n in YEARS]
            print(f"END838 perturb={name} bound={bound} "
                  f"mu_over_sd_slope_ratio=" +
                  ",".join(f"{x:.4f}" for x in ratios) +
                  f" (r^2={R**2:.4f} if COLD, 1/r^2={1/R**2:.4f} if W4)")

    # Continuous-N crossover |max_g slope| = |min_f slope| per strategy
    # (end factor cancels; formula reading between the 5y/10y grid only).
    for name in ("COLD", "W4"):
        s_star = STRAT[OTHER[name]]["s"]

        def ratio(n):
            return (db_dlns_abs(s_star, n, "max_g")
                    / db_dlns_abs(s_star, n, "min_f"))
        lo, hi = 5.0, 10.0
        assert ratio(lo) < 1.0 < ratio(hi)
        for _ in range(80):
            mid = (lo + hi) / 2
            if ratio(mid) < 1.0:
                lo = mid
            else:
                hi = mid
        print(f"CROSS838 perturb={name} s_star={s_star:.5f} "
              f"crossover_N_years={(lo+hi)/2:.2f} "
              f"ratio_at_5y={ratio(5):.4f} ratio_at_10y={ratio(10):.4f} "
              f"ratio_at_20y={ratio(20):.4f}")

    print(f"DONE838 trials={trials} slope cells (2strat x 2end x 2bound "
          f"x 3years) + 8 decay series; inputs=833/828 published numbers "
          f"only; descriptive only, no candidate")


if __name__ == "__main__":
    main()
