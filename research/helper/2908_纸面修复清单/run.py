#!/usr/bin/env python3
"""2908 纸面48错修复执行清单:读2902 output.txt裁定段,按实质/字段缺口分P0-P2,
逐行出修复动作与验收口径。只清单,不改任何历史行/纸面文件,不联网。

分级定义(本项定,写死于此):
 P0 归属冲突(3):POOL_CONFLICT/SIGNAL_DATE_MISMATCH/ENTRY_PRICE_CONFLICT
    ——不解决则该笔/该日归属不可判,相关行冻结、不得入任何纸面统计。
 P1 系统性口径偏离(13):ENTRY_PRICE_TYPE(次日开盘入场 vs v2次一交易日收盘)
    ——直接污染入场价与浮动收益口径,须append-only追加修正行。
 P2 旧行遗留字段缺口(32):MISSING_FIELD(pool_snapshot_id/data_asof)
    ——非数值错误;能重建则补,不可重建须明示legacy_unrecoverable,禁止编造id。
 实质16=P0+P1,字段缺口32=P2,合计48,与2902裁定一致。
补充检查75项不计入48,附带分组列动作(同属P2类字段/流程缺口)。
修正方式一律append-only(2896):修正行带supersedes_id/reason/corrected_at/
caliber_version=v2-2896,旧行仅status改superseded,数值永不原地改。
"""
import collections, pathlib, re

WS = pathlib.Path.home() / "workspace"
SRC = WS / "helper2901_2905/2902_纸面校验全量/output.txt"
text = SRC.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()

def section(start_pred, end_pred):
    out, on = [], False
    for ln in lines:
        if not on and start_pred(ln):
            on = True; continue
        if on and end_pred(ln):
            break
        if on and ln.startswith("  ") and ln.strip():
            out.append(ln.strip())
    return out

adj = section(lambda l: l.startswith("ADJUDICATED errors="),
              lambda l: l.startswith("EXPECTED_REJECTIONS"))
supp = section(lambda l: l.startswith("SUPPLEMENTARY n="),
               lambda l: l.startswith("PER_ROW_SUMMARY"))

PRIORITY = {"POOL_CONFLICT": "P0", "SIGNAL_DATE_MISMATCH": "P0",
            "ENTRY_PRICE_CONFLICT": "P0", "ENTRY_PRICE_TYPE": "P1",
            "MISSING_FIELD": "P2"}

ACTION = {
 "POOL_CONFLICT":
   "冻结2026-12-09全部相关行统计;以信号引擎+冻结面板/data_asof重演当日池判定孰对"
   "(63空池elig2814 vs 2685三只),证据落盘后append-only追加裁定行"
   "(pool_snapshot_id+status=ok/disputed);判不了则status=disputed整日排除,禁止二选一猜测。"
   "须在该日3行P1/P2修正定稿前完成",
 "SIGNAL_DATE_MISMATCH":
   "核sz002942信号日:查生成日志判定真信号日是2026-12-02(在池)还是12-03(不在池),"
   "真因未核实前该行冻结;append-only追加修正行(改signal_date并连带entry_date/"
   "planned_exit_date,或status=void作废),旧行superseded;禁止原地改日期",
 "ENTRY_PRICE_CONFLICT":
   "定版:63的T+1收盘19.72为entry_price(type=close),2685开盘20.00降ref_open;"
   "append-only追加对账/修正行消除-1.40%双价,旧浮动收益标v2685-open不回改;"
   "与该行P1动作合并执行、只追加一行修正",
 "ENTRY_PRICE_TYPE":
   "append-only追加修正行:entry_price_type=close,entry_price=入场日raw收盘价"
   "(须注price_source+data_asof,本清单不给数值、未核实),原开盘价移ref_open,"
   "caliber_version=v2-2896,supersedes_id指旧行;收盘价取不到则status=pending"
   "不得以开盘价冒充;浮动收益只在新口径行重算",
 "MISSING_FIELD":
   "append-only追加补字段行:pool_snapshot_id=信号日池快照id、data_asof=数据截止时点,"
   "须能从生成日志/快照文件重建并注来源;不可重建则明示legacy_unrecoverable+"
   "caliber_version=legacy-pre-v2并排除出v2统计,禁止编造id/时间凑齐校验",
}
ACCEPT = {
 "P0": "最新视图(每键取supersedes链末行)重跑2896校验器:POOL_CONFLICT="
       "SIGNAL_DATE_MISMATCH=ENTRY_PRICE_CONFLICT=0,或未决项status=disputed/void"
       "且已排除统计并留证据;二者之外不算修复",
 "P1": "最新视图重跑:ENTRY_PRICE_TYPE=0;13行ref_open与原开盘价逐一相等、"
       "entry_price为入场日raw收盘且price_source/data_asof齐全",
 "P2": "最新视图重跑:MISSING_FIELD=0,或剩余每项均有legacy_unrecoverable明示"
       "且已排除v2统计;出现无来源id/时间即验收失败",
}
SUPP_ACTION = {
 "SLOT_SEED_MISSING": "旧行不可补seed(补造即造假):标legacy槽位不可对账、排除K=1单票统计;新行生成端seed必入账",
 "CALIBER_VERSION_MISSING": "追加标注行标旧口径版本(v63/v2685-open等,按来源),新旧分开统计",
 "EPS_VERSION_MISSING": "追加标注:能查当时eps_value/asof则补并注来源,查不到标未核实;sh603900在12-09纳入与否待P0池裁定连带判定",
 "PLANNED_EXIT_MISSING": "追加修正行planned_exit_date=入场+10交易日(交易日历须注来源,本清单不算日期)",
 "UNVERIFIED_POOL": "补信号日池快照证据或维持未核实排除V1判定;禁止用扩展面板冒充冻结面板",
 "ENTRY_PRICE_NULL_IN_JSON": "以报告给值/行情源核对后追加修正行统一两处,注price_source;核不实标未核实",
 "HEARTBEAT_MISSING": "补每日心跳行(status=missing/disputed如实标),缺页不得补写成空池;新流程空池显式一行",
}

rows = []
for ln in adj:
    typ = ln.split()[0]
    rows.append((PRIORITY[typ], typ, ln))
order = {"P0": 0, "P1": 1, "P2": 2}
rows.sort(key=lambda r: order[r[0]])  # 稳定排序,同级保持2902原序
pc = collections.Counter(r[0] for r in rows)
tc = collections.Counter(r[1] for r in rows)
sc = collections.Counter(l.split()[0] for l in supp)

print("2908 纸面48错修复执行清单(只清单不改历史行)")
print(f"SOURCE {SRC} ADJUDICATED段解析 n={len(rows)} SUPPLEMENTARY n={len(supp)}")
print(f"COUNTS P0={pc['P0']} P1={pc['P1']} P2={pc['P2']} total={len(rows)} "
      f"实质(P0+P1)={pc['P0']+pc['P1']} 字段缺口(P2)={pc['P2']}")
print(f"BY_TYPE {dict(sorted(tc.items()))}")
print("定义 P0=归属冲突冻结统计 P1=开盘入场口径偏离 P2=遗留字段缺口;修正一律append-only")
print("\n== 逐行修复动作表(48行,按P0->P1->P2执行序) ==")
for i, (p, typ, ln) in enumerate(rows, 1):
    print(f"{i:02d} [{p}] {typ} | {ln}")
    print(f"     动作: {ACTION[typ]}")
    print(f"     验收: {ACCEPT[p]}")
print("\n== 附带:补充检查75项分组动作(不计入48,同属P2类) ==")
for typ in sorted(sc):
    print(f"{typ} n={sc[typ]} | 动作: {SUPP_ACTION[typ]}")
print("\n== 执行序与依赖 ==")
print("1) P0先行:POOL_CONFLICT(12-09整日)->SIGNAL_DATE_MISMATCH(sz002942)->"
      "ENTRY_PRICE_CONFLICT(与sz001234@12-08的P1合并);P0未决行冻结不入统计")
print("2) P1次之:13行开盘->收盘修正行批量追加,ref_open保原值")
print("3) P2+补充最后:字段补齐/legacy标注/心跳补行;生成端按v2落盘防新增")
print("\n== 验收重跑命令 ==")
print("# A 本清单复跑(计数应P0=3 P1=13 P2=32 total=48):")
print("cd ~/workspace/helper2906_2910/2908_纸面修复清单 && python3 run.py > output.txt 2>&1; grep -E '^COUNTS|formal_pass' output.txt")
print("# B 修复前基线复跑(历史行未改,应仍ADJUDICATED errors=48 SUPPLEMENTARY n=75):")
print("cd ~/workspace/helper2901_2905/2902_纸面校验全量 && python3 run.py > /tmp/2902_rerun.txt 2>&1; grep -E 'ADJUDICATED|SUPPLEMENTARY|formal_pass' /tmp/2902_rerun.txt")
print("# C 修复后验收(修正视图校验脚本待建、未核实;建成后对supersedes链末行视图跑2896 validate(),"
      "期望P0三类=0、ENTRY_PRICE_TYPE=0、MISSING_FIELD=0或全legacy_unrecoverable明示排除):")
print("python3 <修正视图校验脚本:待建未核实> --view latest --validator 2896  # 期望见上,未建成前不得宣称修复完成")

checks = {"total48": len(rows) == 48, "P0_3_P1_13_P2_32":
          (pc["P0"], pc["P1"], pc["P2"]) == (3, 13, 32),
          "实质16字段32": pc["P0"] + pc["P1"] == 16 and pc["P2"] == 32,
          "supp75": len(supp) == 75,
          "by_type": tc == {"ENTRY_PRICE_TYPE": 13, "MISSING_FIELD": 32,
                            "POOL_CONFLICT": 1, "SIGNAL_DATE_MISMATCH": 1,
                            "ENTRY_PRICE_CONFLICT": 1}}
print(f"\nCHECKS {checks}")
assert all(checks.values())
print("formal_pass=0")
