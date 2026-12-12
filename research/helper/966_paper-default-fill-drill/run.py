#!/usr/bin/env python3
"""966: 961的12项首记前未决默认处置演练校验。只整理不代定版, trials=0。
读 ../helper961/report.md 提取截止=12-14首记前 的条目id, 与本文件12项演练表交叉校验:
计数、字段覆盖(每项>=3字段)、标记覆盖、首记日检查顺序覆盖全部12项。"""
import re, pathlib, sys

SRC = pathlib.Path(__file__).resolve().parent.parent / "helper961" / "report.md"
text = SRC.read_text(encoding="utf-8")

pre_ids = []
for line in text.splitlines():
    m = re.match(r"\| (\d+) \|", line)
    if m and "12-14首记前" in line:
        pre_ids.append(int(m.group(1)))

# 每项: (961编号, 主题, [(字段名, 示例值格式, 标记), ...])
ITEMS = [
 (1, "门时点A above[D] vs B above[D-1]", [
   ("gate_A_above_D", "provisional/true/false(收盘回填)", "双记"),
   ("gate_B_above_Dminus1", "true/false(D-1已知)", "双记"),
   ("gate_official", "未定版", "未核实"),
   ("count_merge", "no(两口径不合并累计)", "双记")]),
 (2, "纸面成交假设(D+1开盘 vs D收盘,B成交未定)", [
   ("entry_price_assumed_Dplus1_open", "价格或空", "未核实"),
   ("entry_price_engine_D_close", "价格", "双记"),
   ("entry_price_official", "未定版", "未核实"),
   ("ret_gross/ret_net", "空(未到期不填)", "留空")]),
 (3, "947的17行转正式/作废与B的12-04三行补记", [
   ("row_prefix", "RECON-(对账行)/无前缀(首记新行)", "隔离"),
   ("in_official_cum", "no(17行不入正式累计)", "隔离"),
   ("backfill_1204_B", "未定版(不补记)", "未核实")]),
 (4, "eps_ttm过滤(875)", [
   ("eps_ttm", "数值或未核实", "未核实"),
   ("eps_filter_applied", "no(不作剔除依据)", "未核实"),
   ("eps_source", "来源名或未核实", "未核实")]),
 (5, "free_slots_before/真实空槽与在持", [
   ("free_slots_before", "整数或未核实", "未核实"),
   ("holdings_real_paper", "清单或未核实", "未核实"),
   ("engine_sim_slots", "30seeds模拟(单列不混记)", "隔离")]),
 (6, "slot_id/pick_method/抽取seed记录", [
   ("slot_id", "对账编号(注明非正式槽位)", "未核实"),
   ("pick_method", "pool<=8全取(假设)", "假设"),
   ("pick_seed", "整数或未记录", "未核实")]),
 (7, "12-09~11 isST占位False与elig虚增", [
   ("isST", "False(占位)/true/false(实源)", "未核实"),
   ("isST_source_date", "日期或占位", "未核实"),
   ("elig_note", "2822->2898虚增未核实", "未核实")]),
 (14, "竞价工作流触发时刻/最近run结论(B1)", [
   ("auction_workflow_trigger", "时刻或未核实", "未核实"),
   ("auction_last_run", "结论或未读", "未核实"),
   ("auction_http_status", "200/403/429(403/429停记不重试)", "记录")]),
 (15, "63的seed candidates.csv实际路径(A1)", [
   ("seed_candidates_path", "实际路径或未确认", "未核实"),
   ("seed_path_confirmed_at", "确认时刻或空", "未核实"),
   ("candidate_source", "62目录为准(未确认前标注)", "未核实")]),
 (16, "120缓存止日与T-1是否为12-11(A2)", [
   ("cache_end_date", "日期(须>=12-11)", "核对"),
   ("Tminus1_date", "2026-12-11或实际值", "核对"),
   ("funnel_anomaly", "无/异常描述+原因(不改规则)", "未核实")]),
 (19, "时序冲突:09:32记录 vs 9:20/9:25/9:26/15:30链路", [
   ("record_time", "实际记录时刻", "双记"),
   ("signal_known_at", "09:32provisional/收盘回填", "双记"),
   ("timeline_conflict_note", "冲突描述原文", "记录")]),
 (20, "rules_version仍为DRAFT未冻结", [
   ("rules_version", "913引擎口径_DRAFT未定版", "DRAFT"),
   ("rules_frozen", "no", "未核实"),
   ("version_change_note", "空(未定版期间不回改,另记新行)", "记录")]),
]

# 首记日(12-14)检查顺序: (时刻/阶段, 覆盖961编号, 动作)
ORDER = [
 ("12-13晚/12-14开盘前", [15, 16, 14], "确认seed路径、缓存止日/T-1、竞价工作流触发与最近run"),
 ("09:20前", [7, 4, 5, 6], "候选资格:isST占位标注、eps标未核实、空槽/槽位/seed标注"),
 ("09:25-09:32", [1, 19, 2], "门双记(provisional)、记录时刻双记、成交假设价双记"),
 ("首记落表时", [3, 20], "RECON-隔离核对、rules_version维持DRAFT"),
 ("15:30后/收盘回填", [1, 19, 2], "gate_A收盘回填、时序冲突注记、ret仍留空"),
]

ids = [i[0] for i in ITEMS]
fields_total = sum(len(i[2]) for i in ITEMS)
markers = sorted({f[2] for i in ITEMS for f in i[2]})
order_covered = sorted({x for _, xs, _ in ORDER for x in xs})
checks = {
 "count12": len(ITEMS) == 12,
 "ids_match_961pre": ids == pre_ids,
 "each_fields>=3": all(len(i[2]) >= 3 for i in ITEMS),
 "each_has_marker": all(all(f[2] for f in i[2]) for i in ITEMS),
 "order_covers12": order_covered == sorted(ids),
 "no_official_claim": all("定版" not in f[1] or "未定版" in f[1] for i in ITEMS for f in i[2]),
}
print(f"SRC966 helper961/report.md pre_1214_ids={','.join(map(str,pre_ids))} n={len(pre_ids)}")
print(f"ITEMS966 total={len(ITEMS)} fields_total={fields_total} markers={','.join(markers)} trials=0")
for i, name, fields in ITEMS:
    print(f"ITEM966 id={i} fields={len(fields)} names={','.join(f[0] for f in fields)} name={name}")
for t, xs, act in ORDER:
    print(f"ORDER966 stage={t} ids={','.join(map(str,xs))} action={act}")
print("CHECKS966 " + " ".join(f"{k}={'OK' if v else 'FAIL'}" for k, v in checks.items()))
sys.exit(0 if all(checks.values()) else 1)
