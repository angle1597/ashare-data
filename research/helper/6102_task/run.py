from pathlib import Path
p=Path.home()/"workspace/top20-10day-daily.md"
txt=p.read_text(encoding="utf-8",errors="replace") if p.exists() else ""
print("top20_file_exists",p.exists(),"lines",len(txt.splitlines()))
print("periods",[l for l in txt.splitlines() if l.startswith("## 2026")])
conds=["new_theme_ladder","capacity_first_board","trend_type","clarification_exclusion","sentiment_gate"]
for c in conds: print("prereg",c,"denominator=mainboard non-ST PIT pool on signal date; hit=condition true ex-ante; entry=T+1 executable (not sealed limit-up); gate=five-line + code-last-digit split-half both halves")
print("no backtest run in this task; no filter adopted")
print("formal_pass=0")
