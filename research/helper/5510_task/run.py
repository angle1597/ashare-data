#!/usr/bin/env python3
"""5510: 548 hub-leaf edge HHI negative-excess composition audit (续5505). Audit only, no filter.
Data self-contained: transit counts from 5500/5505 (edge betweenness 9,8,5,5,5,3,3,3; transit=E-1).
Exact rational arithmetic; assertions reproduce 5500/5505 numbers incl. leaf excess -0.038654.
"""
from fractions import Fraction as F

# (edge, type, E)  -- 沿5485/5500/5505; first two hub-hub, last six hub-leaf (audit target)
EDGES = [
    ("sh603709-sh603042", "hub-hub", 9),
    ("sh603709-sh600202", "hub-hub", 8),
    ("sh601212-sh603042", "hub-leaf6", 5),
    ("sh603630-sh600202", "hub-leaf6", 5),
    ("sz002805-sh603042", "hub-leaf6", 5),
    ("sh603628-sh603135", "hub-leaf-star", 3),
    ("sz000819-sh603135", "hub-leaf-star", 3),
    ("sz002707-sh603135", "hub-leaf-star", 3),
]
n = len(EDGES)
transit = [e - 1 for _, _, e in EDGES]
assert transit == [8, 7, 4, 4, 4, 2, 2, 2] and sum(transit) == 33
assert sum(e for _, _, e in EDGES) == 41

u = F(1, n)                 # uniform share 1/8
u_contrib = u * u           # 1/64
share = [F(t, 33) for t in transit]
contrib = [s * s for s in share]
excess = [c - u_contrib for c in contrib]
HHI = sum(contrib)
HHI_self = n * u_contrib
net = HHI - HHI_self

# --- reproduce 5500/5505 ---
assert HHI == F(173, 1089) and abs(float(HHI) - 0.158861) < 5e-7
assert HHI_self == F(1, 8) and abs(float(1 / HHI) - 6.294798) < 5e-7
assert net == F(295, 8712) and abs(float(net) - 0.033861) < 5e-7
hub = [0, 1]; leaf = list(range(2, 8))
leaf6 = [2, 3, 4]; star = [5, 6, 7]
hub_excess = sum(excess[i] for i in hub)
leaf_excess = sum(excess[i] for i in leaf)
assert hub_excess == F(2527, 34848) and abs(float(hub_excess) - 0.072515) < 5e-7
assert leaf_excess == F(-449, 11616)
assert abs(float(leaf_excess) - (-0.038654)) < 5e-7, float(leaf_excess)  # given -0.038654 (6dp)
assert hub_excess + leaf_excess == net
assert sum(excess) == net and sum(contrib) == HHI
assert leaf_excess / net == F(-1347, 1180) and abs(float(leaf_excess / net) - (-1.141525)) < 5e-7
assert leaf_excess / HHI == F(-1347, 5536) and abs(float(leaf_excess / HHI) - (-0.243316)) < 5e-7

# --- per-edge leaf excess: two distinct values only (transit 4 vs 2) ---
for i in leaf6:
    assert excess[i] == F(-65, 69696) and abs(float(excess[i]) - (-0.000933)) < 5e-7
for i in star:
    assert excess[i] == F(-833, 69696) and abs(float(excess[i]) - (-0.011952)) < 5e-7
leaf6_excess = sum(excess[i] for i in leaf6)
star_excess = sum(excess[i] for i in star)
assert leaf6_excess == F(-65, 23232) and star_excess == F(-833, 23232)
assert leaf6_excess + star_excess == leaf_excess
# shares of leaf negative excess (positive fractions, both subgroups negative)
assert leaf6_excess / leaf_excess == F(195, 2694)
assert star_excess / leaf_excess == F(2499, 2694)
assert leaf6_excess / leaf_excess + star_excess / leaf_excess == 1

def f(x, d=6): return f"{float(x):.{d}f}"

print("5510 hub-leaf HHI negative-excess composition audit (续5505) formal_pass=0 audit-only")
print(f"transit={transit} sum=33 HHI={HHI}={f(HHI)} eff={f(1/HHI)} self_HHI={f(HHI_self)} net={net}={f(net)}")
print(f"leaf excess (6 edges) = {leaf_excess} = {f(leaf_excess)}  (given -0.038654, match at 6dp: {f(leaf_excess)=='-0.038654'})")
print(f"hub excess (2 edges, 5505) = {hub_excess} = {f(hub_excess)} ; hub+leaf=net {hub_excess+leaf_excess==net}")
print()
print("PER-EDGE (hub-leaf, 6 edges):")
print(f"{'edge':<22}{'type':<14}{'E':>3}{'transit':>8}{'share':>10}{'dev_vs_u':>10}{'contrib':>10}{'excess':>10}"
      f"{'excess_in_leaf':>15}{'excess/HHI':>11}{'contrib/HHI':>12}{'excess/net':>11}{'excess/unif':>12}{'excess/contrib':>15}")
for i in leaf:
    name, typ, e = EDGES[i]
    print(f"{name:<22}{typ:<14}{e:>3}{transit[i]:>8}{f(share[i]):>10}{f(share[i]-u):>10}{f(contrib[i]):>10}{f(excess[i]):>10}"
          f"{f(excess[i]/leaf_excess):>15}{f(excess[i]/HHI):>11}{f(contrib[i]/HHI):>12}{f(excess[i]/net):>11}"
          f"{f(excess[i]/u_contrib):>12}{f(excess[i]/contrib[i]):>15}")
for label, idx in [("hub-leaf6 sum(3)", leaf6), ("hub-leaf-star sum(3)", star), ("hub-leaf sum(6)", leaf)]:
    ex = sum(excess[i] for i in idx); co = sum(contrib[i] for i in idx)
    unif = len(idx) * u_contrib
    print(f"{label:<36}{sum(EDGES[i][2] for i in idx):>3}{sum(transit[i] for i in idx):>8}"
          f"{f(sum(share[i] for i in idx)):>10}{f(sum(share[i]-u for i in idx)):>10}"
          f"{f(co):>10}{f(ex):>10}{f(ex/leaf_excess):>15}{f(ex/HHI):>11}{f(co/HHI):>12}"
          f"{f(ex/net):>11}{f(ex/unif):>12}{f(ex/co):>15}")
print()
print("EXCESS DECOMPOSITION excess = dev^2 + 2*u*dev  (dev = share - 1/8; dev<0 for all 6 leaf edges):")
for label, idx in [("hub-leaf6 (each)", [2]), ("hub-leaf-star (each)", [5]),
                   ("hub-leaf6 sum(3)", leaf6), ("hub-leaf-star sum(3)", star), ("hub-leaf sum(6)", leaf)]:
    ex = sum(excess[i] for i in idx)
    sq = sum((share[i] - u) ** 2 for i in idx)
    lin = sum(2 * u * (share[i] - u) for i in idx)
    assert sq + lin == ex
    print(f"  {label:<22} dev_sum={f(sum(share[i]-u for i in idx))} dev^2={sq}={f(sq)} ({f(sq/ex)} of excess)"
          f" 2u*dev={lin}={f(lin)} ({f(lin/ex)} of excess) sum={f(ex)}")
# mirror identity vs hub (5505): linear terms cancel exactly, net = total dev^2
hub_sq = sum((share[i] - u) ** 2 for i in hub); hub_lin = sum(2 * u * (share[i] - u) for i in hub)
leaf_sq = sum((share[i] - u) ** 2 for i in leaf); leaf_lin = sum(2 * u * (share[i] - u) for i in leaf)
assert hub_lin == F(9, 176) and leaf_lin == F(-9, 176) and hub_lin + leaf_lin == 0
assert hub_sq + leaf_sq == net
print(f"  mirror: hub 2u*dev={f(hub_lin)} + leaf 2u*dev={f(leaf_lin)} = 0 (sum dev=0);"
      f" hub dev^2={f(hub_sq)} + leaf dev^2={f(leaf_sq)} = net {f(net)}")
print()
print(f"checks: sum(contrib)=HHI {sum(contrib)==HHI}; hub_excess+leaf_excess=net {hub_excess+leaf_excess==net};"
      f" leaf6+star=leaf {leaf6_excess+star_excess==leaf_excess};"
      f" star share of leaf excess={f(star_excess/leaf_excess)}, leaf6 share={f(leaf6_excess/leaf_excess)}")
print(f"leaf offset: leaf_excess={f(leaf_excess)} = {f(leaf_excess/net)} x net; hub excess = {f(hub_excess/net)} x net (>1 due to offset)")
print("formal_pass=0 (audit only; no filter, no threshold scan, freeze unchanged)")
