#!/usr/bin/env python3
"""1136 SUMMARY补1127-1130溯源核对：关键数字须逐字出现在各原项report.md与更新后SUMMARY.md。
无新回测。读 ../src/{1127,1128,1129,1130}*.md（PAT get-file拉取原文）与 ./SUMMARY.md（更新版）。"""
import glob, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
src = here.parent / "src"
summary = (here / "SUMMARY.md").read_text(encoding="utf-8")
CHECKS = {
 "1127": ["794", "1.9189", "2.88", "459", "1.2315", "0.53", "0.55", "沪深300口径未核实", "186"],
 "1128": ["1.6991", "1.3572", "1.5894%", "1.3151%", "1.3615%", "2.4857%", "0.57"],
 "1129": ["+0.0000", "82段", "172只", "不可交易"],
 "1130": ["2.6656", "2.7517", "2.6705", "2.6852", "2.6392", "1.0426"],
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
        print(f"CHECK1136 item={item} key={k} in_report={in_src} in_SUMMARY={in_sum} {'OK' if ok else 'FAIL'}")
rows = [l for l in summary.splitlines() if l.startswith("| ")][1:]
print(f"SUMMARY1136 data_rows={len(rows)} (1131初版25+新增4=29)")
for item in CHECKS:
    present = any(l.startswith(f"| {item} |") for l in rows)
    fails += (not present)
    print(f"ROW1136 item={item} present={present}")
for phrase, want in [("正式过线候选：**0**", True), ("不纳入结论", False), ("1136补1127", True)]:
    got = phrase in summary
    fails += (got != want)
    print(f"PHRASE1136 {phrase!r} present={got} want={want}")
print(f"RESULT1136 fails={fails} formal_pass=0 new_backtest=none")
sys.exit(1 if fails else 0)
