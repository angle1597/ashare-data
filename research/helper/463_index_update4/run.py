#!/usr/bin/env python3
"""463: append 456-461 one-line conclusions to 00_index copy; recount; formal pass=0 check.
Note: task range was 457-461, but remote 00_index (sha 8db68f55) ends at 455,
so 456 is included to avoid a permanent gap; flagged in report.md."""
import re, pathlib
here = pathlib.Path(__file__).parent
idx = (here / "00_index_before.md").read_text()
lines = [
"- 456. 2026-12-12 07:16 索引437→442条（451-455新增5），正式过线仍为0（456_index_update3）。",
"- 457. 2026-12-12 07:27 缺口27只=退市7（records全0）+存续20（records中位4.0、无申万行原因未核实），申万官网单次核查连接被远端关闭未重试，覆盖88.31%/严格PIT85.43%<90%不下行业结论（457_sw_gap）。",
"- 458. 2026-12-12 07:27 严格PIT未知36笔（无行27+首行入场后9）、覆盖85.43%<90%只报界，剔最大行业0.5%终值情景界[1.5489,2.7011]（BASE3.6568），不下行业结论（458_industry_pit_bounds）。",
"- 459. 2026-12-12 07:27 记录器v2定版（逐笔核心28+扩展11、周账13、判别20，W4=A95强制、事件/单仓计数分离），判别对齐442自测12/12全过（459_ledger_v2）。",
"- 460. 2026-12-12 07:27 33笔join验收脚本预置模拟跑通（assets1001→1082→1802计数与合成33/33 join全PASS、注入错误检出），未dispatch真实join未核实（460_auction_join_check）。",
"- 461. 2026-12-12 07:27 424四行双账回放单槽成交1行闲置19.03%、八槽成交2行闲置2.86%/1.70%，closed=0收益未核实不推荐结构（461_cold_dual_replay）。",
]
body = re.sub(r"\n已✅条目数.*$", "\n", idx, flags=re.S)
before = len(re.findall(r"^- \d+\.", body, re.M))
for ln in lines:
    num = ln.split(".")[0].lstrip("- ")
    assert not re.search(rf"^- {num}\.", body, re.M), f"dup {num}"
    body = body.rstrip() + "\n" + ln + "\n"
entries = re.findall(r"^- (\d+)\.", body, re.M)
formal_pass = 0  # 456 says formal=0; 457-461 none claim pass (gap/bounds/ledger/join-sim/replay, returns unverified)
out = body.rstrip() + f"\n\n已✅条目数（文本计数）：{len(entries)}；未✅见 HELPER_TODO 原文。\n"
(here / "00_index.md").write_text(out)
print(f"entries_before={before} entries_after={len(entries)} added={len(lines)} range=456-461")
print(f"formal_pass={formal_pass}")
print("last_entry=" + entries[-1])
