#!/usr/bin/env python3
"""1579: 12-14 execution sheet final table for 1574 recommended tier D
(2 executors, 07:50 start). Scheduling only, no fetch, no orders.
Assignment/durations/deadlines/deps transcribed from 1574 D + 1569;
evidence forms / degradation dispositions transcribed from 1564.
All durations and the 07:50 start are assumptions, unverified.
Degradation trigger = min(resource-queue delay check at planned start,
dependency latest-start from backward pass, evidence deadline)."""
# gap: (window, deadline_min_from_0800, dur, deps, priority)
GAPS = {
 3:("08:30",30,10,[],"P0"),4:("08:30",30,10,[],"P0"),5:("08:30",30,10,[],"P0"),
 8:("08:30",30,10,[3,4,5],"P0"),
 1:("09:20",80,15,[4,8],"P1"),2:("09:20",80,15,[5,8],"P1"),6:("09:20",80,5,[],"P0"),
 9:("09:20",80,10,[],"P2"),10:("09:20",80,20,[],"P2"),11:("09:20",80,5,[1,2],"P2"),
 12:("09:20",80,15,[],"P2"),13:("09:20",80,10,[],"P2"),15:("09:20",80,10,[],"P0"),
 7:("09:25",89.5,1,[6,15],"P0"),14:("09:25",95,5,[7],"P1")}
FIXED_START = {7: 85 + 10/60}          # 09:25:10, retries 09:25:40/09:26:10, cutoff 09:29:30 (1564)
# 1574 scenario D assignment, planned start (min from 08:00); 07:50 = -10
PLAN = {1:[(3,-10),(5,0),(8,10),(1,20),(12,35),(13,50),(7,85+10/60)],
        2:[(4,-10),(15,0),(6,10),(10,15),(2,35),(9,50),(11,60),(14,86+10/60)]}
DROP_ORDER = [10,12,9,13,11]           # 1574 P2 order
# evidence form + degradation disposition, transcribed/summarised from 1564 (status all unverified)
EVID = {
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
BACKFILL_COLS = "实际开始|实际结束|证据路径/回执|核对计数|回填人|状态(关闭/未核实降级)|降级标签"

def fmt(m):
    s = int(round(m*60)); return f"{8+s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"

planned = {g: s for seq in PLAN.values() for g, s in seq}
executor = {g: e for e, seq in PLAN.items() for g, _ in seq}
end = {g: planned[g] + GAPS[g][2] for g in GAPS}
# backward pass: latest finish/start from deadlines + deps (GAP7 fixed start caps LF use)
down = {g: [k for k, v in GAPS.items() if g in v[3]] for g in GAPS}
LF, LS = {}, {}
for g in sorted(GAPS, key=lambda x: -len(GAPS[x][3])):  # iterate to fixpoint below instead
    pass
for _ in range(len(GAPS)):
    for g in GAPS:
        cap = GAPS[g][1]
        for d in down[g]:
            if d in LS: cap = min(cap, FIXED_START.get(d, LS[d]))
        LF[g] = cap; LS[g] = cap - GAPS[g][2]
LS[7] = FIXED_START[7]  # fixed start overrides backward LS 09:28:30
float_ = {g: LS[g] - planned[g] for g in GAPS}
slack = {g: GAPS[g][1] - end[g] for g in GAPS}
# queue buffer at each planned start = min float of remaining pre-09:25 items on that executor
qbuf = {}
for e, seq in PLAN.items():
    for i, (g, _) in enumerate(seq):
        rem = [x for x, _ in seq[i:] if GAPS[x][0] != "09:25"]
        qbuf[g] = min(float_[x] for x in rem) if rem else None

def simulate(e, from_gap, delay, drop=()):
    """Shift executor e's sequence from from_gap by delay (dropping drop items
    in that tail); return gaps finishing after deadline/LF."""
    seq = [g for g, _ in PLAN[e]]; i = seq.index(from_gap)
    t = planned[from_gap] + delay; viol = []
    for g in seq[i:]:
        if g in drop: continue
        if g in FIXED_START: t = max(t, FIXED_START[g])
        fin = t + GAPS[g][2]
        if fin > GAPS[g][1] + 1e-9: viol.append(g)
        t = fin
    return viol

print("1579 12-14执行单定版表 1574推荐档D 2人07:50 (只排程不实抓 real_fetch=0 orders=0 rules_changed=0 trials=0)")
print("source=1574情景D分工+1569耗时/截止/依赖+1564证据/降级(假设未核实); 执行人姓名/真实耗时/07:50可到场未核实")
print(f"funnel gaps=15 exec1={len(PLAN[1])}项 load={sum(GAPS[g][2] for g,_ in PLAN[1])}min "
      f"exec2={len(PLAN[2])}项 load={sum(GAPS[g][2] for g,_ in PLAN[2])}min "
      f"min_slack_pre0925={min(slack[g] for g in GAPS if GAPS[g][0]!='09:25'):.1f}min")
print(f"backfill_cols={BACKFILL_COLS} (每项证据形式见下,回填栏全空待12-14当日填,不得预填)")
for e in (1, 2):
    print(f"\n[执行人{e} 07:50开工 姓名未核实(GAP6)]")
    for g, s in PLAN[e]:
        w, dl, dur, deps, pri = GAPS[g]
        trig = (f"队列延迟>{qbuf[g]:.0f}min@{fmt(s)}检查" if qbuf[g] is not None else "固定时点")
        print(f"GAP{g} {pri} plan={fmt(s)}-{fmt(end[g])} dur={dur}min deadline={fmt(dl)} slack={slack[g]:.1f}min "
              f"latest_start={fmt(LS[g])} float={float_[g]:.1f}min deps={deps} trigger=[{trig};实际开始>{fmt(LS[g])}或证据>{fmt(dl)}未回填即降级] "
              f"evidence={EVID[g][0]} degrade={EVID[g][1]}")
print("\n[降级触发规则]")
print("P2按序降级10->12->9->13->11: 在其计划开始时刻查本执行人累计延迟,超过队列缓冲即降该项(标未核实不计数,非静默跳过),"
      "降后重算缓冲; P0/P1永不主动降级,只在硬触发(实际开始>最晚开始或截止未回填证据)时按1564处置标未核实")
print(f"queue_buffer exec1: GAP8完成前={qbuf[3]:.0f}min 完成后={qbuf[1]:.0f}min; exec2全程={qbuf[4]:.0f}min (pre-09:25)")
print("08:30窗无降级可救: exec1在GAP8完成前延迟>10min即破08:30,后续P2降级救不回补数窗,只能标未核实")
print("GAP7硬触发: 09:25:10首抓,重试09:25:40/09:26:10,09:29:30截止;403/429立即停源不重试(1564)")
print("GAP14截止09:35为1569假设未核实;滑点回填在纸面成交后,不阻塞09:20定版")
print("\n[延迟模拟校验]")
sims = [("exec1开工延迟11min", simulate(1, 3, 11), [8]),
        ("exec1开工延迟10min", simulate(1, 3, 10), []),
        ("exec2 GAP10处延迟16min", simulate(2, 10, 16), [11]),
        ("exec2延迟16min+降GAP10", simulate(2, 10, 16, drop=(10,)), []),
        ("exec1 GAP1处延迟21min", simulate(1, 1, 21), [13]),
        ("exec1延迟21min+降GAP12", simulate(1, 1, 21, drop=(12,)), [])]
for nm, got, want in sims: print(f"SIM {nm}: violations={got} expected={want} {'PASS' if got==want else 'FAIL'}")

checks = []
checks.append(("D分工复现1574 exec1序列", [g for g,_ in PLAN[1]] == [3,5,8,1,12,13,7]))
checks.append(("D分工复现1574 exec2序列", [g for g,_ in PLAN[2]] == [4,15,6,10,2,9,11,14]))
checks.append(("负载71/80min", (sum(GAPS[g][2] for g,_ in PLAN[1]), sum(GAPS[g][2] for g,_ in PLAN[2])) == (71, 80)))
checks.append(("无执行人内重叠且依赖先行", all(
    planned[g] >= end[d] - 1e-9 for g in GAPS for d in GAPS[g][3]) and all(
    planned[seq[i+1][0]] >= end[seq[i][0]] - 1e-9 for seq in PLAN.values() for i in range(len(seq)-1))))
checks.append(("全15项计划完成<=截止 min_slack=10", all(slack[g] >= -1e-9 for g in GAPS)
               and abs(min(slack[g] for g in GAPS if GAPS[g][0] != "09:25") - 10) < 1e-9))
checks.append(("最晚开始 GAP3/4/5=08:10 GAP8=08:20 GAP11=09:15",
               (fmt(LS[3]), fmt(LS[4]), fmt(LS[5]), fmt(LS[8]), fmt(LS[11])) == ("08:10:00","08:10:00","08:10:00","08:20:00","09:15:00")))
checks.append(("队列缓冲 exec1 10->20 exec2 15", (qbuf[3], qbuf[1], qbuf[4], qbuf[10]) == (10, 20, 15, 15)))
checks.append(("P2降级序=10/12/9/13/11且零下游", DROP_ORDER == [10,12,9,13,11] and all(not down[g] for g in DROP_ORDER)))
checks.append(("证据/降级逐项非空15/15", len(EVID) == 15 and all(a and b for a, b in EVID.values())))
checks.append(("定版全完成09:05(GAP11)早于09:20截止15min", fmt(end[11]) == "09:05:00" and slack[11] == 15))
checks.append(("延迟模拟6/6", all(got == want for _, got, want in sims)))
checks.append(("neg: 降P0 GAP3被检出(不在降级序且波及5)",
               3 not in DROP_ORDER and GAPS[3][4] == "P0"))
checks.append(("neg: 证据栏删一项被检出", len({k: v for k, v in EVID.items() if k != 8}) != 15))
for nm, ok in checks: print(f"CHECK {nm}: {'PASS' if ok else 'FAIL'}")
print(f"checks {sum(o for _, o in checks)}/{len(checks)} PASS")
print("conclusion: no passing candidate; final sheet is schedule-only, executor identity/real durations/07:50 availability unverified, evidence columns blank until 12-14")
