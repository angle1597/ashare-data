#!/usr/bin/env python3
"""1478 contrib-view offset ratio cost slope; constants from 1473 OFFSET rows."""
data={1:[(0.0025,0.4547,0.0379,0.0172),(0.005,0.4512,0.0376,0.0170),(0.01,0.4440,0.0371,0.0165)],
2:[(0.0025,0.3576,0.0683,0.0244),(0.005,0.3532,0.0677,0.0239),(0.01,0.3443,0.0666,0.0229)]}
meanview={1:0.7007,2:0.6077}
for k,rows in data.items():
 for (c,r,f,b),(c2,r2,f2,b2) in zip(rows,rows[1:]):
  print(f"SLOPE1478 k={k} cost {c:.3%}->{c2:.3%} ratio {r:.4f}->{r2:.4f} delta={r2-r:+.4f} per_25bp={(r2-r)/((c2-c)/0.0025):+.4f} front_delta={f2-f:+.4f} back_delta={b2-b:+.4f}")
 print(f"TOTAL1478 k={k} ratio_spread={rows[0][1]-rows[-1][1]:.4f} meanview_ratio={meanview[k]:.4f} meanview_spread=0.0000 gap_at_05={meanview[k]-rows[1][1]:.4f}")
print("NOTE1478 contrib-view ratio falls with cost because numerator/denominator shrink at different rn/N rates; mean-view ratio cost-invariant identity (1473). Ex-post, not tradable, no pass.")
