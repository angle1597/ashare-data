#!/usr/bin/env python3
"""1574: compress 1569 single-executor serial timeout. Scheduling only, no fetch.
Durations/deadlines/deps transcribed from 1569 (assumptions, unverified).
Merging claims NO duration saving (sum unchanged); only handoff count drops."""
GAPS={ # window, deadline(min from 08:00), dur, deps
 3:("08:30",30,10,[]),4:("08:30",30,10,[]),5:("08:30",30,10,[]),8:("08:30",30,10,[3,4,5]),
 1:("09:20",80,15,[4,8]),2:("09:20",80,15,[5,8]),6:("09:20",80,5,[]),9:("09:20",80,10,[]),
 10:("09:20",80,20,[]),11:("09:20",80,5,[1,2]),12:("09:20",80,15,[]),13:("09:20",80,10,[]),
 15:("09:20",80,10,[]),7:("09:25",89.5,1,[6,15]),14:("09:25",95,5,[7])}
FIXED_START={7:85+10/60}  # 09:25:10 per 1569
def fmt(m):
    s=int(round(m*60)); return f"{8+s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"
def downstream(g):
    seen=set(); st=[g]
    while st:
        x=st.pop()
        for k,v in GAPS.items():
            if x in v[3] and k not in seen: seen.add(k); st.append(k)
    return seen
BLAST={g:1+len(downstream(g)) for g in GAPS}

def schedule(n_exec,start,keep):
    """Event-driven list scheduling; priority=deadline asc, blast desc, dur desc."""
    keep=set(keep); done={}; running=[]; t=start; assign={i:[] for i in range(n_exec)}
    free=list(range(n_exec)); pending=set(keep)
    while pending or running:
        ready=[g for g in pending if all(d in done and done[d]<=t+1e-9 for d in GAPS[g][3] if d in keep)
               and t>=FIXED_START.get(g,-1e9)-1e-9]
        ready.sort(key=lambda g:(GAPS[g][1],-BLAST[g],-GAPS[g][2],g))
        while free and ready:
            g=ready.pop(0); e=free.pop(0); end=t+GAPS[g][2]
            running.append((end,g,e)); assign[e].append((g,t,end)); pending.discard(g)
        if not running:  # wait for fixed start
            t=min(FIXED_START[g] for g in pending if g in FIXED_START); continue
        t=min(r[0] for r in running)
        for end,g,e in [r for r in running if abs(r[0]-t)<1e-9]:
            done[g]=end; free.append(e); running.remove((end,g,e))
    viol=[g for g in keep if done[g]>GAPS[g][1]+1e-9]
    return done,assign,sorted(viol)

print("1574 12-14串行超时压缩 (只排程不实抓 real_fetch=0 orders=0 rules_changed=0 trials=0)")
print("source=1569任务/假设耗时/截止/依赖(未核实); 真实耗时/人数/提前可做性未核实; 合并不假设省时")
tot={w:sum(v[2] for v in GAPS.values() if v[0]==w) for w in ("08:30","09:20","09:25")}
print(f"funnel gaps=15 serial_sum 08:30={tot['08:30']}min/窗30 09:20={tot['09:20']}min pre0920_total={tot['08:30']+tot['09:20']}min all={sum(tot.values())}min")
# theoretical lower bounds
print(f"LB 1exec all-to-0920: need start<=08:00-({tot['08:30']+tot['09:20']}-80)min = {fmt(80-(tot['08:30']+tot['09:20']))} (lead {tot['08:30']+tot['09:20']-80}min); 08:30 subset alone lead>={tot['08:30']-30}min")
print(f"LB execs 08:30窗: ceil(40/30)=2; pre0920 ceil(145/80)=2 (deps may raise, checked by schedule below)")

ALL=list(GAPS)
CORE=[3,4,5,8,1,2,6,15,7,14]          # P0+P1
DEFER=[10,12,9,13,11]                    # drop order: zero-downstream, longest first
scen=[("A 1人 08:00 全15",1,0,ALL),("B 1人 06:55(提前65) 全15",1,-65,ALL),
      ("C 2人 08:00 全15",2,0,ALL),("D 2人 07:50(提前10) 全15",2,-10,ALL),
      ("E 3人 08:00 全15",3,0,ALL),("F 1人 08:00 核心10(降级5)",1,0,CORE),
      ("G 1人 07:50(提前10) 核心10(降级5)",1,-10,CORE),
      ("H 1人 07:30(提前30) 核心10+11/9/13(降级10/12)",1,-30,CORE+[11,9,13])]
res={}
for name,n,s,keep in scen:
    done,assign,viol=schedule(n,s,keep); res[name]=(done,assign,viol)
    slack0920=min(GAPS[g][1]-done[g] for g in keep if GAPS[g][0]!="09:25")
    print(f"\n[{name}] keep={len(keep)} deferred={sorted(set(ALL)-set(keep))} violations={viol} feasible={int(not viol)} min_slack_pre0925={slack0920:.1f}min")
    for e in range(n):
        print(f"  exec{e+1}: "+" ".join(f"GAP{g}[{fmt(a)}-{fmt(b)}]" for g,a,b in assign[e])+
              f" load={sum(b-a for _,a,b in assign[e]):.0f}min")
# merging packs (no time saving assumed)
packs={"补数包[3,4,5,8]":[3,4,5,8],"cold包[1,2,11]":[1,2,11],"竞价包[6,15,7,14]":[6,15,7,14],"影子复核包[9,10,12,13]":[9,10,12,13]}
print("\n[task_merging: handoffs 15->4 packs, duration sum unchanged, saving unverified=0 assumed]")
for k,v in packs.items(): print(f"  {k} sum_dur={sum(GAPS[g][2] for g in v)}min blast_max={max(BLAST[g] for g in v)}/15")
print(f"  packs_total={sum(GAPS[g][2] for v in packs.values() for g in v)}min == all {sum(tot.values())}min")
# degradation priority
print("\n[degradation_priority: drop in order, each=按1569处置标未核实不计数,非静默跳过]")
cum=0
for g in DEFER:
    cum+=GAPS[g][2]; print(f"  drop GAP{g} dur={GAPS[g][2]}min blast={BLAST[g]}/15 cum_saved={cum}min")
print("  never_drop P0=[3,4,5,8,6,15,7] (blast5/5/5/4, GAP6处置波及全部信号, GAP7首抓固定时点) P1=[1,2,14]")
checks=[("1569 totals 40/105/6", (tot['08:30'],tot['09:20'],tot['09:25'])==(40,105,6)),
 ("A 1人08:00全15 infeasible", bool(res[scen[0][0]][2])),
 ("B 1人提前65全15 feasible", not res[scen[1][0]][2]),
 ("C 2人08:00全15 feasible", not res[scen[2][0]][2]),
 ("E 3人08:00全15 feasible", not res[scen[4][0]][2]),
 ("F 1人08:00核心仍infeasible(08:30窗)", bool(res[scen[5][0]][2])),
 ("G 1人提前10+降级5核心feasible", not res[scen[6][0]][2]),
 ("packs cover15 no overlap", sorted(g for v in packs.values() for g in v)==list(range(1,16))),
 ("defer set zero-downstream", all(BLAST[g]==1 for g in DEFER)),
 ("neg: dropping P0 GAP3 flagged blast5", BLAST[3]==5 and 3 not in DEFER)]
for nm,ok in checks: print(f"CHECK {nm}: {'PASS' if ok else 'FAIL'}")
print(f"checks {sum(o for _,o in checks)}/{len(checks)} PASS")
print("conclusion: no passing candidate; compression options are schedule-only, real duration/headcount/early-start feasibility unverified")
