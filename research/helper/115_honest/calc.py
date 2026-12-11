import math
from statistics import NormalDist
nd=NormalDist()
print("Bonferroni alpha=0.05 scenarios (approx normal critical z, two-sided)")
for N in [18,27,100,648,1000,15000,15922]:
    p=0.05/N; z=nd.inv_cdf(1-p/2)
    emax=nd.inv_cdf((N-0.375)/(N+0.25))  # Blom approx E[max] of N iid std normal
    print(f"N={N} p_thresh={p:.3e} z_crit={z:.2f} E_max_z_approx={emax:.2f}")
print()
print("Observed t -> two-sided normal p (approx, as reports use normal approx where stated)")
for name,t in [("cold D+gate weekly",1.11),("cold D lag1 weekly",0.98),("W4 weekly 116",3.0),("W4 weekly 118",2.36),("W4 event",3.06)]:
    print(name,t,f"p={2*(1-nd.cdf(abs(t))):.4f}")
print()
print("Breakeven cost: log-linear interpolation/extrapolation of REPORTED terminal vs cost (estimate, not rerun)")
def be(name,pts):
    # use last two points slope in ln(term) per 1.0 cost unit (cost as fraction)
    (c1,v1),(c2,v2)=pts[-2],pts[-1]
    slope=(math.log(v2)-math.log(v1))/(c2-c1)
    cstar=c2-math.log(v2)/slope
    print(f"{name}: pts={pts} breakeven_cost_est={cstar*100:.2f}% fragile(<1.5%)={cstar<0.015}")
be("cold D+gate lag1 (62)",[(0.0025,3.119),(0.005,2.535),(0.01,1.676)])
be("cold D lag1 (10)",[(0.0025,3.161),(0.005,2.381),(0.01,1.334)])
be("cold B lag1 A+gate (10)",[(0.0025,2.854),(0.005,2.281),(0.01,1.456)])
be("W4 center overall (116/118)",[(0.0025,5.3617),(0.005,3.7996),(0.01,1.9034)])
be("W4 late seg 2024-26 (116)",[(0.005,1.3892),(0.01,0.9317)])
be("W4 early seg 2021-23 (116)",[(0.005,2.6825),(0.01,2.0017)])
be("H-B5 panic+cold 3 (10)",[(0.0025,2.142),(0.005,1.828),(0.01,1.332)])
be("pool-split S9A (09)",[(0.0025,0.0049),(0.005,0.0037),(0.01,0.0022)])
