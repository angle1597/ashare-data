#!/usr/bin/env python3
"""828 t=2 residual misread tolerance, per horizon x strategy x single end.

Question: 823 found the COLD-vs-W4 tolerance gap is a 6.6-7.7% residual
after mu drag and sd relief hedge ~93%. How large a single-end relative
misread of mu0 OR sd0 (one strategy only, other strategy and other end
fixed) exactly swallows (zeroes) the tolerance gap, per horizon 5/10/20y?

Inputs: 823/818 published numbers only (re-pulled via PAT 2026-12-12):
  W4   mu0=0.00348 sd0=0.04660 s_pub=0.07468 t0=1.30
  COLD mu0=0.00223 sd0=0.02773 s_pub=0.08043 t0=1.40, weeks0=303
Here s is derived as mu0/sd0 for internal consistency (COLD 0.08042 vs
published rounded 0.08043; ratio diff 0.01pp, printed below).

Pooled boundary model (818/823): existing 303 weeks at (mu0,sd0), future
52N weeks at (f*mu0, g*sd0), pooled t>=2:
  min_f(s,N) = (2*sqrt(303+52N)/s - 303)/(52N)          [g=1]
  max_g2(s,N)= ((s*(303+52N)/2)^2 - 303)/(52N), g=sqrt  [f=1]
Both bounds depend on (mu0,sd0) ONLY through s=mu0/sd0, min_f strictly
decreasing in s, max_g strictly increasing in s. Hence gap=0 iff the
perturbed strategy's s equals the other strategy's s, for every N and
for both bounds. With r = s_COLD/s_W4 > 1, adverse single-end misreads
(delta = (true-published)/published) that exactly zero the gap:
  COLD mu: delta = 1/r - 1  (<0, published mu overstates)
  COLD sd: delta = r - 1    (>0, published sd understates)
  W4   mu: delta = r - 1    (>0, published mu understates)
  W4   sd: delta = 1/r - 1  (<0, published sd overstates)
Beyond the threshold the gap sign reverses. Descriptive only.
"""
import math

WEEKS0 = 303
STRAT = {
    "W4":   {"mu0": 0.00348, "sd0": 0.04660, "s_pub": 0.07468, "t0": 1.30},
    "COLD": {"mu0": 0.00223, "sd0": 0.02773, "s_pub": 0.08043, "t0": 1.40},
}
YEARS = [5, 10, 20]
for d in STRAT.values():
    d["s"] = d["mu0"] / d["sd0"]


def bounds(s, n):
    w1, w = 52 * n, WEEKS0 + 52 * n
    min_f = (2.0 * math.sqrt(w) / s - WEEKS0) / w1
    g2 = ((s * w / 2.0) ** 2 - WEEKS0) / w1
    return min_f, (math.sqrt(g2) if g2 >= 0 else None)


def main():
    trials = 0
    for name, d in STRAT.items():
        print(f"BASE828 {name} mu0={d['mu0']:.5f} sd0={d['sd0']:.5f} "
              f"s_derived={d['s']:.5f} s_pub823={d['s_pub']:.5f} t0={d['t0']:.2f} weeks0={WEEKS0}")
    r = STRAT["COLD"]["s"] / STRAT["W4"]["s"]
    r_pub = STRAT["COLD"]["s_pub"] / STRAT["W4"]["s_pub"]
    print(f"RATIO828 s_COLD/s_W4 derived={r:.4f} published_s={r_pub:.4f} "
          f"ln_r={math.log(r):+.4f} (823 LOG ln_s_gap=+0.0741) "
          f"r-1={100*(r-1):.2f}% 1-1/r={100*(1-1/r):.2f}%")

    # Reconcile gaps with 823 DECOMP net values before perturbing.
    for n in YEARS:
        fw, gw = bounds(STRAT["W4"]["s"], n)
        fc, gc = bounds(STRAT["COLD"]["s"], n)
        trials += 1
        print(f"GAP828 N={n}y min_f W4={fw:.3f} COLD={fc:.3f} net={fc-fw:+.3f} "
              f"max_g W4={gw:.3f} COLD={gc:.3f} net={gc-gw:+.3f} "
              f"(823 nets: f -0.174/-0.105/-0.067, g +0.167/+0.124/+0.127)")

    # Four adverse single-end cases: (perturbed strategy, end, delta, threshold value)
    cases = []
    for name, other in (("COLD", "W4"), ("W4", "COLD")):
        d, s_target = STRAT[name], STRAT[other]["s"]
        mu_star = s_target * d["sd0"]          # mu that makes s = s_target
        sd_star = d["mu0"] / s_target          # sd that makes s = s_target
        cases.append((name, "mu", mu_star / d["mu0"] - 1, d["mu0"], mu_star))
        cases.append((name, "sd", sd_star / d["sd0"] - 1, d["sd0"], sd_star))

    for name, end, delta, published, star in cases:
        print(f"THRESH828 perturb={name} end={end} published={published:.5f} "
              f"zero_gap_value={star:.5f} delta_true_vs_published={100*delta:+.2f}% "
              f"abs_change={star-published:+.5f}")

    # Per horizon x case: verify gap is exactly zero at threshold, and
    # sign-reversed at 1.5x the adverse delta (direction check).
    for n in YEARS:
        for name, end, delta, published, star in cases:
            other = "W4" if name == "COLD" else "COLD"
            d = dict(STRAT[name])
            d[end + "0"] = star
            s_pert = d["mu0"] / d["sd0"]
            f_p, g_p = bounds(s_pert, n)
            f_o, g_o = bounds(STRAT[other]["s"], n)
            # gap signed as COLD minus W4
            sign = 1 if name == "COLD" else -1
            gap_f = sign * (f_p - f_o)
            gap_g = sign * (g_p - g_o)
            d2 = dict(STRAT[name])
            d2[end + "0"] = published * (star / published) ** 1.5  # 1.5x in log terms
            f_p2, g_p2 = bounds(d2["mu0"] / d2["sd0"], n)
            gap_f_15 = sign * (f_p2 - f_o)
            gap_g_15 = sign * (g_p2 - g_o)
            trials += 1
            print(f"MISREAD828 N={n}y perturb={name} end={end} "
                  f"delta={100*delta:+.2f}% gap_f_at_thresh={gap_f:+.6f} "
                  f"gap_g_at_thresh={gap_g:+.6f} "
                  f"gap_f_at_1.5x={gap_f_15:+.3f} gap_g_at_1.5x={gap_g_15:+.3f}")

    # Why horizon-invariant despite gap size varying: local sensitivity
    # d(min_f)/d(ln s) and d(max_g)/d(ln s) scale with the gap itself.
    for n in YEARS:
        w1, w = 52 * n, WEEKS0 + 52 * n
        for name in ("W4", "COLD"):
            s = STRAT[name]["s"]
            df_dlns = -2.0 * math.sqrt(w) / (w1 * s)
            _, g = bounds(s, n)
            dg2_dlns = 2.0 * ((s * w / 2.0) ** 2) / w1
            dg_dlns = dg2_dlns / (2.0 * g)
            print(f"SENS828 N={n}y {name} d_min_f/d_ln_s={df_dlns:+.3f} "
                  f"d_max_g/d_ln_s={dg_dlns:+.3f}")
    print(f"DONE828 trials={trials} gap reconciliations + threshold verifications; "
          f"inputs=823/818 published numbers only; descriptive only, no candidate")


if __name__ == "__main__":
    main()
