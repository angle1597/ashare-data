#!/usr/bin/env python3
"""1146 SUMMARY补1137-1141溯源核对：关键数字须逐字出现在各原项report.md/output.txt与更新后SUMMARY.md。
无新回测。读 ../../helper-2347/{1137..1141}/{report.md,output.txt} 与 ./SUMMARY.md（更新版，基底为1141版34行）。"""
import pathlib, sys
here = pathlib.Path(__file__).resolve().parent
src_root = here / ".." / ".." / "helper-2347"
summary = (here / "SUMMARY.md").read_text(encoding="utf-8")
CHECKS = {
 "1137": ["2.1780", "-0.2332", "0.9891", "0.16", "1.3420/1.6045", "1.16", "1.55", "未核实"],
 "1138": ["4.2042", "3.4146", "-0.2331", "-0.3526", "T+1", "未核实"],
 "1139": ["1.6043", "-0.2568", "1.3572", "1.7529%", "1.5894%", "0.45", "1.59"],
 "1140": ["20.88%→42.83–45.29%", "693→608", "59.83%→52.85%", "1.9868<2", "未核实"],
 "1141": ["1132–1136", "29行→34行", "fails=0"],
}
fails = 0
for item, keys in CHECKS.items():
    report = (src_root / item / "report.md").read_text(encoding="utf-8")
    output = (src_root / item / "output.txt").read_text(encoding="utf-8")
    for k in keys:
        in_rep, in_out, in_sum = k in report, k in output, k in summary
        ok = (in_rep or in_out) and in_sum
        fails += (not ok)
        print(f"CHECK1146 item={item} key={k} in_report={in_rep} in_output={in_out} in_SUMMARY={in_sum} {'OK' if ok else 'FAIL'}")
rows = [l for l in summary.splitlines() if l.startswith("| ")][1:]
print(f"SUMMARY1146 data_rows={len(rows)} (1141版34+新增5=39)")
fails += (len(rows) != 39)
for item in CHECKS:
    present = any(l.startswith(f"| {item} |") for l in rows)
    fails += (not present)
    print(f"ROW1146 item={item} present={present}")
for phrase in ["正式过线候选：**0**", "正式过线仍为0（无）", "1146补1137–1141"]:
    got = phrase in summary
    fails += (not got)
    print(f"PHRASE1146 {phrase!r} present={got} want=True")
print(f"RESULT1146 fails={fails} formal_pass=0 new_backtest=none")
sys.exit(1 if fails else 0)
