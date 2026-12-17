import math
for name,x in [("3->4",0.759672),("4->5",0.084861)]:
 f=100/x; d=-100/x**2; d2=200/x**3
 print(f"D5962 PAIR {name} net_over_gross={x:.6f} share={f:.4f}% slope_df_dx={d:.4f}pp_per_unit elasticity={d*x/f:.4f} second_deriv={d2:.4f}")
 for dx in (0.01,-0.01,0.001):
  exact=100/(x+dx)-f; lin=d*dx
  print(f"D5962 PERT {name} dx={dx:+.3f} exact_df={exact:+.4f}pp linear_df={lin:+.4f}pp curvature_gap={exact-lin:+.4f}pp")
ratio=(0.759672/0.084861)**2
print(f"D5962 SENS slope_abs_ratio_45_over_34={ratio:.4f} x_ratio={0.759672/0.084861:.4f}")
print("D5962 VERDICT hyperbola slope -100/x^2 is -173.27 vs -13886pp/unit at the two opposite pairs (80.14x, square of x ratio); elasticity -1 at both, so relative sensitivity equal while absolute pp sensitivity explodes at small net/gross; post-hoc accounting only formal_pass=0")
print("DONE 5962")
