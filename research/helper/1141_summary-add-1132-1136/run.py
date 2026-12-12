#!/usr/bin/env python3
"""1141 SUMMARY补1132-1136溯源核对：关键数字须逐字出现在各原项report.md与更新后SUMMARY.md。
无新回测。读 ./src/{1132,1133,1134,1135,1136}*.md（PAT get-file拉取原文）与 ./SUMMARY.md（更新版）。"""
import glob, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
src = here / "src"
summary = (here / "SUMMARY.md").read_text(encoding="utf-8")
CHECKS = {
 "1132": ["1.9868", "1.9978", "-0.1923", "-0.2458", "37.43%", "3163/8450", "未核实"],
 "1133": ["+3.7612", "+0.9429", "-2.1975", "-3.43%", "[0.960,0.970]", "1.17"],
 "1134": ["2.2019", "-0.2286", "0.8260", "0/30", "1.3356", "1.6348", "1.23", "1.49"],
 "1135": ["-0.4496", "n=6", "0.3711", "+0.2266", "+0.2185", "27触发日", "0.9139"],
 "1136": ["1127–1130", "25行→29行", "fails=0"],
}
fails = 0
for item, keys in CHECKS.items():
    files = glob.glob(str(src / f"{item}*.md"))
    assert len(files) == 1, (item, files)
    text = pathlib.Path(files[0]).read_text(encoding="utf-8")
    for k in keys:
        in_src, in_sum = k in text, k in summary
        ok = in_src and in_sum
        fails += (not ok)
        print(f"CHECK1141 item={item} key={k} in_report={in_src} in_SUMMARY={in_sum} {'OK' if ok else 'FAIL'}")
rows = [l for l in summary.splitlines() if l.startswith("| ")][1:]
print(f"SUMMARY1141 data_rows={len(rows)} (1136版29+新增5=34)")
fails += (len(rows) != 34)
for item in CHECKS:
    present = any(l.startswith(f"| {item} |") for l in rows)
    fails += (not present)
    print(f"ROW1141 item={item} present={present}")
for phrase, want in [("正式过线候选：**0**", True), ("正式过线仍为0（无）", True), ("1141补1132–1136", True)]:
    got = phrase in summary
    fails += (got != want)
    print(f"PHRASE1141 {phrase!r} present={got} want={want}")
print(f"RESULT1141 fails={fails} formal_pass=0 new_backtest=none")
sys.exit(1 if fails else 0)
