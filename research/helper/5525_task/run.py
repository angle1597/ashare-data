#!/usr/bin/env python3
"""5525: 548 six-node component within-inequality per-edge composition audit (续5520).
Audit only, no filter, no threshold scan. Self-contained data from 5520/5515.
Exact rational arithmetic. Reproduces comp6 excess +0.069717 = scale +0.055759
(79.9794%) + within-inequality@actual +0.013958 (20.0206%), then decomposes the
within term per edge under TWO allocations that sum to the same total:
 A diff allocation  within_i = W^2*(p_i^2 - 1/m^2)      (scale_i+within_i = excess_i)
 B centred-square   within_i = W^2*(p_i - 1/m)^2 >= 0   (differs by a zero-sum linear term)
and contrasts each with the uniform per-edge scale term. Economic quantities
NOT rerun (未核实).
"""
from fractions import Fraction as F

EDGES = [
    ("sh603709-sh603042", "hub-hub",       9, "comp6"),
    ("sh603709-sh600202", "hub-hub",       8, "comp6"),
    ("sh601212-sh603042", "hub-leaf6",     5, "comp6"),
    ("sh603630-sh600202", "hub-leaf6",     5, "comp6"),
    ("sz002805-sh603042", "hub-leaf6",     5, "comp6"),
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
assert HHI == F(173, 1089) and net == F(295, 8712)
idx6 = [i for i, e in enumerate(EDGES) if e[3] == "comp6"]
idxs = [i for i, e in enumerate(EDGES) if e[3] == "star"]

# --- reproduce 5520 comp6 headline numbers (task numbers) ---
m, T = len(idx6), sum(transit[i] for i in idx6)
W, W0 = F(T, 33), F(m, n)
assert (m, T) == (5, 27) and W == F(27, 33) == F(9, 11) and W0 == F(5, 8)
assert W - W0 == F(17, 88)
p = [F(transit[i], T) for i in idx6]
assert p == [F(8, 27), F(7, 27), F(4, 27), F(4, 27), F(4, 27)]
H_in = sum(x * x for x in p); dH = H_in - F(1, m)
assert H_in == F(161, 729) and dH == F(76, 3645)
exc6 = sum(excess[i] for i in idx6)
scale = (W * W - W0 * W0) / m
ineq_actual = W * W * dH
ineq_base = W0 * W0 * dH
interact = (W * W - W0 * W0) * dH
assert exc6 == F(4859, 69696) and f"{float(exc6):.6f}" == "0.069717"
assert scale == F(2159, 38720) and f"{float(scale):.6f}" == "0.055759"
assert ineq_actual == F(76, 5445) and f"{float(ineq_actual):.6f}" == "0.013958"
assert ineq_base == F(95, 11664) and f"{float(ineq_base):.6f}" == "0.008145"
assert scale + ineq_actual == exc6 and scale + ineq_base + interact == exc6
assert f"{float(scale / exc6) * 100:.4f}" == "79.9794"
assert f"{float(ineq_actual / exc6) * 100:.4f}" == "20.0206"

# --- per-edge decomposition of the within term, two allocations ---
# scale_i: uniform per edge, scale/m = (W^2-W0^2)/m^2 (5520 scale at uniform within)
scale_i = (W * W - W0 * W0) / (m * m)
assert scale_i == F(2159, 193600) and m * scale_i == scale
rows = []
for k, i in enumerate(idx6):
    dp2 = p[k] * p[k] - F(1, m * m)          # A kernel: p^2 - (1/m)^2
    sq = (p[k] - F(1, m)) ** 2               # B kernel: (p - 1/m)^2
    lin = 2 * W * W * F(1, m) * (p[k] - F(1, m))   # A - B, zero-sum
    r = dict(edge=EDGES[i][0], cls=EDGES[i][1], p=p[k], excess=excess[i],
             scale_i=scale_i,
             within_A=W * W * dp2, within_B=W * W * sq, lin=lin,
             base_A=W0 * W0 * dp2, inter_A=(W * W - W0 * W0) * dp2)
    # A is the excess-consistent allocation; B is not (needs the linear term)
    assert r["scale_i"] + r["within_A"] == r["excess"]
    assert r["base_A"] + r["inter_A"] == r["within_A"]
    assert r["within_A"] - r["within_B"] == r["lin"]
    assert r["scale_i"] + r["within_B"] + r["lin"] == r["excess"]
    rows.append(r)
# both allocations sum to the same within total; linear term cancels
assert sum(r["within_A"] for r in rows) == ineq_actual
assert sum(r["within_B"] for r in rows) == ineq_actual
assert sum(r["lin"] for r in rows) == 0
assert sum(r["base_A"] for r in rows) == ineq_base
assert sum(r["inter_A"] for r in rows) == interact
assert all(r["within_B"] >= 0 for r in rows)          # B never negative
# exact per-edge values (hub-hub x2, hub-leaf x3 identical)
assert [r["within_A"] for r in rows] == [F(871, 27225), F(496, 27225)] + [F(-329, 27225)] * 3
assert [r["within_B"] for r in rows] == [F(169, 27225), F(64, 27225)] + [F(49, 27225)] * 3
assert [r["excess"] for r in rows] == [F(3007, 69696), F(2047, 69696)] + [F(-65, 69696)] * 3
assert f"{float(rows[0]['within_A']):.6f}" == "0.031993"
assert f"{float(rows[1]['within_A']):.6f}" == "0.018219"
assert f"{float(rows[2]['within_A']):.6f}" == "-0.012084"
assert f"{float(scale_i):.6f}" == "0.011152"
# grouped: hub-hub pair vs three hub-leaf edges
hub_A = rows[0]["within_A"] + rows[1]["within_A"]
leaf_A = sum(r["within_A"] for r in rows[2:])
hub_B = rows[0]["within_B"] + rows[1]["within_B"]
leaf_B = sum(r["within_B"] for r in rows[2:])
hub_exc = rows[0]["excess"] + rows[1]["excess"]
leaf_exc = sum(r["excess"] for r in rows[2:])
assert hub_A == F(1367, 27225) and leaf_A == F(-329, 9075) and hub_A + leaf_A == ineq_actual
assert hub_B == F(233, 27225) and leaf_B == F(49, 9075) and hub_B + leaf_B == ineq_actual
assert hub_exc + leaf_exc == exc6 and leaf_exc < 0 < hub_exc
# A-allocation shares of the net within term exceed 100% / go negative (gross >> net)
assert hub_A / ineq_actual == F(1367, 380) and leaf_A / ineq_actual == F(-987, 380)
assert hub_B / ineq_actual == F(233, 380) and leaf_B / ineq_actual == F(147, 380)
# within_A vs per-edge scale contrast: hub edges within > scale, leaf within < -scale
assert rows[0]["within_A"] > scale_i and rows[1]["within_A"] > scale_i
assert rows[2]["within_A"] < -scale_i           # hence leaf excess < 0 despite scale_i > 0
assert abs(leaf_A) > 2 * ineq_actual            # gross leaf offset > 2x the net within term

# --- star contrast: within term identically zero under both allocations ---
ms, Ts = len(idxs), sum(transit[i] for i in idxs)
Ws, W0s = F(Ts, 33), F(ms, n)
ps = [F(transit[i], Ts) for i in idxs]
assert ps == [F(1, 3)] * 3
assert all(Ws * Ws * (x * x - F(1, ms * ms)) == 0 for x in ps)
assert all(Ws * Ws * (x - F(1, ms)) ** 2 == 0 for x in ps)
star_scale_i = (Ws * Ws - W0s * W0s) / (ms * ms)
assert all(excess[i] == star_scale_i for i in idxs)   # star excess = pure scale (5520)

def f(x, d=6): return f"{float(x):.{d}f}"
def pc(x): return f"{float(x) * 100:.4f}%"

print("5525 comp6 within-inequality per-edge composition audit (续5520) formal_pass=0 audit-only")
print(f"transit={transit} sum=33 HHI={HHI}={f(HHI)} net={net}={f(net)}")
print(f"comp6 W=27/33={W}={f(W)} W0={W0}={f(W0)} m=5 p={[str(x) for x in p]}"
      f" H_in={H_in}={f(H_in)} dH={dH}={f(dH)}")
print(f"excess={exc6}={f(exc6)} = scale {scale}={f(scale)} ({pc(scale / exc6)})"
      f" + within@actual {ineq_actual}={f(ineq_actual)} ({pc(ineq_actual / exc6)})")
print(f"within@actual = ineq@base {ineq_base}={f(ineq_base)} + interact {interact}={f(interact)}")
print()
print("PER-EDGE: scale_i uniform (W^2-W0^2)/m^2; A within=W^2(p^2-1/m^2) [scale_i+A=excess];"
      " B within=W^2(p-1/m)^2>=0 [A-B=zero-sum linear]")
print(f"{'edge':<22}{'class':<10}{'p':>9}{'excess':>10}{'scale_i':>10}{'within_A':>10}"
      f"{'A/ineq':>10}{'A/scale_i':>10}{'within_B':>10}{'B/ineq':>10}{'linear':>10}")
for r in rows:
    print(f"{r['edge']:<22}{r['cls']:<10}{f(r['p']):>9}{f(r['excess']):>10}{f(r['scale_i']):>10}"
          f"{f(r['within_A']):>10}{pc(r['within_A'] / ineq_actual):>10}"
          f"{f(r['within_A'] / r['scale_i'], 4):>10}{f(r['within_B']):>10}"
          f"{pc(r['within_B'] / ineq_actual):>10}{f(r['lin']):>10}")
print(f"{'TOTAL comp6':<32}{'':>9}{f(exc6):>10}{f(scale):>10}{f(ineq_actual):>10}"
      f"{pc(F(1)):>10}{'':>10}{f(ineq_actual):>10}{pc(F(1)):>10}{f(F(0)):>10}")
print()
print("PER-EDGE A SPLIT: within_A = ineq@base_i + interact_i")
for r in rows:
    print(f"{r['edge']:<22} base_A={r['base_A']}={f(r['base_A'])}"
          f" interact_A={r['inter_A']}={f(r['inter_A'])} within_A={f(r['within_A'])}")
print(f"sum base_A={f(ineq_base)} interact_A={f(interact)}")
print()
print("GROUPED hub-hub(2) vs hub-leaf(3):")
print(f"hub2 : excess={f(hub_exc)} ({pc(hub_exc / exc6)} of comp6 excess)"
      f" scale={f(2 * scale_i)} within_A={hub_A}={f(hub_A)} ({pc(hub_A / ineq_actual)} of net within)"
      f" within_B={hub_B}={f(hub_B)} ({pc(hub_B / ineq_actual)})")
print(f"leaf3: excess={f(leaf_exc)} ({pc(leaf_exc / exc6)} of comp6 excess)"
      f" scale={f(3 * scale_i)} within_A={leaf_A}={f(leaf_A)} ({pc(leaf_A / ineq_actual)} of net within)"
      f" within_B={leaf_B}={f(leaf_B)} ({pc(leaf_B / ineq_actual)})")
print("net within +0.013958 is a small residual: A-allocation gross hub +0.050211"
      " offset by leaf -0.036253; B-allocation splits it 61.3158%/38.6842% all-positive")
print("leaf edge: scale_i +0.011152 but within_A -0.012084 (A/scale_i=-1.0836) -> excess -0.000933;"
      " under B the same edge is +0.001800, sign is allocation-dependent, not an edge property")
print(f"star contrast: p=1/3 each, within A=B=0 per edge, excess=scale_i={f(star_scale_i)} each (5520)")
print()
print("checks: all assertions passed; headline +0.069717/+0.055759/+0.013958 reproduced;"
      " A and B both sum to within total, linear term zero-sum, scale_i+A=excess per edge")
print("formal_pass=0 (audit only; no filter, no threshold scan, freeze unchanged;"
      " economic quantities not rerun, 未核实)")
