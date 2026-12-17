import math
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
ol=(mid-lo)/(hi-mid); og=math.log(mid/lo)/math.log(hi/mid)
L=lambda a,b:(b-a)/math.log(b/a)
assert abs(og/ol-1.2778)<5e-5 and abs(og/ol-L(mid,hi)/L(lo,mid))<1e-12
print(f"odds_lin={ol:.4f} odds_log={og:.4f} odds_ratio={og/ol:.4f} ln_ratio={math.log(og/ol):.4f}")
print(f"L_lo_mid={L(lo,mid):.4f} L_mid_hi={L(mid,hi):.4f} L_ratio={L(mid,hi)/L(lo,mid):.4f}")
print(f"arith_ratio={((mid+hi)/2)/((lo+mid)/2):.4f} L_over_arith_lo={L(lo,mid)/((lo+mid)/2):.4f} hi={L(mid,hi)/((mid+hi)/2):.4f}")
print("formal_pass=0")
