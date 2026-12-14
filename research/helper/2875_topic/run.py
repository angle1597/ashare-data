#!/usr/bin/env python3
"""2875 DAILY夜间二十二更自检: 校验DAILY草稿要素, 不联网不推仓库不改TODO。

口径: 实测821(2870拉取时); 826/831均为投影待打勾核实, 非实测。
校验通过exit=0并生成同目录output.txt; 任一要素缺失exit=1。
"""
import pathlib
import sys

here = pathlib.Path(__file__).resolve().parent
daily = here.parent / "DAILY_2026-12-14.md"
txt = daily.read_text(encoding="utf-8") if daily.exists() else ""
# 只校验二十二更段, 避免旧段同词误放行
seg = txt.split("## 夜间二十二更", 1)[1] if "## 夜间二十二更" in txt else ""

checks = {
    "section_22": bool(seg),
    "measured_821": "实测821" in seg,
    "projected_826_pending": "826" in seg and "投影待打勾核实" in seg,
    "batch_2871_2875": "2871-2875本批5项" in seg,
    "projected_831": "826+5=831" in seg and 826 + 5 == 831,
    "formal_pass_0": "正式过线0" in seg and "formal_pass=0" in seg,
    "paper_0_30": "fail-closed维持纸面0/30" in seg,
    "tomorrow_first": "明日第一优先：isST补数+当日验收实跑" in seg,
    "queue_2876_2895_20": "2876-2895已排队20项冷门池复核类" in seg and 2895 - 2876 + 1 == 20,
    "unverified_2871_2874": "2871-2874结论未核实" in seg,
}
ok = all(checks.values())
lines = [
    "measured_at_2870_pull=821 projected_2866_2870=826 projected_2871_2875=831 (projection_pending_check=1)",
    "formal_pass=0 fail_closed=1 paper=0/30",
    "tomorrow_first=isST补数+当日验收实跑 queue=2876-2895 count=20",
    "checks=" + ",".join(f"{k}={int(v)}" for k, v in checks.items()),
    f"OVERALL item=2875 verdict={'DAILY_22' if ok else 'FAIL'} formal_pass=0",
]
out = "\n".join(lines) + "\n"
(here / "output.txt").write_text(out, encoding="utf-8")
print(out, end="")
sys.exit(0 if ok else 1)
