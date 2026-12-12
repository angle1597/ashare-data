# 757 W4 truncation gap direction composition (descriptive, paper only)
# Sources (published, pulled via PAT): 752 report/output, 747 output HALF747/AREA747
# No new scan/backtest/params. Direction area shares: not in published data -> unverified.

# 752: coeff mean 0.5-5pp, 10pp pred/actual
coeff_mean=0.00003215; t=10.0
pred_area=0.00321508; actual_area=0.00264255  # 752 PRED752/AREA752
gap=pred_area-actual_area
print(f"FUNNEL757 inherited752/747 published only; trials_new_params=0; no scan/backtest")
print(f"GAP757 pred_area={pred_area:.8f} actual_area={actual_area:.8f} gap={gap:.8f} gap_rate={gap/pred_area*100:.2f}% actual_over_pred={actual_area/pred_area:.4f} coeff_check={coeff_mean*t*t:.8f}")

# HALF747 widths: thresholds 0.5,1,2,3,5,10 pp
dirs={
 "L_only":   ([0.002819,0.005639,0.011287,0.016951,0.028354,0.054517], (-0.030000,0.024517)),
 "U_only":   ([0.002819,0.005639,0.011287,0.016951,0.028354,0.054517], (-0.024517,0.030000)),
 "translate":([0.001878,0.003758,0.007518,0.011278,0.018796,0.037592], (-0.018796,0.018796)),
 "widen":    ([0.002819,0.005643,0.011317,0.017055,0.028843,0.051688], (-0.021688,0.030000)),
}
ths=[0.5,1,2,3,5,10]
for basis in ["mean05_5","last5pp_x2"]:
    deficits={}
    for name,(widths,endpoints) in dirs.items():
        if basis=="mean05_5":
            wot=[w/th for w,th in zip(widths[:5],ths[:5])]
            pred=sum(wot)/len(wot)*10
        else:
            pred=widths[4]*2
        actual=widths[5]; d=pred-actual; deficits[name]=max(d,0.0)
        hit = endpoints[0]<=-0.03 or endpoints[1]>=0.03
        print(f"SLICE757 basis={basis} dir={name} pred_width={pred:.6f} actual_width={actual:.6f} deficit={d:.6f} deficit_pct={d/pred*100:.2f}% endpoints10pp={endpoints} bound_hit={hit}")
    tot=sum(deficits.values())
    for name,d in deficits.items():
        print(f"SHARE757 basis={basis} dir={name} slice_deficit_share={d/tot*100:.2f}% (1D slice deficit sum={tot:.6f}; NOT area-gap share)")
    print(f"SHARE757 basis={basis} max_single_share={max(deficits.values())/tot*100:.2f}% widen_vs_LplusU={deficits['widen']:.6f} vs {deficits['L_only']+deficits['U_only']:.6f}")

print("AREA_SHARE757 per-direction area-gap share: unverified - 747/752 publish no 2D mask/quadrant/sector area counts and no scan outside +-0.03 square, so area gap cannot be partitioned by direction from published data")
print("NOTE757 slice deficits are 1D through-origin width对照 only; do not sum/convert to 17.81% area gap; descriptive only, no ranking/filter")
print("DONE757")
