#!/usr/bin/env python3
"""281 multiple-testing: Bonferroni/BH on cited p-values only. No new backtest.
Inputs cited verbatim:
 251_bootstrap_t output.txt: block-bootstrap (L=4wk,B=10000) p_boot_centered
   62 orig 0.2213 (n=303); W4 all-weeks vsEW 0.1917 (n=302), active-weeks 0.0006 (n=120);
   41 hold20/60/120 vsEW 0.0007/0.0001/0.0134 (n=294/285/272)
 245_random1000/252: 62 permutation p A=0.001 B=0.006, weekly p=0.2422
 252: trial layers N=124,1866,2366,~15000,17366 (overlap unverified)
BH q_i = min_{k>=rank} p_(k)*m/k capped 1. Bonferroni p=min(1,m*p).
"""
import math

def bh(ps):
    m=len(ps); order=sorted(range(m),key=lambda i:ps[i]); q=[0]*m; run=1.0
    for r in range(m,0,-1):
        i=order[r-1]; run=min(run, ps[i]*m/r); q[i]=min(1.0,run)
    return q
def bonf(ps): return [min(1.0,len(ps)*p) for p in ps]
def holm(ps):
    m=len(ps); order=sorted(range(m),key=lambda i:ps[i]); out=[0]*m; run=0
    for r,i in enumerate(order):
        run=max(run,(m-r)*ps[i]); out[i]=min(1.0,run)
    return out
def show(title, rows):
    ps=[r[1] for r in rows]; b,qq,h=bonf(ps),bh(ps),holm(ps)
    print(f"\n== {title} m={len(rows)} ==")
    print("candidate | p_raw | bonf_p | BH_q | Holm_p | sig_bonf05 | sig_BH05")
    for (name,p),bb,qqq,hh in zip(rows,b,qq,h):
        print(f"{name} | {p:.4f} | {bb:.4f} | {qqq:.4f} | {hh:.4f} | {bb<=0.05} | {qqq<=0.05}")
    print(f"survivors bonf={sum(x<=0.05 for x in b)}/{len(rows)} BH={sum(x<=0.05 for x in qq)}/{len(rows)} Holm={sum(x<=0.05 for x in h)}/{len(rows)}")

honest3=[("62_weekly_boot",0.2213),("W4_allweeks_boot",0.1917),("41_hold20_boot",0.0007)]
honest5=honest3+[("41_hold60_boot",0.0001),("41_hold120_boot",0.0134)]
optimistic3=[("62_permA_cond",0.0010),("W4_activeweeks_boot",0.0006),("41_hold60_boot",0.0001)]
show("A honest headline (all-weeks, 251)",honest3)
show("B honest expanded (+41 horizons)",honest5)
show("C optimistic conditional (cherry denominators, for bound only)",optimistic3)

print("\n== D large-N layers from 252: BH supplement ==")
print("Note: BH needs full p-vector of all N trials (unrecorded/未核实). If candidate is rank1, BH_q=min(1,N*p)=Bonferroni_p exactly.")
print("If rank=r, BH_q<=N*p/r (before monotonic min); q<=0.05 needs r>=N*p/0.05.")
cands=[("62_permA",0.0010),("62_permB",0.0060),("62_weekly",0.2422),("W4_active",0.0006),("W4_allweeks",0.1917),("41_hold60",0.0001),("41_hold20",0.0007)]
for N in [124,1866,2366,15000,17366]:
    print(f"\nN={N} bonf_alpha={0.05/N:.3e} E[false_pos@0.05]={0.05*N:.1f} FWER_indep={1-(0.95**N):.4f}")
    print("candidate | p | bonf_p=BH_q_if_rank1 | min_rank_for_BH_q<=0.05 | min_rank_frac")
    for name,p in cands:
        need=math.ceil(N*p/0.05)
        print(f"{name} | {p:.4f} | {min(1,N*p):.4f} | {need} | {need/N:.4f}")
    # survival cap
    print("max N for bonf<=0.05:", {n:round(0.05/p,1) for n,p in cands})

print("\n== E interpretation bounds ==")
print("BH within m=3/5 rescues 41 only because family excludes the search that produced 41; it does not correct selection over N>=124.")
print("At N=124 rank1: 41_hold60 bonf/BH=0.0124 survives, 41_hold20=0.0868 fails, W4_active=0.0744 fails, 62_permA=0.1240 fails.")
print("At N=1866 rank1: even smallest p=0.0001 -> 0.1866 fails; BH rescue would need rank>=4 such p-values (need table above), unrecorded.")
print("41 p-values are overlapping-event weekly iid/bootstrap (251/279: cross-stock overlap remains), so raw p is optimistic; correction cannot fix that.")
print("CONCLUSION: honest m=3 BH survivor=41_hold20 only; m=5 BH survivors=41 20/60/120. Under 252 search denominator N>=1866 no candidate survives Bonferroni or rank-1 BH; 62/W4 honest weekly p fail before any correction. No candidate upgraded.")
