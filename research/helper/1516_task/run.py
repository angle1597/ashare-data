w=[0.3158,0.8947,1.0526]; d=[0.6842,0.1412,0.0500]
for i in range(2):
    dw=w[i+1]-w[i]; dd=d[i]-d[i+1]
    print(f"seg{i+1} dw={dw:.4f} dd={dd:.4f} slope={dd/dw:.4f}")
overall=(d[0]-d[2])/(w[2]-w[0]); pred=d[0]-overall*(w[1]-w[0])
print(f"equal_slope={overall:.4f} pred_mid_diff={pred:.4f} actual={d[1]:.4f} counterfactual_gap={d[1]-pred:+.4f}")
print("new_params=0 formal_pass=False")
