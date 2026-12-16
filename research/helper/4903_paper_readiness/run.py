#!/usr/bin/env python3
"""4903 paper readiness: file existence / row counts only. No new returns, no rule change."""
import csv, pathlib
W=pathlib.Path.home()/"workspace"
def info(p):
    p=pathlib.Path(p)
    if not p.exists(): return f"MISSING {p}"
    if p.is_dir(): return f"DIR {p} entries={len(list(p.iterdir()))} {sorted(x.name for x in p.iterdir())[:20]}"
    lines=p.read_text(errors='ignore').splitlines()
    return f"FILE {p} bytes={p.stat().st_size} lines={len(lines)} head={lines[:2]}"
checks=[
 W/"topic-qturn-lowcold.md", W/"topic-bidincseq-lowcold.md",
 W/"topic-paper-hold-datagate-20261216.md",
 W/"goals/goal-4/hidden_files/paper-548/SPEC.md",
 W/"goals/goal-4/hidden_files/paper-548/ledger.csv",
 W/"goals/goal-4/hidden_files/paper-62", W/"goals/goal-4/hidden_files/paper-632",
 W/"goals/goal-4/hidden_files/paper-548",
 W/"data-3y/manifest.md", W/"data-3y/gap_20261214.csv", W/"data-3y/gap_20261215.csv",
]
for c in checks: print(info(c))
# ledger data rows (exclude header)
for name,p in [("548",W/"goals/goal-4/hidden_files/paper-548/ledger.csv")]:
    if p.exists():
        rows=list(csv.reader(open(p))); print(f"ledger_{name}_total_rows={len(rows)} data_rows={max(0,len(rows)-1)} header={rows[0] if rows else []}")
# gap headers / row counts
for d in ["20261214","20261215"]:
    p=W/f"data-3y/gap_{d}.csv"
    if p.exists():
        with open(p) as f:
            r=csv.reader(f); h=next(r,[]); n=sum(1 for _ in r)
        print(f"gap_{d} header={h} data_rows={n} has_isST={'isST' in h} has_amount={'amount' in h}")
# keyword presence in source reports (frozen kill rule / paper status)
for label,p in [("548_report",W/"topic-qturn-lowcold.md"),("632_report",W/"topic-bidincseq-lowcold.md"),("548_SPEC",W/"goals/goal-4/hidden_files/paper-548/SPEC.md"),("datagate",W/"topic-paper-hold-datagate-20261216.md")]:
    if p.exists():
        t=p.read_text(errors='ignore')
        for kw in ["0.15%","30腿","0/30","纸面only","HOLD","isST"]:
            if kw in t: print(f"kw {label} contains {kw}")
print("formal_pass=0")
print("conclusion: readiness check only; no new backtest")
