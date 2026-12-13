#!/usr/bin/env python3
# Inherited 1516/1511: widths .3158/.8947/1.0526 diffs .6842/.1412/.0500
w=[0.3158,0.8947,1.0526]; d=[0.6842,0.1412,0.0500]
dw1,dw2=w[1]-w[0],w[2]-w[1]; dd1,dd2=d[0]-d[1],d[1]-d[2]
s1,s2=dd1/dw1,dd2/dw2; eq=(dd1+dd2)/(dw1+dw2)
pred=d[0]-eq*dw1; gap=d[1]-pred
c1=-(s1-eq)*dw1; c2=(eq-s2)*dw2
lines=["1521 equal-slope counterfactual gap decomposition (descriptive)"]
lines.append(f"dw1={dw1:.4f} dd1={dd1:.4f} slope1={s1:.4f}; dw2={dw2:.4f} dd2={dd2:.4f} slope2={s2:.4f}; equal={eq:.4f}")
lines.append(f"pred_mid={pred:.4f} actual={d[1]:.4f} gap={gap:.4f}")
lines.append(f"seg1_deviation_contrib=-(slope1-equal)*dw1={c1:.4f}")
lines.append(f"seg2_deviation_contrib=(equal-slope2)*dw2={c2:.4f}")
lines.append(f"check c1-gap={c1-gap:.4f} c2+gap={c2+gap:.4f} (rounding 4dp)")
lines.append(f"slope_dev1={s1-eq:+.4f} slope_dev2={s2-eq:+.4f} dw_ratio={dw1/dw2:.4f}")
lines.append("conclusion: gap -0.0447 fully from seg1 slope above equal; seg2 mirror equal magnitude, descriptive only new_params=0 formal_pass=False")
print("\n".join(lines))
