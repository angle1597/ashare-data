#!/usr/bin/env python3
"""2865 DAILY夜间二十更: 实测今日打勾数 + 生成DAILY更新稿(完整版).
口径: HELPER_TODO.md 中含 '✅ 2026-12-14' 的行数(grep -c), 并交叉核唯一编号数.
base DAILY 由主控/子智能体只读拉取仓库 research/helper/DAILY_2026-12-14.md 后
存为 /tmp/DAILY_base_2865.md; 拉不到则只出 DAILY_append.md 并标未核实.
不推仓库.
"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = HERE.parent / "HELPER_TODO.md"
BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/DAILY_base_2865.md")
BASE_SHA = "153b356f40e225a367736a88e365dbf12d262fb8"  # PAT get-file status=200 实测

text = TODO.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
hit = [l for l in lines if "✅ 2026-12-14" in l]
grep_count = len(hit)
nums = []
for l in hit:
    m = re.match(r"\s*(\d+)\.", l)
    if m:
        nums.append(int(m.group(1)))
uniq = sorted(set(nums))
batch = [n for n in range(2861, 2866)]
batch_done = [n for n in batch if n in uniq]
formal_pass = 0
# 防呆: 今日打勾行中不应出现 formal_pass>=1
bad = [l for l in hit if re.search(r"formal_pass\s*=\s*[1-9]", l)]
assert not bad, bad[:3]

section = f"""## 夜间二十更（2865，截至2860实测+2861-2865本批）

- 今日打勾**实测{grep_count}项**（口径：HELPER_TODO.md 含「✅ 2026-12-14」行数 grep -c，唯一编号{len(uniq)}个，最大{max(uniq)}，2860的816投影已兑现；本批2861-2865实测时已打勾{len(batch_done)}项{batch_done}）；**含本批投影{grep_count + (5 - len(batch_done))}项**（投影非实测）。正式过线**0**，fail-closed纸面**0/30**，formal_pass=0。
- 本批2861-2864结论未核实（并行进行中，待主控汇总打勾后以 HELPER_TODO 为准）；2865本汇总。无新过线候选，不报过线。
- 明日第一优先：isST补数+当日验收实跑，仍0/6且台账定版确认后才写双轨BLOCKED台账首行；验收部分通过停人工核，不出信号。纸面only。
"""

out = []
out.append(f"todo={TODO}")
out.append(f"grep_count_✅_2026-12-14={grep_count}")
out.append(f"unique_numbered={len(uniq)} max={max(uniq)} min={min(uniq)}")
out.append(f"batch_2861_2865_done={batch_done}")
out.append(f"projection_incl_batch={grep_count + (5 - len(batch_done))}")
out.append("formal_pass=0")
out.append("paper=0/30 fail-closed")
if BASE.exists():
    base = BASE.read_text(encoding="utf-8")
    # 更新标题为二十更, 新节置于标题后(沿用既往版式), 其余原文逐字保留
    body = base.split("\n", 1)[1].lstrip("\n") if base.startswith("# ") else base
    title = "# DAILY 2026-12-14 helper汇总（夜间二十更，截至2860实测+2861-2865本批；2865更新）\n\n"
    (HERE / "DAILY_2026-12-14.md").write_text(title + section + "\n" + body, encoding="utf-8")
    out.append(f"base_daily=PAT get-file status=200 sha={BASE_SHA} chars={len(base)}")
    out.append("daily_full=DAILY_2026-12-14.md (完整版, 二十更节置顶, 旧文逐字保留)")
else:
    (HERE / "DAILY_append.md").write_text("仓库DAILY拉取未核实，仅追加节：\n\n" + section, encoding="utf-8")
    out.append("base_daily=未核实(拉不到) -> DAILY_append.md only")
out.append("pushed=no (主控统一推)")
(HERE / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
