#!/usr/bin/env python3
"""4321 DAILY_2026-12-16汇总模板与当日第一优先清单。

只读本地HELPER_TODO副本统计打勾/未✅，生成12-16模板与第一优先清单。
计数口径: 编号行=^\\d+\\.\\s ; 已打勾=含「✅ YYYY-MM-DD」日期戳
(标题内裸✅如4322「未✅项」不算打勾, 防假阳性)。不推仓库, formal_pass=0。
"""
import hashlib
import re
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-1517/HELPER_TODO.md"
TODAY = "2026-12-15"
TARGET = "2026-12-16"

raw = TODO.read_bytes()
lines = raw.decode("utf-8", errors="ignore").splitlines()
numbered = [l for l in lines if re.match(r"^\d+\.\s", l)]
checked_re = re.compile(r"✅\s*\d{4}-\d{2}-\d{2}")
checked = [l for l in numbered if checked_re.search(l)]
unchecked = [l for l in numbered if not checked_re.search(l)]
unchecked_ids = [int(re.match(r"^(\d+)\.", l).group(1)) for l in unchecked]
today = [l for l in numbered if f"✅ {TODAY}" in l]
today_fp1 = [l for l in today if "formal_pass=1" in l]
today_fp0 = [l for l in today if "formal_pass=0" in l]
today_no_fp = [l for l in today if "formal_pass" not in l]
max_id = max(int(re.match(r"^(\d+)\.", l).group(1)) for l in numbered)
# 裸✅假阳性核查: 含✅但无日期戳的编号行
bare = [int(re.match(r"^(\d+)\.", l).group(1))
        for l in numbered if "✅" in l and not checked_re.search(l)]

print(f"source={TODO}")
print(f"source_bytes={len(raw)} sha16={hashlib.sha256(raw).hexdigest()[:16]} lines={len(lines)}")
print(f"funnel numbered_lines={len(numbered)} checked={len(checked)} unchecked={len(unchecked)} max_id={max_id}")
print(f"bare_checkmark_no_datestamp_ids={bare} (not counted as checked)")
print(f"today={TODAY} today_checked={len(today)} today_formal_pass0={len(today_fp0)} "
      f"today_formal_pass1={len(today_fp1)} today_no_formal_pass_field={len(today_no_fp)}")
print(f"unchecked_ids={unchecked_ids}")
print(f"unchecked_old_blocked={ [i for i in unchecked_ids if i < 4321] } "
      f"unchecked_current_batch={ [i for i in unchecked_ids if i >= 4321] }")
today_fp1_ids = [int(re.match(r"^(\d+)\.", l).group(1)) for l in today_fp1]
print(f"today_fp1_ids={today_fp1_ids}")

print()
print(f"=== DAILY_{TARGET} 汇总模板 (22:00前填写, 数字只复制当日output, 不确定写未核实) ===")
template = [
    f"# DAILY_{TARGET}",
    "## 打勾与过线",
    f"- 当日打勾数: __ (口径: 编号行含「✅ {TARGET}」日期戳; 标题裸✅不算)",
    "- 当日formal_pass=1项: __ (逐项列编号; 五线全过须先续跑代码末位奇偶分半、"
    "每半单独五线, 两半都过才报过线候选, 任一半不过只写文件降级观察)",
    "- 新单票过线候选: __ (组合因子formal_pass=1不算单票候选, 单列注明)",
    "- 累计编号行/已打勾/未✅: __/__/__ (未✅逐一列编号+阻塞原因)",
    "## 纸面与HOLD",
    "- 62纸面: __/30, 五门__/5, HOLD/入账 __ (数据未到如实HOLD, 不造数)",
    "- 548纸面: __/30 (新披露未到则冻结, 写明)",
    "- premLT20台账: 入账__行/台账__行 (面板未更新标0行HOLD)",
    "- 评分板<60台账: collect_days=__, 当日采集__行 (过期版整日拒绝, 只排除永不买入)",
    "## 数据新鲜度",
    "- 面板max日期: __; 日线max日期: __; isST缺口: __日/__行, last_full_day=__",
    "- 16:30增量是否落地: __ (未落地写PRE_1630/HOLD, 不提前判定)",
    "## 当日第一优先执行结果",
    "- [ ] P1 62五门: __",
    "- [ ] P2 评分板首采: __",
    "- [ ] P3 premLT20首日: __",
    "- [ ] P4 isST缺口: __",
    "## 未核实",
    "- __ (无证据数字一律未核实, 不编)",
    "formal_pass=0 (汇总本身非策略判定)",
]
for t in template:
    print(t)

print()
print(f"=== {TARGET} 第一优先清单 (按时序, fail-closed) ===")
priority = [
    ("P1", f"{TODAY} 16:30增量后62五门正式复核",
     "增量落地后重跑五门; 五门全过才入账纸面, 任一不过继续HOLD如实记账不造数; "
     "16:30前不提前判定(PRE_1630)"),
    ("P2", f"{TARGET} 09:00-09:25评分板12-16首采",
     "窗内只读采集全榜; 过期版整日拒绝不回填; 无可核实数据fail-closed标0行; "
     "<60只作排除永不买入信号"),
    ("P3", f"{TARGET} premLT20首日扫描入账",
     "按4168/4183规格扫描; 面板/日线未达门槛则HOLD标0行不造数"),
    ("P4", "isST缺口补齐与复核",
     "核isST PIT增量是否补齐缺口日; 未补齐则62五门相关门继续不过、纸面不入账; "
     "缺口天数/行数以当日实测output为准, 本模板不预填"),
]
for tag, title, rule in priority:
    print(f"{tag} {title}: {rule}")
print(f"priority_count={len(priority)}")
print("note=本项只做模板与清单, 不判定策略、不报过线")
print("formal_pass=0")
