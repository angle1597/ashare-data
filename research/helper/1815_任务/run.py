import math
# Verified inputs transcribed from 1810 report (only)
w_mean=4.00; J10=0.9797; J19=0.0822; N=98; trades10=96; retain10=0.9796
cand_days=736; total_days=1431; p=cand_days/total_days; a=1-p
log10=0.6925; log19=0.5017; sd19=0.2655
print(f"inputs w_mean={w_mean:.2f} J10={J10:.4f} J1-9mean={J19:.4f} N={N} trades10={trades10} retain10={retain10:.4f}")
print(f"candidate density p={cand_days}/{total_days}={p:.4f} a=1-p={a:.4f}")
print(f"interval mean=10+w={10+w_mean:.2f} window/N={total_days/N:.4f}")
# Boundary ideal upper bound delta=20: drop 2 teeth, rest adsorb, shifted subset of baseline
J_bound=(N-2)/N
print(f"boundary_ideal_J_upper=(N-2)/N={J_bound:.4f} trades_upper={N-2}")
print(f"delta10 boundary ideal={(N-1)/N:.4f} actual J10={J10:.4f} diff={J10-(N-1)/N:.4f}")
# Jensen: E[a^w] >= a^Ew (a^w convex in w)
print(f"Jensen lower bound E[a^w] >= a^w_mean = {a**w_mean:.4f}")
# w distribution scenarios, all mean 4 (assumptions, NOT verified distribution)
def stats(name, pmf): # pmf dict k->prob (truncated, renormalised check)
    tot=sum(pmf.values()); mean=sum(k*v for k,v in pmf.items())/tot
    pw0=pmf.get(0,0)/tot
    Eaw=sum(v*a**k for k,v in pmf.items())/tot
    # quantiles
    cdf=0; qs={}
    for k in sorted(pmf):
        cdf+=pmf[k]/tot
        for q in (0.1,0.5,0.9):
            if q not in qs and cdf>=q: qs[q]=k
    print(f"{name}: mean={mean:.4f} P(w=0)={pw0:.4f} E[a^w]={Eaw:.4f} q10/q50/q90={qs[0.1]}/{qs[0.5]}/{qs[0.9]}")
    return Eaw
sc={}
sc['deterministic_w4']=stats('deterministic w=4',{4:1.0})
sc['poisson4']=stats('Poisson(4) assumption',{k:math.exp(-4)*4**k/math.factorial(k) for k in range(0,40)})
# geometric support 0.. mean (1-q)/q=4 => q=0.2
q=0.2
sc['geometric_q0.2']=stats('Geometric q=0.2 assumption',{k:q*(1-q)**k for k in range(0,200)})
# two-point extreme illustration: w=0 or 8 equally, mean4
sc['twopoint_0_8']=stats('Two-point 0/8 assumption',{0:0.5,8:0.5})
# No nontrivial upper bound from mean alone: mass at 0 and M
for M in (8,20,100):
    probM=w_mean/M; Eaw=(1-probM)*1+probM*a**M
    print(f"mean-only extreme M={M}: P(w=0)={1-probM:.4f} E[a^w]={Eaw:.4f} -> sup->1 as M grows, mean alone gives no nontrivial upper bound")
# Jaccard as function of adsorption prob s per eligible tooth (N-2 eligible)
# I=(N-2)*s (+ coincidental overlap ignored => upper-style for given s if s is total hit prob)
# J_typical: all shifted attempts retained M=N-2 => J=I/(N+M-I)
# J_upper_given_s: non-adsorbed all occupancy-skipped M=I => J=I/N
print("s_scenario s I=(N-2)s J_all_retained J_upper_M=I")
for name,s in sc.items():
    I=(N-2)*s; Jtyp=I/(N+(N-2)-I); Jup=I/N
    print(f"{name} s={s:.4f} I={I:.2f} J_all_retained={Jtyp:.4f} J_upper={Jup:.4f}")
# s needed to reach J10 / J19 under all-retained formula: J=I/(2N-2-I) => I=J(2N-2)/(1+J), s=I/(N-2)
for label,J in [('J10',J10),('J1-9mean',J19)]:
    I=J*(2*N-2)/(1+J); print(f"s_needed_for_{label}={J:.4f}: I={I:.2f} s={I/(N-2):.4f}")
# Effective candidate prob implied if w were geometric waiting time
print(f"geometric-implied daily candidate q=1/(1+w_mean)={1/(1+w_mean):.4f} vs overall density p={p:.4f} ratio={p/(1/(1+w_mean)):.4f} (conditional density unverified)")
print(f"log gap delta10 vs delta1-9 mean={log10-log19:.4f} = {(log10-log19)/sd19:.4f} x sd19 {sd19:.4f}")
checks=[]
checks.append(abs(J_bound-96/98)<1e-12)
checks.append(abs(a**4-0.0556)<0.001)
checks.append(sc['deterministic_w4']<sc['poisson4']<sc['geometric_q0.2'])
checks.append(abs(p-0.5143)<0.001)
print(f"checks {len(checks)} fails {checks.count(False)}")
