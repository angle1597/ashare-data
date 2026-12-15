#!/usr/bin/env python3
"""4162 月度诚实复核模板: 可复跑命令与数字来源. 只本地盘点, 不推, formal_pass=0.

做什么: 盘点同批 *_topic 的 report.md/run.py/output.txt 是否齐全、是否含 P2 固定表头、
是否写可复跑命令、formal_pass 取值; 并打印月度复核模板骨架(字段->数字来源->缺失写法).
不做什么: 不重跑各题回测、不汇总收益、不把题数冒充试次(trials)、缺失一律未核实.
P2 固定表模板来源: ~/workspace/4140_task/report.md
"""
import pathlib, re

HOME = pathlib.Path.home()
BASE = pathlib.Path(__file__).resolve().parent.parent   # helper-20261215-1117/
SELF = pathlib.Path(__file__).resolve().parent.name     # 4162_topic
TEMPLATE = HOME / "workspace/4140_task/report.md"
P2_HEADER = "| 样本数（笔数／独立周数） | 区间 | 宇宙与 ST/退市口径 | 入场与离场时点 | 成本 0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段（2021–23／2024–26） | 逐年 | 按周等权 t 值 | 对照组及差值 t 值 | 滚动样本外 | 结论一句 |"

print(f"BASE={BASE} SELF={SELF} TEMPLATE={TEMPLATE} exists={TEMPLATE.exists()}")
if TEMPLATE.exists():
    t = TEMPLATE.read_text(errors="replace")
    print(f"TEMPLATE has_P2_header={P2_HEADER in t} has_formal_pass0={'formal_pass=0' in t} lines={len(t.splitlines())}")
else:
    print("TEMPLATE 未核实: 文件缺失")

topics = sorted(p for p in BASE.glob("*_topic") if p.is_dir() and p.name != SELF)
n = len(topics)
complete = p2 = p2var = rerun = fp0 = fp1 = fp_missing = 0
for p in topics:
    files = {f: (p / f).exists() for f in ("report.md", "run.py", "output.txt")}
    rep = (p / "report.md").read_text(errors="replace") if files["report.md"] else ""
    out = (p / "output.txt").read_text(errors="replace") if files["output.txt"] else ""
    title = rep.splitlines()[0] if rep.splitlines() else "未核实(无report首行)"
    has_p2 = P2_HEADER in rep
    has_p2var = (not has_p2) and ("| 样本数（笔数／独立周数） |" in rep and "结论一句 |" in rep)
    m = re.search(r"可复跑命令：`([^`]+)`", rep)
    fps = re.findall(r"formal_pass=([01])", rep + "\n" + out)
    fp = fps[-1] if fps else "未核实"
    complete += all(files.values()); p2 += has_p2; p2var += has_p2var; rerun += bool(m)
    fp0 += fp == "0"; fp1 += fp == "1"; fp_missing += fp == "未核实"
    print(f"TOPIC {p.name} files={''.join('1' if v else '0' for v in files.values())}(report,run,output) "
          f"P2exact={int(has_p2)} P2variant={int(has_p2var)} rerun_cmd={m.group(1) if m else '未核实'} formal_pass={fp} title={title}")
print(f"SUMMARY topics_scanned={n} complete_3files={complete}/{n} P2_exact={p2}/{n} P2_variant={p2var}/{n} "
      f"rerun_cmd_present={rerun}/{n} formal_pass0={fp0} formal_pass1={fp1} formal_pass_missing={fp_missing}")
print("NOTE topics_scanned 是本批题数盘点, 不是参数/规则试次(trials); trials 无台账时写未核实, 不许拿题数冒充")

# ---- 月度诚实复核模板骨架: 字段 | 填法 | 数字来源 | 缺失写法 ----
ROWS = [
    ("月份/复核日", "YYYY-MM 与复核日期", "复核当天日期; 数据截止日取各题 output.txt 的 DATA/WINDOW 行", "未核实"),
    ("本月试次 trials", "参数集/规则/阈值组合总数, 含失败与放弃", "逐题 run.py 内循环/网格计数打印; 无计数打印=未核实", "未核实(不拿题数冒充)"),
    ("题数盘点", "本月 *_topic 数、三件套齐全数", "本脚本 SUMMARY 行(可复跑)", "未核实"),
    ("过线候选", "五线全过且代码末位奇偶分半两半各五线全过才报", "候选 report.md P2 表 + 分半 output.txt; 任一半不过=观察", "无/未核实, 不先报过线"),
    ("终值/成本敏感性", "中位/p10/p90 与 0.25%/0.5%/1% 三档", "各题 output.txt 原始打印, 注明扣费口径", "未重跑档位写 N/A"),
    ("两段/逐年/滚动OOS", "2021-23 与 2024-26、逐年、滚动样本外", "各题 output.txt 对应行; 无=未核实", "未核实"),
    ("对照组与 t 值", "对照定义、差值、按周等权 t", "各题 output.txt; 无对照不写显著", "未核实"),
    ("宇宙/PIT/退市", "主板口径、point-in-time isST、含退市未删历史", "数据文件路径+output.txt 宇宙行; 官方退市日缺失须声明", "未核实"),
    ("入场离场/T+1", "信号日、入场价、持有期、顺延/封板处理", "run.py 引擎代码+report.md P2 表该列", "未核实"),
    ("纸面腿数/滑点", "纸面 x/30、买卖腿数、单边滑点中位与 kill 线", "纸面台账文件; 无真实腿=0/30 fail-closed", "未核实/0/30"),
    ("证伪/降级清单", "本月被证伪或降级观察的规则及证据题号", "formal_pass=0 的 report.md 标题+结论一句", "无则写无"),
    ("未核实清单", "所有标未核实的字段逐条列, 不藏", "grep 未核实 各题 report.md/output.txt", "无则写无"),
    ("下月只做/停做", "续做线与 kill 条件, 每条写触发数字", "本月结论推导, 标注为计划非结果", "未定写未定"),
    ("结论一句", "过线候选数/正式主线/纸面进度/formal_pass", "上面各行汇总, 数字逐个可回溯到来源行", "formal_pass=0"),
]
print("TEMPLATE_BEGIN")
print("| 字段 | 填法 | 数字来源(文件+行/命令) | 缺失写法 |")
print("|---|---|---|---|")
for r in ROWS:
    print("| " + " | ".join(r) + " |")
print("TEMPLATE_END")
print("RERUN_THIS python3 4162_topic/run.py  # 在 helper-20261215-1117/ 下; 只读盘点, 不改各题文件")
print("RERUN_EACH_TOPIC 取各题 report.md「可复跑命令」原样执行, 输出与该题 output.txt 逐行 diff; diff 非空先查数据版本, 不改数字凑齐")
print("VERDICT 模板就绪: 每数字须有来源行、无来源写未核实、trials 不拿题数冒充、五线后必分半, formal_pass=0")
