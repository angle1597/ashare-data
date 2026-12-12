# 758 paired flip-weight threshold distance (descriptive only, paper)
# Inputs frozen from 753 output.txt/report.md (748口径): bench tickets & trade excesses
deep, shallow = -7.925, -1.888      # sh603086, sh603599 (pp)
full_bench, full_excess, did = -4.906, -0.069, -4.036
trades = [("sh603801","REPEAT",-2.323),("sz002452","NEW",0.337),("sh603429","NEW",1.780)]
spread = shallow - deep             # 6.037
# plane: w=weight on sh603086, bench(w)=shallow-spread*w, E(w)=trade_mean-bench(w)
trade_mean = full_excess + full_bench   # -4.975
def bench(w): return shallow - spread*w
def excess(w): return trade_mean - bench(w)
w_star = (shallow - trade_mean)/spread  # E=0  (check: excess(w_star)=0)
print(f"ANCHOR758 deep_sh603086={deep:.3f}pp shallow_sh603599={shallow:.3f}pp spread={spread:.3f}pp full_bench={full_bench:.3f}pp full_excess={full_excess:.3f}pp did={did:.3f}pp trade_mean={trade_mean:.3f}pp (753)")
print(f"FUNNEL758 frozen 753: 3 trades/3 identities, benchmark n=2; trials_new_params=0")
print(f"PLANE758 bench(w)={shallow:.3f}-{spread:.3f}*w excess(w)={excess(0):.3f}+{spread:.3f}*w slope_dE_dw={spread:.3f}pp_per_100pp_weight={spread/100:.4f}pp_per_1pp_weight")
for w,label in [(0.0,"drop_deep_loo"),(0.5,"full"),(w_star,"flip"),(1.0,"drop_shallow_loo")]:
    print(f"POINT758 {label} w={w:.4f} bench={bench(w):.3f}pp excess={excess(w):+.3f}pp")
dw = w_star - 0.5; dE = -excess(0.5)
print(f"FLIP758 w_star={w_star:.4f} ({w_star*100:.2f}%) dw_from_full={dw*100:+.2f}pp_of_weight dE_to_zero={dE:+.3f}pp bench_at_flip={bench(w_star):.3f}pp")
print(f"DIST758 horizontal_dw={dw:.4f} rel_to_full_weight={dw/0.5*100:.2f}% rel_to_[0,1]_range={dw*100:.2f}% rel_to_loo_distance(0.5)={dw/0.5*100:.2f}%")
print(f"DIST758 vertical_dE={abs(dE):.3f}pp rel_to_spread={abs(dE)/spread*100:.2f}% rel_to_abs_did={abs(dE)/abs(did)*100:.2f}% rel_to_loo_swing({spread/2:.3f})={abs(dE)/(spread/2)*100:.2f}% rel_to_abs_full_excess={abs(dE)/abs(full_excess)*100:.1f}%")
# normalized plane x=w, y=E/spread -> line y=x-w_star, perpendicular distance
import math
px, py = 0.5, excess(0.5)/spread
along = math.hypot(dw, abs(py))  # full point -> flip point (w_star,0), both on E(w) line
print(f"DIST758 normalized_plane x=w y=E/spread full=({px:.4f},{py:+.4f}) flip=({w_star:.4f},0.0000) along_line_dist={along:.4f} horiz={dw:.4f} vert_norm={abs(py):.4f} dist_to_E0_axis={abs(py):.4f} (mixed-unit Euclidean not used)")
print(f"ROUND758 753_reported dw=+1.14pp w_star=0.5114 (gap0.069/spread); 3dp-ticket recompute dw={dw*100:+.2f}pp w_star={w_star:.4f}; diff 0.01pp from midpoint -4.9065 vs reported -4.906 rounding, beyond-3dp未核实")
print(f"SENS758 1pp_weight_shift_moves_excess={spread/100:.4f}pp = {spread/100/abs(full_excess)*100:.1f}% of |full_excess|; flip needs {dw*100:.2f} such shifts")
for code,kind,ex in trades:
    ch = ex + full_bench
    wi = -(ch - shallow)/spread  # ch-bench(wi)=0 -> wi=(shallow-ch)/spread
    wi = (shallow - ch)/spread
    print(f"TRADE758 {code} {kind} change={ch:.3f}pp excess_full={ex:+.3f}pp flip_w={wi:.4f} dw_from_full={(wi-0.5)*100:+.2f}pp")
for c in (0.25,0.50,1.00):
    print(f"COST758 cost={c:.2f}% w_star={w_star:.4f} dw={dw*100:+.2f}pp invariant (uniform shift, as 753)")
print("TRIALS758 1 descriptive threshold/distance recomputation, 0 new params/filters")
print("NOTE758 inputs 3dp from 753; beyond-3dp threshold未核实; identity vs day not separable未核实; overlap not independent; survivorship未核实. Descriptive only, no filter/candidate, paper only.")
print("DONE758")
