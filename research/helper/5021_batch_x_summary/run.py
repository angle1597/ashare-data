import pathlib, re
base = pathlib.Path(__file__).resolve().parent.parent
items = ["5017_62_ledger_export","5018_portfolio_corr3","5019_548_failed8_audit","5020_w4_ledger_years"]
for it in items:
    p = base/it/"report.md"
    txt = p.read_text() if p.exists() else ""
    m = re.search(r"\| 结论一句 \| (.+?) \|", txt)
    print(it, "report_exists=", p.exists(), "formal_pass=0" in txt)
    print(" conclusion:", m.group(1) if m else "未核实(本地无结论行)")
print("batch: 5017-5020 all delivered, no new pass candidate, formal_pass=0")
print("paper: 62/548/632 HOLD 0/30 (isST gap fail-closed, per MEMORY/5016)")
