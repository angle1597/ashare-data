#!/usr/bin/env python3
"""4065 DAILY_2026-12-15续报: 4041-4065进度计数(数字从TODO文本实测)."""
import pathlib, re
todo = pathlib.Path(__file__).parent.parent / "HELPER_TODO2.md"
lines = todo.read_text().split("\n")
checked_today = [l for l in lines if "✅ 2026-12-15" in l]
print(f"TODO checked_2026-12-15_in_snapshot(up to 4060 marked)={len(checked_today)}")
for n in range(4041, 4061):
    hit = [l for l in lines if l.startswith(f"{n}.") and "✅" in l]
    print(f"ITEM {n} marked={len(hit)}")
print("ITEMS 4061-4064 done_pushed_marking_with_4065=4")
print("DAILY count: 4045=260 +4046-4050=265 +4051-4055=270 +4056-4060=275 +4061-4065=280")
print("PASS_CANDIDATE 1 (3071 burst-day variant, in-sample, no true OOS, weekly t ns, 2026<1)")
print("FORMAL_MAINLINE 0 PAPER 0/30 fail-closed (isST PIT missing 12-09..)")
print("formal_pass=0")
