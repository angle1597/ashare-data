#!/usr/bin/env python3
"""808 weekly t=2 margin-gap decomposition (descriptive only, paper only).
Inputs are 803 published numbers verbatim (PAT-verified report/output, identical
to local helper-803): at 0.5% cost, weekly mean uplift needed for t=2 is
W4 1.538x / COLD 1.429x. This item decomposes that gap into three arithmetic
channels -- trade count / week count / per-trade margin -- and asks whether
adding sample can close it. No panel rerun, no new parameters, no search.

Identities used (all assumptions 未核实, stated in report):
  t = mu_w / (sd_w/sqrt(W));  uplift = 2/t.
  Weeks channel: mu,sd fixed -> t ~ sqrt(W), need W x uplift^2.
  Trades channel: iid identical trades -> t ~ sqrt(N), need N x uplift^2
    (optimistic lower bound; correlated trades need more).
  Margin channel: W,sd fixed -> mu_w x uplift; per-trade accounting unit
    c = mu_w*W/N (weekly-excess units per trade, NOT per-trade PnL).
  Trades and weeks are not independent: N = rate x W at constant rate.
"""
import math

WEEKS = 303          # 803: 303 ISO weeks
DAYS = 1431          # 803: 1431 return days
D = {
 # 803 verbatim at 0.5% cost: weekly mean, required mean, t, trades median,
 # gross per-trade mean/median; W4 signals/signal-days; COLD slots/hold days
 'W4':   dict(mu=0.00348, req=0.00535, t=1.30, n=150,
              gross_mean=0.01463, gross_median=0.00588,
              signals=247, signal_days=186),
 'COLD': dict(mu=0.00223, req=0.00319, t=1.40, n=920,
              gross_mean=0.01406, gross_median=0.00625,
              slots=8, hold_days=10),
}

for name, d in D.items():
    up = 2.0 / d['t']
    gap = d['req'] - d['mu']
    sd = d['mu'] * math.sqrt(WEEKS) / d['t']       # implied weekly sd
    se = sd / math.sqrt(WEEKS)
    print(f"GAP808 {name} cost=0.50% weekly_mean={d['mu']:.5f} required_t2={d['req']:.5f} "
          f"gap={gap:.5f} uplift={up:.3f} t={d['t']:.2f} weeks={WEEKS} trades_median={d['n']}")
    print(f"SD808 {name} implied_weekly_sd={sd:.5f} se={se:.5f} gap_over_se={gap/se:.3f} "
          f"check_required={2*se:.5f}")
    # weeks channel
    w_req = WEEKS * up ** 2
    print(f"WEEKS808 {name} weeks_multiplier_needed={up**2:.3f} weeks_total={w_req:.1f} "
          f"weeks_add={w_req-WEEKS:.1f} years_add_at_52wk={ (w_req-WEEKS)/52:.2f} "
          f"total_span_years={w_req/52:.2f}")
    # trades channel (same window, rate up)
    n_req = d['n'] * up ** 2
    rate = d['n'] / WEEKS
    print(f"TRADES808 {name} trades_multiplier_needed={up**2:.3f} trades_total={n_req:.1f} "
          f"trades_add={n_req-d['n']:.1f} rate_per_week_now={rate:.3f} "
          f"rate_per_week_needed={n_req/WEEKS:.3f} trades_per_year_now={rate*52:.1f} "
          f"years_to_add_at_current_rate={(n_req-d['n'])/(rate*52):.2f}")
    # per-trade margin channel (accounting unit c = mu*W/N)
    c_now = d['mu'] * WEEKS / d['n']
    c_req = d['req'] * WEEKS / d['n']
    print(f"MARGIN808 {name} per_trade_unit_now={c_now:.5f} required={c_req:.5f} "
          f"gap_pp_per_trade={(c_req-c_now)*100:.3f} "
          f"gap_over_gross_mean_scale_only={(c_req-c_now)/d['gross_mean']:.3f} "
          f"gap_over_gross_median_scale_only={(c_req-c_now)/d['gross_median']:.3f}")
    # capacity bound inside the existing window
    if name == 'W4':
        print(f"CAP808 W4 signals_total={d['signals']} signal_days={d['signal_days']} "
              f"fill_rate_needed_vs_signals={n_req/d['signals']:.3f} "
              f"t_if_all_signals_filled_iid={d['t']*math.sqrt(d['signals']/d['n']):.2f} "
              f"t_if_every_signal_day_filled_iid={d['t']*math.sqrt(d['signal_days']/d['n']):.2f}")
    else:
        cap = d['slots'] * DAYS / d['hold_days']
        print(f"CAP808 COLD slots={d['slots']} hold_days={d['hold_days']} days={DAYS} "
              f"slot_capacity_trades={cap:.1f} utilisation_now={d['n']/cap:.3f} "
              f"t_if_slots_100pct_iid={d['t']*math.sqrt(cap/d['n']):.2f} "
              f"slots_needed_at_current_util={d['slots']*up**2:.1f} "
              f"slots_needed_at_100pct_util={n_req* d['hold_days']/DAYS:.1f}")
    # mixed arithmetic illustrations: weeks multiplier -> remaining mean uplift
    for wm in (1.0, 1.5, 2.0):
        print(f"MIX808 {name} weeks_multiplier={wm:.1f} t_from_weeks_only={d['t']*math.sqrt(wm):.2f} "
              f"remaining_mean_uplift={up/math.sqrt(wm):.3f}")
print("DONE808 trials=0 new params; inputs=803 published numbers only; "
      "channels=trades/weeks/per-trade-margin arithmetic; descriptive only")
