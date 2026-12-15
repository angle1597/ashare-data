#!/usr/bin/env python3
"""4191 isST候选表收尾对账: 4186后候选集合与12-08基线140只逐只对账 + 启用前门槛清单。

只读本地面板 + 硬编码已核事件(出处4176/4181/4186 report, 本项不联网、不重读PDF):
 603778 2026-12-09起实施其他风险警示 0->1 (4176 PDF已核; 4181修正窗候选)
 002717 2026-12-14摘牌退出上市宇宙 (4176 PDF已核; 4181修正窗候选)
 002305 2026-12-15撤销退市风险警示续其他风险警示 isST保持1 (4176)
 600735 无新变更 isST保持1 (4176进展公告)
 600818 叠加实施其他风险警示生效2026-12-08 基线已1计数不变 (4186 PDF起始日)
 缓冲区4条生效日全<=基线日过滤4/4: 000698撤销生效12-03基线0 / 600476叠加生效12-02基线1 /
 000877实施生效12-04x2基线1 (4186)
逐只对账: 基线140只逐只标 无事件保持/特殊保持/摘牌退出, 外加新增603778与缓冲区核对000698。
不回填面板、不启用信号、fail-closed; 不测收益 formal_pass=0。
面板: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
"""
import csv, gzip, os, sys
from collections import Counter

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE = "2026-12-08"

# code -> (事件, 出处, 候选12-09~12-11, 候选12-14起含12-15)
SPECIAL = {
    "603778": ("2026-12-09起实施其他风险警示0->1", "4176/4181", 1, 1),
    "002717": ("2026-12-14摘牌退出宇宙", "4176/4181", 1, 0),
    "002305": ("2026-12-15*ST->ST续其他风险警示保持1", "4176/4181", 1, 1),
    "600735": ("无新变更保持1(进展公告)", "4176", 1, 1),
    "600818": ("叠加实施生效2026-12-08=基线日保持1", "4186", 1, 1),
    "600476": ("缓冲区叠加生效2026-12-02<=基线过滤保持1", "4186", 1, 1),
    "000877": ("缓冲区实施生效2026-12-04<=基线过滤保持1(x2公告)", "4186", 1, 1),
    "000698": ("缓冲区撤销生效2026-12-03<=基线过滤基线0不在集合", "4186", 0, 0),
}

def funnel(s, m): print(f"[漏斗] {s}: {m}", flush=True)

if not os.path.exists(PANEL):
    funnel("0-面板", f"不存在 {PANEL} 未核实"); print("formal_pass=0"); sys.exit(0)

baseline = {}          # code -> (symbol, isST) on BASE
rows_by_date = Counter(); isst_nonnull = Counter(); max_date = ""
special_rows = {c: [] for c in SPECIAL}
with gzip.open(PANEL, "rt", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        d, c = row["date"], row["code"]
        if d > max_date: max_date = d
        if d >= "2026-12-01":
            rows_by_date[d] += 1
            if row["isST"] != "": isst_nonnull[d] += 1
        if d == BASE:
            baseline[c] = (row["symbol"], row["isST"])
        if c in special_rows and "2026-12-01" <= d <= "2026-12-14":
            special_rows[c].append((d, row["symbol"], row["isST"]))

base_st = sorted(c for c, (s, v) in baseline.items() if v == "1")
funnel("1-基线", f"{BASE} 面板行数={len(baseline)} isST=1={len(base_st)} isST=0={sum(1 for s,v in baseline.values() if v=='0')}")
funnel("1-面板新鲜度", f"max_date={max_date} 12-01后每日行数={dict(sorted(rows_by_date.items()))}")
funnel("1-isST完整性", f"12-01后isST非空/日={dict(sorted(isst_nonnull.items()))} 基线后isST全空日="
       f"{[d for d in sorted(rows_by_date) if d>BASE and isst_nonnull[d]==0]}")
for c in sorted(SPECIAL):
    seq = ",".join(f"{d[5:]}:{v or '空'}" for d, s, v in special_rows[c])
    funnel("1-特殊股面板序列", f"{c} 基线={baseline.get(c, ('无行','无行'))} 12-01~12-14={seq}")

# ---- 逐只对账 ----
print("\n逐只对账表(候选只落表不启用):")
print("代码|symbol(基线日)|基线12-08isST|事件(出处)|候选12-09~12-11|候选12-14起|判定")
cat = Counter(); cand_mid = set(); cand_late = set()
for c in base_st:
    sym, v = baseline[c]
    if c in SPECIAL:
        ev, src, mid, late = SPECIAL[c]
        kind = "摘牌退出" if c == "002717" else "特殊保持1"
    else:
        ev, src, mid, late, kind = "无已核事件", "-", 1, 1, "无事件保持1(观察类40条未核实覆盖,见门槛清单)"
    cat[kind.split('(')[0]] += 1
    if mid: cand_mid.add(c)
    if late: cand_late.add(c)
    print(f"{c}|{sym}|{v}|{ev}({src})|{mid}|{late}|{kind}")
# 基线外两只: 新增603778 + 缓冲区核对000698
for c in ("603778", "000698"):
    ev, src, mid, late = SPECIAL[c]
    sym = baseline.get(c, ("(基线日无行/见序列)", ""))[0]
    base_v = baseline.get(c, ("", "无行"))[1]
    kind = "新增入集合" if c == "603778" else "缓冲区过滤不在集合"
    cat[kind] += 1
    if mid: cand_mid.add(c)
    if late: cand_late.add(c)
    print(f"{c}|{sym}|{base_v}|{ev}({src})|{mid}|{late}|{kind}")

funnel("2-对账分类", f"基线140只分类={dict(cat)} 对账总行数={len(base_st)+2}")
funnel("3-候选集合", f"12-08基线={len(base_st)} 12-09~12-11候选={len(cand_mid)} 12-14起候选={len(cand_late)}")
funnel("3-集合差", f"候选(12-14起)减基线={sorted(cand_late-set(base_st))} 基线减候选(12-14起)={sorted(set(base_st)-cand_late)} "
       f"交集={len(cand_late & set(base_st))}")
funnel("3-算术复核", f"140+1(603778)-1(002717)={140+1-1} 与候选12-14起={len(cand_late)} 一致={140+1-1==len(cand_late)}; "
       f"140+1={141} 与候选12-09~12-11={len(cand_mid)} 一致={141==len(cand_mid)}")
# 自检: 特殊股基线值与4176/4181/4186一致
expect_base = {"002717":"1","002305":"1","600735":"1","600818":"1","600476":"1","000877":"1","000698":"0"}
checks = {c: baseline.get(c, ("", "无行"))[1] == v for c, v in expect_base.items()}
checks["603778基线日无行"] = "603778" not in baseline
checks["基线140"] = len(base_st) == 140
checks["分类和=142"] = sum(cat.values()) == 142
funnel("4-自检", f"{checks} all_pass={all(checks.values())}")

print("""
启用前门槛清单(全部满足才可谈启用; 任一未满足=fail-closed不启用信号):
G1 观察类清零: 4181修正窗观察类40条逐条读PDF定生效日/判定, 未核实=0 [未满足: 40条未读, 4186明示不在其范围]
G2 关键词漏检率: 三关键词(风险警示/终止上市/摘牌)外标题变体(仅停复牌/退市整理等)漏检率实测 [未满足: 未核实, 4181]
G3 口径对齐: *ST/ST/摘牌与baostock isST口径对齐验证 [未满足: 未核实, 承4166/4171/4176/4181/4186]
G4 PIT交叉验证: 候选141/140与独立PIT源逐只比对差异=0 [未满足: 面板12-09起isST全空(见漏斗1), 无PIT源]
G5 历史回放: 在baostock真值存在的历史窗回放整套扫描+分类+生效日过滤, 报precision/recall与逐只差异 [未满足: 未做]
G6 扫描规则冻结: 起点=基线日/三关键词去重/摘牌单列/缓冲区是否采7天重叠窗+逐条PDF生效日过滤, 书面冻结 [未满足: 重叠窗未定未测4181; 4186仅证4条样本过滤4/4不可外推]
G7 增量日更: 每日扫描窗衔接(公告日/生效日跨周末假期滞后)、announcementId去重幂等、摘牌/停牌无行处理, 连续影子运行与G4源逐日对账 [未满足: 未建; 候选冻结于4181扫描至2026-12-15, 其后公告未核实]
G8 影子期门槛: 影子运行天数与差异容忍度(如连续N个交易日差异=0)须事前定死 [未满足: N未定, 本项不擅定]
G9 启用决策: G1-G8全过后另行决策启用, 已fail-closed日不回填 [未满足: 前置未过]
结论: G1-G9无一满足(0/9), 不启用信号、fail-closed不变; 本表仅为候选对账, 不是isST真值。
停止记录: 无联网(本地只读), 无403/429。
只落候选表、不回填面板、不启用信号、不测收益、trials=0、paper only、不动真钱、不下单
formal_pass=0""")
