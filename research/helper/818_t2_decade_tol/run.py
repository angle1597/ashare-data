#!/usr/bin/env python3
"""818 t=2 decade-boundary tolerance gap decomposition (descriptive, paper).

Reuses 813 pooled-t arithmetic verbatim in form. Inputs are 813/808 published
numbers at 0.5% cost: W0=303 weeks banked, Wa=520 future weeks (10y).
  W4   mu0=0.00348, t0=1.30 -> implied sd0=mu0*sqrt(303)/t0
  COLD mu0=0.00223, t0=1.40 -> implied sd0 likewise
813 boundaries: min future margin fraction f (g=1) W4 0.895 / COLD 0.789;
max future vol multiple g (f=1) W4 1.111 / COLD 1.234.
This item decomposes the tolerance gap (COLD-W4) by present t, weekly mean
mu, weekly sd. Method: 2x2 counterfactuals swapping mu and sd between the
two strategies, Shapley (average of the two sequential orders) split, which
sums exactly to the gap. Plus log decomposition of mu/sd, scale-invariance
and equal-t checks. 8 counterfactual boundary solves (4 mu/sd combos x
f/g boundaries); no parameter search, no best cell, no candidate.
Pooled t (813): mean=(W0*mu+Wa*f*mu)/(W0+Wa);
 var=[W0*sd^2+Wa*(g*sd)^2+W0*Wa/(W0+Wa)*((1-f)*mu)^2]/(W0+Wa);
 t=mean/sqrt(var/(W0+Wa)). Note t depends on mu,sd only via s=mu/sd
 (=t0/sqrt(W0)); mu and sd levels cancel except through s.
"""
import math

W0, WA = 303, 520
D = {'W4': dict(mu=0.00348, t=1.30), 'COLD': dict(mu=0.00223, t=1.40)}
for d in D.values():
    d['sd'] = d['mu'] * math.sqrt(W0) / d['t']
    d['s'] = d['mu'] / d['sd']

def pooled_t(mu, sd, f, g, wa=WA):
    wt = W0 + wa
    mean = (W0 * mu + wa * f * mu) / wt
    var = (W0 * sd**2 + wa * (g * sd)**2
           + W0 * wa / wt * ((1 - f) * mu)**2) / wt
    return mean / math.sqrt(var / wt)

def min_f(mu, sd):
    lo, hi = 0.0, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if pooled_t(mu, sd, mid, 1.0) < 2.0:
            lo = mid
        else:
            hi = mid
    return hi

def max_g(mu, sd):
    lo, hi = 0.01, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if pooled_t(mu, sd, 1.0, mid) > 2.0:
            lo = mid
        else:
            hi = mid
    return lo

for name, d in D.items():
    print(f"BASE818 {name} mu0={d['mu']:.5f} sd0={d['sd']:.5f} "
          f"s_mu_over_sd={d['s']:.5f} t0={d['t']:.2f} weeks0={W0} "
          f"min_f_10y={min_f(d['mu'], d['sd']):.3f} "
          f"max_g_10y={max_g(d['mu'], d['sd']):.3f} "
          f"(813: W4 0.895/1.111, COLD 0.789/1.234)")

w, c = D['W4'], D['COLD']
print(f"RATIO818 COLD/W4 mu={c['mu']/w['mu']:.4f} sd={c['sd']/w['sd']:.4f} "
      f"s={c['s']/w['s']:.4f} t0={c['t']/w['t']:.4f}")
print(f"LOG818 ln_s_gap={math.log(c['s']/w['s']):+.4f} "
      f"= ln_mu_gap {math.log(c['mu']/w['mu']):+.4f} "
      f"- ln_sd_gap {math.log(c['sd']/w['sd']):+.4f} "
      f"(mu part {math.log(c['mu']/w['mu']):+.4f}, "
      f"sd part {-math.log(c['sd']/w['sd']):+.4f})")

# 2x2 counterfactuals: (mu source, sd source)
combos = {}
for mname, md in D.items():
    for sname, sdd in D.items():
        mu, sd = md['mu'], sdd['sd']
        f_, g_ = min_f(mu, sd), max_g(mu, sd)
        combos[(mname, sname)] = (f_, g_)
        print(f"COMBO818 mu_from={mname} sd_from={sname} mu={mu:.5f} "
              f"sd={sd:.5f} s={mu/sd:.5f} implied_t0={mu/sd*math.sqrt(W0):.3f} "
              f"min_f={f_:.3f} max_g={g_:.3f}")

for idx, label in ((0, 'min_f'), (1, 'max_g')):
    ww = combos[('W4', 'W4')][idx]
    cw = combos[('COLD', 'W4')][idx]   # swap mu first
    wc = combos[('W4', 'COLD')][idx]   # swap sd first
    cc = combos[('COLD', 'COLD')][idx]
    gap = cc - ww
    # sequential order A: mu then sd; order B: sd then mu; Shapley = mean
    mu_a, sd_a = cw - ww, cc - cw
    sd_b, mu_b = wc - ww, cc - wc
    mu_sh, sd_sh = (mu_a + mu_b) / 2, (sd_a + sd_b) / 2
    print(f"DECOMP818 {label} gap_COLD_minus_W4={gap:+.3f} "
          f"order_mu_first mu={mu_a:+.3f} sd={sd_a:+.3f} "
          f"order_sd_first sd={sd_b:+.3f} mu={mu_b:+.3f} "
          f"shapley mu={mu_sh:+.3f} sd={sd_sh:+.3f} "
          f"shapley_sum={mu_sh+sd_sh:+.3f}")

# slack amplification vs t gap
f_w, g_w = combos[('W4', 'W4')]
f_c, g_c = combos[('COLD', 'COLD')]
print(f"SLACK818 margin_decay_tolerated W4={1-f_w:.3f} COLD={1-f_c:.3f} "
      f"ratio={(1-f_c)/(1-f_w):.3f} "
      f"vol_amplification_tolerated W4={g_w-1:.3f} COLD={g_c-1:.3f} "
      f"ratio={(g_c-1)/(g_w-1):.3f} t0_ratio={c['t']/w['t']:.4f} "
      f"elasticity_ln_slack_f_over_ln_t="
      f"{math.log((1-f_c)/(1-f_w))/math.log(c['t']/w['t']):.2f} "
      f"elasticity_ln_slack_g_over_ln_t="
      f"{math.log((g_c-1)/(g_w-1))/math.log(c['t']/w['t']):.2f}")

# checks: scale invariance (mu,sd x2 or x0.5 -> same bounds) and equal-t
for name, d in D.items():
    print(f"SCALE818 {name} x2 min_f={min_f(2*d['mu'], 2*d['sd']):.3f} "
          f"max_g={max_g(2*d['mu'], 2*d['sd']):.3f} "
          f"x0.5 min_f={min_f(0.5*d['mu'], 0.5*d['sd']):.3f} "
          f"max_g={max_g(0.5*d['mu'], 0.5*d['sd']):.3f}")
# COLD with mu rescaled so t0=1.30 (sd kept); W4 with mu rescaled to t0=1.40
mu_c_eq = c['sd'] * w['t'] / math.sqrt(W0)
mu_w_eq = w['sd'] * c['t'] / math.sqrt(W0)
print(f"EQUALT818 COLD_mu_rescaled_to_t0_1.30 mu={mu_c_eq:.5f} "
      f"min_f={min_f(mu_c_eq, c['sd']):.3f} max_g={max_g(mu_c_eq, c['sd']):.3f} "
      f"(=W4 bounds) W4_mu_rescaled_to_t0_1.40 mu={mu_w_eq:.5f} "
      f"min_f={min_f(mu_w_eq, w['sd']):.3f} max_g={max_g(mu_w_eq, w['sd']):.3f} "
      f"(=COLD bounds) residual_gap_after_equal_t=0.000")
print("DONE818 trials=8 counterfactual boundary solves (4 mu/sd combos x "
      "f/g) + scale/equal-t checks; inputs=813/808 published numbers only; "
      "descriptive decomposition only, no candidate")
