# 1156 SUMMARY补1147-1151 数字溯源核对:关键数字须逐字出现在对应report原文与更新后SUMMARY.md
import pathlib, sys
base = pathlib.Path(__file__).resolve().parent
src = {
 1147: base/"src/1147_eps-two-leg-remove-best5_report.md",
 1148: base/"src/1148_w4-exit-intraday-composition_report.md",
 1149: base/"src/1149_cold-eps-removed-2024-tail-entry-dates_report.md",
 1150: base/"src/1150_eps-two-leg-codown-drawdown_report.md",
 1151: base/"src/1151_summary-add-1142-1146_report.md",
}
checks = {
 1147: ["2.1780→0.9828","0.4562","1.0226","11/30","-0.2561","0.9544"],
 1148: ["+0.3661","+0.8256","-0.4595","14.78%","-0.7758"],
 1149: ["84.21%","-6.80%","-16.79","71.18%","32.86%","2.89%","1.9868"],
 1150: ["2023-03-01→2024-02-07","232日","1.72%","0.2568","0.7395","0.8711","0.8938","-0.2332","-0.2286"],
 1151: ["39行→44行","29个关键数字","fails=0"],
}
summary = (base/"SUMMARY.md").read_text()
old = (base/"src/SUMMARY.md").read_text()
def rows(t): return sum(1 for l in t.splitlines() if l.startswith("| "))-1  # 减表头
fails = 0; total = 0
for item, toks in checks.items():
    text = src[item].read_text()
    for tok in toks:
        total += 1
        ok_src, ok_sum = tok in text, tok in summary
        print(f"CHECK{item} {tok} in_report={ok_src} in_summary={ok_sum}")
        if not (ok_src and ok_sum): fails += 1
for item in checks:
    present = f"| {item} |" in summary
    print(f"ROW{item} present={present}")
    if not present: fails += 1
print(f"ROWS old={rows(old)} new={rows(summary)}")
if not (rows(old)==44 and rows(summary)==49): fails += 1
formal = "正式过线候选：**0**" in summary and "正式过线仍为0（无）" in summary
print(f"FORMAL_PASS zero_stated={formal}")
if not formal: fails += 1
print(f"RESULT1156 checks={total} fails={fails} formal_pass=0 new_backtest=none")
sys.exit(1 if fails else 0)
