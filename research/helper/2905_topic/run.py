#!/usr/bin/env python3
"""2905 DAILY_2026-12-15首版统计：只读本地HELPER_TODO副本+上一版DAILY+本目录DAILY草稿，不联网、不改TODO。"""
import re
from pathlib import Path

TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO.md"
PREV_DAILY = Path.home() / "workspace/helper2896_2900/2900_topic/DAILY_new.md"
HERE = Path(__file__).resolve().parent
DAILY = HERE / "DAILY_2026-12-15.md"

lines = TODO.read_text(encoding="utf-8", errors="replace").splitlines()
by_num = {}
for ln in lines:
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        by_num.setdefault(int(m.group(1)), []).append(ln)

def ticked_on(date):
    return sorted(n for n, ls in by_num.items() if any(f"✅ {date}" in x for x in ls))

t1214 = ticked_on("2026-12-14")
t1215 = ticked_on("2026-12-15")
unticked = sorted(n for n, ls in by_num.items() if not any("✅" in x for x in ls))
batch = list(range(2901, 2906))
batch_ticked = [n for n in batch if any("✅" in x for x in by_num.get(n, []))]
fp1_1214 = sum(1 for x in lines if "✅ 2026-12-14" in x and "formal_pass=1" in x)
fp0_1214 = sum(1 for x in lines if "✅ 2026-12-14" in x and "formal_pass=0" in x)
lines_1214 = sum(1 for x in lines if "✅ 2026-12-14" in x)

print(f"todo_path={TODO}")
print(f"numbered_unique={len(by_num)} min={min(by_num)} max={max(by_num)}")
print(f"ticked_2026-12-14_unique={len(t1214)} range={t1214[0]}-{t1214[-1]} lines_containing={lines_1214}")
print(f"ticked_2026-12-15_unique={len(t1215)}")
print(f"formal_pass1_lines_2026-12-14={fp1_1214} formal_pass0_lines_2026-12-14={fp0_1214}")
print(f"unticked_all={unticked}")
print(f"batch_2901_2905_ticked={batch_ticked} (empty=in progress, not completed)")
print(f"prev_daily_exists={PREV_DAILY.exists()} bytes={PREV_DAILY.stat().st_size if PREV_DAILY.exists() else '未核实'}")

prev = PREV_DAILY.read_text(encoding="utf-8")
assert "夜间二十四更" in prev and "正式过线0" in prev

daily = DAILY.read_text(encoding="utf-8")
for key in ["DAILY 2026-12-15", "856", "正式过线**0**", "0/30", "isST补数", "BLOCKED台账首行",
            "2901-2905", "本批完成后更新", "formal_pass=0"]:
    assert key in daily, f"DAILY草稿缺关键词: {key}"
print(f"daily_draft={DAILY.name} bytes={len(daily.encode())} keyword_check=PASS")
assert fp1_1214 == 0
assert batch_ticked == [], "2901-2905已打勾则须先更新DAILY首版数字再跑"
print("formal_pass=0")
print("OK")
