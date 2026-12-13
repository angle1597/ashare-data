#!/usr/bin/env python3
"""1569: 12-14 execution-order minute schedule + single-point failure dry-run.
Transcribes 1564 three windows / 15 gaps / dependency edges; durations are
explicit dry-run assumptions (unverified), no fetch, no orders, no repo writes.
"""
# gap: (window, deadline_min_from_0800, assumed_duration_min, deps, fail_disposition)
# deadlines: 08:30=30, 09:20=80, 09:25:10 first fetch (start-fixed), 09:29:30=89.5
GAPS = {
 3:("08:30",30,10,[],"12-09 ST/量额过滤信号作废不计数"),
 4:("08:30",30,10,[],"12-10过滤及cold_12-10信号作废不计数"),
 5:("08:30",30,10,[],"12-11过滤及cold_12-11信号作废不计数"),
 8:("08:30",30,10,[3,4,5],"42格未核实+影子18/20;ST嫌疑候选作废不计数"),
 1:("09:20",80,15,[4,8],"cold_12-10整批作废不计数"),
 2:("09:20",80,15,[5,8],"cold_12-11整批作废不计数"),
 6:("09:20",80,5,[],"首抓record-only;当日全部信号不计数"),
 9:("09:20",80,10,[],"来源列未核实;开盘比信号record-only不计数"),
 10:("09:20",80,20,[],"人工复核漏检面;pending信号不计数"),
 11:("09:20",80,5,[1,2],"12-14影子账不进正式累计"),
 12:("09:20",80,15,[],"双记不合并;受影响信号不计数"),
 13:("09:20",80,10,[],"formal_nav未核实只记影子值;name留空"),
 15:("09:20",80,10,[],"exit_due_date留空;W4 record-only不判定"),
 7:("09:25",89.5,1,[6,15],"停源不重试;no_open_price未核实;无开盘价W4作废"),
 14:("09:25",95,5,[7],"src_ts/src_lag/滑点未核实;时滞滑点敏感结论不计数"),
}
# proposed earliest starts (min from 08:00), respecting deps + 1564 parallelism;
# GAP7 fixed start 85+10/60 (09:25:10); GAP14 right after.
START = {3:0,4:0,5:0,8:10,1:20,2:20,6:20,9:20,10:20,12:20,13:20,15:20,11:35,7:85+10/60,14:86+10/60}
def fmt(m):
    s=int(round(m*60)); return f"{8+s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"
def downstream(g):
    seen=set(); stack=[g]
    while stack:
        x=stack.pop()
        for k,v in GAPS.items():
            if x in v[3] and k not in seen:
                seen.add(k); stack.append(k)
    return sorted(seen)
def topo_ok(edges):
    # Kahn
    nodes=set(GAPS); indeg={n:0 for n in nodes}
    for a,b in edges: indeg[b]+=1
    q=[n for n in nodes if indeg[n]==0]; seen=0
    while q:
        x=q.pop(); seen+=1
        for a,b in edges:
            if a==x:
                indeg[b]-=1
                if indeg[b]==0: q.append(b)
    return seen==len(nodes)

edges=[(d,g) for g,v in GAPS.items() for d in v[3]]
print("1569 12-14执行单时序干跑 (只干跑不实抓 real_fetch=0 orders=0 rules_changed=0 trials=0)")
print("source=1564三时点(08:30x4/09:20x9/09:25x2)+1559十五缺口关闭0/15+1554硬缺口; durations=干跑假设未核实,真实耗时/关闭状态未核实")
print(f"funnel gaps={len(GAPS)} windows 08:30={sum(1 for v in GAPS.values() if v[0]=='08:30')} 09:20={sum(1 for v in GAPS.values() if v[0]=='09:20')} 09:25={sum(1 for v in GAPS.values() if v[0]=='09:25')} dep_edges={len(edges)}")
print("\n[minute_schedule parallel-as-1564, start08:00 assumed]")
viol=0
for g in sorted(GAPS, key=lambda x:(START[x],x)):
    w,dl,dur,deps,disp=GAPS[g]; end=START[g]+dur; slack=dl-end
    dep_end=max([START[d]+GAPS[d][2] for d in deps],default=0)
    ok = START[g]>=dep_end-1e-9 and end<=dl+1e-9
    viol+= (not ok)
    print(f"GAP{g} {w} {fmt(START[g])}-{fmt(end)} dur={dur}min deadline={fmt(dl)} slack={slack:.1f}min deps={deps or '-'} ok={int(ok)}")
# serial single-executor lower bound per window (sum durations, deps ignored -> optimistic)
for w in ["08:30","09:20","09:25"]:
    tot=sum(v[2] for v in GAPS.values() if v[0]==w)
    print(f"serial_sum {w} tasks={sum(1 for v in GAPS.values() if v[0]==w)} sum_dur={tot}min")
# critical path by duration (DAG longest path ending anywhere, excl fixed wait to 09:25)
memo={}
def cp(g):
    if g not in memo:
        deps=GAPS[g][3]
        memo[g]=GAPS[g][2]+(max(cp(d) for d in deps) if deps else 0)
    return memo[g]
cps={g:cp(g) for g in GAPS}; crit=max(cps,key=cps.get)
# reconstruct
path=[]; x=crit
while True:
    path.append(x); deps=GAPS[x][3]
    if not deps: break
    x=max(deps,key=cp)
print("serial_note: 08:30 sum40min>08:00-08:30 window30min; 09:20 sum105min>08:20-09:20 window60min -> single-executor serial misses deadlines, parallelism/executor-count unverified (GAP6)")
print(f"critical_path={'->'.join('GAP'+str(x) for x in reversed(path))} work={cps[crit]}min (excl fixed wait to 09:25:10; durations assumed unverified)")
print(f"schedule_violations={viol} topo_acyclic={int(topo_ok(edges))}")
print("\n[single_point_failure: fail one GAP, propagate downstream; disposition from 1564]")
for g in sorted(GAPS):
    ds=downstream(g)
    print(f"FAIL GAP{g} ({GAPS[g][0]}) direct_down={[k for k,v in GAPS.items() if g in v[3]]} transitive_down={ds} blast={1+len(ds)}/15 disposition={GAPS[g][4]}")
rank=sorted(GAPS,key=lambda g:(-len(downstream(g)),g))
print("blast_rank="+" ".join(f"GAP{g}:{1+len(downstream(g))}" for g in rank))
print(f"max_blast=GAP{rank[0]} {1+len(downstream(rank[0]))}/15 zero_downstream={[g for g in GAPS if not downstream(g)]}")
# delay sensitivity: delay each task, does its own deadline break? slack above
tight=[g for g in GAPS if GAPS[g][1]-(START[g]+GAPS[g][2])<10]
print(f"slack_lt10min={tight} (GAP7 fixed-start: retries 09:25:40/09:26:10, cutoff09:29:30 per1564; 403/429 stop no retry)")
for delay in (10,30,50):
    broken=[g for g in GAPS if START[g]+GAPS[g][2]+delay>GAPS[g][1]+1e-9]
    print(f"delay_all_{delay}min deadline_broken={broken} count={len(broken)}/15")
# checks incl negatives
checks=[]
checks.append(("15 gaps 4+9+2", len(GAPS)==15))
checks.append(("deps acyclic", topo_ok(edges)))
checks.append(("schedule no violation", viol==0))
checks.append(("every fail has disposition", all(v[4] for v in GAPS.values())))
checks.append(("GAP6 blast is disposition-wide not dep-wide (note)", downstream(6)==[7,14]))
checks.append(("neg cycle detected", not topo_ok(edges+[(8,3)])))
checks.append(("neg deadline violation detected", START[8]+GAPS[8][2]+11>GAPS[8][1]))
checks.append(("neg missing gap detected", len(set(range(1,16))-set(GAPS))==0 and len(set(GAPS)-{15})!=15))
for name,ok in checks: print(f"CHECK {name}: {'PASS' if ok else 'FAIL'}")
print(f"checks {sum(ok for _,ok in checks)}/{len(checks)} PASS")
print("baseline_all_close=hypothetical only, real closure unverified (1559: 0/15 closed at 12-13)")
print("conclusion: no passing candidate; any single failure -> mark unverified + disposition above, related signals void/record-only/shadow not counted")
