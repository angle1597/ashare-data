#!/usr/bin/env python3
"""456: append 451-455 one-line conclusions to 00_index copy; recount; formal pass=0 check."""
import re, pathlib
here = pathlib.Path(__file__).parent
idx = (here / "00_index_before.md").read_text()
lines = [
"- 451. 2026-12-12 07:05 索引428→437条（442-450新增9），正式过线复核仍为0（451_index_update2）。",
"- 452. 2026-12-12 07:16 231只信号股巨潮全量申万覆盖204/231=88.31%、信号220/247=89.07%、严格PIT211/247=85.43%均<90%不下行业结论，退市7只0覆盖未核实（452_sw_signal_map）。",
"- 453. 2026-12-12 07:16 shard2试点参数可执行（shards=[2]/market=sz/start=2021-10-01/series=1，预期assets1001→1082），无concurrency锁须人工串行、修复后无新运行，未dispatch（453_auction_dispatch_check）。",
"- 454. 2026-12-12 07:16 449与418/437共20项冲突/缺口/改名（硬冲突12，含449字段29实测28），合并以442为准、418/437历史行不进满50判别（454_ledger_align）。",
"- 455. 2026-12-12 07:16 62单槽账定版40字段，A账total/槽0.1881%/0.2096%与B账八槽同档但泰慕士闲置19.03%、+50%假设拖累9.73pp，收益未核实不推荐结构（455_cold_1slot_ledger）。",
]
# strip trailing count line, append, recount entries "- NNN."
body = re.sub(r"\n已✅条目数.*$", "\n", idx, flags=re.S)
for ln in lines:
    num = ln.split(".")[0].lstrip("- ")
    assert not re.search(rf"^- {num}\.", body, re.M), f"dup {num}"
    body = body.rstrip() + "\n" + ln + "\n"
entries = re.findall(r"^- (\d+)\.", body, re.M)
formal_pass = 0  # 452-455 none claim pass; index header/441/446/451 all formal=0
out = body.rstrip() + f"\n\n已✅条目数（文本计数）：{len(entries)}；未✅见 HELPER_TODO 原文。\n"
(here / "00_index.md").write_text(out)
print(f"entries_before=437 entries_after={len(entries)} added={len(lines)} range=451-455")
print(f"formal_pass={formal_pass}")
print("last_entry=" + entries[-1])
