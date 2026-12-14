#!/usr/bin/env python3
"""2739 证伪清单: 解析本地 HELPER_TODO 副本, 计数 + 提取原文结论作证据 (paper only).
数据源: ../HELPER_TODO3.md (本地副本, 同目录上一级; 找不到时回退到
~/workspace/goals/goal-4/hidden_files/helper-1927-1214/HELPER_TODO3.md).
数字全部取 TODO 原文结论 (✅ 后文本逐字摘录), 不编造; 本项无新回测.
2734 W4 中盘档单列未证伪待纸面, 不入证伪表.
只新增 research/helper/2739_证伪清单/, 不改 HELPER_TODO.
"""
import collections, hashlib, json, os, re

OUT = os.path.dirname(os.path.abspath(__file__))
CANDS = [os.path.join(OUT, "..", "HELPER_TODO3.md"),
         os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1927-1214/HELPER_TODO3.md")]
SRC = next((os.path.normpath(p) for p in CANDS if os.path.exists(p)), None)
assert SRC, "HELPER_TODO3.md not found"
raw = open(SRC, "rb").read()
sha = hashlib.sha256(raw).hexdigest()
lines = raw.decode("utf-8").splitlines()

items = []  # (id, line)
for l in lines:
    m = re.match(r"^(\d+)\.\s+(.*)", l)
    if m:
        items.append((int(m.group(1)), l))
by_id = {}
for i, l in items:
    by_id.setdefault(i, []).append(l)
done = [(i, l) for i, l in items if "✅" in l]
undone = [(i, l) for i, l in items if "✅" not in l]
dup = {k: v for k, v in collections.Counter(i for i, _ in items).items() if v > 1}
missing = [i for i in range(1, max(i for i, _ in items) + 1) if i not in by_id]

KEYWORDS = ["证伪", "正式过线0", "无过线", "降级观察", "0/5", "五线", "分半",
            "过线候选", "失败", "负期望", "衰减", "未核实", "只描述", "只观察"]
kw_counts = {k: sum(k in l for _, l in items) for k in KEYWORDS}
kw_done = {k: sum(k in l for _, l in done) for k in KEYWORDS}

def conclusion(i):
    """取该编号首条已完成行的 ✅ 后原文 (逐字, 去首尾空格)."""
    for l in by_id.get(i, []):
        if "✅" in l:
            return l.split("✅", 1)[1].strip()
    return "未核实(无✅结论)"

# (层级, 方向, 证据编号, 防重复判据) —— 证据数字见 conclusion 原文摘录
ROWS = [
    ("已证伪/关闭", "R1 池内分流(追涨停分流)", [439, 473, 542, 2721],
     "邻域42格全<1且全样本0/5分半均0/5; 无新预注册定义+真OOS不得重开, 换阈值/持有期属重复"),
    ("已证伪/关闭", "R2 公告窄口", [439, 476, 543, 2723],
     "零滑点已负期望, 滑点只放大; 公告词族微调不得重开"),
    ("已证伪/关闭", "板块轮动(申万一级20日动量前3/后3)", [45],
     "代理口径已证伪; 申万PIT分类未核实, 仅PIT分类落地后可预注册重测一次"),
    ("已证伪/关闭", "板块内龙头/跟风次日开盘买持5", [46],
     "龙头不优于跟风且三组净均值全负; 顺序分组微调属重复"),
    ("已证伪/关闭", "情绪指标择时(涨停家数/炸板率/连板高度等)", [48],
     "10条主规则0/10胜持有; 指标组合扫描属重复"),
    ("已证伪/关闭", "日历效应择时(周内/月内/节前节后)", [49],
     "46桶校正后0显著; 桶划分微调属重复"),
    ("已证伪/关闭", "人气榜跃升追买", [84],
     "信号日已涨+8.49%后T+1跑输随机; 排名变化阈值扫描属重复"),
    ("已证伪/关闭", "爆发周离场后换股三来源(同板块补涨/新板块首板/稳涨池)", [107],
     "三来源全跑输随机; 来源定义微调属重复"),
    ("已证伪/关闭", "B首板无rp60(2674预注册格)", [2676],
     "五线0/5分半均0/5; 同格改参数须新预注册且计试验数"),
    ("已证伪/关闭", "冷门62单票全仓版", [2399],
     "单票奇4/5偶1/5; 过线结论只在八槽口径, 不得移作单票"),
    ("降级观察(分半不过)", "W4/R3 合并口径(非市值分层)", [2120, 2394, 2722, 2725],
     "全样本强但奇偶分半不过(2120奇卡L5偶卡L2/L5; 2722基格奇4/5偶3/5); 不换分半不扫阈值, 只纸面"),
    ("降级观察(救不回)", "牛熊三态/流动性分层/行业中性救R1", [2726, 2727, 2733],
     "三路分层后R1仍0/5; 分层维度再扫属重复"),
    ("降级观察(救不回)", "持有拉长(3/5/10/20日)救R1/W4", [2730],
     "24格无一五线全过; 持有期网格再扫属重复"),
    ("降级观察(救不回)", "容量/成本平衡救R1/W4", [2724, 2731],
     "R1平衡换手无正解; W4分半不过, 容量论证不得替代分半"),
    ("陷阱(口径证伪)", "一字板/封死虚假成交口径", [2735],
     "虚假成交虚增W4终值103.3倍; 任何回测须先剔封死再判"),
    ("陷阱(口径证伪)", "W4延迟成交追价(错过竞价后VWAP买)", [36],
     "延迟15/30分钟终值<1; 开盘带外追价属重复"),
    ("陷阱(口径证伪)", "事后挑袖组合(62+W4+草案等权/风险平价)", [57, 510],
     "事后挑袖+随机权重无增量; 组合权重扫描属重复, R1/R2并入摧毁组合"),
]
for _, _, ids, _ in ROWS:
    for i in ids:
        assert i in by_id and any("✅" in l for l in by_id[i]), f"evidence {i} not done"

pending_2734 = {"id": 2734, "conclusion": conclusion(2734),
                "status": "未证伪待纸面(过线候选, 事后三档胜出未多重校正, 纸面验证不动真钱; W4合并分半仍不过)"}
cold62_8slot = {"id": 2394, "note": "冷门62八槽版称过线候选但降格标注仍纸面(见2394原文); 单票版已证伪见2399, 不得混口径"}

res = {
    "item": 2739, "source": "HELPER_TODO3.md(本地副本)", "source_sha256": sha,
    "total_lines": len(lines), "item_rows": len(items),
    "id_range": [min(i for i, _ in items), max(i for i, _ in items)],
    "done_rows": len(done), "undone_rows": len(undone),
    "undone_ids": [i for i, _ in undone],
    "duplicate_ids": {str(k): v for k, v in sorted(dup.items())},
    "missing_ids_in_range": missing,
    "keyword_counts_all_rows": kw_counts, "keyword_counts_done_rows": kw_done,
    "falsified_rows": [{"tier": t, "direction": d, "evidence_ids": ids,
                        "evidence_conclusions": {str(i): conclusion(i) for i in ids},
                        "anti_repeat": a} for t, d, ids, a in ROWS],
    "tier_counts": dict(collections.Counter(t for t, _, _, _ in ROWS)),
    "pending_not_falsified_2734_midcap": pending_2734,
    "cold62_8slot_note": cold62_8slot,
    "formal_pass_new": 0,
    "note": "本项为清单审计无新回测; 数字取TODO原文, 不确定写未核实; 只新增不改TODO; 纸面only",
}

out_lines = []
def emit(s=""):
    out_lines.append(s); print(s)

emit(f"2739 证伪清单 source={os.path.basename(SRC)} sha256={sha}")
emit(f"lines={len(lines)} item_rows={len(items)} id_range={res['id_range']} done={len(done)} undone={len(undone)} undone_ids={res['undone_ids']}")
emit(f"duplicate_ids={res['duplicate_ids']} missing_ids={missing}")
for k in KEYWORDS:
    emit(f"kw {k}: all={kw_counts[k]} done={kw_done[k]}")
emit(f"tier_counts={res['tier_counts']} rows={len(ROWS)}")
for t, d, ids, a in ROWS:
    emit(f"[{t}] {d} evidence={ids}")
    for i in ids:
        emit(f"  {i}: {conclusion(i)}")
    emit(f"  anti_repeat: {a}")
emit(f"[未证伪待纸面] 2734 W4中盘档: {pending_2734['conclusion']}")
emit(f"cold62_8slot: {cold62_8slot['note']}")
emit("formal_pass_new=0 (本项无新回测, 不报过线)")

with open(os.path.join(OUT, "output.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out_lines) + "\n")
with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

# ---- report.md (P2表 + 证伪表, 数字源于 output.txt / TODO原文) ----
def esc(s):
    return s.replace("|", "／")
r = []
r.append("# 2739 证伪清单：至今证伪方向及证据数字防重复（2026-12-14）\n")
r.append("## 结论先行\n")
r.append(f"本地 TODO 副本共 {len(items)} 行编号项（编号 {res['id_range'][0]}–{res['id_range'][1]}，"
         f"✅ {len(done)} 行、未✅ {len(undone)} 行），含「证伪」{kw_counts['证伪']} 行、"
         f"「正式过线0」{kw_counts['正式过线0']} 行、「降级观察」{kw_counts['降级观察']} 行。"
         f"本清单归并 {len(ROWS)} 个方向（{res['tier_counts']}），证据数字全部逐字取 TODO 原文结论。"
         "**2734 W4 中盘档单列未证伪待纸面，不入证伪表**（见下）。本项无新回测，formal_pass_new=0。\n")
r.append("## P2 固定表（本项为清单审计，无新回测；数字源于 output.txt）\n")
r.append("| 项目 | 2739 证伪清单 |")
r.append("|---|---|")
r.append(f"| 样本数 | TODO 编号行 {len(items)}（✅{len(done)}/未✅{len(undone)}，未✅编号 {res['undone_ids']}）；重号 {res['duplicate_ids']}、缺号 {missing}；试验数=0 新回测（只解析计数+原文摘录），累计试验精确数未核实 |")
r.append(f"| 区间 | TODO 副本 sha256={sha[:16]}…（全值见 results.json）；结论时间以各行✅后原文为准 |")
r.append("| 宇宙与 ST/退市口径 | 不适用（无新回测）；各方向原口径见其证据行原文，未核实处不补 |")
r.append("| 入场与离场时点 | 不适用（无新信号/无下单） |")
r.append("| 成本 0.25%/0.5%/1% 三列 | 不适用；引用终值多为 0.5% 口径，以原文标注为准 |")
r.append("| 终值中位 p10 p90 | 不适用；各方向终值见证伪表原文摘录 |")
r.append("| 最大回撤 | 不适用；见原文摘录（如 R1 回撤-0.9969，542行） |")
r.append("| 两段 2021-23/2024-26 | 不适用；见原文摘录 |")
r.append("| 逐年 | 不适用；见原文摘录 |")
r.append("| 按周等权 t | 不适用；见原文摘录（如 R1 周t=-3.048，542行；R2 周t=-5.42，543行） |")
r.append("| 对照组及差值 t | 对照=TODO 原文结论本身；脚本断言每个证据编号均已✅，缺一即报错 |")
r.append("| 滚动样本外 | 不适用；2725 行原文：胜窗率 R1 1/8、R2 3/8、R3 6/8 但全伪 OOS |")
r.append(f"| 关键词计数 | 证伪 {kw_counts['证伪']}、正式过线0 {kw_counts['正式过线0']}、无过线 {kw_counts['无过线']}、降级观察 {kw_counts['降级观察']}、0/5 {kw_counts['0/5']}、分半 {kw_counts['分半']}、过线候选 {kw_counts['过线候选']}（含「无过线候选」否定式，不等于候选数）、未核实 {kw_counts['未核实']} |")
r.append("| 结论一句 | 已证伪/关闭方向不得换参数重开；降级观察只纸面不换分半不扫阈值；2734 中盘候选未证伪待纸面。 |")
r.append("\n可复跑命令：`cd research/helper/2739_证伪清单 && python3 run.py`（读上一级 HELPER_TODO3.md 本地副本，写 output.txt/results.json/report.md；零网络）\n")
r.append("## 证伪表（证据为 TODO 原文结论逐字摘录）\n")
r.append("| 层级 | 方向 | 证据编号 | 证据数字（原文摘录） | 防重复判据 |")
r.append("|---|---|---|---|---|")
for t, d, ids, a in ROWS:
    ev = "<br>".join(f"{i}：{esc(conclusion(i))}" for i in ids)
    r.append(f"| {t} | {d} | {','.join(map(str, ids))} | {ev} | {a} |")
r.append("\n## 未证伪待纸面（单列，不入证伪表）\n")
r.append(f"- **2734 W4 中盘档**：{esc(pending_2734['conclusion'])}")
r.append("  定级：过线候选、纸面验证不动真钱；事后三档胜出、未多重校正、分半候选 33/50 薄（均为 2734 原文），"
         "W4 合并口径分半仍不过——中盘档不得反推合并口径过线，也不得据此改冻结参数。")
r.append(f"- 冷门62八槽版：{cold62_8slot['note']}（2394 原文奇中位1.8033/偶2.2007@0.5%）。")
r.append("\n## 重开门槛（防重复投入）\n")
r.append("- 已证伪/关闭：仅当有新数据（真样本外时段）或原证伪口径被证明错误（如 45 行申万 PIT 分类落地）时，"
         "以预注册新定义重开一次并计入试验数；换阈值/持有期/分组/词族微调一律算重复，不立项。")
r.append("- 降级观察：只纸面跟踪；不换分半方式、不扫阈值救活（292 教训门槛）；五线全过也须先奇偶分半每半五线，两半都过才报过线候选。")
r.append("- 口径陷阱：新回测先过封死剔除、T+1 可执行、point-in-time isST 三关，虚假成交/同日收盘数字只作诊断永不判过线。")
r.append("\n## 未核实清单\n")
r.append("- TODO 副本与仓库最新版是否一致未核实（本项按任务用本地副本 HELPER_TODO3.md）；累计试验精确数未核实；"
         "各方向原回测数据口径沿其原文，未在本项重跑核验。")
r.append("\n## 边界\n")
r.append("纸面 only，不动真钱、不下单；无令牌/密码/邮件/持仓。只新增 research/helper/2739_证伪清单/，未改 HELPER_TODO 与已有文件。数字不确定处写未核实，不编。")
with open(os.path.join(OUT, "report.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(r) + "\n")
print("wrote output.txt results.json report.md")
