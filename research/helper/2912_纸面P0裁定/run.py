#!/usr/bin/env python3
"""2912 纸面P0三项裁定稿: 解析2908 prior文件, 提取P0三项并打印裁定表.
只读prior, 不改历史行, 不联网. 无证据项一律未核实.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "prior"
OUT_TXT = PRIOR / "2908_纸面修复清单_output.txt"
REPORT = PRIOR / "2908_纸面修复清单_report.md"

out = OUT_TXT.read_text(encoding="utf-8")
rep = REPORT.read_text(encoding="utf-8")

# --- 提取P0三项(2908 output 01-03行) ---
p0 = re.findall(r"^0([123]) \[P0\] (\w+) \| (.+)$", out, re.M)
assert len(p0) == 3, p0
types = [t for _, t, _ in p0]
assert types == ["POOL_CONFLICT", "SIGNAL_DATE_MISMATCH", "ENTRY_PRICE_CONFLICT"], types

# --- 计数基线 ---
m = re.search(r"COUNTS P0=(\d+) P1=(\d+) P2=(\d+) total=(\d+)", out)
p0n, p1n, p2n, total = map(int, m.groups())
assert (p0n, p1n, p2n, total) == (3, 13, 32, 48)

# --- P2行键: 唯一(信号日,代码)组合与冻结组合占比(纯prior内算术) ---
p2keys = re.findall(r"\[P2\] MISSING_FIELD \| MISSING_FIELD \('cold62', '([\d-]+)', '(\w+)'\) pool_snapshot_id", out)
uniq = sorted(set(p2keys))
frozen = sorted({("2026-12-09", "sh603900"), ("2026-12-09", "sz001234"),
                 ("2026-12-09", "sz002999"), ("2026-12-03", "sz002942"),
                 ("2026-12-08", "sz001234")})
assert all(k in uniq for k in frozen), (frozen, uniq)

# --- 受P0-01连带阻塞的P1/P2项数(信号2026-12-09三只, 入场2026-12-10) ---
p1_blocked = len(re.findall(r"\[P1\] ENTRY_PRICE_TYPE \| ENTRY_PRICE_TYPE 2685 \w+ entry 2026-12-10", out))
p2_blocked = len(re.findall(r"\[P2\] MISSING_FIELD \| MISSING_FIELD \('cold62', '2026-12-09'", out))
# P0-02连带: sz002942的P1 1行 + P2 2项; P0-03连带: sz001234入场12-09的P1 1行(合并)
p1_sz002942 = len(re.findall(r"\[P1\] ENTRY_PRICE_TYPE \| ENTRY_PRICE_TYPE 2685 sz002942", out))
p1_sz001234_1209 = len(re.findall(r"\[P1\] ENTRY_PRICE_TYPE \| ENTRY_PRICE_TYPE 2685 sz001234 entry 2026-12-09", out))

# --- P0-03价差复算 ---
mp = re.search(r"prices=\{'63/340': ([\d.]+), '2685': ([\d.]+)\} diff=(-?[\d.]+)%", out)
close_px, open_px, diff_rep = float(mp.group(1)), float(mp.group(2)), float(mp.group(3))
diff_calc = (close_px / open_px - 1) * 100
assert abs(diff_calc - diff_rep) < 0.005, (diff_calc, diff_rep)
# 入场价分母效应: 同一出场价P下 close口径收益- open口径收益 = P*(1/close-1/open), P未核实(已平仓0)
denom_coef = 1 / close_px - 1 / open_px

# --- report侧关键事实存在性 ---
checks = {
    "elig2814_in_report": "elig2814" in rep,
    "closed0_in_report": "已平仓0笔" in rep,
    "formal_pass0_in_output": "formal_pass=0" in out,
    "p0_types_order": types == ["POOL_CONFLICT", "SIGNAL_DATE_MISMATCH", "ENTRY_PRICE_CONFLICT"],
    "counts_3_13_32_48": (p0n, p1n, p2n, total) == (3, 13, 32, 48),
    "frozen5_in_p2keys": all(k in uniq for k in frozen),
    "diff_recalc_ok": abs(diff_calc - diff_rep) < 0.005,
}

print("2912 纸面P0三项裁定稿(只稿不改历史行, 基于2908 prior)")
print(f"SOURCE {OUT_TXT.name} + {REPORT.name} (只读解析)")
print(f"COUNTS P0={p0n} P1={p1n} P2={p2n} total={total}")
print()
print("== P0三项原文提取 ==")
for idx, typ, detail in p0:
    print(f"0{idx} [P0] {typ} | {detail}")
print()
print("== 裁定表(建议稿, 未执行任何写入) ==")
rows = [
    ("P0-01 POOL_CONFLICT 2026-12-09",
     "暂不可裁孰对(重演证据未核实); interim冻结整日, 证据缺失到期默认disputed整日排除, 禁止因2685非空或63为空二选一",
     f"冻结信号行3只(sh603900/sz001234/sz002999); 连带阻塞P1={p1_blocked}行(入场2026-12-10)+P2={p2_blocked}项; sh603900 eps连带未核实"),
    ("P0-02 SIGNAL_DATE_MISMATCH sz002942",
     "暂不可裁真信号日(生成日志未核实); interim冻结该行, 无日志证据默认void排除, 禁止猜测回拨至2026-12-02(回拨=事后选日, 引入选择偏差)",
     f"冻结信号行1只(2026-12-03 sz002942); 连带P1={p1_sz002942}行(entry 2026-12-04 open 14.15)+P2=2项; 若改信号日则entry/planned_exit连带移位, 移位后日期与收盘价未核实"),
    ("P0-03 ENTRY_PRICE_CONFLICT sz001234",
     f"原则可裁: entry_price={close_px:.2f}(close, v2次一交易日收盘口径), {open_px:.2f}降ref_open, 与该行P1合并append-only一行; 数值真伪待price_source核对(未核实), 核对前不入浮动统计",
     f"冻结信号行1只(2026-12-08 sz001234, 入场2026-12-09); 连带P1={p1_sz001234_1209}行合并处理; 价差复算{diff_calc:.2f}%(报{diff_rep:.2f}%); 分母效应系数1/{close_px:.2f}-1/{open_px:.2f}={denom_coef:.6f}/元出场价, 出场价未核实"),
]
for name, ruling, impact in rows:
    print(f"{name}\n  裁定建议: {ruling}\n  冻结影响: {impact}")
print()
print("== 冻结统计影响汇总(prior内算术, 非新数据) ==")
print(f"P2行键唯一(信号日,代码)组合={len(uniq)} (P2行{len(p2keys)}行含重复键, 见2908)")
print(f"P0冻结组合={len(frozen)} {frozen}")
print(f"冻结占比(唯一组合口径)={len(frozen)}/{len(uniq)}={len(frozen)/len(uniq)*100:.1f}%")
print("已平仓0笔(沿2908): 已实现收益影响=0; 影响在样本分母/浮动收益/命中率口径, 含冻结行的任何统计均未核实")
print("裁定任一走向均不改变formal_pass: 纸面only, 无过线结论")
print(f"CHECKS {checks}")
assert all(checks.values())
print("formal_pass=0")
