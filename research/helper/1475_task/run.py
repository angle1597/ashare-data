#!/usr/bin/env python3
"""1475 redundancy: constants copied from 1470 output.txt OFF/SHAP/LOO/PAIR rows (4dp). No new params."""
import itertools, math
years=[2021,2022,2023,2024,2025,2026]
A=dict(zip(years,[0,0,0,0,0,-0.1415])); B=dict(zip(years,[-0.0270,0.1467,0,0.1471,0,0.0887]))
def off(ys):
 a=sum(A[y] for y in ys); b=sum(B[y] for y in ys); return abs(a)+abs(b)-abs(a+b)
full=off(years); print(f"FULL1475 offset={full:.4f} sum_yearly={sum(off([y]) for y in years):.4f} D={full-sum(off([y]) for y in years):+.4f}")
shap={}
for y in years:
 s=0
 for r in range(6):
  for S in itertools.combinations([z for z in years if z!=y],r):
   s+=math.factorial(len(S))*math.factorial(5-len(S))/math.factorial(6)*(off(list(S)+[y])-off(list(S)))
 shap[y]=s; loo=off([z for z in years if z!=y])
 print(f"YEAR1475 {y} shapley={s:+.4f} share={s/full:+.4f} loo_offset={loo:.4f} loo_delta={loo-full:+.4f} loo_invariant={int(abs(loo-full)<5e-5)}")
print(f"SHAPSUM1475 sum={sum(shap.values()):.4f} check={sum(shap.values())-full:+.6f} pos_sum={sum(v for v in shap.values() if v>0):.4f} neg_sum={sum(v for v in shap.values() if v<0):.4f}")
inv=[y for y in years if abs(off([z for z in years if z!=y])-full)<5e-5]
pair=[y for y in years if y!=2026 and abs(off([2026,y])-full)<5e-5]
print(f"REDUND1475 loo_invariant_years={inv} n={len(inv)}/6 pair2026_saturating={pair} n={len(pair)}/5 zero_years={[y for y in years if A[y]==0 and B[y]==0]}")
print("NOTE1475 Shapley is a convention, LOO invariance shows 5/6 years individually redundant; only 2026 (sole A year) is necessary. Descriptive, no filter, no pass. Rounding: inputs 4dp from 1470.")
