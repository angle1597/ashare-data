#!/usr/bin/env python3
"""1476 cluster dispersion; rows (seed,age,lag,depth_censor) copied from 1471 BIMROW rows."""
import statistics as st
rows=[(2, 202, 51, -0.0413), (12, 202, 57, -0.0713), (18, 202, 60, -0.0618), (24, 218, 60, -0.0622), (28, 205, 60, -0.0598), (1, 219, 61, -0.0514), (8, 203, 166, -0.0741), (0, 202, 181, -0.0825), (3, 205, 181, -0.0651), (5, 202, 181, -0.1005), (10, 205, 181, -0.0884), (13, 219, 181, -0.0829), (15, 203, 181, -0.0835), (23, 205, 181, -0.1035), (7, 203, 182, -0.0592), (9, 218, 182, -0.0973), (11, 199, 182, -0.0639), (17, 205, 182, -0.0979), (21, 205, 182, -0.1078), (22, 205, 182, -0.0459), (25, 199, 182, -0.0481), (27, 200, 182, -0.0797), (29, 203, 182, -0.1024), (20, 205, 196, -0.0956), (4, 205, 206, -0.144), (19, 202, 206, -0.0792), (6, 205, 208, -0.0998), (14, 199, 208, -0.0881)]
def q(v,p):
 v=sorted(v); i=(len(v)-1)*p; lo=int(i); hi=min(lo+1,len(v)-1); return v[lo]+(v[hi]-v[lo])*(i-lo)
for name,grp in [("fast_le61",[r for r in rows if r[2]<=61]),("slow_ge166",[r for r in rows if r[2]>=166])]:
 for idx,lab in [(2,"lag"),(1,"age"),(3,"depth")]:
  v=[r[idx] for r in grp]; med=st.median(v)
  print(f"CL1476 {name} {lab} n={len(v)} med={med:.4f} q1={q(v,.25):.4f} q3={q(v,.75):.4f} iqr={q(v,.75)-q(v,.25):.4f} mad={st.median([abs(x-med) for x in v]):.4f} min={min(v):.4f} max={max(v):.4f} range={max(v)-min(v):.4f} sd={st.pstdev(v):.4f}")
fast=max([r for r in rows if r[2]<=61],key=lambda r:r[2]); slow=min([r for r in rows if r[2]>=166],key=lambda r:r[2])
print(f"GAP1476 fast_edge seed={fast[0]} age={fast[1]} lag={fast[2]} depth={fast[3]:.4f} slow_edge seed={slow[0]} age={slow[1]} lag={slow[2]} depth={slow[3]:.4f} lag_gap={slow[2]-fast[2]} age_diff={slow[1]-fast[1]} depth_diff={slow[3]-fast[3]:+.4f}")
alllag=[r[2] for r in rows]; gm=st.mean(alllag); ss=sum((x-gm)**2 for x in alllag)
within=sum(sum((x[2]-st.mean([y[2] for y in g]))**2 for x in g) for g in [[r for r in rows if r[2]<=61],[r for r in rows if r[2]>=166]])
print(f"VAR1476 lag_total_ss={ss:.1f} within_ss={within:.1f} between_share={1-within/ss:.4f}")
print("NOTE1476 seeds not independent (same year-end); dispersion registry only, no upgrade, no pass.")
