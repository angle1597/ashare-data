#!/usr/bin/env python3
"""5485: 548 edge-betweenness composition audit (continuation of 5480).

Self-contained graph reconstruction. Source of graph: 5480_task/report.md+output.txt
(BET-EDGE / ART-SUM lines): 11 nodes, 8 inversion edges, components 6/4/1,
batch entry 2026-11-02. Economic/P2 context inherited from 5480, not recomputed here.
Definitions (unnormalized, undirected, unordered pairs s<t):
  node betweenness B(v) = # connected pairs whose (unique, tree) shortest path
                          has v as intermediate (endpoints excluded)
  edge betweenness E(e) = # connected pairs whose shortest path uses e
                          (endpoints of the pair may be endpoints of e)
Normalized variants printed: share of sum E (=41), E/C(11,2)=E/55, E/21 connected pairs.
Ordered-pair convention would double every E and B; not used.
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
print(f"GRAPH hubs={sorted(HUBS)} leaves={[n for n in NODES if role(n)=='leaf']} isolated={[n for n in NODES if role(n)=='isolated']}")

pairs=[]  # (s,t,path)
for s,t in combinations(NODES,2):
    p=path(s,t)
    if p: pairs.append((s,t,p))
dist_sum=sum(len(p)-1 for _,_,p in pairs)
print(f"PAIRS all={len(list(combinations(NODES,2)))} connected={len(pairs)} unreachable={55-len(pairs)} dist_dist={dict(sorted(Counter(len(p)-1 for _,_,p in pairs).items()))} sum_dist_connected={dist_sum}")

# node betweenness by enumeration
B=Counter({n:0 for n in NODES})
for s,t,p in pairs:
    for v in p[1:-1]: B[v]+=1
print(f"NODE-BET total={sum(B.values())} " + ",".join(f"{n}:{B[n]}" for n in sorted(NODES,key=lambda x:-B[x])))
assert sum(B.values())==20 and B["sh603042"]==7 and B["sh603709"]==6 and B["sh600202"]==4 and B["sh603135"]==3
assert all(B[n]==0 for n in NODES if n not in HUBS)
assert dist_sum-len(pairs)==sum(B.values())  # 41-21=20

# edge betweenness: enumeration + bridge-split product (independent)
E={}; edge_pairs={}
for e in EDGES:
    key=tuple(sorted(e))
    lst=[(s,t,p) for s,t,p in pairs if any(tuple(sorted((p[i],p[i+1])))==key for i in range(len(p)-1))]
    edge_pairs[key]=lst; E[key]=len(lst)
    rest=[x for x in EDGES if tuple(sorted(x))!=key]
    sides=sorted((len(c) for c in components(NODES,rest) if len(c)>1 or c[0] in e),reverse=True)
    # sides containing the two endpoints:
    cs=components(NODES,rest)
    sa=[c for c in cs if e[0] in c][0]; sb=[c for c in cs if e[1] in c][0]
    assert len(sa)*len(sb)==E[key], (e,len(sa),len(sb),E[key])
    dc=Counter(len(p)-1 for _,_,p in lst)
    rc=Counter("/".join(sorted((role(s),role(t)))) for s,t,_ in lst)
    print(f"EDGE {e[0]}-{e[1]} roles={role(e[0])}/{role(e[1])} edge_betweenness={E[key]} split={len(sa)}x{len(sb)}={len(sa)*len(sb)} "
          f"side_a={sorted(sa)} side_b={sorted(sb)} share_of_41={E[key]/41:.4f} norm_E_over_C11_2={E[key]/55:.4f} E_over_connected21={E[key]/21:.4f} "
          f"dist_counts={dict(sorted(dc.items()))} endpoint_role_counts={dict(sorted(rc.items()))} own_inversion_pair=1 beyond_own={E[key]-1}")
    print(f"EDGE-PAIRS {e[0]}-{e[1]} " + ";".join(f"{s}-{t}(d{len(p)-1})" for s,t,p in lst))

total_E=sum(E.values())
print(f"EDGE-SUM total={total_E} sum_dist_connected={dist_sum} node_bet_total={sum(B.values())} connected_pairs={len(pairs)} identity_totalE_eq_nodeB_plus_connected={total_E==sum(B.values())+len(pairs)}")
assert total_E==41==dist_sum
assert E[tuple(sorted(("sh603709","sh603042")))]==9
assert E[tuple(sorted(("sh603709","sh600202")))]==8
hh=[v for (a,b),v in E.items() if role(a)=="hub" and role(b)=="hub"]
hl=[v for (a,b),v in E.items() if {role(a),role(b)}=={"hub","leaf"}]
comp6=[v for (a,b),v in E.items() if len(comp_of[a])==6]
comp4=[v for (a,b),v in E.items() if len(comp_of[a])==4]
print(f"EDGE-CLASS hub_hub n={len(hh)} sum={sum(hh)} share={sum(hh)/41:.4f} values={sorted(hh,reverse=True)} hub_leaf n={len(hl)} sum={sum(hl)} share={sum(hl)/41:.4f} values={sorted(hl,reverse=True)} leaf_leaf n=0 sum=0")
print(f"EDGE-CLASS component6 n={len(comp6)} sum={sum(comp6)} share={sum(comp6)/41:.4f} component4_star n={len(comp4)} sum={sum(comp4)} share={sum(comp4)/41:.4f} isolated_edges=0")
print(f"EDGE-CLASS own_inversion_pairs={len(EDGES)} beyond_own_sum={total_E-len(EDGES)} top2_sum={sum(sorted(E.values(),reverse=True)[:2])} top2_share={sum(sorted(E.values(),reverse=True)[:2])/41:.4f}")
# by distance over all edge-pair incidences
dc_all=Counter(); rc_all=Counter()
for lst in edge_pairs.values():
    for s,t,p in lst:
        dc_all[len(p)-1]+=1; rc_all["/".join(sorted((role(s),role(t))))]+=1
print(f"EDGE-INCIDENCE-BY-DIST {dict(sorted(dc_all.items()))} check_sum={sum(dc_all.values())} (dist d pair contributes d edge incidences)")
print(f"EDGE-INCIDENCE-BY-ENDPOINT-ROLE {dict(sorted(rc_all.items()))} check_sum={sum(rc_all.values())}")
assert sum(dc_all.values())==41 and sum(rc_all.values())==41

# incident sums and identity: incident(v)=2*B(v)+(comp_size(v)-1)
# proof sketch: pair path uses 2 incident edges at v if v intermediate,
# 1 if v is an endpoint (comp_size-1 such pairs), 0 otherwise.
print("IDENTITY incident(v)=2*B(v)+(comp_size(v)-1); degree variant 2*B(v)+deg(v) tested as counterexample")
inc={}
for n in NODES:
    vals=[E[tuple(sorted(e))] for e in EDGES if n in e]
    inc[n]=sum(vals); deg=len(adj[n]); cs=len(comp_of[n])
    rhs=2*B[n]+(cs-1); deg_rhs=2*B[n]+deg
    print(f"INCIDENT {n} role={role(n)} degree={deg} comp_size={cs} node_betweenness={B[n]} incident_edges={sorted(vals,reverse=True)} incident_sum={inc[n]} "
          f"2B+comp-1={rhs} identity_ok={inc[n]==rhs} 2B+degree={deg_rhs} degree_form_ok={inc[n]==deg_rhs} residual_vs_degree_form={inc[n]-deg_rhs}")
    assert inc[n]==rhs
print(f"INCIDENT-SUM sum_incident={sum(inc.values())} 2*total_E={2*total_E} 2*nodeB_total+sum(comp_size-1)={2*sum(B.values())+sum(len(comp_of[n])-1 for n in NODES)} sum_comp_minus1={sum(len(comp_of[n])-1 for n in NODES)}")
assert sum(inc.values())==82==2*total_E
hub_inc={n:inc[n] for n in HUBS}
print(f"HUB-INCIDENT " + ",".join(f"{n}:{hub_inc[n]}(B={B[n]})" for n in sorted(HUBS,key=lambda x:-inc[x])) +
      f" leaf_incident=" + ",".join(f"{n}:{inc[n]}" for n in NODES if role(n)=='leaf') + f" isolated_incident={inc['sh600540']}")

# cost invariance: inherited from 5480 BET-COST (inversion set equal at 0.25/0.5/1%,
# node-betweenness vector equal). Same edge set => same edge-betweenness vector.
# Economic quantities at each cost are NOT recomputed in this self-contained script.
for c in ("0.25%","0.50%","1.00%"):
    print(f"COST-INHERITED cost{c} inversion_edges=8/55 same_as_0.50pct=True(per_5480_BET-COST) edge_betweenness_vector=" +
          ",".join(f"{a}-{b}:{E[tuple(sorted((a,b)))]}" for a,b in EDGES) + f" total={total_E}")
print("NOTE cost graph-equality inherited from 5480 output, economics not recomputed here (unverified in this script); edge/node betweenness are bookkeeping topology only, no filter/threshold/selection rule")
print("TRIALS: 0 new parameter sets (descriptive edge-betweenness composition audit only); cumulative historical trials unverified")
print("formal_pass=0 (548 edge-betweenness composition audit only, no filter, freeze unchanged, no pass report)")
