#!/usr/bin/env python3
"""5520: 548 component-scale difference composition audit (续5515).
Audit only, no filter, no threshold scan. Self-contained data from 5515/5510.
Exact rational arithmetic. Reproduces star W=2/11 vs edge weight 3/8,
delta=-17/88, and audits the mirror 6-node component W=27/33=9/11 vs 5/8,
delta=+17/88: per-component dev / excess / scale-vs-within-inequality
decomposition, plus the isolated node. Economic quantities NOT rerun (未核实).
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
# component -> node count (11 nodes total: 6 + 4 + 1 isolated)
NODES = {"comp6": 6, "star": 4, "isolated": 1}
n = len(EDGES)                                   # 8 edges
transit = [e - 1 for _, _, e, _ in EDGES]
assert transit == [8, 7, 4, 4, 4, 2, 2, 2] and sum(transit) == 33
u = F(1, n); u_contrib = u * u                   # uniform share / contrib per edge
share = [F(t, 33) for t in transit]
contrib = [s * s for s in share]
excess = [c - u_contrib for c in contrib]
HHI = sum(contrib); net = HHI - n * u_contrib
assert HHI == F(173, 1089) and net == F(295, 8712)
idx = {c: [i for i, e in enumerate(EDGES) if e[3] == c] for c in ("comp6", "star")}
idx["isolated"] = []
S = lambda ii, v: sum(v[i] for i in ii)

# --- per-component aggregates ---
comp = {}
for c in ("comp6", "star", "isolated"):
    ii = idx[c]; m = len(ii); T = S(ii, transit)
    W = F(T, 33)                                 # transit share
    W0 = F(m, n)                                 # edge-count weight
    comp[c] = dict(nodes=NODES[c], m=m, T=T, W=W, W0=W0, delta=W - W0,
                   node_share=F(NODES[c], 11),
                   dev_sum=sum(share[i] - u for i in ii),
                   contrib=S(ii, contrib), excess=S(ii, excess),
                   expected=W0 * 33)             # transit if paid at edge weight

# --- reproduce 5515 star numbers + 6-node mirror (task numbers) ---
st, c6, iso = comp["star"], comp["comp6"], comp["isolated"]
assert st["W"] == F(6, 33) == F(2, 11) and st["W0"] == F(3, 8)
assert st["delta"] == F(-17, 88)
assert f"{float(st['W']):.6f}" == "0.181818" and f"{float(st['W0']):.6f}" == "0.375000"
assert f"{float(st['delta']):.6f}" == "-0.193182"
assert c6["T"] == 27 and c6["W"] == F(27, 33) == F(9, 11) and c6["W0"] == F(5, 8)
assert c6["delta"] == F(17, 88) == -st["delta"]          # exact mirror
assert f"{float(c6['W']):.6f}" == "0.818182" and f"{float(c6['W0']):.6f}" == "0.625000"
assert f"{float(c6['delta']):.6f}" == "0.193182"
assert iso["m"] == 0 and iso["T"] == 0 and iso["W"] == iso["W0"] == iso["delta"] == 0
assert st["delta"] + c6["delta"] + iso["delta"] == 0
assert sum(comp[c]["W"] for c in comp) == 1 and sum(comp[c]["W0"] for c in comp) == 1
# expected transit at edge weight: surplus/deficit mirror +-51/8
assert c6["expected"] == F(165, 8) and c6["T"] - c6["expected"] == F(51, 8)
assert st["expected"] == F(99, 8) and st["T"] - st["expected"] == F(-51, 8)
assert iso["expected"] == 0
# relative scale: W/W0 and delta/W0
assert c6["W"] / c6["W0"] == F(72, 55) and st["W"] / st["W0"] == F(16, 33)
assert c6["delta"] / c6["W0"] == F(17, 55) and st["delta"] / st["W0"] == F(-17, 33)
assert F(c6["T"], c6["m"]) == F(27, 5) and F(st["T"], st["m"]) == 2   # avg transit/edge
# node-share contrast (accounting only; HHI denominator is edges, not nodes)
assert [comp[c]["node_share"] for c in ("comp6", "star", "isolated")] == [F(6, 11), F(4, 11), F(1, 11)]
assert c6["W"] - c6["node_share"] == F(3, 11)
assert st["W"] - st["node_share"] == F(-2, 11)
assert iso["W"] - iso["node_share"] == F(-1, 11)
assert c6["W0"] - c6["node_share"] == F(7, 88)
assert st["W0"] - st["node_share"] == F(1, 88)
assert iso["W0"] - iso["node_share"] == F(-8, 88)

# --- dev: dev_sum per component is exactly delta (within terms cancel) ---
for c in comp:
    assert comp[c]["dev_sum"] == comp[c]["delta"]
assert c6["excess"] == F(4859, 69696) and st["excess"] == F(-833, 23232)
assert c6["excess"] + st["excess"] + iso["excess"] == net
assert c6["contrib"] == F(161, 1089) and st["contrib"] == F(4, 363)

# --- scale vs within-component inequality, exact three-term decomposition ---
# s_i = W*p_i (p_i = within-component transit share); uniform u = W0/m.
# excess_C = W^2*H_in - W0^2/m,  H_in = sum p_i^2
#          = (W^2-W0^2)/m            [scale, at uniform within]
#          + W0^2*(H_in-1/m)         [within inequality, at baseline scale]
#          + (W^2-W0^2)*(H_in-1/m)   [interaction]
# Two-term form: scale + W^2*(H_in-1/m) [within at actual scale].
for c in ("comp6", "star"):
    d = comp[c]; ii = idx[c]
    p = [F(transit[i], d["T"]) for i in ii]
    H_in = sum(x * x for x in p); dH = H_in - F(1, d["m"])
    dW2 = d["W"] ** 2 - d["W0"] ** 2
    d.update(p=p, H_in=H_in, dH=dH,
             scale=dW2 / d["m"], ineq_base=d["W0"] ** 2 * dH,
             interact=dW2 * dH, ineq_actual=d["W"] ** 2 * dH)
    assert d["scale"] + d["ineq_base"] + d["interact"] == d["excess"]
    assert d["scale"] + d["ineq_actual"] == d["excess"]
    assert d["ineq_base"] + d["interact"] == d["ineq_actual"]
# star: within perfectly uniform -> 100% scale, 0% inequality (5515)
assert st["p"] == [F(1, 3)] * 3 and st["H_in"] == F(1, 3) and st["dH"] == 0
assert st["scale"] == st["excess"] == F(-833, 23232)
assert st["ineq_base"] == st["interact"] == st["ineq_actual"] == 0
# comp6: within concentrated (p = 8/27,7/27,4/27,4/27,4/27)
assert c6["p"] == [F(8, 27), F(7, 27), F(4, 27), F(4, 27), F(4, 27)]
assert c6["H_in"] == F(161, 729) and c6["dH"] == F(76, 3645)
assert 1 / c6["H_in"] == F(729, 161)                     # eff. edges 4.527950 < 5
assert c6["scale"] == F(2159, 38720)
assert c6["ineq_base"] == F(95, 11664)
assert c6["ineq_actual"] == F(76, 5445)
assert c6["interact"] == c6["ineq_actual"] - c6["ineq_base"] > 0
assert c6["H_in"] / F(1, 5) - 1 == F(76, 729)            # within HHI +10.425% over uniform

# --- per-edge dev three-term: s_i-u = delta/m + W0*(p_i-1/m) + delta*(p_i-1/m) ---
dev_terms = {}
for c in ("comp6", "star"):
    d = comp[c]
    for k, i in enumerate(idx[c]):
        dp = d["p"][k] - F(1, d["m"])
        terms = (d["delta"] / d["m"], d["W0"] * dp, d["delta"] * dp)
        assert sum(terms) == share[i] - u
        dev_terms[i] = terms
    # within + interaction cancel inside a component: dev_sum is pure scale
    assert sum(dev_terms[i][1] for i in idx[c]) == 0
    assert sum(dev_terms[i][2] for i in idx[c]) == 0
    assert sum(dev_terms[i][0] for i in idx[c]) == d["delta"]
assert dev_terms[5] == (F(-17, 264), F(0), F(0))         # star edge: pure scale
assert dev_terms[0][0] == F(17, 440) and share[0] - u == F(31, 264)
assert share[2] - u == F(-1, 264)                        # comp6 leaf: scale + cancelled

# --- dev^2 + linear per component (linear mirrors, dev^2 sums to net) ---
for c in comp:
    ii = idx[c]
    comp[c]["dev2"] = sum((share[i] - u) ** 2 for i in ii)
    comp[c]["linear"] = sum(2 * u * (share[i] - u) for i in ii)
    assert comp[c]["dev2"] + comp[c]["linear"] == comp[c]["excess"]
assert c6["dev2"] == F(1493, 69696) and c6["linear"] == F(17, 352)
assert st["dev2"] == F(289, 23232) and st["linear"] == F(-17, 352)
assert iso["dev2"] == iso["linear"] == 0
assert c6["dev2"] + st["dev2"] == net and c6["linear"] + st["linear"] == 0

def f(x, d=6): return f"{float(x):.{d}f}"

print("5520 component-scale difference composition audit (续5515) formal_pass=0 audit-only")
print(f"transit={transit} sum=33 HHI={HHI}={f(HHI)} net={net}={f(net)}")
print(f"star W={st['W']}={f(st['W'])} vs edge weight {st['W0']}={f(st['W0'])} delta={st['delta']}={f(st['delta'])}")
print(f"comp6 W=27/33={c6['W']}={f(c6['W'])} vs edge weight {c6['W0']}={f(c6['W0'])} delta=+{c6['delta']}={f(c6['delta'])} (exact mirror)")
print()
print("PER-COMPONENT TABLE:")
print(f"{'component':<10}{'nodes':>6}{'edges':>6}{'transit':>8}{'W':>10}{'W0':>10}{'delta':>10}"
      f"{'expT':>9}{'surplus':>10}{'avgT':>10}{'W/W0':>10}{'node_sh':>10}")
for c in ("comp6", "star", "isolated"):
    d = comp[c]
    avg = f(F(d['T'], d['m'])) if d['m'] else "-"
    ratio = f(d['W'] / d['W0']) if d['m'] else "-"
    print(f"{c:<10}{d['nodes']:>6}{d['m']:>6}{d['T']:>8}{f(d['W']):>10}{f(d['W0']):>10}{f(d['delta']):>10}"
          f"{f(d['expected'],3):>9}{f(d['T']-d['expected'],3):>10}{avg:>10}{ratio:>10}{f(d['node_share']):>10}")
print(f"delta/W0: comp6 {c6['delta']/c6['W0']}={f(c6['delta']/c6['W0'])}  star {st['delta']/st['W0']}={f(st['delta']/st['W0'])}"
      f"  (global avg transit/edge 33/8=4.125)")
print(f"W-node_share: comp6 +3/11={f(F(3,11))} star -2/11={f(F(-2,11))} isolated -1/11={f(F(-1,11))};"
      f" W0-node_share: +7/88, +1/88, -8/88 (sum 0; node share is not the HHI denominator)")
print()
print("DEV / EXCESS PER COMPONENT (dev_sum = delta exactly; within terms cancel):")
print(f"{'component':<10}{'dev_sum':>10}{'contrib':>10}{'unif_con':>10}{'excess':>10}{'excess/net':>11}{'dev2':>10}{'linear':>10}")
for c in ("comp6", "star", "isolated"):
    d = comp[c]
    en = f(d['excess'] / net) if d['m'] else "-"
    print(f"{c:<10}{f(d['dev_sum']):>10}{f(d['contrib']):>10}{f(d['m']*u_contrib):>10}{f(d['excess']):>10}"
          f"{en:>11}{f(d['dev2']):>10}{f(d['linear']):>10}")
print(f"linear mirrors +-17/352={f(F(17,352))} cancel; dev2 comp6+star = net {f(net)}")
print()
print("SCALE vs WITHIN-COMPONENT INEQUALITY (excess = scale + ineq@baseline + interaction"
      " = scale + ineq@actual):")
for c in ("comp6", "star"):
    d = comp[c]
    print(f"{c}: p={[str(x) for x in d['p']]} H_in={d['H_in']}={f(d['H_in'])} vs uniform 1/{d['m']}={f(F(1,d['m']))}"
          f" dH={d['dH']}={f(d['dH'])} eff.edges={f(1/d['H_in'])}")
    print(f"  scale={d['scale']}={f(d['scale'])} ({f(d['scale']/d['excess'])} of excess)"
          f"  ineq@base={d['ineq_base']}={f(d['ineq_base'])} ({f(d['ineq_base']/d['excess'])})"
          f"  interact={d['interact']}={f(d['interact'])} ({f(d['interact']/d['excess'])})")
    print(f"  two-term: scale {f(d['scale']/d['excess'])} + within@actual {d['ineq_actual']}={f(d['ineq_actual'])}"
          f" ({f(d['ineq_actual']/d['excess'])}) = excess {f(d['excess'])}")
print("isolated: m=0,T=0,W=W0=delta=0, dev=excess=0; p/H_in undefined (no edge), contributes nothing")
print()
print("PER-EDGE DEV THREE-TERM: dev = delta/m [scale] + W0*(p-1/m) [within] + delta*(p-1/m) [interact]")
print(f"{'edge':<22}{'comp':<7}{'share':>10}{'dev':>10}{'scale':>10}{'within':>10}{'interact':>10}{'excess':>10}")
for i, e in enumerate(EDGES):
    t = dev_terms[i]
    print(f"{e[0]:<22}{e[3]:<7}{f(share[i]):>10}{f(share[i]-u):>10}{f(t[0]):>10}{f(t[1]):>10}{f(t[2]):>10}{f(excess[i]):>10}")
print("comp6 leaf edges: scale +17/440=0.038636 cancelled by within+interact -> dev -1/264=-0.003788")
print("star edges: within=interact=0, dev = scale = -17/264 = -0.064394 each (5515)")
print()
print("checks: all assertions passed; deltas mirror +-17/88 and sum 0 with isolated;"
      " dev_sum=delta per component; scale+ineq decompositions exact; excess sums to net")
print("formal_pass=0 (audit only; no filter, no threshold scan, freeze unchanged;"
      " economic quantities not rerun, 未核实)")
