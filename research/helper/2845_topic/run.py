#!/usr/bin/env python3
"""2845 DAILY夜间十六更: 解析本地HELPER_TODO副本计数, 生成output.txt与更新版DAILY.
口径: 编号行 ^(\\d+)\\. 含「✅ 2026-12-14」唯一编号计数.
上一版DAILY保留既有内容, 顶部十六更; 2841-2844本批进行中不虚构结论.
"""
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]          # helper-2227-1214/
TODO = BASE / "HELPER_TODO.md"
PREV_DAILY = BASE.parent / "helper-2217-1214/work/DAILY_2026-12-14.md"
OUT_DIR = Path(__file__).resolve().parent
DAILY_OUT = BASE / "work/DAILY_2026-12-14.md"

lines = TODO.read_text(encoding="utf-8").splitlines()
num_re = re.compile(r"^(\d+)\.\s")
today, checked_all, numbered = set(), set(), {}
formal_pass1_today = 0
for ln in lines:
    m = num_re.match(ln)
    if not m:
        continue
    n = int(m.group(1))
    numbered.setdefault(n, ln)
    if "✅" in ln:
        checked_all.add(n)
    if "✅ 2026-12-14" in ln:
        if n not in today and "formal_pass=1" in ln:
            formal_pass1_today += 1
        today.add(n)

max_today = max(today) if today else 0
unchecked = sorted(set(numbered) - checked_all)
batch = list(range(2841, 2846))
batch_unchecked = [n for n in batch if n not in checked_all]
prev_batch = list(range(2836, 2841))
prev_checked = [n for n in prev_batch if n in today]
proj = len(today) + len(batch_unchecked)
proj_unchecked = [n for n in unchecked if n not in batch]

out = [
    "2845 DAILY_2026-12-14夜间十六更与明日交接",
    f"todo={TODO}",
    f"today_checked_unique={len(today)} max={max_today}",
    f"prev_batch_2836_2840_checked={prev_checked}",
    f"batch_2841_2845_unchecked={batch_unchecked} (本批进行中, 以TODO✅为准)",
    f"projected_after_batch={proj} (投影非实测)",
    f"unchecked_total={len(unchecked)} {unchecked}",
    f"projected_unchecked_after_batch={len(proj_unchecked)} {proj_unchecked}",
    f"formal_pass1_today_lines={formal_pass1_today}",
    "formal_pass=0 正式过线0 fail-closed纸面0/30",
    "明日第一优先=isST补数+BLOCKED台账首行",
]
(OUT_DIR / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

# --- 更新DAILY: 保留既有, 标题十六更, 顶部插入十六更段 ---
prev = PREV_DAILY.read_text(encoding="utf-8")
prev_lines = prev.splitlines()
# 去掉旧标题行, 其余原样保留
body = "\n".join(prev_lines[1:]).lstrip("\n") if prev_lines and prev_lines[0].startswith("# ") else prev
section = f"""# DAILY 2026-12-14 helper汇总（夜间十六更，截至2840实测+2841-2845本批；2845更新）

## 夜间十六更（2845，截至2840实测+2841-2845本批）

- 今日打勾**实测{len(today)}项**（口径：编号行含「✅ 2026-12-14」唯一编号计数，最大{max_today}，含2836-2840，`2845_topic/run.py`解析本地HELPER_TODO副本；本批2841-2845尚无✅不含本批）；**含本批后投影{proj}项**（{len(today)}+5，投影非实测）。未打勾{len(unchecked)}项{unchecked}（历史卡点6+未来判别5+本批5），本批后投影{len(proj_unchecked)}项。正式过线**0**（今日✅行formal_pass=1共{formal_pass1_today}行），fail-closed维持纸面**0/30**，formal_pass=0。
- 本批2841-2844为本批进行中（2841台账v2接线/2842哈希仓库对照/2843验收负例二/2844 BLOCKED干跑），结论以HELPER_TODO该项✅为准，本汇总不虚构其结论；2845为本汇总，formal_pass=0。上一批2836-2840已打勾：验收负例四类逐一FAIL、判据哈希16文件冻结、强证据7字段入账共26字段、明日检查单PASS3/BLOCKED5、DAILY十五更796投影，formal_pass=0。
- 明日（2026-12-15）第一优先：**isST补数+BLOCKED台账首行**——①开盘前先当日实跑2824验收器，仍0/6才按2839检查单确切命令写双轨BLOCKED正式行（COLD62/2821-v1＋W4_MID/2743-v1.1，code/NAV全空，不补填、BLOCKED永不转正式）；②isST延段补数过六项验收前正式名单空、观察严格分离；③纸面判据按2821-v1/2743-v1.1+2834裁定冻结执行，累计至30笔再判维持/退役。纸面only、不动真钱、不下单。

"""
DAILY_OUT.parent.mkdir(parents=True, exist_ok=True)
DAILY_OUT.write_text(section + body, encoding="utf-8")
print(f"daily_written={DAILY_OUT} bytes={DAILY_OUT.stat().st_size}")
