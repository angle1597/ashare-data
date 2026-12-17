up,down,peak=1.0443,1.1242,1.0901
r=(peak-up)/(down-peak); pos=r/(1+r); elast=1/(1+r)
assert abs(elast-0.4268)<5e-5 and abs(elast-(1-pos))<1e-12
assert abs(elast-(down-peak)/(down-up))<1e-12
print(f"ratio={r:.4f} pos={pos:.4%} elasticity={elast:.4f} 1-pos={1-pos:.4f} down_share={(down-peak)/(down-up):.4f}")
print(f"dpos_dlnr={pos*(1-pos):.4f} gap_to_max={0.25-pos*(1-pos):.4f}")
for f in (1.01,0.99):
    p2=r*f/(1+r*f); print(f"ratio_x{f} pos={p2:.4%} dpp={(p2-pos)*100:.4f}")
print("formal_pass=0")
