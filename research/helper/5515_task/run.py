#!/usr/bin/env python3
"""5515: 548 star-component 3-edge negative-excess composition audit (续5510).
Audit only, no filter. Self-contained data from 5510 (transit vector, edge names).
Exact rational arithmetic; assertions reproduce task numbers:
per star edge excess -0.011952, 3 edges = 0.927617 of hub-leaf negative excess.
New decomposition: per-edge / within-star equality / component-scale vs
within-component inequality / gap x level factorisation / component table.
Economic quantities NOT rerun (未核实, inherited from 5510 P2 table).
"""
from fractions import Fraction as F

EDGES = [
    ("sh603709-sh603042", "hub-hub", 9, "comp6"),
    ("sh603709-sh600202", "hub-hub", 8, "comp6"),
    ("sh601212-sh603042", "hub-leaf6", 5, "comp6"),
    ("sh603630-sh600202", "hub-leaf6", 5, "comp6"),
    ("sz002805-sh603042", "hub-leaf6", 5, "comp6"),
    ("sh603628-sh603135", "hub-leaf-star", 3, "star"),
    ("sz000819-sh603135", "hub-leaf-star", 3, "star"),
    ("sz002707-sh603135", "hub-leaf-star", 3, "star"),
]
n = len(EDGES)
transit = [e - 1 for _, _, e, _ in EDGES]
assert transit == [8, 7, 4, 4, 4, 2, 2, 2] and sum(transit) == 33
u = F(1, n); u_contrib = u * u
share = [F(t, 33) for t in transit]
contrib = [s * s for s in share]
excess = [c - u_contrib for c in contrib]
HHI = sum(contrib); net = HHI - n * u_contrib
hub, leaf6, star, leaf = [0, 1], [2, 3, 4], [5, 6, 7], list(range(2, 8))
comp6 = list(range(5))
S = lambda idx, v: sum(v[i] for i in idx)

# --- reproduce 5510 / task numbers ---
assert HHI == F(173, 1089) and net == F(295, 8712)
assert S(leaf, excess) == F(-449, 11616)
for i in star:
    assert excess[i] == F(-833, 69696)
    assert f"{float(excess[i]):.6f}" == "-0.011952"          # task: 每边 -0.011952
star_ex = S(star, excess); leaf_ex = S(leaf, excess)
assert star_ex == F(-833, 23232) and f"{float(star_ex):.6f}" == "-0.035856"
assert star_ex / leaf_ex == F(833, 898)
assert f"{float(star_ex / leaf_ex):.6f}" == "0.927617"       # task: 占 0.927617
assert S(leaf6, excess) / leaf_ex == F(65, 898)
assert f"{float(S(leaf6, excess) / leaf_ex):.6f}" == "0.072383"

# --- per-edge: three star edges identical in every metric (tie, no ranking) ---
for i in star:
    assert (EDGES[i][2], transit[i], share[i], contrib[i], excess[i]) == \
           (3, 2, F(2, 33), F(4, 1089), F(-833, 69696))
    assert excess[i] / leaf_ex == F(833, 2694)               # 0.309206 each
    assert excess[i] / star_ex == F(1, 3)
assert max(excess[i] for i in star) == min(excess[i] for i in star)  # spread 0
within_hhi = sum((excess[i] / star_ex) ** 2 for i in star)
assert within_hhi == F(1, 3) and 1 / within_hhi == 3         # eff. edges = 3, Gini 0
# cumulative (any order, identical): 1/2/3 edges of leaf negative excess
cum = [k * excess[5] / leaf_ex for k in (1, 2, 3)]
assert cum == [F(833, 2694), F(833, 1347), F(833, 898)]

# --- component-scale vs within-component inequality (new) ---
# star = K1,3 (centre sh603135): within-component transit shares all 1/3.
W = F(S(star, transit), 33); W0 = F(3, 8)                    # actual vs edge-count weight
p = F(1, 3)
assert W == F(2, 11) and W * p == share[5] and W0 * p == u
assert share[5] - u == p * (W - W0) == F(-17, 264)           # all dev = scale term
within_ineq_hhi = 3 * p * p
assert within_ineq_hhi == F(1, 3)                            # = uniform 1/3, excess 0
# component table: comp6 (5 edges) + star (3) + isolated node (0 edges)
assert S(comp6, transit) == 27 and F(27, 33) == F(9, 11)
assert S(comp6, excess) == F(4859, 69696)
assert S(comp6, excess) + star_ex == net
assert S(comp6, excess) / net == F(4859, 2360)               # 2.058898
assert sum(share[i] - u for i in comp6) == F(17, 88)
assert sum(share[i] - u for i in star) == F(-17, 88)         # exact mirror

# --- gap x level factorisation: excess = -(u-s)(u+s) ---
gap, level = u - share[5], u + share[5]
assert (gap, level) == (F(17, 264), F(49, 264)) and -gap * level == excess[5]
gap6, level6 = u - share[2], u + share[2]
assert (gap6, level6) == (F(1, 264), F(65, 264)) and -gap6 * level6 == excess[2]
assert excess[5] / excess[2] == F(833, 65) == (gap / gap6) * (level / level6)
assert gap / gap6 == 17 and level / level6 == F(49, 65)

# --- denominators: same -0.035856 against hub / net / HHI / uniform ---
hub_ex = S(hub, excess)
assert star_ex / hub_ex == F(-357, 722)                      # -0.494460
assert star_ex / net == F(-2499, 2360)                       # -1.058898
assert star_ex / HHI == F(-2499, 11072)                      # -0.225704
assert S(star, contrib) == F(4, 363) and S(star, contrib) / HHI == F(12, 173)
assert S(star, contrib) / (3 * u_contrib) == F(256, 1089)    # 0.235078 of uniform
assert excess[5] / contrib[5] == F(-833, 256)                # -3.253906 (5510)

# --- dev^2 + linear, star share of mirror ---
star_sq = sum((share[i] - u) ** 2 for i in star)
star_lin = sum(2 * u * (share[i] - u) for i in star)
hub_lin = sum(2 * u * (share[i] - u) for i in hub)
assert star_sq == F(289, 23232) and star_lin == F(-17, 352)
assert star_sq + star_lin == star_ex
assert star_lin / hub_lin == F(-17, 18)                      # -0.944444 of mirror
assert star_sq / net == F(867, 2360)                         # 0.367373 of net
# uniform-share transit shortfall (accounting, total held fixed; not graph-realised)
assert F(33, 8) - 2 == F(17, 8)                              # 4.125 needed, short 2.125

def f(x, d=6): return f"{float(x):.{d}f}"

print("5515 star-component 3-edge negative-excess composition audit (续5510) formal_pass=0 audit-only")
print(f"transit={transit} sum=33 HHI={HHI}={f(HHI)} net={net}={f(net)} leaf_excess={leaf_ex}={f(leaf_ex)}")
print(f"star each excess={excess[5]}={f(excess[5])} (task -0.011952)  star sum={star_ex}={f(star_ex)}"
      f"  star/leaf={star_ex/leaf_ex}={f(star_ex/leaf_ex)} (task 0.927617)")
print()
print("PER-EDGE (star, 3 edges, identical):")
print(f"{'edge':<22}{'E':>3}{'transit':>8}{'share':>10}{'dev':>10}{'contrib':>10}{'excess':>10}"
      f"{'in_leaf':>10}{'in_star':>10}{'excess/HHI':>11}{'excess/net':>11}{'excess/hub':>11}")
for i in star:
    print(f"{EDGES[i][0]:<22}{EDGES[i][2]:>3}{transit[i]:>8}{f(share[i]):>10}{f(share[i]-u):>10}"
          f"{f(contrib[i]):>10}{f(excess[i]):>10}{f(excess[i]/leaf_ex):>10}{f(excess[i]/star_ex):>10}"
          f"{f(excess[i]/HHI):>11}{f(excess[i]/net):>11}{f(excess[i]/hub_ex):>11}")
print(f"within-star: spread(max-min excess)=0, excess-share HHI={within_hhi}={f(within_hhi)}, eff.edges=3, Gini=0")
print(f"cumulative of leaf neg.excess: 1 edge {f(cum[0])}, 2 edges {f(cum[1])}, 3 edges {f(cum[2])},"
      f" remainder leaf6 {f(S(leaf6,excess)/leaf_ex)}")
print()
print("COMPONENT TABLE (6-node / star K1,3 / isolated node):")
print(f"{'component':<14}{'nodes':>6}{'edges':>6}{'transit':>8}{'t_share':>10}{'edge_wt':>10}"
      f"{'contrib':>10}{'excess':>10}{'excess/net':>11}{'dev_sum':>10}")
for label, nodes, idx in [("comp6", 6, comp6), ("star", 4, star), ("isolated", 1, [])]:
    if idx:
        print(f"{label:<14}{nodes:>6}{len(idx):>6}{S(idx,transit):>8}{f(F(S(idx,transit),33)):>10}"
              f"{f(F(len(idx),8)):>10}{f(S(idx,contrib)):>10}{f(S(idx,excess)):>10}"
              f"{f(S(idx,excess)/net):>11}{f(sum(share[i]-u for i in idx)):>10}")
    else:
        print(f"{label:<14}{nodes:>6}{0:>6}{0:>8}{f(F(0)):>10}{f(F(0)):>10}{f(F(0)):>10}{f(F(0)):>10}{'-':>11}{f(F(0)):>10}")
print(f"scale-vs-inequality: W(star transit share)={W}={f(W)} vs edge-count weight W0={W0}={f(W0)},"
      f" W-W0={W-W0}={f(W-W0)}; within p=1/3 each, within HHI={within_ineq_hhi}={f(within_ineq_hhi)}=uniform -> within excess 0")
print(f"  per-edge dev = p*(W-W0) = (1/3)*({f(W-W0)}) = {f(p*(W-W0))}: 100% component-scale, 0% within-component inequality")
print()
print("GAP x LEVEL: excess = -(u-s)(u+s)")
print(f"  star each: gap u-s={gap}={f(gap)}, level u+s={level}={f(level)}, product={f(gap*level)}")
print(f"  leaf6 each: gap={gap6}={f(gap6)}, level={level6}={f(level6)}, product={f(gap6*level6)}")
print(f"  ratio star/leaf6 per edge = {excess[5]/excess[2]} = {f(excess[5]/excess[2])}"
      f" = gap ratio {gap/gap6} x level ratio {level/level6}={f(level/level6)}")
print()
print("SAME -0.035856, DIFFERENT DENOMINATORS (star sum):")
for label, val in [("leaf neg.excess", star_ex/leaf_ex), ("hub excess", star_ex/hub_ex),
                   ("net", star_ex/net), ("HHI", star_ex/HHI),
                   ("uniform contrib(3/64)", star_ex/(3*u_contrib)),
                   ("own contrib", star_ex/S(star,contrib))]:
    print(f"  star / {label:<24} = {val} = {f(val)}")
print(f"  star contrib={S(star,contrib)}={f(S(star,contrib))} = {f(S(star,contrib)/HHI)} of HHI,"
      f" {f(S(star,contrib)/(3*u_contrib))} of uniform contrib")
print(f"dev^2+linear (star sum): dev^2={star_sq}={f(star_sq)} ({f(star_sq/net)} of net)"
      f" 2u*dev={star_lin}={f(star_lin)} ({f(star_lin/hub_lin)} of hub linear mirror) sum={f(star_ex)}")
print(f"uniform-share transit needed per star edge (total fixed, accounting only): 33/8=4.125, actual 2, shortfall 17/8=2.125")
print("checks: all assertions passed; comp6+star excess=net; dev sums mirror +/-17/88")
print("formal_pass=0 (audit only; no filter, no threshold scan, freeze unchanged; economic quantities not rerun, 未核实)")
