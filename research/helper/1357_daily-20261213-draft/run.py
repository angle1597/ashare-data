#!/usr/bin/env python3
"""1357 DAILY_2026-12-13 预写: 真实解析 HELPER_TODO 1319-1352 打勾结论, 计数, 生成 DAILY 草稿.
0 新回测/0 参数搜索; 数字全部来自 TODO 结论行原文 + 1338/1348/1350 report 已报值(标注出处).
用法: python3 run.py [HELPER_TODO.md 路径]  (默认 ../HELPER_TODO.md)
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
todo_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "HELPER_TODO.md"
lines = todo_path.read_text(encoding="utf-8").splitlines()

items = {}  # num -> (title, conclusion or None)
for ln in lines:
    m = re.match(r"^(\d{3,4})\.\s+(.*)$", ln.strip())
    if not m:
        continue
    num = int(m.group(1))
    if not (1319 <= num <= 1352):
        continue
    rest = m.group(2)
    if "✅" in rest:
        title, concl = rest.split("✅", 1)
        items[num] = (title.strip().rstrip("。"), concl.strip())
    else:
        items[num] = (rest.strip(), None)

nums = list(range(1319, 1353))
missing = [n for n in nums if n not in items]
checked = [n for n in nums if n in items and items[n][1]]
unchecked = [n for n in nums if n in items and not items[n][1]]

def has(n, *keys):
    c = items[n][1] or ""
    return any(k in c for k in keys)

no_pass = [n for n in checked if has(n, "无过线", "不过线", "无正式过线", "正式过线为零")]
# 审计/核算类: 结论未写无过线但明确不作候选/只核算/答不了/待核/关闭等, 无一升级为候选
audit_only = [n for n in checked if n not in no_pass]
formal_pass = [n for n in checked if has(n, "正式过线") and not has(n, "正式过线为零", "无正式过线")]
unverified = [n for n in checked if has(n, "未核实")]

groups = [
    ("冷门池压力与样本外（1319–1324）", range(1319, 1325)),
    ("R1/R2 证伪与恐慌+冷门组合（1325–1327）", range(1325, 1328)),
    ("K1/K2 复核与口径审计（1328–1337）", range(1328, 1338)),
    ("一页总览（1338）", range(1338, 1339)),
    ("eps 两腿/W4 台账与 ST/2015 判别（1339–1342）", range(1339, 1343)),
    ("2015 小闭环/ST 修正/纸面规格/分钟/北向（1343–1347）", range(1343, 1348)),
    ("判别线预注册/首日预演/关闭入账（1348–1352）", range(1348, 1353)),
]

print(f"todo_path={todo_path}")
print(f"range=1319-1352 expected={len(nums)} found={len(items)} missing={missing}")
print(f"checked={len(checked)} unchecked={unchecked}")
print(f"conclusion_says_no_pass={len(no_pass)} {no_pass}")
print(f"audit_or_closeout_no_candidate_upgrade={len(audit_only)} {audit_only}")
print(f"formal_pass_candidates={len(formal_pass)} {formal_pass}")
print(f"conclusion_mentions_unverified={len(unverified)} {unverified}")
for name, rng in groups:
    g = [n for n in rng if n in checked]
    print(f"group {name}: checked={len(g)}/{len(list(rng))}")
assert not missing and len(checked) == 34, "1319-1352 应全打勾, 否则先核对 TODO 快照"
assert len(formal_pass) == 0

out = []
out.append("# DAILY 2026-12-13（预写版，22:00 前终版更新）")
out.append("")
out.append("> 状态：**预写版**（2026-12-13 晨，汇总 HELPER_TODO 1319–1352 已打勾结论）；"
           "22:00 前须以当日后续项（1353 起）与纸面启动冻结结果更新为终版，未更新前不得当终版引用。")
out.append("> 纸面 only，不下单、不动真钱；数字均引 TODO 结论行或 1338/1348/1350 report，"
           "不确定处写「未核实」，不编。")
out.append("")
out.append("## 结论先行")
out.append("")
out.append(f"- **正式过线候选：0。** 1319–1352 共 {len(checked)}/34 项已打勾，其中 {len(no_pass)} 项结论明写"
           f"无过线/不过线/正式过线为零，其余 {len(audit_only)} 项为审计/核算/规格/关闭入账类，"
           "无一升级为候选（run.py 解析计数，见 1357 output.txt）。")
out.append("- 今日无过线候选上报用户；本文件只作汇总留档。")
out.append("- 仍在纸面跟踪的只有两条观察线：eps 两腿（1216 唯一纸面线）与 W4 观察线，"
           "均未过线、维持≠过线（1338/1348）。")
out.append("")
out.append("## 1319–1352 分组结论（结论原文摘录，编号为出处）")
for name, rng in groups:
    out.append("")
    out.append(f"### {name}")
    out.append("")
    for n in rng:
        title, concl = items[n]
        short_title = title.split("；")[0].split("：")[0]
        out.append(f"- **{n} {short_title}**：{concl}")
out.append("")
out.append("## 12-14 纸面启动条件（引 1345 规格/1348 预注册/1350 预演）")
out.append("")
out.append("- **启动对象**：eps 两腿（eps 冷门 + 恐慌袖套各半）真纸面 + W4 观察线，2026-12-14 起逐交易日记账；"
           "真纸面样本当前 0 日/0 笔，2026 台账（1339/1340）是伪 OOS 回放、不计入（1348/1350）。")
out.append("- **首日预演已跑通（1350，信号日 2026-12-11）**：eps 门开、候选 1 只 sz001234，12-14 收盘买须过当日"
           " traded 且非封死涨停（开盘前未核实）；恐慌 nDN=12<50 不触发；W4 候选 20 只待 09:25 竞价开盘比落"
           " [0.960,0.970] 才成事件。daily 台账 45 字段预填 23，余为入场日待填/合法留空。")
out.append("- **eps 判别线已冻结（1348，12-14 首个信号前）**：240 个有效交易日主判定；退役=NAV050<0.90 或 "
           "vsEW<0.95 或回撤<-0.30 或 NAV100<0.85（任一）；维持须 NAV050≥1.00、vsEW≥1.00、回撤≥-0.25、"
           "NAV100≥0.95 且活动量达标（全部）；灰区只延长一次至 360 日同线终判，仍灰退役；120 日仅风险退役。"
           "维持仅指继续纸面观察，不构成过线。")
out.append("- **W4 判别**：自 12-14 起满 50 笔判别（92 项口径），当前正式计数 0/50；2026 事件净均值已衰减至零附近"
           "（1340），只维持观察。")
out.append("- **有效日计数前提（1348）**：data_status=ok 且 isST 为 PIT 口径之日才计入 120/240/360；"
           "占位/缺失日记账不计数。规则变更即预注册失效、重新计数，不得拼接。")
out.append("")
out.append("## 待冻结/待补（12-14 开盘前，1350 清单 8 项，1353 落地中）")
out.append("")
for i, s in enumerate([
    "rng_seed 单值（W4 同日≥2 只落带选笔用，竞价前必须定）",
    "净值基日（建议 2026-12-11 收盘=1.0，待确认）与主板等权成分口径",
    "eps 袖套名义本金/整手/槽位权重",
    "2026-12-09..11 真实 isST 补数（现为占位，21 只候选非 ST 状态未核实）",
    "name 数据源（现无来源，或正式决定留空）",
    "12-14 数据抓取安排（09:25 竞价开盘价 + 收盘价来源/快照/失败处置）",
    "交易日历（is_trading_day、持 10 日到期日、W4 次日离场日）",
    "W4 判别计数层（事件/组合）口径确认（eps 判别线已由 1348 冻结）",
], 1):
    out.append(f"{i}. {s}——未冻结前相关日子不计入观察期（1348：先冻结、后计数）。")
out.append("")
out.append("## 未核实与关闭方向")
out.append("")
out.append(f"- 1319–1352 中 {len(unverified)} 项结论含「未核实」{unverified}，主要为：2015 压力段、"
           "ST 幅度断点外部公告、竞价真实填充/滑点、分钟线 2026-08-08 后缺口、北向本地覆盖、"
           "isST 占位与 name 源。终版须逐项保留标注，不得抹掉。")
out.append("- 已关闭/证伪不重开（除非重开条件满足）：R1、R2（1325/1326）、北向（1352：仅日频恢复/"
           "独立季≥20 约 2029Q3/升月频之一才重开）、含 ST 作候选（1344 只核算）。")
out.append("- 2015 回填卡在沙箱 baostock 登录被 reset，须 Actions pilot 过五门后才议全量（1343/1351），"
           "过门前不可 dispatch 全量 fetch-daily。")
out.append("")
out.append("## 22:00 终版更新清单")
out.append("")
out.append("- [ ] 并入 1353–1356 及当日后续项结论，更新正式过线计数（若仍为零明说）。")
out.append("- [ ] 待冻结 8 项逐项标注冻结值或未核实登记，确认 12-14 是否满足启动条件。")
out.append("- [ ] 本预写版标题改终版并注更新时间；预写版结论与终版差异逐条列明。")
out.append("")

daily = HERE / "DAILY_2026-12-13.md"
daily.write_text("\n".join(out), encoding="utf-8")
print(f"wrote {daily} bytes={daily.stat().st_size} lines={len(out)}")
print("ALL CHECKS PASS")
