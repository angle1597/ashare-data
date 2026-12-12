#!/usr/bin/env python3
"""803 same-cost breakeven slippage headroom composition (descriptive only).
Inputs are 798 published numbers verbatim (PAT-verified report + local output.txt);
no panel rerun, no new parameters, no parameter search. Auction slippage tiers
use the existing predefined roundtrip-cost tiers 0.25/0.5/1% as assumed total
cost (real auction slippage is 未核实). Weekly t=2 margin: linear interpolation
of published same-cost weekly t across cost tiers + mean-uplift arithmetic
(weekly sd assumed locally constant, 未核实). Paper only."""
import math
# 798 verbatim: excess_vs_samecost, weekly mean/t samecost, breakevens
D = {
 'W4':   dict(excess={0.0:5.3189,0.0025:3.9118,0.005:2.8747,0.01:1.5486},
              excess_gross={0.005:2.6717,0.01:1.3375},
              wmean={0.0:0.00552,0.0025:0.00450,0.005:0.00348,0.01:0.00144},
              wt={0.0:2.03,0.0025:1.66,0.005:1.30,0.01:0.54},
              wt_p10_1pct=0.21, be_same=0.01354, be_gross=0.01210,
              gross_trade_mean=0.01463, gross_trade_median=0.00588, n=150),
 'COLD': dict(excess={0.0:3.1921,0.0025:2.5035,0.005:1.9631,0.01:1.2061},
              excess_gross={0.005:1.8244,0.01:1.0418},
              wmean={0.0:0.00383,0.0025:0.00303,0.005:0.00223,0.01:0.00062},
              wt={0.0:2.41,0.0025:1.91,0.005:1.40,0.01:0.39},
              wt_p10_1pct=-0.13, be_same=0.01192, be_gross=0.01037,
              gross_trade_mean=0.01406, gross_trade_median=0.00625, n=920),
}
WEEKS=303
for name,d in D.items():
    # verify breakeven recomputation (0.5->1% log-linear, same-cost & gross)
    for lab,key,be in (('samecost','excess',d['be_same']),('grossbench','excess_gross',d['be_gross'])):
        l5,l1=math.log(d[key][0.005]),math.log(d[key][0.01]); slope=(l5-l1)/0.005
        print(f"BE803 {name} {lab} breakeven_recomputed={0.01+l1/slope:.5f} cited798={be:.5f} log_slope_per_pp={slope/100:.4f}")
    add=d['be_same']-d['be_gross']
    print(f"COMP803 {name} breakeven_samecost={d['be_same']*100:.3f}% = grossbench {d['be_gross']*100:.3f}% + samecost_addback {add*100:.3f}pp (addback_share={add/d['be_same']:.3f})")
    for tier in (0.0025,0.005,0.01):
        head=d['be_same']-tier
        print(f"HEAD803 {name} assumed_cost={tier*100:.2f}% headroom_pp={head*100:.3f} headroom_over_assumed={head/tier:.3f} breakeven_multiple={d['be_same']/tier:.3f} weekly_t_samecost={d['wt'][tier]:.2f} t_gap_to_2={2-d['wt'][tier]:.2f}")
    # t=2 crossing cost: linear interp of weekly t between adjacent tiers
    tiers=sorted(d['wt'])
    cross=None
    for a,b in zip(tiers,tiers[1:]):
        if d['wt'][a]>=2>=d['wt'][b]:
            cross=a+(d['wt'][a]-2)/(d['wt'][a]-d['wt'][b])*(b-a)
    print(f"T2_803 {name} t2_crossing_cost_interp={cross*100:.3f}% breakeven_over_t2cost={d['be_same']/cross:.2f} t_at_0cost={d['wt'][0.0]:.2f} t_p10_at_1pct={d['wt_p10_1pct']:.2f}")
    # required weekly mean uplift for t=2 at each tier (sd locally constant)
    slope_w=(d['wmean'][0.005]-d['wmean'][0.01])/0.005  # weekly mean per unit cost
    for tier in (0.0025,0.005,0.01):
        req=d['wmean'][tier]*2/d['wt'][tier]; gap=req-d['wmean'][tier]
        print(f"T2REQ803 {name} cost={tier*100:.2f}% weekly_mean={d['wmean'][tier]:.5f} required_for_t2={req:.5f} gap={gap:.5f} uplift_factor={2/d['wt'][tier]:.3f} cost_equiv_pp={gap/slope_w*100:.3f} implied_cost_pct={(tier-gap/slope_w)*100:.3f}")
    print(f"TRADE803 {name} gross_per_trade_mean={d['gross_trade_mean']:.5f} median={d['gross_trade_median']:.5f} n_trades_median={d['n']} breakeven_vs_gross_mean_ratio={d['be_same']/d['gross_trade_mean']:.3f}")
print("DONE803 trials=0 new params; inputs=798 published numbers only; tiers=predefined 0.25/0.5/1%; descriptive only")
