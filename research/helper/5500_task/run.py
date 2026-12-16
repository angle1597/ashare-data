#!/usr/bin/env python3
"""5500: 548 transit concentration composition audit (continuation of 5495).

Decomposes transit HHI 0.1589 / effective edges 6.2948 vs own-incidence
uniform baseline 0.1250 / 8.0000 into per-edge squared-share contributions,
top-k cumulatives, group contributions, and the E-heterogeneity identity
HHI=(1/n)(1+Var/mean^2) with transit=E-1. Graph/definitions reused from
5495 (source 5490/5485/5480): 11 nodes, 8 inversion edges, components
6/4/1, batch entry 2026-11-02. Unnormalized undirected unordered pairs
s<t; E(e)=#connected pairs whose (unique, tree) shortest path uses e;
own=the edge's own inversion pair (=1), transit=E-own. Audit only, no
filter/threshold. Given numbers compared, not asserted as input: the
graph is enumerated independently and mismatch would print match=False.
Exact rational arithmetic (Fraction) for all HHI quantities.
"""
from collections import defaultdict, deque
from fractions import Fraction as F
from itertools import combinations
import statistics

NODES = ["sh603628","sz002707","sz000819","sh603135","sh601212","sz002805",
         "sh603709","sh603042","sh603630","sh600202","sh600540"]
EDGES = [("sh603709","sh603042"),("sh603709","sh600202"),
         ("sh601212","sh603042"),("sz002805","sh603042"),("sh603630","sh600202"),
         ("sh603628","sh603135"),("sz002707","sh603135"),("sz000819","sh603135")]
HUBS = {"sh603042","sh603709","sh600202","sh603135"}
def role(n): return "hub" if n in HUBS else ("isolated" if n=="sh600540" else "leaf")
EDGE_SET = {tuple(sorted(e)) for e in EDGES}

adj = defaultdict(set)
for a,b in EDGES: adj[a].add(b); adj[b].add(a)
for n in NODES: adj.setdefault(n,set())

def path(s,t):
    prev={s:None}; q=deque([s])
    while q:
        u=q.popleft()
        if u==t: break
        for w in adj[u]:
            if w not in prev: prev[w]=u; q.append(w)
    if t not in prev: return None
    p=[]; u=t
    while u is not None: p.append(u); u=prev[u]
    return p[::-1]

def components(nodes, edges):
    a=defaultdict(set)
    for x,y in edges: a[x].add(y); a[y].add(x)
    seen=set(); comps=[]
    for n in nodes:
        if n in seen: continue
        comp=[]; q=deque([n]); seen.add(n)
        while q:
            u=q.popleft(); comp.append(u)
            for w in a[u]:
                if w not in seen: seen.add(w); q.append(w)
        comps.append(sorted(comp))
    return comps

comps = components(NODES, EDGES)
comp_of = {n:c for c in comps for n in c}
print(f"GRAPH nodes={len(NODES)} edges={len(EDGES)} components={len(comps)} comp_sizes={sorted((len(c) for c in comps),reverse=True)} comps={comps}")

pairs=[]
for s,t in combinations(NODES,2):
    p=path(s,t)
    if p: pairs.append((s,t,p))
def is_inversion(s,t): return tuple(sorted((s,t))) in EDGE_SET
print(f"PAIRS all={len(list(combinations(NODES,2)))} connected={len(pairs)} inversion_pairs={sum(is_inversion(s,t) for s,t,_ in pairs)} noninversion_connected={sum(not is_inversion(s,t) for s,t,_ in pairs)}")

rows=[]
for e in EDGES:
    key=tuple(sorted(e))
    lst=[(s,t,p) for s,t,p in pairs if any(tuple(sorted((p[i],p[i+1])))==key for i in range(len(p)-1))]
    own=[x for x in lst if is_inversion(x[0],x[1])]
    transit=[x for x in lst if not is_inversion(x[0],x[1])]
    assert len(own)==1 and tuple(sorted((own[0][0],own[0][1])))==key
    assert len(lst)==len(own)+len(transit)
    cls = "hub_hub" if role(e[0])=="hub" and role(e[1])=="hub" else "hub_leaf"
    rows.append(dict(edge=e, cls=cls, comp=len(comp_of[e[0]]),
                     E=len(lst), own=len(own), transit=len(transit)))
rows.sort(key=lambda r:(-r["transit"], r["edge"]))

n=len(rows)
total_E=sum(r["E"] for r in rows); total_own=sum(r["own"] for r in rows)
total_tr=sum(r["transit"] for r in rows)
assert (n,total_E,total_own,total_tr)==(8,41,8,33)
computed=[r["transit"] for r in rows]
given=[8,7,4,4,4,2,2,2]
print(f"TRANSIT-LIST computed_desc={computed} given_desc={given} match={computed==given} sum={total_tr} own_each=1 own_sum={total_own} total_E={total_E}")

# ---- HHI decomposition, exact rationals ----
hhi_tr=sum(F(r["transit"],total_tr)**2 for r in rows)
hhi_own=sum(F(r["own"],total_own)**2 for r in rows)
eff_tr=1/hhi_tr; eff_own=1/hhi_own
given_hhi_tr, given_eff_tr = "0.1589", "6.2948"
given_hhi_own, given_eff_own = "0.1250", "8.0000"
match = (f"{float(hhi_tr):.4f}"==given_hhi_tr and f"{float(eff_tr):.4f}"==given_eff_tr
         and f"{float(hhi_own):.4f}"==given_hhi_own and f"{float(eff_own):.4f}"==given_eff_own)
print(f"HHI transit={hhi_tr}={float(hhi_tr):.6f} (4dp {float(hhi_tr):.4f}) effective_edges={eff_tr}={float(eff_tr):.6f} (4dp {float(eff_tr):.4f}) "
      f"own={hhi_own}={float(hhi_own):.6f} own_effective={eff_own}={float(eff_own):.6f} "
      f"given transit {given_hhi_tr}/{given_eff_tr} own {given_hhi_own}/{given_eff_own} match={match}")
assert hhi_tr==F(173,1089) and eff_tr==F(1089,173)
assert hhi_own==F(1,8) and eff_own==8
diff=hhi_tr-hhi_own
print(f"HHI-DIFF transit_minus_own={diff}={float(diff):.6f} effective_deficit={float(eff_own-eff_tr):.6f} "
      f"effective_ratio={float(eff_tr/eff_own):.6f} normalized_HHI={(float(diff)/(1-1/n)):.6f} "
      f"uniform_per_edge_contrib={F(1,n*n)}={1/(n*n):.6f}")

cum_share=F(0); cum_hhi=F(0)
for k,r in enumerate(rows,1):
    share=F(r["transit"],total_tr); contrib=share**2
    own_share=F(r["own"],total_own); own_contrib=own_share**2
    cum_share+=share; cum_hhi+=contrib
    print(f"EDGE-HHI rank={k} {r['edge'][0]}-{r['edge'][1]} class={r['cls']} comp_size={r['comp']} "
          f"E={r['E']} own={r['own']} transit={r['transit']} "
          f"transit_share={share}={float(share):.6f} hhi_contrib={contrib}={float(contrib):.6f} "
          f"contrib_share_of_HHI={float(contrib/hhi_tr):.6f} "
          f"own_share={float(own_share):.6f} own_contrib={float(own_contrib):.6f} "
          f"excess_vs_uniform={float(contrib-own_contrib):+.6f} "
          f"cum_transit_share_top{k}={float(cum_share):.6f} cum_hhi_top{k}={float(cum_hhi):.6f} "
          f"cum_hhi_share_top{k}={float(cum_hhi/hhi_tr):.6f} own_cum_share_top{k}={k/n:.6f}")
    assert r["transit"]==r["E"]-1 and r["own"]==1
assert cum_share==1 and cum_hhi==hhi_tr
excess=[F(r["transit"],total_tr)**2-F(1,n*n) for r in rows]
assert sum(excess)==diff
pos=sum(x for x in excess if x>0); neg=sum(x for x in excess if x<0)
print(f"EXCESS-SPLIT positive_edges={sum(1 for x in excess if x>0)} positive_sum={float(pos):.6f} "
      f"negative_edges={sum(1 for x in excess if x<0)} negative_sum={float(neg):.6f} net={float(pos+neg):.6f} "
      f"note=only the 2 hub_hub edges exceed the uniform per-edge contribution; all 6 hub_leaf edges sit below it, so the net HHI excess is hub_hub surplus minus hub_leaf shortfall")

# ---- top-k summary (share and HHI) ----
for k in (1,2,3,5,8):
    top=rows[:k]
    s=sum(F(r["transit"],total_tr) for r in top)
    h=sum(F(r["transit"],total_tr)**2 for r in top)
    print(f"TOPK k={k} transit_sum={sum(r['transit'] for r in top)} share_of_33={float(s):.6f} "
          f"own_share={k/n:.6f} share_excess={float(s)-k/n:+.6f} hhi_cum={float(h):.6f} hhi_share={float(h/hhi_tr):.6f}")

# ---- group contributions ----
def grp(name, sel):
    es=[r for r in rows if sel(r)]
    tr=sum(r["transit"] for r in es)
    h=sum(F(r["transit"],total_tr)**2 for r in es)
    uniform=F(len(es),n*n)
    print(f"GROUP-HHI {name} edges={len(es)} transit={tr} transit_share={float(F(tr,total_tr)):.6f} "
          f"hhi_contrib={h}={float(h):.6f} contrib_share_of_HHI={float(h/hhi_tr):.6f} "
          f"uniform_contrib_same_edge_count={float(uniform):.6f} excess_vs_uniform={float(h-uniform):+.6f}")
    return h
h_hh=grp("hub_hub", lambda r: r["cls"]=="hub_hub")
h_hl=grp("hub_leaf", lambda r: r["cls"]=="hub_leaf")
h_c6=grp("component6", lambda r: r["comp"]==6)
h_c4=grp("component4_star", lambda r: r["comp"]==4)
assert h_hh+h_hl==hhi_tr and h_c6+h_c4==hhi_tr

# ---- E-heterogeneity identity: HHI=(1/n)(1+Var/mean^2), transit=E-1 ----
mean_tr=F(total_tr,n); var_tr=sum(F(r["transit"])**2 for r in rows)/n-mean_tr**2
mean_E=F(total_E,n); var_E=sum(F(r["E"])**2 for r in rows)/n-mean_E**2
assert var_tr==var_E  # shift by own=1 leaves variance unchanged
ident=F(1,n)*(1+var_tr/mean_tr**2)
assert ident==hhi_tr
hhi_E=sum(F(r["E"],total_E)**2 for r in rows)
print(f"IDENTITY mean_transit={mean_tr}={float(mean_tr):.6f} var_transit={var_tr}={float(var_tr):.6f} "
      f"pstdev={statistics.pstdev(computed):.6f} CV2={float(var_tr/mean_tr**2):.6f} "
      f"HHI_via_(1/n)(1+CV2)={ident}={float(ident):.6f} equals_direct_HHI={ident==hhi_tr}")
print(f"E-CONTRAST mean_E={mean_E}={float(mean_E):.6f} var_E={float(var_E):.6f} var_E_equals_var_transit={var_E==var_tr} "
      f"E_HHI={hhi_E}={float(hhi_E):.6f} E_effective={float(1/hhi_E):.6f} "
      f"note=subtracting own=1 (transit=E-1) keeps sd but cuts the mean 5.1250->4.1250, raising CV2 and hence HHI 0.146936->0.158861; concentration difference is pure E heterogeneity rescaled, no amount/return content")

for c in ("0.25%","0.50%","1.00%"):
    print(f"COST-INHERITED cost{c} same_graph_per_5480_BET-COST=True transit_desc={computed} "
          f"transit_HHI={float(hhi_tr):.6f} effective={float(eff_tr):.6f} own_HHI={float(hhi_own):.6f} own_effective={float(eff_own):.6f}")
print("NOTE cost graph-equality inherited from 5480/5490/5495, economics not recomputed here (unverified in this script); HHI decomposition is bookkeeping topology only, no filter/threshold/selection rule")
print("TRIALS: 0 new parameter sets (descriptive transit concentration composition audit only); cumulative historical trials unverified")
print("formal_pass=0 (548 transit concentration composition audit only, no filter, freeze unchanged, no pass report)")
