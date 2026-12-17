import math
up,down=0.010443,-0.011242; net=up+down; gross=abs(up)+abs(down)
print(f"D5961 STEP up={up:+.6f} down={down:+.6f} net={net:+.6f} gross={gross:.6f} net_over_gross={abs(net)/gross:.4f} gross_over_abs_net={gross/abs(net):.4f}")
peak_rel=1.0901; drift_rel=0.0799
print(f"D5961 PEAK peak_rel_pct={peak_rel:.4f}% endpoint_drift_abs_pct={drift_rel:.4f}% peak_over_drift={peak_rel/drift_rel:.4f} range_over_drift={1.1260/drift_rel:.4f}")
print(f"D5961 CANCEL up_share_of_gross={abs(up)/gross*100:.2f}% down_share_of_gross={abs(down)/gross*100:.2f}% down_over_up={abs(down)/abs(up):.4f}")
assert abs(net-(-0.000799))<1e-9
print("D5961 VERDICT log steps +0.010443/-0.011242 nearly cancel (net/gross 0.0368, gross 27.14x |net|); peak height 1.0901% is 13.64x endpoint drift 0.0799%, so endpoint net hides ~96% of gross log movement; bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5961")
