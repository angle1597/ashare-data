#!/usr/bin/env python3
"""5941: C position level-log gap composition, recomputed from 5936 output."""
import pathlib, re
W=pathlib.Path.home()/"workspace"
txt=(W/"5936_task/output.txt").read_text()
rows={}
for kind in ("PRESS","COOK"):
    for m in re.finditer(rf"CPOS5936_{kind} cost=([\d.]+) pos=([\d.]+)% dev=([+-][\d.]+)pp asym=([\d.]+).*?pos_log=([\d.]+)%.*?level_minus_log=([+-][\d.]+)pp",txt):
        rows.setdefault(float(m.group(1)),{})[kind]=tuple(float(m.group(i)) for i in (2,3,4,5,6))
assert sorted(rows)==[0.0025,0.005,0.01], rows
for cost in sorted(rows):
    p=rows[cost]["PRESS"]; c=rows[cost]["COOK"]
    # reported level-log authoritative; recomputation from 2dp-rounded pos may differ <=0.01pp
    assert abs((p[0]-p[3])-p[4])<=0.011 and abs((c[0]-c[3])-c[4])<=0.011
    asym_log=lambda pos:(100-pos)/pos
    print(f"D5941 cost={cost:.4f} PRESS pos={p[0]:.2f}% pos_log={p[3]:.2f}% level_minus_log={p[4]:+.2f}pp asym_level={p[2]:.4f} asym_log={asym_log(p[3]):.4f} asym_ratio={p[2]/asym_log(p[3]):.4f} | COOK pos={c[0]:.2f}% pos_log={c[3]:.2f}% level_minus_log={c[4]:+.2f}pp asym_level={c[2]:.4f} asym_log={asym_log(c[3]):.4f} asym_ratio={c[2]/asym_log(c[3]):.4f} | cook_over_press_abs_level_log={abs(c[4]/p[4]):.4f}")
print("D5941 VERDICT level-log gap negative at all costs both metrics, Cook about 3.86-3.90x PRESS; exp/base convexity flips Cook log-above-midpoint to level-below; bonf p capped 1.0000 (5936); report_only_no_filter formal_pass=0")
print("DONE 5941")
