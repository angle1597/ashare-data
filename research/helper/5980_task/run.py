import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
lin=(mid-lo)/(hi-lo); logp=math.log(mid/lo)/math.log(hi/lo)
assert abs((logp-lin)*100-6.1134)<5e-5
print(f"lin={lin:.4%} log={logp:.4%} diff_pp={(logp-lin)*100:.4f}")
print(f"odds_lin={lin/(1-lin):.4f} odds_log={logp/(1-logp):.4f} odds_ratio={(logp/(1-logp))/(lin/(1-lin)):.4f}")
print(f"mid_vs_lin_midpoint={mid-(lo+hi)/2:.4f} pct={(mid/((lo+hi)/2)-1)*100:.4f}% mid_over_geomean={mid/math.sqrt(lo*hi):.4f} hi_over_lo={hi/lo:.4f}")
print("formal_pass=0")
