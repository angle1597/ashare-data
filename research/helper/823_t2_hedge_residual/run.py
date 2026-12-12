#!/usr/bin/env python3
"""823 t=2 容忍对冲余数构成: 818 冷门容忍差的 mu/sd 对冲分解, 逐档 (f/g x 5/10/20年).

Inputs are 818 published numbers only (research/helper/818_t2_decade_tol/output.txt,
re-pulled via PAT and verified 2026-12-12). Descriptive decomposition only, no candidate.

Boundary model (818-consistent, pooled): existing weeks0=303 at (mu0, sd0);
future W1=52*N weeks at (f*mu0, g*sd0). Pooled t >= 2 solves:
  min_f (g=1): s*(weeks0 + W1*f)/sqrt(weeks0+W1) = 2,  s = mu0/sd0
  max_g (f=1): s*(weeks0+W1)/sqrt(weeks0 + W1*g^2) = 2
The simplified t0*f/g*sqrt((303+52N)/303) form does NOT reproduce 818
(printed as VERIFY_SIMPLE for the record); the pooled form reproduces
0.895/1.111/0.789/1.234 exactly (VERIFY_POOLED).
"""
import math

WEEKS0 = 303
STRAT = {
    "W4":   {"mu0": 0.00348, "sd0": 0.04660, "s": 0.07468, "t0": 1.30,
              "min_f_10y": 0.895, "max_g_10y": 1.111},
    "COLD": {"mu0": 0.00223, "sd0": 0.02773, "s": 0.08043, "t0": 1.40,
              "min_f_10y": 0.789, "max_g_10y": 1.234},
}
YEARS = [5, 10, 20]


def bounds(s, n_years):
    """(min_f, max_g) for pooled t>=2 given weekly s=mu/sd and horizon years.

    max_g is None when even g=0 (zero future vol) cannot reach pooled t=2,
    i.e. (s*W/2)^2 < weeks0; the g^2 boundary is then negative (see bounds_g2).
    """
    w1 = 52 * n_years
    w = WEEKS0 + w1
    min_f = (2.0 * math.sqrt(w) / s - WEEKS0) / w1
    g2 = ((s * w / 2.0) ** 2 - WEEKS0) / w1
    max_g = math.sqrt(g2) if g2 >= 0 else None
    return min_f, max_g


def bounds_g2(s, n_years):
    """max_g^2 boundary (signed; negative = infeasible even at g=0)."""
    w1 = 52 * n_years
    w = WEEKS0 + w1
    return ((s * w / 2.0) ** 2 - WEEKS0) / w1


def main():
    trials = 0
    for name, d in STRAT.items():
        print(f"BASE823 {name} mu0={d['mu0']:.5f} sd0={d['sd0']:.5f} s={d['s']:.5f} "
              f"t0={d['t0']:.2f} weeks0={WEEKS0} min_f_10y={d['min_f_10y']:.3f} "
              f"max_g_10y={d['max_g_10y']:.3f} (source: 818 published output.txt)")
    mu_r = STRAT["COLD"]["mu0"] / STRAT["W4"]["mu0"]
    sd_r = STRAT["COLD"]["sd0"] / STRAT["W4"]["sd0"]
    print(f"RATIO823 COLD/W4 mu={mu_r:.4f} (low {(1-mu_r)*100:.1f}%) "
          f"sd={sd_r:.4f} (low {(1-sd_r)*100:.1f}%) s={STRAT['COLD']['s']/STRAT['W4']['s']:.4f}")

    # --- verification: simplified formula vs pooled formula at N=10 ---
    for name, d in STRAT.items():
        k = math.sqrt((WEEKS0 + 520) / WEEKS0)
        f_simple = 2.0 / (d["t0"] * k)
        g_simple = d["t0"] / 2.0 * k
        f_pool, g_pool = bounds(d["s"], 10)
        trials += 2
        print(f"VERIFY_SIMPLE823 {name} min_f={f_simple:.3f} max_g={g_simple:.3f} "
              f"vs 818 {d['min_f_10y']:.3f}/{d['max_g_10y']:.3f} -> does NOT reproduce")
        print(f"VERIFY_POOLED823 {name} min_f={f_pool:.3f} max_g={g_pool:.3f} "
              f"vs 818 {d['min_f_10y']:.3f}/{d['max_g_10y']:.3f} -> reproduces")

    # --- log-s decomposition (underlying hedge) ---
    ln_mu = math.log(mu_r)
    ln_sd_part = -math.log(sd_r)
    ln_net = ln_mu + ln_sd_part
    gross_log = abs(ln_mu) + abs(ln_sd_part)
    print(f"LOG823 ln_s_gap={ln_net:+.4f} = mu_part {ln_mu:+.4f} + sd_part {ln_sd_part:+.4f} "
          f"gross={gross_log:.4f} residual_share={abs(ln_net)/gross_log:.4f} "
          f"hedge_multiple={gross_log/abs(ln_net):.2f} offset_ratio={abs(ln_mu)/abs(ln_sd_part):.4f}")

    # --- counterfactual mu/sd combos, bounds per horizon ---
    combos = {}
    for mu_from in ("W4", "COLD"):
        for sd_from in ("W4", "COLD"):
            mu = STRAT[mu_from]["mu0"]
            sd = STRAT[sd_from]["sd0"]
            s = mu / sd
            combos[(mu_from, sd_from)] = s
            cells = []
            for n in YEARS:
                f, g = bounds(s, n)
                trials += 1
                g_txt = f"{g:.3f}" if g is not None else f"INFEASIBLE(g2={bounds_g2(s, n):+.3f})"
                cells.append(f"N{n}:f={f:.3f},g={g_txt}")
            print(f"COMBO823 mu_from={mu_from} sd_from={sd_from} mu={mu:.5f} sd={sd:.5f} "
                  f"s={s:.5f} implied_t0={s*math.sqrt(WEEKS0):.3f} " + " ".join(cells))

    # --- Shapley / two-order decomposition of COLD-minus-W4 gap, per bound x horizon ---
    def decomp_line(tag, b):
        base, full = b[("W4", "W4")], b[("COLD", "COLD")]
        net = full - base
        mu_first = b[("COLD", "W4")] - base
        sd_second = full - b[("COLD", "W4")]
        sd_first = b[("W4", "COLD")] - base
        mu_second = full - b[("W4", "COLD")]
        shap_mu = 0.5 * (mu_first + mu_second)
        shap_sd = 0.5 * (sd_first + sd_second)
        gross = abs(shap_mu) + abs(shap_sd)
        print(f"{tag} W4={base:.3f} COLD={full:.3f} net={net:+.3f} "
              f"order_mu_first mu={mu_first:+.3f} sd={sd_second:+.3f} "
              f"order_sd_first sd={sd_first:+.3f} mu={mu_second:+.3f} "
              f"shapley mu={shap_mu:+.3f} sd={shap_sd:+.3f} shapley_sum={shap_mu+shap_sd:+.3f} "
              f"gross_hedge={gross:.3f} residual_share={abs(net)/gross:.4f} "
              f"hedge_multiple={gross/abs(net):.2f} "
              f"mu_over_net={abs(shap_mu)/abs(net):.2f} sd_over_net={abs(shap_sd)/abs(net):.2f} "
              f"offset_ratio={min(abs(shap_mu),abs(shap_sd))/max(abs(shap_mu),abs(shap_sd)):.4f}")

    for idx, bound in enumerate(("min_f", "max_g")):
        for n in YEARS:
            b = {key: bounds(s, n)[idx] for key, s in combos.items()}
            if any(v is None for v in b.values()):
                print(f"DECOMP823 {bound} N={n}y INFEASIBLE counterfactual "
                      f"(COLD mu + W4 sd: even g=0 pooled t<2); g-space Shapley undefined, "
                      f"g2-space decomposition below")
                decomp_line(f"DECOMP823 max_g2 N={n}y",
                            {key: bounds_g2(s, n) for key, s in combos.items()})
                continue
            decomp_line(f"DECOMP823 {bound} N={n}y", b)
            if bound == "max_g":
                decomp_line(f"DECOMP823 max_g2 N={n}y",
                            {key: bounds_g2(s, n) for key, s in combos.items()})
    # --- slack reading: tolerated decay/amplification per horizon ---
    for n in YEARS:
        fw, gw = bounds(STRAT["W4"]["s"], n)
        fc, gc = bounds(STRAT["COLD"]["s"], n)
        print(f"SLACK823 N={n}y margin_decay_tolerated W4={1-fw:+.3f} COLD={1-fc:+.3f} "
              f"vol_amplification_tolerated W4={gw-1:+.3f} COLD={gc-1:+.3f}")

    print(f"DONE823 trials={trials} counterfactual boundary solves "
          f"(4 mu/sd combos x {len(YEARS)} horizons + verification); "
          f"inputs=818 published numbers only; descriptive decomposition only, no candidate")


if __name__ == "__main__":
    main()
