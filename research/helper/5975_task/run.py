import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483  # 5970三段压缩比源数
assert abs(lo-3.6848)<5e-5 and abs(mid-4.8273)<5e-5 and abs(hi-6.0286)<5e-5
lin=(mid-lo)/(hi-lo); logp=(math.log(mid)-math.log(lo))/(math.log(hi)-math.log(lo))
print(f"lo={lo:.4f} mid={mid:.4f} hi={hi:.4f} width={hi-lo:.4f}")
print(f"dist_lo={mid-lo:.4f} dist_hi={hi-mid:.4f} dist_ratio={(mid-lo)/(hi-mid):.4f}")
print(f"linear_pos={lin:.4%} log_pos={logp:.4%} diff_pp={(logp-lin)*100:.4f}")
print(f"lin_midpoint={(lo+hi)/2:.4f} mid_minus_midpoint={mid-(lo+hi)/2:.4f} geomean={math.sqrt(lo*hi):.4f} mid_over_geomean={mid/math.sqrt(lo*hi):.4f}")
print(f"log_dist_lo={math.log(mid/lo):.4f} log_dist_hi={math.log(hi/mid):.4f}")
assert lin<0.5<logp
print("formal_pass=0")
