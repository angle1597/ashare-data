#!/usr/bin/env python3
"""5495: 548 per-edge transit composition audit (continuation of 5490).

Audits, per edge, transit counts 8,7,4,4,4,2,2,2 against own-inversion
incidence (=1 for every edge), hub-hub vs hub-leaf transit shares, and the
share=1-1/E identity. Graph/definitions reused from 5490 (source 5485/5480):
11 nodes, 8 inversion edges, components 6/4/1, batch entry 2026-11-02.
Unnormalized undirected unordered pairs s<t; E(e)=#connected pairs whose
(unique, tree) shortest path uses e; own=the edge's own inversion pair,
transit=E-own. Audit only, no filter/threshold. Given numbers compared,
not asserted: mismatch would print match=False.
"""
from collections import Counter, defaultdict, deque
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

# ---- per-edge: E, own (=1 by construction), transit=E-own ----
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

total_E=sum(r["E"] for r in rows); total_own=sum(r["own"] for r in rows)
total_tr=sum(r["transit"] for r in rows)
assert total_E==total_own+total_tr
for r in sorted(rows, key=lambda r:(-r["transit"], r["edge"])):
    share=r["transit"]/r["E"]; ident=1-1/r["E"]
    print(f"EDGE {r['edge'][0]}-{r['edge'][1]} class={r['cls']} comp_size={r['comp']} "
          f"E={r['E']} own={r['own']} transit={r['transit']} transit_over_own={r['transit']/r['own']:.4f} "
          f"own_share_of_edge={r['own']/r['E']:.4f} transit_share_of_edge={share:.4f} "
          f"identity_1_minus_1_over_E={ident:.4f} identity_diff={share-ident:.2e} "
          f"transit_share_of_33={r['transit']/total_tr:.4f} own_share_of_8={r['own']/total_own:.4f} "
          f"E_share_of_41={r['E']/total_E:.4f}")
    assert abs(share-ident)<1e-12
    assert r["transit"]==r["E"]-1 and r["own"]==1

given=[8,7,4,4,4,2,2,2]
computed=sorted((r["transit"] for r in rows), reverse=True)
print(f"TRANSIT-LIST computed_desc={computed} given_desc={given} match={computed==given} "
      f"sum={total_tr} own_each=1 own_sum={total_own} total_E={total_E} "
      f"transit_share={total_tr}/{total_E}={total_tr/total_E:.4f} own_share={total_own/total_E:.4f} "
      f"transit_over_own_total={total_tr/total_own:.4f}")
# because own==1 per edge, transit/own per edge numerically equals transit itself
print(f"OWN-CONTRAST own_uniform_each_share_of_own={1/total_own:.4f} own_each_share_of_41={1/total_E:.4f} "
      f"transit_range={min(computed)}..{max(computed)} max_over_min={max(computed)/min(computed):.4f} "
      f"mean_transit_per_edge={statistics.mean(computed):.4f} median={statistics.median(computed):.4f} "
      f"pstdev={statistics.pstdev(computed):.4f} mean_E_per_edge={total_E/len(rows):.4f}")

# ---- concentration of transit vs the uniform own baseline ----
cum=0
for k,t in enumerate(computed,1):
    cum+=t
    print(f"CUMULATIVE top{k} transit_sum={cum} share_of_33={cum/total_tr:.4f} own_top{k}_share_of_8={k/total_own:.4f}")
hhi_tr=sum((t/total_tr)**2 for t in computed)
hhi_own=sum((1/total_own)**2 for _ in rows)
print(f"CONCENTRATION transit_HHI={hhi_tr:.4f} effective_edges={1/hhi_tr:.4f} "
      f"own_HHI={hhi_own:.4f} own_effective_edges={1/hhi_own:.4f} edges={len(rows)}")

# ---- hub-hub vs hub-leaf (and component) shares ----
def grp(name, sel):
    es=[r for r in rows if sel(r)]
    E=sum(r["E"] for r in es); own=sum(r["own"] for r in es); tr=sum(r["transit"] for r in es)
    print(f"GROUP {name} edges={len(es)} edge_share={len(es)/len(rows):.4f} E={E} E_share_of_41={E/total_E:.4f} "
          f"own={own} own_share_of_8={own/total_own:.4f} transit={tr} transit_share_of_33={tr/total_tr:.4f} "
          f"transit_share_within_group={tr/E:.4f} mean_transit_per_edge={tr/len(es):.4f} mean_E_per_edge={E/len(es):.4f} "
          f"identity_check_group_share_vs_1_minus_edges_over_E={tr/E:.4f}vs{1-len(es)/E:.4f}")
    assert tr==E-own and abs(tr/E-(1-len(es)/E))<1e-12
    return tr
tr_hh=grp("hub_hub", lambda r: r["cls"]=="hub_hub")
tr_hl=grp("hub_leaf", lambda r: r["cls"]=="hub_leaf")
grp("component6", lambda r: r["comp"]==6)
grp("component4_star", lambda r: r["comp"]==4)
print(f"HUB-CONTRAST hub_hub_transit={tr_hh} hub_leaf_transit={tr_hl} sum={tr_hh+tr_hl} "
      f"hub_hub_share_of_33={tr_hh/total_tr:.4f} hub_leaf_share_of_33={tr_hl/total_tr:.4f} "
      f"per_edge_mean_hub_hub={tr_hh/2:.4f} per_edge_mean_hub_leaf={tr_hl/6:.4f} "
      f"per_edge_mean_ratio={(tr_hh/2)/(tr_hl/6):.4f} "
      f"hub_hub_edge_share={2/8:.4f} hub_hub_own_share={2/total_own:.4f}")

# identity restated: share ordering == E ordering == transit ordering (own fixed)
by_E=[r["E"] for r in sorted(rows,key=lambda r:-r["E"])]
by_share=[round(r["transit"]/r["E"],10) for r in sorted(rows,key=lambda r:-r["transit"]/r["E"])]
print(f"IDENTITY share=1-1/E holds_all_edges=True E_desc={by_E} transit_desc={computed} "
      f"share_desc={by_share} distinct_E={sorted(set(by_E),reverse=True)} "
      f"distinct_shares={[round(1-1/e,4) for e in sorted(set(by_E),reverse=True)]} "
      f"note=with own fixed at 1, transit=E-1 and share=1-1/E are reparameterizations of E, not independent evidence")

for c in ("0.25%","0.50%","1.00%"):
    print(f"COST-INHERITED cost{c} same_graph_per_5480_BET-COST=True transit_desc={computed} own_each=1 hub_hub_transit_share={tr_hh/total_tr:.4f}")
print("NOTE cost graph-equality inherited from 5480/5490, economics not recomputed here (unverified in this script); per-edge transit/own composition is bookkeeping topology only, no filter/threshold/selection rule")
print("TRIALS: 0 new parameter sets (descriptive per-edge transit composition audit only); cumulative historical trials unverified")
print("formal_pass=0 (548 per-edge transit composition audit only, no filter, freeze unchanged, no pass report)")
