# 6023 三候选纸面腿数实查:实际读本机账本计数(路径写死本机路径,换机需改)
import csv, pathlib
BOOKS = [
    ("62", "/home/hatch/workspace/5611_task/paper_ledger.csv", "计入纸面计数"),
    ("548", "/home/hatch/workspace/5631_task/paper_ledger_548.csv", "counted_in_paper"),
    ("632", "/home/hatch/workspace/5631_task/paper_ledger_632.csv", "counted_in_paper"),
]
for name, path, col in BOOKS:
    p = pathlib.Path(path)
    if not p.exists():
        print(f"{name} MISSING {path} paper=未核实/30")
        continue
    lines = sum(1 for _ in p.open(encoding="utf-8-sig", newline=""))
    rows = list(csv.DictReader(p.open(encoding="utf-8-sig", newline="")))
    counted = 0
    for r in rows:
        try:
            counted += int(float((r.get(col) or "0").strip() or 0))
        except ValueError:
            pass
    statuses = sorted({(r.get("状态") or r.get("status") or "") for r in rows})
    print(f"{name} file={path} lines={lines} data_rows={len(rows)} counted_legs={counted} paper={counted}/30 statuses={statuses}")
print("HOLD: 62 PIT isST/amount缺口未核实补齐; 548 fin_bs最新2026-11-02待2027Q1新鲜披露; 632无已核实新鲜信号/披露时点; 解除条件无一满足,不回填")
print("formal_pass=0")
