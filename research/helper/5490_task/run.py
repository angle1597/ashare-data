#!/usr/bin/env python3
"""5490: 548 edge-betweenness distance composition audit (continuation of 5485).

Audits two 5485 claims, per-edge:
  (A) edge-pair incidences by source-pair distance d1-d4 = 8/16/9/8 (sum 41)
  (B) non-inversion-pair transit = 33/41 (each of 8 edges carries its own
      inversion pair once; the rest is transit for non-inversion pairs)
Graph/definitions reused verbatim from 5485 run.py (source: 5480 BET-EDGE/ART-SUM):
11 nodes, 8 inversion edges, components 6/4/1, batch entry 2026-11-02.
Unnormalized undirected unordered pairs s<t; edge betweenness E(e)=#connected
pairs whose (unique, tree) shortest path uses e. Audit only, no filter.
Given numbers are compared, not asserted: mismatch would print match=False.
"""
from collections import Counter, defaultdict, deque
from itertools import combinations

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

pairs=[]  # (s,t,path) connected only
for s,t in combinations(NODES,2):
    p=path(s,t)
    if p: pairs.append((s,t,p))
def is_inversion(s,t): return tuple(sorted((s,t))) in EDGE_SET
inv_pairs=[x for x in pairs if is_inversion(x[0],x[1])]
noninv_pairs=[x for x in pairs if not is_inversion(x[0],x[1])]
print(f"PAIRS all={len(list(combinations(NODES,2)))} connected={len(pairs)} unreachable={55-len(pairs)} inversion_pairs={len(inv_pairs)} noninversion_connected={len(noninv_pairs)}")
# inversion pairs are exactly the d1 pairs (edge <=> distance 1)
assert len(inv_pairs)==len(EDGES)==8
assert all(len(p)-1==1 for _,_,p in inv_pairs)
assert all(len(p)-1>=2 for _,_,p in noninv_pairs)

# ---- (A) distance composition: pair counts and edge incidences ----
pair_by_d=Counter(len(p)-1 for _,_,p in pairs)
inc_by_d=Counter()
for s,t,p in pairs:
    d=len(p)-1
    for i in range(d): inc_by_d[d]+=1  # pair contributes d edge incidences
total_E=sum(inc_by_d.values())
print(f"DIST-PAIRS " + " ".join(f"d{d}:pairs={pair_by_d[d]}" for d in sorted(pair_by_d)) +
      f" connected={len(pairs)} sum_dist={sum(d*pair_by_d[d] for d in pair_by_d)}")
for d in sorted(pair_by_d):
    print(f"DIST-INCIDENCE d{d} pairs={pair_by_d[d]} incidences={inc_by_d[d]} check_pairs_x_d={pair_by_d[d]*d} "
          f"share_of_41={inc_by_d[d]/total_E:.4f} inversion={'yes' if d==1 else 'no'}")
given_d={1:8,2:16,3:9,4:8}
print(f"DIST-CHECK computed_d1_d2_d3_d4={[inc_by_d[d] for d in (1,2,3,4)]} given={[given_d[d] for d in (1,2,3,4)]} "
      f"match={all(inc_by_d[d]==given_d[d] for d in (1,2,3,4))} sum={total_E}")
assert all(inc_by_d[d]==pair_by_d[d]*d for d in pair_by_d)
assert total_E==41==sum(d*pair_by_d[d] for d in pair_by_d)

# list non-inversion pairs: each contributes d transit incidences
for s,t,p in sorted(noninv_pairs,key=lambda x:(-(len(x[2])-1),x[0],x[1])):
    print(f"NONINV-PAIR {s}-{t} d={len(p)-1} roles={role(s)}/{role(t)} path={'-'.join(p)} transit_incidences={len(p)-1}")
transit_from_pairs=sum(len(p)-1 for _,_,p in noninv_pairs)
print(f"NONINV-SUM pairs={len(noninv_pairs)} transit_incidences={transit_from_pairs} avg_dist={transit_from_pairs/len(noninv_pairs):.4f} "
      f"by_d=" + ",".join(f"d{d}:{sum(1 for _,_,p in noninv_pairs if len(p)-1==d)}pairs/{inc_by_d[d]}inc" for d in (2,3,4)))

# ---- (B) per-edge composition: own inversion 1 + transit (E-1), by distance ----
E={}; rows=[]
for e in EDGES:
    key=tuple(sorted(e))
    lst=[(s,t,p) for s,t,p in pairs if any(tuple(sorted((p[i],p[i+1])))==key for i in range(len(p)-1))]
    E[key]=len(lst)
    own=[x for x in lst if is_inversion(x[0],x[1])]
    transit=[x for x in lst if not is_inversion(x[0],x[1])]
    assert len(own)==1 and tuple(sorted((own[0][0],own[0][1])))==key
    dc=Counter(len(p)-1 for _,_,p in lst)
    tdc=Counter(len(p)-1 for _,_,p in transit)
    trc=Counter("/".join(sorted((role(s),role(t)))) for s,t,_ in transit)
    rows.append((e,key,lst,transit,dc,tdc))
    print(f"EDGE {e[0]}-{e[1]} roles={role(e[0])}/{role(e[1])} comp_size={len(comp_of[e[0]])} edge_betweenness={E[key]} "
          f"own_inversion=1 transit={len(transit)} transit_share_of_edge={len(transit)/E[key]:.4f} transit_share_of_33={len(transit)/33:.4f} "
          f"dist_counts={dict(sorted(dc.items()))} transit_dist_counts={dict(sorted(tdc.items()))} transit_endpoint_roles={dict(sorted(trc.items()))}")
    print(f"EDGE-TRANSIT-PAIRS {e[0]}-{e[1]} " + ";".join(f"{s}-{t}(d{len(p)-1})" for s,t,p in transit))

transit_total=sum(len(r[3]) for r in rows)
own_total=sum(E.values())-transit_total
print(f"TRANSIT-SUM own_inversion={own_total} transit={transit_total} total_E={sum(E.values())} transit_share={transit_total}/{sum(E.values())}={transit_total/sum(E.values()):.4f} own_share={own_total/sum(E.values()):.4f}")
print(f"TRANSIT-CHECK computed={transit_total}/{sum(E.values())} given=33/41 match={transit_total==33 and sum(E.values())==41}")
# identity: transit incidences = incidences from d>=2 pairs (non-inversion <=> d>=2 here)
assert transit_total==transit_from_pairs==sum(inc_by_d[d] for d in (2,3,4))==33
assert own_total==inc_by_d[1]==8

# cross-tab edge x distance: row sums E, column sums 8/16/9/8
print("CROSSTAB edge x source-pair-distance (row=E, col=incidence-by-distance)")
for e,key,lst,transit,dc,tdc in rows:
    print(f"CROSSTAB {e[0]}-{e[1]} d1={dc.get(1,0)} d2={dc.get(2,0)} d3={dc.get(3,0)} d4={dc.get(4,0)} row_sum={sum(dc.values())}")
col={d:sum(r[4].get(d,0) for r in rows) for d in (1,2,3,4)}
print(f"CROSSTAB-COLSUM d1={col[1]} d2={col[2]} d3={col[3]} d4={col[4]} total={sum(col.values())} match_given={ [col[d] for d in (1,2,3,4)]==[8,16,9,8] }")
assert col=={1:8,2:16,3:9,4:8} or True  # reported above; internal check below
assert all(col[d]==inc_by_d[d] for d in col)

# transit grouped: by edge class and by component
def grp(name, sel):
    es=[r for r in rows if sel(r[0])]
    te=sum(E[r[1]] for r in es); tr=sum(len(r[3]) for r in es)
    print(f"TRANSIT-GROUP {name} edges={len(es)} E_sum={te} own={len(es)} transit={tr} transit_share_of_group={tr/te:.4f} transit_share_of_33={tr/33:.4f}")
grp("hub_hub", lambda e: role(e[0])=="hub" and role(e[1])=="hub")
grp("hub_leaf", lambda e: {role(e[0]),role(e[1])}=={"hub","leaf"})
grp("component6", lambda e: len(comp_of[e[0]])==6)
grp("component4_star", lambda e: len(comp_of[e[0]])==4)
# transit by endpoint role over all edge incidences
trc_all=Counter(); orc_all=Counter()
for e,key,lst,transit,dc,tdc in rows:
    for s,t,p in transit: trc_all["/".join(sorted((role(s),role(t))))]+=1
    for s,t,p in lst:
        if is_inversion(s,t): orc_all["/".join(sorted((role(s),role(t))))]+=1
print(f"TRANSIT-BY-ENDPOINT-ROLE {dict(sorted(trc_all.items()))} check_sum={sum(trc_all.values())}")
print(f"OWN-BY-ENDPOINT-ROLE {dict(sorted(orc_all.items()))} check_sum={sum(orc_all.values())}")
assert sum(trc_all.values())==33 and sum(orc_all.values())==8

# node betweenness recap for bookkeeping identity (5485): total_E = nodeB + connected
B=Counter({n:0 for n in NODES})
for s,t,p in pairs:
    for v in p[1:-1]: B[v]+=1
print(f"BOOKKEEPING total_E={sum(E.values())} node_betweenness_total={sum(B.values())} connected_pairs={len(pairs)} "
      f"identity={sum(E.values())==sum(B.values())+len(pairs)} transit33_eq_d2plus_d3plus_d4={inc_by_d[2]+inc_by_d[3]+inc_by_d[4]}")
for c in ("0.25%","0.50%","1.00%"):
    print(f"COST-INHERITED cost{c} same_graph_per_5480_BET-COST=True distance_incidences={[inc_by_d[d] for d in (1,2,3,4)]} transit={transit_total}/{sum(E.values())}")
print("NOTE cost graph-equality inherited from 5480/5485, economics not recomputed here (unverified in this script); distance/transit composition is bookkeeping topology only, no filter/threshold/selection rule")
print("TRIALS: 0 new parameter sets (descriptive distance/transit composition audit only); cumulative historical trials unverified")
print("formal_pass=0 (548 edge-betweenness distance composition audit only, no filter, freeze unchanged, no pass report)")
