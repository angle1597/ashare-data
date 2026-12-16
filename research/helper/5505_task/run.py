#!/usr/bin/env python3
"""5505: 548 hub-hub edge HHI excess composition audit (续5500). Audit only, no filter.
Data self-contained: transit counts from 5500/5485 (edge betweenness 9,8,5,5,5,3,3,3; transit=E-1).
Exact rational arithmetic; assertions reproduce 5500 numbers and correct the title's 0.653179.
"""
from fractions import Fraction as F

# (edge, type, E)  -- 沿5485/5500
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

# --- reproduce 5500 ---
assert HHI == F(173, 1089) and abs(float(HHI) - 0.158861) < 5e-7
assert HHI_self == F(1, 8) and abs(float(1 / HHI) - 6.294798) < 5e-7
assert net == F(295, 8712) and abs(float(net) - 0.033861) < 5e-7
hub = [0, 1]; leaf = list(range(2, 8))
hub_excess = sum(excess[i] for i in hub)
leaf_excess = sum(excess[i] for i in leaf)
assert excess[0] == F(3007, 69696) and excess[1] == F(2047, 69696)
assert hub_excess == F(2527, 34848) and abs(float(hub_excess) - 0.072515) < 5e-7
assert abs(float(leaf_excess) - (-0.038654)) < 5e-7
assert hub_excess + leaf_excess == net
assert sum(excess) == net and sum(contrib) == HHI

# --- title correction: 0.653179 is contribution share, NOT excess share ---
hub_contrib = sum(contrib[i] for i in hub)
assert hub_contrib == F(113, 1089)
assert hub_contrib / HHI == F(113, 173)
assert abs(float(hub_contrib / HHI) - 0.653179) < 5e-7          # <- source of title number
assert hub_excess / HHI == F(2527, 5536)
assert abs(float(hub_excess / HHI) - 0.456467) < 5e-7           # true excess share of HHI
# decomposition of 0.653179 = uniform baseline part + excess part
uniform_part = 2 * u_contrib
assert uniform_part == F(1, 32) and hub_contrib == uniform_part + hub_excess
assert uniform_part / HHI == F(1089, 5536)
assert uniform_part / HHI + hub_excess / HHI == hub_contrib / HHI

def f(x, d=6): return f"{float(x):.{d}f}"

print("5505 hub-hub HHI excess composition audit (续5500) formal_pass=0 audit-only")
print(f"transit={transit} sum=33 HHI={HHI}={f(HHI)} eff={f(1/HHI)} self_HHI={f(HHI_self)} net={net}={f(net)}")
print()
print("TITLE CORRECTION:")
print(f"  hub excess = {hub_excess} = {f(hub_excess)} ; excess/HHI = {hub_excess/HHI} = {f(hub_excess/HHI)}  (NOT 0.653179)")
print(f"  hub contrib = {hub_contrib} = {f(hub_contrib)} ; contrib/HHI = {hub_contrib/HHI} = {f(hub_contrib/HHI)}  (= title 0.653179)")
print(f"  0.653179 decomposes: uniform baseline {uniform_part}={f(uniform_part)} ({f(uniform_part/HHI)} of HHI)"
      f" + excess {f(hub_excess)} ({f(hub_excess/HHI)} of HHI)")
print()
print("PER-EDGE (hub-hub):")
print(f"{'edge':<22}{'E':>3}{'transit':>8}{'share':>10}{'dev_vs_u':>10}{'contrib':>10}{'excess':>10}"
      f"{'excess_in_hub':>14}{'excess/HHI':>11}{'contrib/HHI':>12}{'excess/net':>11}{'excess/unif':>12}{'excess/contrib':>15}")
for i in hub:
    name, typ, e = EDGES[i]
    print(f"{name:<22}{e:>3}{transit[i]:>8}{f(share[i]):>10}{f(share[i]-u):>10}{f(contrib[i]):>10}{f(excess[i]):>10}"
          f"{f(excess[i]/hub_excess):>14}{f(excess[i]/HHI):>11}{f(contrib[i]/HHI):>12}{f(excess[i]/net):>11}"
          f"{f(excess[i]/u_contrib):>12}{f(excess[i]/contrib[i]):>15}")
print(f"{'hub-hub sum':<22}{17:>3}{15:>8}{f(sum(share[i] for i in hub)):>10}{f(sum(share[i]-u for i in hub)):>10}"
      f"{f(hub_contrib):>10}{f(hub_excess):>10}{f(F(1)):>14}{f(hub_excess/HHI):>11}{f(hub_contrib/HHI):>12}"
      f"{f(hub_excess/net):>11}{f(hub_excess/uniform_part):>12}{f(hub_excess/hub_contrib):>15}")
print(f"{'hub-leaf sum(6)':<22}{24:>3}{18:>8}{f(sum(share[i] for i in leaf)):>10}{f(sum(share[i]-u for i in leaf)):>10}"
      f"{f(sum(contrib[i] for i in leaf)):>10}{f(leaf_excess):>10}{'--':>14}{f(leaf_excess/HHI):>11}"
      f"{f(sum(contrib[i] for i in leaf)/HHI):>12}{f(leaf_excess/net):>11}{'--':>12}{'--':>15}")
assert hub_excess / net == F(2527, 1180) and leaf_excess / net == F(-1347, 1180)
print()
print("EXCESS DECOMPOSITION excess = dev^2 + 2*u*dev  (dev = share - 1/8):")
tot_sq = tot_lin = F(0)
for i in hub:
    dev = share[i] - u
    sq, lin = dev * dev, 2 * u * dev
    assert sq + lin == excess[i]
    tot_sq += sq; tot_lin += lin
    print(f"  {EDGES[i][0]} dev={dev}={f(dev)} dev^2={f(sq)} ({f(sq/excess[i])} of own excess)"
          f" 2u*dev={f(lin)} ({f(lin/excess[i])}) sum={f(excess[i])}")
assert tot_sq + tot_lin == hub_excess
print(f"  pooled dev^2={tot_sq}={f(tot_sq)} ({f(tot_sq/hub_excess)} of hub excess)"
      f" 2u*dev sum={tot_lin}={f(tot_lin)} ({f(tot_lin/hub_excess)})")
print()
print(f"checks: sum(contrib)=HHI {sum(contrib)==HHI}; hub_excess+leaf_excess=net {hub_excess+leaf_excess==net};"
      f" excess/HHI+uniform/HHI=contrib/HHI {hub_excess/HHI+uniform_part/HHI==hub_contrib/HHI}")
print(f"leaf offset: leaf_excess={f(leaf_excess)} = {f(leaf_excess/net)} x net; hub excess = {f(hub_excess/net)} x net (>1 due to offset)")
print("formal_pass=0 (audit only; no filter, no threshold scan, freeze unchanged)")
