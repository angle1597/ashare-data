#!/usr/bin/env python3
"""1564: 2026-12-14 (Mon) gap-closure execution sheet integrity check.
Dry-run only: no auction fetch, no orders, no repo push, no rule change.
Input facts are transcribed from 1559 (15 gaps, closed 0/15, all 未核实);
this script validates the schedule structure, not real-world closure.
Slots: 08:30 补数 / 09:20 定版 / 09:25 首抓 (Asia/Shanghai)."""
from collections import Counter, defaultdict, deque
import copy

SLOTS = ["08:30", "09:20", "09:25"]
SLOT_ORDER = {s: i for i, s in enumerate(SLOTS)}

# gap, slot, title, action, evidence_form, deadline, degradation(label+void), deps
GAPS = [
 (3,"08:30","12-09 isST/amount/turnover字段",
  "B渠道单次补数(1391稿)回填12-09三字段,补后重数非空",
  "补数落盘文件+行数/三字段非空计数打印(对照1559:0/3192)+来源渠道记录",
  "2026-12-14 08:30",
  "三字段标未核实;依赖12-09的ST剔除/量额过滤信号作废不计数,prev_close(3192/3192)可留痕但不单独计数",
  []),
 (4,"08:30","12-10 isST/amount/turnover字段",
  "B渠道单次补数回填12-10三字段,补后重数非空",
  "补数落盘文件+行数/三字段非空计数打印(对照1559:0/3192)+来源渠道记录",
  "2026-12-14 08:30",
  "三字段标未核实;依赖12-10的ST剔除/量额过滤及cold_12-10生成信号作废不计数",
  []),
 (5,"08:30","12-11 isST/amount/turnover字段",
  "B渠道单次补数回填12-11三字段,补后重数非空",
  "补数落盘文件+行数/三字段非空计数打印(对照1559:0/3191)+来源渠道记录",
  "2026-12-14 08:30",
  "三字段标未核实;依赖12-11的ST剔除/量额过滤及cold_12-11生成信号作废不计数",
  []),
 (8,"08:30","isST候选格(21候选42格)",
  "补数后逐格核21候选isST,含sh600818/sh603825嫌疑格",
  "42格逐格核对表(格值+来源)+嫌疑2格单独结论行",
  "2026-12-14 08:30",
  "42格标未核实+影子18/20口径;ST嫌疑未清的候选信号作废不计数,不进正式纸面账",
  [3,4,5]),
 (1,"09:20","cold_2026-12-10信号文件",
  "数据落地后重跑63生成cold_12-10并推仓库;未落地不编候选",
  "仓库文件200回执+文件字节数+生成输入日期行",
  "2026-12-14 09:20",
  "cold_12-10标未核实(1559仓库404);该日cold信号整批作废不计数,不以手工候选替代",
  [4,8]),
 (2,"09:20","cold_2026-12-11信号文件",
  "数据落地后重跑63生成cold_12-11并推仓库;未落地不编候选",
  "仓库文件200回执+文件字节数+生成输入日期行",
  "2026-12-14 09:20",
  "cold_12-11标未核实(1559仓库404);该日cold信号整批作废不计数,不以手工候选替代",
  [5,8]),
 (6,"09:20","竞价执行人/备份",
  "填实执行人/备份姓名或账号(1358唯一待填项)",
  "1358/1363执行人栏填实文本+备份行,留痕可查",
  "2026-12-14 09:20",
  "执行人标未核实;当日09:25首抓即便抓到也只记record-only,当日全部信号不计数",
  []),
 (9,"09:20","prev_close来源枚举签核",
  "首记前签核prev_close_source枚举/template_prev产出",
  "签核枚举表(取值全集)+产出脚本路径/运行输出行",
  "2026-12-14 09:20",
  "prev_close值可用(9575/9575)但来源列标未核实;依赖来源可信度的开盘比信号只记record-only不计数",
  []),
 (10,"09:20","pending补丁实施",
  "走1512清单+批复实施三账pending补丁",
  "实施完成记录+批复留痕+实施后隔离检出复测输出(1512干跑20/20非实施证据)",
  "2026-12-14 09:20",
  "补丁标未核实/未实施;首日人工复核漏检面并在纸面账标注,pending相关信号不计数",
  []),
 (11,"09:20","cold落地+12-14记录责任",
  "cold双文件落地并写死12-14记录责任方(846起始12-15差1日)",
  "cold_12-10/11双200回执+责任方书面行(谁记12-14)",
  "2026-12-14 09:20",
  "责任方标未核实;12-14记录只作影子账,不进正式累计/不计数,不得事后补记为正式",
  [1,2]),
 (12,"09:20","权威参数定版",
  "定版权威参数件并消除门时点/eps过滤2处不一致,补version",
  "frozen_rules.json新版回执+version字段+2处不一致消除对照行",
  "2026-12-14 09:20",
  "参数标未核实(1559无version);双口径双记不合并累计,受2处不一致影响的信号不计数",
  []),
 (13,"09:20","formal_nav同步/name留空",
  "核仓库外记录器formal_nav_1pct 21列同步;name维持正式留空",
  "21列同步核对表+name留空/code唯一键确认行",
  "2026-12-14 09:20",
  "formal_nav标未核实;净值列只记影子值不进正式NAV累计,name留空不填、不按记忆补名",
  []),
 (15,"09:20","交易日历/W4主判定层",
  "确认2026-12-14交易日历+W4主判定层真值并留痕",
  "日历确认来源行+W4主判定层定版行;exit_due_date据此可填",
  "2026-12-14 09:20",
  "日历/W4主层标未核实,exit_due_date留空;W4信号只记record-only不计数,不判定触发/到期",
  []),
 (7,"09:25","竞价主源首抓",
  "按1358规格09:25:10首抓新浪hq批量(备源腾讯qt;push2禁用主源),重试09:25:40/09:26:10,09:29:30截止",
  "首抓原始快照落盘+fetch_ts+请求/响应状态行;403/429停源记录",
  "2026-12-14 09:25:10",
  "403/429停源不重试、缺失记no_open_price标未核实;无开盘价的W4开盘比信号作废不计数,不以昨收/现价冒充",
  [6,15]),
 (14,"09:25","src_ts/src_lag/滑点",
  "首抓带fetch_ts近似标签;滑点纸面成交后实测回填",
  "fetch_ts标签行+src_ts/src_lag未核实标注;滑点回填表(成交后)",
  "2026-12-14 09:25首抓后",
  "src_ts/src_lag恒标未核实、滑点标未核实;时滞/滑点敏感结论不计数,纸面成交价不宣称可实盘复现",
  [7]),
]

def validate(gaps):
    errs = []
    ids = [g[0] for g in gaps]
    if sorted(ids) != list(range(1, 16)):
        errs.append(f"coverage ids={sorted(ids)} != 1..15")
    if len(ids) != len(set(ids)):
        errs.append("duplicate gap id")
    slot_of = {}
    for gid, slot, title, action, evid, deadline, degr, deps in gaps:
        slot_of[gid] = slot
        if slot not in SLOTS:
            errs.append(f"GAP{gid} bad slot {slot}")
        for name, val in [("title",title),("action",action),("evidence",evid),
                          ("deadline",deadline),("degradation",degr)]:
            if not str(val).strip():
                errs.append(f"GAP{gid} empty {name}")
        if "未核实" not in degr:
            errs.append(f"GAP{gid} degradation lacks 未核实 label")
        if not any(k in degr for k in ("不计数","record-only","作废","影子")):
            errs.append(f"GAP{gid} degradation lacks void/not-counted rule")
        if not deadline.startswith("2026-12-14"):
            errs.append(f"GAP{gid} deadline not 2026-12-14: {deadline}")
        for d in deps:
            if d not in ids:
                errs.append(f"GAP{gid} dep GAP{d} missing")
    # dependency slot order: dep slot <= own slot (same-slot allowed only if listed earlier)
    pos = {g[0]: i for i, g in enumerate(gaps)}
    for gid, slot, *_rest, deps in [(g[0],g[1],g[7]) for g in gaps]:
        for d in deps:
            if d in slot_of and SLOT_ORDER[slot_of[d]] > SLOT_ORDER[slot]:
                errs.append(f"GAP{gid}({slot}) depends on later GAP{d}({slot_of[d]})")
            if d in pos and SLOT_ORDER.get(slot_of.get(d,""),9) == SLOT_ORDER[slot] and pos[d] > pos[gid]:
                errs.append(f"GAP{gid} same-slot dep GAP{d} listed after it")
    # cycle check (Kahn)
    indeg = {i: 0 for i in ids}; adj = defaultdict(list)
    for g in gaps:
        for d in g[7]:
            if d in indeg:
                adj[d].append(g[0]); indeg[g[0]] += 1
    q = deque([i for i in ids if indeg[i] == 0]); seen = 0
    while q:
        n = q.popleft(); seen += 1
        for m in adj[n]:
            indeg[m] -= 1
            if indeg[m] == 0: q.append(m)
    if seen != len(ids):
        errs.append(f"dependency cycle: topo seen={seen}/{len(ids)}")
    return errs

def main():
    print("== 1564 execution sheet 2026-12-14 Mon (Asia/Shanghai) dry-run ==")
    print("source=1559 gaps=15 closed=0 open_unverified=15 (transcribed, not re-probed)")
    counts = Counter(g[1] for g in GAPS)
    for s in SLOTS:
        items = [g[0] for g in GAPS if g[1] == s]
        print(f"slot {s}: n={counts[s]} gaps={items}")
    for gid, slot, title, action, evid, deadline, degr, deps in GAPS:
        print(f"GAP{gid} [{slot}] {title} | action={action} | evidence={evid} "
              f"| deadline={deadline} | degrade={degr} | deps={deps or '-'} | status=未核实")
    errs = validate(GAPS)
    checks = [
        ("coverage_15", sorted(g[0] for g in GAPS) == list(range(1,16))),
        ("slot_counts_4_9_2", [counts[s] for s in SLOTS] == [4,9,2]),
        ("all_have_degradation_unverified", all("未核实" in g[6] for g in GAPS)),
        ("all_have_void_rule", all(any(k in g[6] for k in ("不计数","record-only","作废","影子")) for g in GAPS)),
        ("all_have_evidence", all(g[4].strip() for g in GAPS)),
        ("validate_no_errors", errs == []),
    ]
    # negative controls: validator must catch each mutation
    muts = []
    m = copy.deepcopy(GAPS); m.pop(); muts.append(("drop_one_gap", validate(m) != []))
    m = copy.deepcopy(GAPS); m[0] = m[0][:6] + ("",) + m[0][7:]; muts.append(("empty_degradation", validate(m) != []))
    m = copy.deepcopy(GAPS); m[0] = m[0][:7] + ([8],); muts.append(("cycle_3_8", validate(m) != []))
    m = copy.deepcopy(GAPS); m[-1] = (14,"08:30")+m[-1][2:]; muts.append(("later_dep_slot", validate(m) != []))
    for name, ok in checks + muts:
        print(f"check {name}: {'PASS' if ok else 'FAIL'}")
    if errs:
        print("errors:", errs)
    passed = sum(ok for _, ok in checks + muts)
    print(f"== SUMMARY gaps=15 closed=0 open_unverified=15 slots=08:30:{counts['08:30']}/09:20:{counts['09:20']}/09:25:{counts['09:25']} "
          f"checks={passed}/{len(checks)+len(muts)} real_fetch=0 orders=0 repo_push=0 rules_changed=0 trials=0 ==")
    assert passed == len(checks) + len(muts), "integrity check failed"

if __name__ == "__main__":
    main()
