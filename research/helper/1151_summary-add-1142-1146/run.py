#!/usr/bin/env python3
"""1151 SUMMARY补1142-1146溯源核对：关键数字须逐字出现在各原项report.md/output.txt与更新后SUMMARY_push.md。
无新回测。基底为PAT get-file拉取的research/helper/SUMMARY.md现版（39行，sha ba763d9ba5eb89a856982123fff9b7153e8f5e1b）。
读 ../../helper-2357/{1142..1146}/{report.md,output.txt} 与 ./SUMMARY_push.md（补后全文，主控统一推）。"""
import pathlib, sys
here = pathlib.Path(__file__).resolve().parent
src_root = here / ".." / ".." / "helper-2357"
summary = (here / "SUMMARY_push.md").read_text(encoding="utf-8")
CHECKS = {
 "1142": ["1.6293", "-0.2577", "1.3572", "1.8490%", "1.7529%", "+0.0961pp", "1.4204%", "2.4857%", "0.47", "未核实"],
 "1143": ["1.8012", "3.4146", "0.5262", "0/30", "-0.3634", "1.6207/1.1099", "+0.3661", "未核实"],
 "1144": ["10.81% vs 保留 0.74%", "约 77 格中约 76 格在 2024", "+1.04 个百分点", "0.44% vs 0.47%"],
 "1145": ["-0.68/1.66/0.02/0.44/0.40/0.97", "-0.51/1.51/-0.12/0.10/0.33/1.38", "1.23/1.16"],
 "1146": ["1137–1141", "34行→39行", "29个", "fails=0"],
}
fails = 0
for item, keys in CHECKS.items():
    report = (src_root / item / "report.md").read_text(encoding="utf-8")
    output = (src_root / item / "output.txt").read_text(encoding="utf-8")
    for k in keys:
        in_rep, in_out, in_sum = k in report, k in output, k in summary
        ok = (in_rep or in_out) and in_sum
        fails += (not ok)
        print(f"CHECK1151 item={item} key={k} in_report={in_rep} in_output={in_out} in_SUMMARY={in_sum} {'OK' if ok else 'FAIL'}")
rows = [l for l in summary.splitlines() if l.startswith("| ")][1:]
print(f"SUMMARY1151 data_rows={len(rows)} (1146版39+新增5=44)")
fails += (len(rows) != 44)
for item in CHECKS:
    present = any(l.startswith(f"| {item} |") for l in rows)
    fails += (not present)
    print(f"ROW1151 item={item} present={present}")
for phrase in ["正式过线候选：**0**", "正式过线仍为0（无）", "1151补1142–1146"]:
    got = phrase in summary
    fails += (not got)
    print(f"PHRASE1151 {phrase!r} present={got} want=True")
print(f"RESULT1151 fails={fails} formal_pass=0 new_backtest=none")
sys.exit(1 if fails else 0)
