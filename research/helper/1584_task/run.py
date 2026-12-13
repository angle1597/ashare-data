#!/usr/bin/env python3
"""1584: 12-14 final-sheet dry run. Minute-by-minute walk of the 1579
2-executor schedule + single-item overtime injection (+10/+20 min each,
30 scenarios) with 1579 three-layer degradation triggers.
Dry run only: no fetch, no orders. Assignment/durations/deadlines/deps/
buffers transcribed from 1579 (1574 tier D + 1569); all durations and
executor identity unverified assumptions."""
# gap: (window, deadline_min_from_0800, dur, deps, priority)
GAPS = {
 3:("08:30",30,10,[],"P0"),4:("08:30",30,10,[],"P0"),5:("08:30",30,10,[],"P0"),
 8:("08:30",30,10,[3,4,5],"P0"),
 1:("09:20",80,15,[4,8],"P1"),2:("09:20",80,15,[5,8],"P1"),6:("09:20",80,5,[],"P0"),
 9:("09:20",80,10,[],"P2"),10:("09:20",80,20,[],"P2"),11:("09:20",80,5,[1,2],"P2"),
 12:("09:20",80,15,[],"P2"),13:("09:20",80,10,[],"P2"),15:("09:20",80,10,[],"P0"),
 7:("09:25",89.5,1,[6,15],"P0"),14:("09:25",95,5,[7],"P1")}
FIXED_START = {7: 85 + 10/60}          # 09:25:10 first fetch (1579)
PLAN = {1:[(3,-10),(5,0),(8,10),(1,20),(12,35),(13,50),(7,85+10/60)],
        2:[(4,-10),(15,0),(6,10),(10,15),(2,35),(9,50),(11,60),(14,86+10/60)]}
DROP_ORDER = [10,12,9,13,11]           # 1574/1579 P2 order, never P0/P1
planned = {g: s for seq in PLAN.values() for g, s in seq}
executor = {g: e for e, seq in PLAN.items() for g, _ in seq}
end0 = {g: planned[g] + GAPS[g][2] for g in GAPS}
# latest start (1579 backward pass) + queue buffer, recomputed identically
down = {g: [k for k, v in GAPS.items() if g in v[3]] for g in GAPS}
LF, LS = {}, {}
for _ in range(len(GAPS)):
    for g in GAPS:
        cap = GAPS[g][1]
        for d in down[g]:
            if d in LS: cap = min(cap, FIXED_START.get(d, LS[d]))
        LF[g] = cap; LS[g] = cap - GAPS[g][2]
LS[7] = FIXED_START[7]
float_ = {g: LS[g] - planned[g] for g in GAPS}
qbuf = {}
for e, seq in PLAN.items():
    for i, (g, _) in enumerate(seq):
        rem = [x for x, _ in seq[i:] if GAPS[x][0] != "09:25"]
        qbuf[g] = min(float_[x] for x in rem) if rem else None
ORDER = sorted(GAPS, key=lambda g: (planned[g], executor[g]))  # deps+queue-prev precede

def fmt(m):
    s = int(round(m*60)); return f"{8+s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"
def hm(m):
    s = int(round(m*60)); return f"{8+s//3600:02d}:{(s%3600)//60:02d}"

def simulate(inject_gap=None, extra=0, policy=True):
    """One overtime injection (duration+extra on inject_gap, discovered only
    while it runs, so it cannot be proactively dropped itself).
    policy=True applies 1579 layer-1: a P2 whose candidate start delay
    exceeds its queue buffer is dropped (marked unverified, not counted);
    P0/P1 only warn. Layers: L1warn delay>buffer, L1drop P2 dropped,
    L2 actual start>latest start, L3 end>deadline (evidence hard trigger)."""
    start, end, dropped, layers = {}, {}, [], set()
    exec_free = {1: -10, 2: -10}
    for g in ORDER:
        w, dl, dur, deps, pri = GAPS[g]
        cand = max(planned[g], exec_free[executor[g]],
                   max([end[d] for d in deps if d in end], default=-10))
        delay = cand - planned[g]
        if qbuf[g] is not None and delay > qbuf[g] + 1e-9:
            layers.add("L1warn")
            if policy and pri == "P2" and g != inject_gap:
                dropped.append(g); layers.add("L1drop"); continue
        start[g] = cand
        end[g] = cand + dur + (extra if g == inject_gap else 0)
        exec_free[executor[g]] = end[g]
        if cand > LS[g] + 1e-9: layers.add("L2")
        if end[g] > dl + 1e-9: layers.add("L3")
    pre = [g for g in GAPS if GAPS[g][0] != "09:25" and g in end]
    finalize = max(end[g] for g in pre)          # 定版完成时刻 (pre-09:25 items)
    viol = sorted(g for g in end if end[g] > GAPS[g][1] + 1e-9)
    return dict(start=start, end=end, dropped=dropped, layers=layers,
                finalize=finalize, viol=viol)

print("1584 12-14定版表干跑 1579分工2人07:50 分钟走查+单项超时注入 (只干跑不实抓 real_fetch=0 orders=0 rules_changed=0 trials=0)")
print("source=1579定版表(1574档D分工/队列缓冲/三层触发)+1569耗时/截止/依赖(假设未核实); 执行人姓名/真实耗时/07:50可到场未核实")
print(f"funnel gaps=15 exec1=7项 load=71min exec2=8项 load=80min inject_scenarios=30 (15项x+10/+20min) "
      f"queue_buffer exec1 GAP8前={qbuf[3]:.0f}min 后={qbuf[1]:.0f}min exec2={qbuf[4]:.0f}min")

# ---- minute-by-minute walk, baseline (no injection) 07:50-09:31 ----
print("\n[分钟级走查 基线无注入 每行=该分钟内在做]")
events = {}
for g in GAPS:
    events.setdefault(int(planned[g]//1), []).append(f"GAP{g}开始")
    events.setdefault(int(end0[g]//1), []).append(f"GAP{g}结束")
for t, lab in [(30, "08:30补数截止"), (65, "09:05计划定版"), (80, "09:20定版截止")]:
    events.setdefault(t, []).append(lab)
def state(e, t):
    for g, s in PLAN[e]:
        if s <= t < end0[g]: return f"GAP{g}({GAPS[g][4]})"
    return "空档/待首抓" if t < 85 else "空档"
rows = 0
for t in range(-10, 92):                      # 07:50 .. 09:31
    ev = ";".join(events.get(t, []))
    print(f"{hm(t)} exec1={state(1,t):<12} exec2={state(2,t):<12} {ev}")
    rows += 1
print(f"walk_rows={rows} (07:50-09:31) checkpoints: 08:20 GAP8计划结束(余量10min) 09:00 exec1空档 09:05 GAP11结束=定版 09:20截止 09:25:10 GAP7首抓 09:26:10 GAP14开始")

# ---- single-item overtime injection ----
print("\n[单项超时注入 +10/+20min 无降级 vs 1579三层降级后]")
print("层: L1warn=队列延迟>缓冲(P0/P1只预警) L1drop=P2超缓冲被降(标未核实不计数) L2=实际开始>最晚开始 L3=结束>截止(证据硬触发)")
res = {}
for extra in (10, 20):
    for g in sorted(GAPS, key=lambda x: (executor[x], planned[x])):
        raw = simulate(g, extra, policy=False)
        pol = simulate(g, extra, policy=True)
        res[(g, extra)] = (raw, pol)
        print(f"INJ GAP{g}({GAPS[g][4]},exec{executor[g]}) +{extra}min: "
              f"无降级定版={fmt(raw['finalize'])} 破截止={raw['viol']} -> "
              f"降级后定版={fmt(pol['finalize'])} 仍09:05={'YES' if pol['finalize'] <= 65+1e-9 else 'NO'} "
              f"守09:20={'YES' if pol['finalize'] <= 80+1e-9 else 'NO'} "
              f"降P2={pol['dropped']} 层={sorted(pol['layers']) or ['无']} 破截止={pol['viol']}")
for extra in (10, 20):
    pre = [g for g in GAPS if GAPS[g][0] != "09:25"]
    keep05 = [g for g in pre if res[(g,extra)][1]['finalize'] <= 65+1e-9]
    keep20 = [g for g in pre if res[(g,extra)][1]['finalize'] <= 80+1e-9]
    drops = {g: res[(g,extra)][1]['dropped'] for g in GAPS if res[(g,extra)][1]['dropped']}
    l3 = [g for g in GAPS if res[(g,extra)][1]['viol']]
    print(f"SUM +{extra}min: pre0925共13项 仍09:05定版={len(keep05)}项{keep05} 守09:20={len(keep20)}/13 "
          f"触发降P2的注入={drops} 降级后仍破截止的注入={l3}")

checks = []
base = simulate()
checks.append(("基线复现1579 定版09:05/无破截止/无降级",
               fmt(base['finalize']) == "09:05:00" and base['viol'] == [] and base['dropped'] == []))
checks.append(("分钟走查102行且每分钟双执行人状态非空", rows == 102))
checks.append(("注入30例齐全(15x2)", len(res) == 30))
checks.append(("+10 pre13项全部错过09:05但守09:20",
               all(65 < res[(g,10)][1]['finalize'] <= 80+1e-9 for g in GAPS if GAPS[g][0] != "09:25")))
checks.append(("+10 GAP7/GAP14注入破自身截止(定版不受影响)",
               res[(7,10)][1]['viol'] != [] and res[(14,10)][1]['viol'] != []
               and res[(7,10)][1]['finalize'] <= 65+1e-9 and res[(14,10)][1]['finalize'] <= 65+1e-9))
checks.append(("+20 仅GAP15/6靠降GAP10恢复09:05,GAP4跨依赖拖GAP8只回09:10",
               sorted(g for g in GAPS if GAPS[g][0] != "09:25" and res[(g,20)][1]['finalize'] <= 65+1e-9) == [6, 15]
               and all(res[(g,20)][1]['dropped'] == [10] for g in (4, 15, 6))
               and fmt(res[(4,20)][1]['finalize']) == "09:10:00"))
checks.append(("+20 08:30窗GAP3/5/8注入破GAP8且降级救不回",
               all(8 in res[(g,20)][1]['viol'] for g in (3, 5, 8))))
checks.append(("+20 GAP11注入定版09:25破09:20(无后续P2可降)",
               fmt(res[(11,20)][1]['finalize']) == "09:25:00" and res[(11,20)][1]['dropped'] == []))
checks.append(("降级只降P2且在降级序内",
               all(GAPS[d][4] == "P2" and d in DROP_ORDER
                   for _, pol in res.values() for d in pol['dropped'])))
checks.append(("降级后定版不晚于无降级(30/30)",
               all(pol['finalize'] <= raw['finalize'] + 1e-9 for raw, pol in res.values())))
checks.append(("队列缓冲复现1579 exec1 10->20 exec2 15", (qbuf[3], qbuf[1], qbuf[4]) == (10, 20, 15)))
checks.append(("neg: 注入项本身不被主动降(超时在运行中才发现)",
               all(g not in pol['dropped'] for (g, _), (_, pol) in res.items())))
checks.append(("neg: 降P0被检出(GAP3不在降级序)", 3 not in DROP_ORDER and GAPS[3][4] == "P0"))
for nm, ok in checks: print(f"CHECK {nm}: {'PASS' if ok else 'FAIL'}")
print(f"checks {sum(o for _, o in checks)}/{len(checks)} PASS")
print("conclusion: no passing candidate; dry-run only, +10min single-item overtime already misses 09:05 finalize "
      "(holds 09:20), executor identity/real durations unverified")
