# 782 W4 1D slice deficit -> 2D area gap conversion factors (descriptive only)
# Sources (published, fetched via PAT get-file 2026-12-12):
#  research/helper/757_w4_trunc_gap/report.md + output.txt (GAP757/SLICE757/SHARE757)
#  research/helper/752_w4_selfsimilar/report.md + output.txt (PRED752 10pp)
#  research/helper/747_w4_neighborhood_area/output.txt (HALF747 10pp endpoints)
# No new scan/backtest/params. No 2D mask published -> per-direction area share unverified.
import math

pred_area, act_area = 0.00321508, 0.00264255
gap = pred_area - act_area
gap_rate = gap / pred_area
print("FUNNEL782 inherited757/752/747 published only; trials_new_params=0; no scan/backtest; no 2D mask")
print(f"GAP782 pred_area={pred_area:.8f} actual_area={act_area:.8f} gap={gap:.8f} gap_rate={gap_rate*100:.2f}% actual_over_pred={act_area/pred_area:.4f}")
print(f"SIDE782 pred_side={math.sqrt(pred_area):.6f} actual_side={math.sqrt(act_area):.6f} side_shortfall={(1-math.sqrt(act_area/pred_area))*100:.2f}% square_side=0.060000")

# 757 SLICE757: basis -> dir -> (pred_width, actual_width)
slices = {
 "mean05_5": {"L_only":(0.056483,0.054517),"U_only":(0.056483,0.054517),
              "translate":(0.037583,0.037592),"widen":(0.056786,0.051688)},
 "last5pp_x2": {"L_only":(0.056708,0.054517),"U_only":(0.056708,0.054517),
              "translate":(0.037592,0.037592),"widen":(0.057686,0.051688)},
}
for basis, dirs in slices.items():
    deficits = {k:max(p-a,0.0) for k,(p,a) in dirs.items()}  # translate clipped at 0 as in 757 share
    tot = sum(deficits.values())
    print(f"SUM782 basis={basis} slice_deficit_sum={tot:.6f} pred_width_sum={sum(p for p,a in dirs.values()):.6f} "
          f"weighted_deficit_pct={tot/sum(p for p,a in dirs.values())*100:.2f}% common_transverse_W_for_gap={gap/tot:.6f} W_over_square={gap/tot/0.06:.4f} W_over_pred_side={gap/tot/math.sqrt(pred_area):.4f}")
    for k,(p,a) in dirs.items():
        d = deficits[k]; dpct = d/p
        share = d/tot if tot else 0
        iso = 1-(1-dpct)**2          # both dims shrink by dpct
        strip = dpct                 # only one dim shrinks (rectangle)
        ratio = gap_rate/dpct if dpct>0 else float('nan')
        w_alone = gap/d if d>0 else float('nan')  # transverse width needed if this dir alone explained whole gap
        print(f"DIR782 basis={basis} dir={k} pred_width={p:.6f} actual_width={a:.6f} deficit={d:.6f} deficit_pct={dpct*100:.2f}% "
              f"slice_share={share*100:.2f}% naive_share_x_gap={share*gap:.8f} area_rate_over_deficit_pct={ratio:.4f} "
              f"iso_pred_area_rate={iso*100:.2f}% iso_over_actual_gap_rate={iso/gap_rate:.4f} strip_pred_area_rate={strip*100:.2f}% "
              f"W_alone_for_whole_gap={w_alone:.6f} W_alone_over_square={w_alone/0.06:.4f}")

# Share identification: area share_i = d_i*W_i / sum(d_j*W_j); 1D share preserved iff all W_i equal.
# Sensitivity: widen transverse width = k * (common W of others)
for basis, dirs in slices.items():
    deficits = {k:max(p-a,0.0) for k,(p,a) in dirs.items()}
    s = deficits["widen"]/sum(deficits.values())
    for k in (0.5, 1.0, 2.0):
        s2 = s*k/(s*k+(1-s))
        print(f"SENS782 basis={basis} widen_slice_share={s*100:.2f}% k_Wwiden_over_Wothers={k:.1f} implied_widen_area_share={s2*100:.2f}%")
print("MASK782 per-direction area share: unverified - 747/752/757 publish no 2D mask/quadrant/sector counts, no scan outside +-0.03 square, slice orientation/transverse chord profile unverified")
print("NOTE782 1D slices through origin overlap (not a partition of 2D gap); deficit is overshoot length along slice, area piece needs transverse width W_i per direction; descriptive only, no ranking/filter")
print("DONE782")
