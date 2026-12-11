#!/usr/bin/env python3
"""158: DAILY页首计数修正至155 + 补151-155收尾。

用法: python3 run.py <HELPER_TODO.md> <DAILY_20261211.md> <输出DAILY路径>
计数口径: TODO中行首编号项, 含✅为已打勾; 页首口径取1-155。
156/157未完成, 只标进行中未核实, 不写成已完成。
"""
import re
import sys

TODO, DAILY, OUT = sys.argv[1], sys.argv[2], sys.argv[3]

items = {}
for line in open(TODO, encoding="utf-8").read().splitlines():
    m = re.match(r"^(\d{1,3})\.\s", line)
    if m:
        items[int(m.group(1))] = "✅" in line

def count(hi):
    sel = {n: c for n, c in items.items() if 1 <= n <= hi}
    checked = sum(sel.values())
    unchecked = sorted(n for n, c in sel.items() if not c)
    return len(sel), checked, unchecked

for hi in (135, 150, 155, 160):
    total, checked, unchecked = count(hi)
    print(f"1-{hi}: total={total} checked={checked} unchecked={len(unchecked)} {unchecked}")

total, checked, unchecked = count(155)
assert (total, checked, len(unchecked)) == (155, 143, 12), (total, checked, unchecked)
assert unchecked == [3, 5, 17, 39, 41, 51, 92, 94, 96, 99, 100, 124], unchecked
assert not items.get(156) and not items.get(157), "156/157应未打勾"

lines = open(DAILY, encoding="utf-8").read().splitlines()
assert lines[0].startswith("# DAILY 2026-12-11"), lines[0]
assert "135" in lines[2], lines[2]  # 154遗留: 页首停135过期计数

lines[0] = "# DAILY 2026-12-11 更新稿（158项，页首计数更新至155；2026-12-11 23:58后）"
lines[2] = (
    "> 最新计数口径（覆盖下方原文文首「78行」、22:52后「120/107/13」、"
    "136项稿「135/123/12」三处过期计数）：以拉取时 research/HELPER_TODO.md "
    "编号行1–155为准（脚本实算），共155项、已打勾143项、未打勾12项；"
    "K1/K2两项已打勾但不计入编号计数；156–160已续写、拉取时均未打勾"
    "（156/157进行中未核实，158为本项），不计入155口径。"
    "正式过达标线：无，无过线候选。"
)
lines[3] = (
    "> 未打勾12项分类：数据卡点6项（3/5/17/39/41/51，截止2026-12-31）、"
    "纸面/未来判别4项（92/94/96/99，12-14起）、定期1项（100，12-17前）、"
    "定时1项（124，12-13执行）。"
)
lines[4] = (
    "> 下方为此前 DAILY_20261211.md 全文逐字保留（原结论与原数字不改），"
    "文末附23:49后补充（151–155收尾）。原计数行与本更新稿冲突时，"
    "以本页首与文末补充为准。"
)

text = "\n".join(lines).rstrip() + "\n"
supplement = """
## 23:49后补充（158项：页首计数修正至155＋151–155收尾）

- 计数（脚本实算，拉取时TODO）：1–155共155项、已打勾143项、未打勾12项（3/5/17/39/41/51数据卡点截止2026-12-31、92/94/96/99纸面判别12-14起、100定期12-17前、124定时12-13执行）；1–160共160项、已打勾143项、未打勾17项（多156–160续写未打勾）。154指出的页首停135过期计数，本项已修正至155。
- 150 DAILY计数更新二 ✅ 23:39（上方补充正文止于149，此处补记）：DAILY已补136–149收尾，1–150打勾138/未打勾12，正式过线无；但页首未同步（154遗留），本158修正。
- 151 00_index增量核查三 ✅ 23:49：146–150五目录report全存在5/5，00_index总数131仍过期、确切总量未核实。
- 152 台账-手册字段缺口补丁预览 ✅ 23:49：13项缺口建议19列承接（台账20→43列），open_ratio拆列、92判定分子须批准时二选一，待批准才生效。
- 153 crawl-auction 12-14首跑处置清单 ✅ 23:49：清单已推，recs=0只存series属预期不算失败、双空或非第5步失败抄日志留档，修复未经Actions实跑未核实。
- 154 计数对账二 ✅ 23:49：共150项打勾138未打勾12三方一致，DAILY页首仍停135过期计数——本158即据此修正页首。
- 155 未打勾12项触发日历刷新 ✅ 23:49：数据卡点6截止12-31、纸面4、定期100于12-17前、定时124于12-13，无一可立即新开回测。
- 156/157：进行中未核实，未完成，不计入已打勾；158为本项（页首计数修正）。
- 正式过线候选：无。151–155均为核查/预览/清单/对账/日历，无新增正式过线，不打扰用户。
"""
if "158项：页首计数修正至155" not in text:
    text += supplement

open(OUT, "w", encoding="utf-8").write(text)

# 自检
assert "共155项、已打勾143项、未打勾12项" in text.splitlines()[2]
for n in (151, 152, 153, 154, 155):
    assert re.search(rf"^- {n} .*✅", text, re.M), n
assert "156/157：进行中未核实" in text
assert "正式过线候选：无" in text
print("header_fixed=155/143/12 supplement_151_155=OK 156_157=in_progress_unverified formal_pass=none")
print(f"wrote {OUT} chars={len(text)}")
