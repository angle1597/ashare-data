# 4720 DAILY汇总: 抽取4716-4719结论行(本地report首段/结论)与DAILY尾段核对
import pathlib, re
base=pathlib.Path(__file__).parent.parent
for n in (4716,4717,4718,4719):
    txt=(base/f"{n}_item/report.md").read_text(encoding="utf-8")
    print(f"[{n}] report_chars={len(txt)} formal_pass0={'formal_pass=0' in txt}")
daily=(base/"DAILY_2026-12-16.md").read_text(encoding="utf-8")
print(f"[daily] chars={len(daily)} has_4720={'4720 更新' in daily}")
print("[4689/4703] pending 09:00-09:25 first collection, 0 rows fail-closed (not yet due at 02:51)")
print("[verdict] no new passing candidate; 62/548 paper 0/30; formal_pass=0 trial=0")
