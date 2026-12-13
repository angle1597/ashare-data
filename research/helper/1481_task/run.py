#!/usr/bin/env python3
"""1481: cold Q1 old-segment bimodal depth/age quantile-band overlap registry.
Rows (seed,age,lag,depth_censor) copied verbatim from 1476 run.py (orig 1471 BIMROW).
Fast cluster lag<=61 (n=6), slow cluster lag>=166 (n=22). Registry only, no upgrade.
Bands: IQR [q25,q75], p10-p90, min-max. Overlap length, overlap/own width, overlap/union.
Plus 2D IQR rectangle (depth x age) overlap area. Offline, self-contained.
"""
import statistics as st

rows=[(2, 202, 51, -0.0413), (12, 202, 57, -0.0713), (18, 202, 60, -0.0618), (24, 218, 60, -0.0622), (28, 205, 60, -0.0598), (1, 219, 61, -0.0514), (8, 203, 166, -0.0741), (0, 202, 181, -0.0825), (3, 205, 181, -0.0651), (5, 202, 181, -0.1005), (10, 205, 181, -0.0884), (13, 219, 181, -0.0829), (15, 203, 181, -0.0835), (23, 205, 181, -0.1035), (7, 203, 182, -0.0592), (9, 218, 182, -0.0973), (11, 199, 182, -0.0639), (17, 205, 182, -0.0979), (21, 205, 182, -0.1078), (22, 205, 182, -0.0459), (25, 199, 182, -0.0481), (27, 200, 182, -0.0797), (29, 203, 182, -0.1024), (20, 205, 196, -0.0956), (4, 205, 206, -0.144), (19, 202, 206, -0.0792), (6, 205, 208, -0.0998), (14, 199, 208, -0.0881)]

def q(v,p):
    v=sorted(v); i=(len(v)-1)*p; lo=int(i); hi=min(lo+1,len(v)-1)
    return v[lo]+(v[hi]-v[lo])*(i-lo)

fast=[r for r in rows if r[2]<=61]
slow=[r for r in rows if r[2]>=166]
print(f"N1481 total={len(rows)} fast_le61={len(fast)} slow_ge166={len(slow)}")

bands={}
for idx,lab in [(3,"depth"),(1,"age")]:
    fv=[r[idx] for r in fast]; sv=[r[idx] for r in slow]
    for bname,plo,phi in [("IQR",0.25,0.75),("p10p90",0.10,0.90),("minmax",0.0,1.0)]:
        flo,fhi=q(fv,plo),q(fv,phi); slo,shi=q(sv,plo),q(sv,phi)
        fw,sw=fhi-flo,shi-slo
        ov=max(0.0,min(fhi,shi)-max(flo,slo))
        union=max(fhi,shi)-min(flo,slo)
        gap=max(0.0,max(flo,slo)-min(fhi,shi)) if ov==0 else 0.0
        bands[(lab,bname)]=(flo,fhi,slo,shi,ov)
        print(f"OV1481 {lab} {bname} fast=[{flo:.4f},{fhi:.4f}] w_fast={fw:.4f} "
              f"slow=[{slo:.4f},{shi:.4f}] w_slow={sw:.4f} overlap_len={ov:.4f} "
              f"ov_over_fast={ov/fw if fw else float('nan'):.4f} "
              f"ov_over_slow={ov/sw if sw else float('nan'):.4f} "
              f"union_len={union:.4f} ov_over_union={ov/union if union else float('nan'):.4f} gap={gap:.4f}")
    print(f"MED1481 {lab} fast_med={st.median(fv):.4f} slow_med={st.median(sv):.4f} med_diff_slow_minus_fast={st.median(sv)-st.median(fv):+.4f}")

# 2D IQR rectangle overlap area (depth x age)
for bname in ["IQR","p10p90","minmax"]:
    d=bands[("depth",bname)]; a=bands[("age",bname)]
    area_ov=d[4]*a[4]
    area_fast=(d[1]-d[0])*(a[1]-a[0]); area_slow=(d[3]-d[2])*(a[3]-a[2])
    area_union=area_fast+area_slow-area_ov
    print(f"AREA1481 {bname} rect_overlap_area={area_ov:.6f} area_fast={area_fast:.6f} area_slow={area_slow:.6f} "
          f"ov_over_fast={area_ov/area_fast if area_fast else float('nan'):.4f} "
          f"ov_over_slow={area_ov/area_slow if area_slow else float('nan'):.4f} "
          f"ov_over_union={area_ov/area_union if area_union else float('nan'):.4f}")

print("NOTE1481 seeds not independent (same year-end, n_fast=6); overlap registry only, no upgrade, no pass.")
print("TRIALS1481 parameter_sets_tried=1 (fixed clusters/bands inherited from 1476, no search)")
