#!/usr/bin/env python3
"""833 t=2 misread direction asymmetry composition (descriptive only).

Reuses 828 formulas/inputs exactly:
  W4   mu0=0.00348 sd0=0.04660 ; COLD mu0=0.00223 sd0=0.02773
  weeks0=303, s=mu0/sd0, r=s_COLD/s_W4 ~= 1.0769
  min_f(s,N)  = (2*sqrt(303+52N)/s - 303)/(52N)
  max_g2(s,N) = ((s*(303+52N)/2)^2 - 303)/(52N), max_g=sqrt(max_g2)
Gaps signed COLD-W4: gap_f=min_f(C)-min_f(W) (<0 at base),
gap_g=max_g(C)-max_g(W) (>0 at base).

For each perturbed strategy (W4/COLD) x end (mu/sd) x boundary
(min_f/max_g) x horizon (5/10/20y):
  delta = (true-published)/published for the single perturbed end,
  other end and other strategy fixed.
  s_factor(delta) = 1+delta (mu end) or 1/(1+delta) (sd end).
  Adverse delta_adv zeroes the gap (s_pert = s_other):
    COLD mu: 1/r-1=-7.14%   COLD sd: r-1=+7.69%
    W4   mu: r-1=+7.69%     W4   sd: 1/r-1=-7.14%
  Favourable, primary definition: same |delta| in percentage points,
    opposite sign, delta_fav=-delta_adv; report gap and expansion
    vs base gap (adverse-to-zero removes 100% of |base gap|).
  Favourable, log-symmetric check: s_factor reciprocal of adverse
    (COLD x r, W4 /r); the delta it requires is the *other* percentage
    (7.69<->7.14 swap), i.e. asymmetry is r vs 1/r in percent space
    and exactly symmetric (+-ln r) in log space.
  Slope beyond threshold: analytic d(gap)/d(delta) at delta_adv
    (= just past threshold; derivative is continuous there),
    cross-checked by central numeric difference, step h=1e-6 in delta.
    d bound/d ln s:  min_f: -2*sqrt(W)/(52N*s)
                      max_g: ((s*W/2)^2)/(52N*g)
    d ln s_pert/d delta = +1/(1+delta) (mu) or -1/(1+delta) (sd);
    gap derivative sign +1 if perturbing COLD, -1 if W4.
Descriptive only, no new candidate.
"""
import math

WEEKS0 = 303
STRAT = {
    "W4":   {"mu0": 0.00348, "sd0": 0.04660},
    "COLD": {"mu0": 0.00223, "sd0": 0.02773},
}
YEARS = [5, 10, 20]
H = 1e-6  # numeric-diff step in delta
for d in STRAT.values():
    d["s"] = d["mu0"] / d["sd0"]
R = STRAT["COLD"]["s"] / STRAT["W4"]["s"]


def bounds(s, n):
    w1, w = 52 * n, WEEKS0 + 52 * n
    min_f = (2.0 * math.sqrt(w) / s - WEEKS0) / w1
    g2 = ((s * w / 2.0) ** 2 - WEEKS0) / w1
    return min_f, (math.sqrt(g2) if g2 >= 0 else None)


def s_perturbed(name, end, delta):
    factor = (1.0 + delta) if end == "mu" else 1.0 / (1.0 + delta)
    return STRAT[name]["s"] * factor


def gap(name, end, delta, n, which):
    """which: 0=min_f gap, 1=max_g gap; signed COLD-W4."""
    other = "W4" if name == "COLD" else "COLD"
    bp = bounds(s_perturbed(name, end, delta), n)[which]
    bo = bounds(STRAT[other]["s"], n)[which]
    return (bp - bo) if name == "COLD" else (bo - bp)


def slope_analytic(name, end, delta, n, which):
    s = s_perturbed(name, end, delta)
    w1, w = 52 * n, WEEKS0 + 52 * n
    if which == 0:
        db_dlns = -2.0 * math.sqrt(w) / (w1 * s)
    else:
        g = bounds(s, n)[1]
        db_dlns = ((s * w / 2.0) ** 2) / (w1 * g)
    dlns_ddelta = (1.0 if end == "mu" else -1.0) / (1.0 + delta)
    sign = 1.0 if name == "COLD" else -1.0
    return sign * db_dlns * dlns_ddelta


def main():
    trials = 0
    for name, d in STRAT.items():
        print(f"BASE833 {name} mu0={d['mu0']:.5f} sd0={d['sd0']:.5f} "
              f"s={d['s']:.5f} weeks0={WEEKS0}")
    print(f"RATIO833 r={R:.4f} 1/r={1/R:.4f} ln_r={math.log(R):+.4f} "
          f"r-1={100*(R-1):.2f}% 1-1/r={100*(1-1/R):.2f}% "
          f"pct_gap_pp={100*((R-1)-(1-1/R)):.2f} "
          f"(r-1)/(1-1/r)={ (R-1)/(1-1/R):.4f}=r_check")
    # Percent asymmetry identity: (r-1) = r*(1-1/r); log: ln r = -ln(1/r).
    print(f"IDENT833 (r-1)-r*(1-1/r)={ (R-1)-R*(1-1/R):+.2e} "
          f"ln_r+ln_1_over_r={math.log(R)+math.log(1/R):+.2e} "
          f"ln_r_pp={100*math.log(R):.2f}log_points")

    cases = []
    for name, other in (("COLD", "W4"), ("W4", "COLD")):
        for end in ("mu", "sd"):
            # adverse: s_pert = s_other
            factor_adv = STRAT[other]["s"] / STRAT[name]["s"]  # COLD 1/r, W4 r
            delta_adv = (factor_adv - 1.0) if end == "mu" else (1.0 / factor_adv - 1.0)
            delta_fav = -delta_adv                      # same |delta|, opposite
            factor_fav = (1.0 + delta_fav) if end == "mu" else 1.0 / (1.0 + delta_fav)
            factor_logsym = 1.0 / factor_adv            # reciprocal s move
            delta_logsym = ((factor_logsym - 1.0) if end == "mu"
                            else (1.0 / factor_logsym - 1.0))
            cases.append((name, end, delta_adv, delta_fav, delta_logsym))
            print(f"THRESH833 perturb={name} end={end} "
                  f"delta_adv={100*delta_adv:+.2f}% s_factor_adv={factor_adv:.4f} "
                  f"ln_s_move_adv={math.log(factor_adv):+.4f} "
                  f"delta_fav_same_abs={100*delta_fav:+.2f}% "
                  f"s_factor_fav={factor_fav:.4f} ln_s_move_fav={math.log(factor_fav):+.4f} "
                  f"delta_fav_logsym={100*delta_logsym:+.2f}% "
                  f"s_factor_logsym={factor_logsym:.4f} "
                  f"ln_s_move_logsym={math.log(factor_logsym):+.4f}")

    for n in YEARS:
        for name, end, d_adv, d_fav, d_log in cases:
            for which, bname in ((0, "min_f"), (1, "max_g")):
                base = gap(name, end, 0.0, n, which)
                g_adv = gap(name, end, d_adv, n, which)
                g_fav = gap(name, end, d_fav, n, which)
                g_log = gap(name, end, d_log, n, which)
                exp_fav = g_fav - base
                exp_log = g_log - base
                sl = slope_analytic(name, end, d_adv, n, which)
                sl_num = (gap(name, end, d_adv + H, n, which)
                          - gap(name, end, d_adv - H, n, which)) / (2 * H)
                # adverse-direction slope: d(gap)/d(adverse progress),
                # progress measured in delta units along adverse sign.
                sl_adv_dir = sl * (1.0 if d_adv > 0 else -1.0)
                trials += 1
                print(f"CELL833 N={n}y perturb={name} end={end} bound={bname} "
                      f"base_gap={base:+.4f} delta_adv={100*d_adv:+.2f}% "
                      f"gap_at_adv={g_adv:+.6f} "
                      f"delta_fav={100*d_fav:+.2f}% gap_fav={g_fav:+.4f} "
                      f"expansion_fav={exp_fav:+.4f} "
                      f"expansion_over_abs_base={abs(exp_fav)/abs(base):.3f} "
                      f"gap_fav_logsym={g_log:+.4f} expansion_logsym={exp_log:+.4f} "
                      f"expansion_logsym_over_abs_base={abs(exp_log)/abs(base):.3f} "
                      f"slope_at_thresh_per_unit_delta={sl:+.4f} "
                      f"slope_per_pp_delta={sl/100:+.5f} "
                      f"slope_per_pp_adverse_progress={sl_adv_dir/100:+.5f} "
                      f"slope_numeric_h1e-6={sl_num:+.4f} "
                      f"slope_analytic_minus_numeric={sl-sl_num:+.2e}")
    print(f"DONE833 trials={trials} cells (2strat x 2end x 2bound x 3years); "
          f"inputs=828 published numbers only; descriptive only, no candidate")


if __name__ == "__main__":
    main()
