#!/usr/bin/env python3
"""813 t=2 gap sensitivity to margin decay / volatility amplification.

Descriptive arithmetic only, paper only, no orders, no candidate, no tuning.
Inputs are 808 published numbers verbatim (PAT-verified 2026-12-12, status 200,
identical to local helper-808), which rest on 803 at 0.5% cost:
  W4   weekly mean mu0=0.00348, t=1.30, weeks W0=303 -> implied sd0
  COLD weekly mean mu0=0.00223, t=1.40, weeks W0=303 -> implied sd0
808 said: if future margin/vol continue exactly, t=2 needs +414.2wk (7.96y)
W4 / +315.4wk (6.06y) COLD. This item asks how that wait changes if the
FUTURE margin decays and/or future volatility amplifies. Past 303 weeks are
banked at (mu0, sd0); only future weeks change. Scenario grid fixed in
advance (not searched, no best cell picked):
  f = future weekly mean / mu0  in {1.00, 0.90, 0.75, 0.50, 0.25, 0.00}
  g = future weekly sd   / sd0  in {1.00, 1.25, 1.50, 2.00}
  6 x 4 = 24 cells per strategy, 48 cells total = trial count of this item.
Pooled t after adding Wa future weeks (moment arithmetic, iid within each
segment; between-segment mean shift included in pooled variance):
  mean = (W0*mu0 + Wa*f*mu0) / (W0+Wa)
  var  = [W0*sd0^2 + Wa*(g*sd0)^2
          + W0*Wa/(W0+Wa) * ((1-f)*mu0)^2] / (W0+Wa)
  t    = mean / sqrt(var/(W0+Wa))
Solve t=2 for Wa by bisection. f=0 never reaches t=2 (pooled mean dilutes
to 0, t -> 0); f<0 likewise (not in grid). Also reports pooled t after
+5y/+10y per cell and two pre-stated boundaries per strategy (minimum f to
reach t=2 within +10y at g=1; maximum g within +10y at f=1) -- derived
from the same formula, not extra parameter search.
All scenario values are assumptions (未核实), not forecasts.
"""
import math

W0 = 303
D = {
    'W4':   dict(mu=0.00348, t=1.30),
    'COLD': dict(mu=0.00223, t=1.40),
}
FS = (1.00, 0.90, 0.75, 0.50, 0.25, 0.00)
GS = (1.00, 1.25, 1.50, 2.00)

def pooled_t(mu, sd, f, g, wa):
    wt = W0 + wa
    mean = (W0 * mu + wa * f * mu) / wt
    var = (W0 * sd**2 + wa * (g * sd)**2
           + W0 * wa / wt * ((1 - f) * mu)**2) / wt
    return mean / math.sqrt(var / wt)

def weeks_to_t2(mu, sd, f, g):
    if f <= 0:
        return None  # never: pooled mean -> 0
    lo, hi = 0.0, 1.0
    while pooled_t(mu, sd, f, g, hi) < 2.0:
        hi *= 2
        if hi > 1e9:
            return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if pooled_t(mu, sd, f, g, mid) < 2.0:
            lo = mid
        else:
            hi = mid
    return hi

for name, d in D.items():
    mu, t0 = d['mu'], d['t']
    sd = mu * math.sqrt(W0) / t0
    base = weeks_to_t2(mu, sd, 1.0, 1.0)
    print(f"BASE813 {name} cost=0.50% mu0={mu:.5f} t0={t0:.2f} weeks0={W0} "
          f"implied_sd0={sd:.5f} check_f1g1_weeks_add={base:.1f} "
          f"years_add={base/52:.2f} (808: W4 414.2wk/7.96y, COLD 315.4wk/6.06y)")
    for f in FS:
        for g in GS:
            wa = weeks_to_t2(mu, sd, f, g)
            t5 = pooled_t(mu, sd, f, g, 5 * 52)
            t10 = pooled_t(mu, sd, f, g, 10 * 52)
            if wa is None:
                print(f"CELL813 {name} f={f:.2f} g={g:.2f} weeks_add=never "
                      f"years_add=never t_after_5y={t5:.3f} t_after_10y={t10:.3f}")
            else:
                print(f"CELL813 {name} f={f:.2f} g={g:.2f} weeks_add={wa:.1f} "
                      f"years_add={wa/52:.2f} years_vs_base={wa/base:.2f} "
                      f"t_after_5y={t5:.3f} t_after_10y={t10:.3f}")
    # pre-stated boundaries: reach t=2 within +10y (520 future weeks)
    lo, hi = 0.0, 2.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if pooled_t(mu, sd, mid, 1.0, 520) < 2.0:
            lo = mid
        else:
            hi = mid
    print(f"BOUND813 {name} min_f_for_t2_within_10y_at_g1={hi:.3f}")
    lo, hi = 0.1, 5.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if pooled_t(mu, sd, 1.0, mid, 520) > 2.0:
            lo = mid
        else:
            hi = mid
    print(f"BOUND813 {name} max_g_for_t2_within_10y_at_f1={lo:.3f}")
print("DONE813 trials=48 scenario cells (6 f x 4 g x 2 strategies, grid fixed "
      "in advance, no best cell picked); inputs=808/803 published numbers only; "
      "past 303wk banked, only future decays/amplifies; descriptive only")
