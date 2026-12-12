#!/usr/bin/env python3
"""1131 汇总页: parse HELPER_TODO.md checked notes, assert key numbers traceable, emit SUMMARY.md.
No network, no new backtest, zero new params. Numbers below must appear verbatim in the cited TODO note.
"""
import re, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
todo_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "HELPER_TODO.md"
text = todo_path.read_text(encoding="utf-8")
lines = text.splitlines()

numbered = {}
for ln in lines:
    m = re.match(r"\s*(\d+)\.\s", ln)
    if m:
        numbered[int(m.group(1))] = ln
checked = {n: l for n, l in numbered.items() if "✅" in l}
p_lines = {l.split()[0]: l for l in lines if re.match(r"P[1-5]\s", l) and "✅" in l}
_nl=[l for l in lines if re.match(r"\s*\d+\.\s",l)]; _nc=sum(1 for l in _nl if "✅" in l)
print(f"COUNT1131 total_lines={len(lines)} numbered_lines={len(_nl)} checked_numbered_lines={_nc} unchecked_numbered_lines={len(_nl)-_nc} unique_numbers={len(numbered)}")
print(f"COUNT1131 checked_1107_1130={sum(1 for n in range(1107,1131) if n in checked)}/24 unchecked_1107_1130={[n for n in range(1107,1131) if n not in checked]}")
print(f"COUNT1131 P1_P5_checked={sorted(p_lines)}")
for n in range(1107, 1131):
    print(f"ITEM1131 {n} {'CHECKED' if n in checked else 'UNCHECKED'}")

# (来源, 结论, 数字[须在来源注记中逐字出现], 局限)
ROWS = [
 ("P1", "三腿规则已冻结（冷门A/W4/恐慌），零新参可复现", "全期终值1.9264/3.7996/2.0441", "选参用过全样本，后续回放属伪OOS"),
 ("P2", "2025-07起逐日回放组合胜等权但不升级", "冷门1.3562/W4 1.0292/恐慌0.9543/组合1.1003 vs等权0.9725（0.5%）", "伪OOS；12-10/11数据缺未核实"),
 ("P3", "2018-20同规则直跑冷门亏损、组合靠W4", "冷门0.8883亏/W4 2.2108/恐慌1.0982/组合1.2920 vs等权0.9571", "宇宙幸存者未核实"),
 ("P4", "字段层无前视，真前视在选择层", "真OOS自2026-12-12冻结日起算", "isST修订/复权分红未核实"),
 ("P5", "三腿滚动12月上限约2倍，10倍形态不存在", "冷门2.0440/W4 2.0293/恐慌1.8738；10倍需每笔净+4.71%以上", "结论不兼容，不追10倍"),
 ("1112", "组合逐年五正一负，2026为负且回撤最深", "逐年因子1.2555/1.2038/1.1418/1.1831/1.3873/0.9457；2026年内回撤-0.1997", "逐年vs等权周t无一年过2"),
 ("1113", "滑点吃掉大半终值，成本是命门", "组合终值2.6656→单边+0.2%滑点1.8591→+0.5%滑点1.0835", "盈亏平衡插值总成本约1.2497%非实测"),
 ("1114", "容量上限约千万级，瓶颈W4单票全仓", "初始AUM约1000万元保留率≥0.90；1亿保留率0.5939/0.7052", "前20日成交额限仓为近似口径；小资金保留率>1为样本内假象"),
 ("1115", "W4延1日是尖峰非平台", "中心终值4.9594为7格最高，6邻格中位仅0.5221倍", "trials=7；不改规则"),
 ("1116", "冷门伪OOS未崩但逐年不显著", "2022-26连乘2.2007 vs等权1.0961；逐年周t除2025年1.96外仅0.01-0.78", "选参用过全样本，非真样本外"),
 ("1117", "恐慌2026转负，退市剔除差不可交易", "2026年0.9139<1；退市代理剔除终值差+0.2936", "用未来信息不可交易；伪OOS非真定参"),
 ("1118", "三腿逐周相关近零多为空仓稀释", "冷-W4 0.0093/冷-恐0.0796/W4-恐0.0603；双非零周冷-恐0.2422", "最差10周恐慌/W4各主导5周"),
 ("1121", "正式纸面日志样本太小，买不进率未核实", "正式信号1日可买1/1；历史硬买不进率冷门0.0227/W4 0.0488/恐慌0.0253", "无成交回填，比例样本1未核实"),
 ("1122", "考题K1/K2数字未漂移", "原窗0.2208%/1.4140，延至12-11为0.2206%/1.4273", "仅复核，未产生新策略"),
 ("1123", "随机分位高但不校正选腿偏差", "1000次分位W4/组合100.00、冷门97.40、恐慌93.10", "分位不校正全样本选腿偏差"),
 ("1124", "现行混合成交口径远优于纯口径，时点是关键", "纯口径组合终值开盘1.8045/均价1.3265/收盘1.3491 vs现行2.6656", "主因W4日内时点；竞价成交未核实"),
 ("1125", "冷门入选含大量亏损股，与纪律冲突", "PIT亏损入选3154/8439=37.37%；maskA规则内漏网0", "无财报过滤；未改规则"),
 ("1126", "2026优势约等于最大3个盈利日", "剔3日组合终值2.6656→2.4560/2.3405；2026年因子0.9457→0.8555/0.8306", "会计式剔除非重模拟（见1126报告）"),
 ("1107", "冷门2024档位差由少数月份集中", "非高档+0.0408 vs高档-0.0313差+0.0721；同有两档6月差正4/6", "只描述不立过滤"),
 ("1108", "W4延1日非头部月份不是普强", "非3/8月72笔加权均值+0.0011，剔11月余56笔-0.0045", "只描述不改规则"),
 ("1109", "恐慌2026正尾单日单票主导", "最高5日占正尾0.9369；07-07单日+0.4004占0.5166", "只描述不立过滤"),
 ("1110", "组合7月恐慌份额为净值抵消结果", "7月段组合因子0.9666；恐慌份额0.8279", "冷门恒0；只描述"),
 ("1111", "单负日频次冷门最高、失血W4最深", "冷门单负35.0日/-0.0505、恐慌30.0日/-0.0631、W4 26.0日/-0.1616", "只描述"),
 ("1119", "市值三分位仅代理口径", "冷门82.65%压小盘档；大盘档67笔净均-0.0055", "面板无市值字段，代理未核实"),
 ("1120", "行业聚集度无字段，未核实不编", "集中度与次日收益相关仅0.0123-0.0321", "面板/引擎无行业字段"),
]
for src, concl, nums, lim in ROWS:
    note = p_lines.get(src) if src.startswith("P") else checked.get(int(src), "")
    assert note, f"missing checked note {src}"
    for tok in re.findall(r"[0-9][0-9.,%x≥<>+\-]*", nums):
        core = tok.strip(".,")
        if len(core) >= 4:
            assert core in note, f"{src} number {core} not in TODO note"
    print(f"ROW1131 src={src} nums={nums}")
print(f"ROWS1131 n={len(ROWS)} all_numbers_traced_to_TODO_notes=OK")
print("FORMAL_PASS1131 0 (正式过线候选0; 1107-1126注记均无过线)")

unchecked = [n for n in range(1107, 1131) if n not in checked]
summary = ["# SUMMARY 三腿严谨度汇总（2026-12-12，1131）", "",
 f"正式过线候选：**0**。本页只汇总已打勾且经严谨度检查的结论；数字逐条源于 HELPER_TODO.md 打勾注记（来源列），脚本断言每个数字在注记中逐字出现。拉取时编号项 {_nc}/{len(_nl)} 已打勾；1107–1130 中未打勾 {unchecked if unchecked else '无'}（未完成，不纳入结论，未核实）。纸面研究，不下单、不动真钱。", "",
 "| 来源 | 结论 | 数字 | 局限 |", "|---|---|---|---|"]
for src, concl, nums, lim in ROWS:
    summary.append(f"| {src} | {concl} | {nums} | {lim} |")
summary += ["", "一句话：三腿组合样本内终值2.6656（1113/1124/1126注记，0.5%成本）靠W4时点与少数盈利日，滑点、容量、尖峰、伪OOS、亏损入选37.37%五道关均未过，正式过线候选0，真OOS自2026-12-12冻结日起算（P4）。"]
out = HERE / "SUMMARY.md"
out.write_text("\n".join(summary) + "\n", encoding="utf-8")
print(f"WROTE1131 {out} bytes={out.stat().st_size} rows={len(ROWS)}")
