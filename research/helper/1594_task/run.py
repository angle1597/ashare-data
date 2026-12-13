#!/usr/bin/env python3
"""1594: 12-14 S9定版表(07:30开工分工/投影降级触发/证据回填栏逐项,只排程不实抓).
口径: 1589首选S9=提前20min至07:30开工+投影触发(每个P2计划开始时以已发生延迟
投影本队列定版,>09:05才降该P2,标未核实不计数,注入/进行中项不自降,P0/P1只预警;
1579层②最晚开始/层③截止硬触发保留). 分工/耗时/截止/最晚开始/证据形式/未回填
处置转录1579, 09:25前13项计划起止整体-20min, GAP7/14首抓时刻不变.
跨队列依赖仅1584实证一条GAP4->GAP8. 真实耗时/人数/07:30到场与数据可得未核实.
"""
# gap: (level, exec, dur_min, planned_start_1579, deadline, latest_start_1579)
# times = minutes after 07:30 (S9 start); 1579 planned starts given after 07:50 then -20
def T(h, m, s=0): return (h - 7) * 60 + (m - 30) + s / 60
RAW = {  # planned start at 1579 (07:50 base), deadline, latest start: transcribed 1579
 3:('P0',1,10,T(7,50),T(8,30),T(8,10)), 5:('P0',1,10,T(8,0),T(8,30),T(8,10)),
 8:('P0',1,10,T(8,10),T(8,30),T(8,20)), 1:('P1',1,15,T(8,20),T(9,20),T(9,0)),
 12:('P2',1,15,T(8,35),T(9,20),T(9,5)), 13:('P2',1,10,T(8,50),T(9,20),T(9,10)),
 7:('P0',1,1,T(9,25,10),T(9,29,30),T(9,25,10)),
 4:('P0',2,10,T(7,50),T(8,30),T(8,10)), 15:('P0',2,10,T(8,0),T(9,20),T(9,10)),
 6:('P0',2,5,T(8,10),T(9,20),T(9,15)), 10:('P2',2,20,T(8,15),T(9,20),T(9,0)),
 2:('P1',2,15,T(8,35),T(9,20),T(9,0)), 9:('P2',2,10,T(8,50),T(9,20),T(9,10)),
 11:('P2',2,5,T(9,0),T(9,20),T(9,15)), 14:('P1',2,5,T(9,26,10),T(9,35),T(9,30))}
ORDER = {1:[3,5,8,1,12,13,7], 2:[4,15,6,10,2,9,11,14]}
PRE = {1:[3,5,8,1,12,13], 2:[4,15,6,10,2,9,11]}          # 09:25前13项
P2_ORDER = [10,12,9,13,11]                                   # 1579全局降级序
EVID = {  # 证据形式 | 未回填处置 (转录1579, 1564口径)
 3:("落盘文件+行数/三字段非空计数(对照0/3192)+渠道记录","三字段标未核实;依赖12-09的ST剔除/量额过滤信号作废不计数"),
 4:("落盘文件+行数/三字段非空计数(对照0/3192)+渠道记录","标未核实;依赖12-10过滤及cold_12-10信号作废不计数"),
 5:("落盘文件+行数/三字段非空计数(对照0/3191)+渠道记录","标未核实;依赖12-11过滤及cold_12-11信号作废不计数"),
 8:("42格核对表(格值+来源)+嫌疑2格(sh600818/sh603825)结论行","42格标未核实+影子18/20;ST嫌疑候选作废不计数"),
 1:("仓库200回执+字节数+输入日期行","标未核实(1559为404);cold_12-10整批作废,不手工替代"),
 2:("仓库200回执+字节数+输入日期行","标未核实(1559为404);cold_12-11整批作废,不手工替代"),
 6:("执行人栏填实文本+备份行","标未核实;首抓只记record-only,当日全部信号不计数"),
 9:("prev_close_source枚举表+产出脚本路径/输出行","来源列标未核实;开盘比信号record-only不计数"),
 10:("实施记录+批复+复测输出(干跑20/20非证据)","标未核实/未实施;人工复核pending信号不计数"),
 11:("cold双200回执+12-14记录责任方书面行","标未核实;12-14只作影子账不进正式累计,不得事后转正"),
 12:("frozen_rules新版回执+version+2处不一致消除对照行","标未核实;双记不合并,受影响信号不计数"),
 13:("formal_nav_1pct 21列核对表+name留空/code唯一键行","formal_nav标未核实只记影子值;name留空不按记忆补名"),
 15:("交易日历来源行+W4主判定层定版行","标未核实,exit_due_date留空;W4 record-only不判定"),
 7:("原始快照+fetch_ts+状态行;403/429停源记录","停源不重试,缺失记no_open_price标未核实;无开盘价W4作废"),
 14:("fetch_ts标签行+src_ts/src_lag未核实标注+滑点回填表(成交后)","src_ts/src_lag/滑点标未核实;时滞滑点敏感结论不计数")}
COLS = ["实际开始","实际结束","证据路径/回执","核对计数","回填人","状态(关闭/未核实降级)","降级标签"]
T_0830, T_0905, T_0920 = T(8,30), T(9,5), T(9,20)
def fmt(m):
    s = round(m * 60); return f"{7+(30*60+s)//3600:02d}:{(30*60+s)%3600//60:02d}" + (f":{s%60:02d}" if s % 60 else "")
# S9 planned: pre-09:25 items -20min vs 1579; GAP7/14 unchanged
plan = {}
for g,(lv,ex,dur,st,dl,late) in RAW.items():
    s9 = st - 20 if g in PRE[1] + PRE[2] else st
    plan[g] = dict(lv=lv, ex=ex, dur=dur, start=s9, end=s9+dur, deadline=dl, latest=late,
                   margin=dl-(s9+dur))
# projection trigger: at P2 would-be start, proj queue finish = actual start + remaining
# queue dur (incl. itself, excl. already-dropped); drop iff proj > 09:05.
# Equivalent: delay at its start > 09:05 - baseline queue finish.
qfin = {q: plan[PRE[q][-1]]['end'] for q in (1,2)}
for q in (1,2):
    for i,g in enumerate(PRE[q]):
        rem = sum(plan[x]['dur'] for x in PRE[q][i:])
        plan[g]['rem'] = rem; plan[g]['proj_base'] = plan[g]['start'] + rem
        plan[g]['allow_delay'] = T_0905 - plan[g]['proj_base']   # >此值触发(P2降/P0P1预警)
        plan[g]['trig_start'] = plan[g]['start'] + plan[g]['allow_delay']  # 实际开始>此值触发

def simulate(inject=None, inject_min=0, start_delay=None):
    """S9 + projection trigger. start_delay={gap:extra delay before it starts}."""
    ends, dropped, idx = {}, [], {q:0 for q in PRE}
    ready = {q:0 for q in PRE}; starts = {}
    while sum(idx.values()) < 13:
        cands = []
        for q in (1,2):
            if idx[q] < len(PRE[q]):
                g = PRE[q][idx[q]]; st = ready[q] + (start_delay or {}).get(g, 0)
                if g == 8:
                    if 4 not in ends and 4 not in dropped: continue
                    st = max(st, ends.get(4, st))
                cands.append((st, q, g))
        st, q, g = sorted(cands)[0]; starts[g] = st
        rem = sum(plan[x]['dur'] for x in PRE[q][idx[q]:] if x not in dropped)
        drop = plan[g]['lv'] == 'P2' and g != inject and st + rem > T_0905
        idx[q] += 1
        if drop: dropped.append(g); ready[q] = st; continue
        ends[g] = st + plan[g]['dur'] + (inject_min if g == inject else 0); ready[q] = ends[g]
    return dict(final=max(ends.values()), dropped=dropped, gap8_end=ends.get(8), ends=ends, starts=starts)

print("== 1594 S9定版表 07:30开工 (09:25前13项较1579整体-20min; GAP7/14不变) ==")
for q in (1,2):
    load_pre = sum(plan[g]['dur'] for g in PRE[q]); load_all = sum(plan[g]['dur'] for g in ORDER[q])
    print(f"执行人{q}: {'->'.join('GAP'+str(g) for g in ORDER[q])} 09:25前负荷{load_pre}min 全负荷{load_all}min "
          f"队列定版{fmt(qfin[q])} 距09:05余量{T_0905-qfin[q]:.0f}min")
for q in (1,2):
    for g in ORDER[q]:
        p = plan[g]
        trig = (f"投影触发:实际开始>{fmt(p['trig_start'])}(延迟>{p['allow_delay']:.0f}min,投影定版>09:05)即降级(序{P2_ORDER.index(g)+1})"
                if p['lv']=='P2' else
                f"投影预警:实际开始>{fmt(p['trig_start'])}(延迟>{p['allow_delay']:.0f}min)投影定版>09:05只预警不降" if g in PRE[q]
                else "首抓固定时刻触发(见1579)")
        print(f"GAP{g} {p['lv']} 人{q} 计划{fmt(p['start'])}-{fmt(p['end'])} 截止{fmt(p['deadline'])} "
              f"余量{p['margin']:.1f}min 最晚开始{fmt(p['latest'])} {trig}; 硬触发:开始>{fmt(p['latest'])}或{fmt(p['deadline'])}未回填")
base = simulate()
print(f"基线定版{fmt(base['final'])} GAP8结束{fmt(base['gap8_end'])}(距08:30余量{T_0830-base['gap8_end']:.0f}min) 基线降级{base['dropped']}")
for im in (10,20,30):
    rows = [(g, simulate(inject=g, inject_min=im)) for g in PRE[1]+PRE[2]]
    print(f"注入+{im}min(13项): 守09:05 {sum(r['final']<=T_0905 for _,r in rows)}/13 "
          f"守09:20 {sum(r['final']<=T_0920 for _,r in rows)}/13 最差定版{fmt(max(r['final'] for _,r in rows))} "
          f"GAP8破08:30 {sum(r['gap8_end']>T_0830 for _,r in rows)}例 降P2 {sum(bool(r['dropped']) for _,r in rows)}例/"
          f"{sum(len(r['dropped']) for _,r in rows)}项 错过09:05注入项{[g for g,r in rows if r['final']>T_0905]}")
# trigger boundary: delay exactly = allowance -> no drop; +1 -> drop that P2
bnd = []
for g in P2_ORDER:
    a = plan[g]['allow_delay']
    r_eq = simulate(start_delay={g:a}); r_over = simulate(start_delay={g:a+1})
    bnd.append((g, a, r_eq['dropped'], r_over['dropped'], fmt(r_over['final'])))
    print(f"触发边界GAP{g}: 开始延迟={a:.0f}min降级{r_eq['dropped']} 延迟={a+1:.0f}min降级{r_over['dropped']} 定版{fmt(r_over['final'])}")
print(f"证据回填栏: 15项 x {len(COLS)}列({'|'.join(COLS)}) 全空待当日填, 不得预填")
for g in sorted(EVID): print(f"GAP{g} 证据形式:{EVID[g][0]} | 未回填处置:{EVID[g][1]} | 回填栏:{'/'.join(['(空)']*len(COLS))}")

checks = []
def ck(name, cond): checks.append((name, bool(cond))); print(f"CHECK {'PASS' if cond else 'FAIL'} {name}")
ck("15项齐全(人1共7/人2共8,P2共5)", len(plan)==15 and len(ORDER[1])==7 and len(ORDER[2])==8 and len(P2_ORDER)==5)
ck("负荷人1 70/71min 人2 75/80min(09:25前/全)", [sum(plan[g]['dur'] for g in PRE[q]) for q in (1,2)]==[70,75]
   and [sum(plan[g]['dur'] for g in ORDER[q]) for q in (1,2)]==[71,80])
ck("13项计划起止=1579-20min且队列无重叠无空档", all(plan[PRE[q][i]]['end']==plan[PRE[q][i+1]]['start']
   for q in (1,2) for i in range(5)) and plan[3]['start']==0 and plan[4]['start']==0)
ck("GAP7/14首抓时刻不变09:25:10/09:26:10", fmt(plan[7]['start'])=="09:25:10" and fmt(plan[14]['start'])=="09:26:10")
ck("基线定版08:45零降级(人1 08:40/人2 08:45)", base['final']==T(8,45) and not base['dropped']
   and qfin[1]==T(8,40) and qfin[2]==T(8,45))
ck("GAP8结束08:00距08:30余量30min为09:25前最小余量", base['gap8_end']==T(8,0)
   and min(plan[g]['margin'] for g in PRE[1]+PRE[2])==30)
ck("投影容忍延迟人1队列25min/人2队列20min", all(plan[g]['allow_delay']==25 for g in PRE[1])
   and all(plan[g]['allow_delay']==20 for g in PRE[2]))
ck("P2触发开始时刻10>08:15/12>08:40/9>08:50/13>08:55/11>09:00",
   [fmt(plan[g]['trig_start']) for g in P2_ORDER]==["08:15","08:40","08:50","08:55","09:00"])
ck("复现1589 S9 +10/+20均13/13守09:05零降级GAP8不破08:30",
   all(simulate(inject=g, inject_min=im)['final']<=T_0905 and not simulate(inject=g, inject_min=im)['dropped']
       and simulate(inject=g, inject_min=im)['gap8_end']<=T_0830 for im in (10,20) for g in PRE[1]+PRE[2]))
ck("触发边界:延迟=容忍不降,容忍+1恰降该P2", all(not eq and over==[g] for g,a,eq,over,_ in bnd))
ck("证据栏15项x7列全空且形式/处置齐全", len(EVID)==15 and len(COLS)==7 and all(all(EVID[g]) for g in EVID))
# negatives
neg1 = all(plan[g]['lv']=='P2' for im in (10,20,30) for g0 in PRE[1]+PRE[2]
           for g in simulate(inject=g0, inject_min=im)['dropped'])
ck("负例:注入下被降项全为P2(P0/P1永不降)", neg1)
ck("负例:注入项不自降", all(g not in simulate(inject=g, inject_min=30)['dropped'] for g in PRE[1]+PRE[2]))
ck("负例:降级后重算投影(延迟40注入GAP10处只降GAP10即恢复守09:20)",
   simulate(start_delay={10:40})['dropped']==[10] and simulate(start_delay={10:40})['final']<=T_0920)
print(f"SUM items=15 pre0925=13 p2=5 inject_cases=39 boundary_cases=10 checks={sum(c for _,c in checks)}/{len(checks)} "
      f"trials=0 real_fetch=0 orders=0 rules_changed=0(仅S9排程定版,未实抓)")
assert all(c for _, c in checks)
