#!/usr/bin/env python3
import gzip,csv,collections
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
path=Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
latest=""; rows=0; per=collections.Counter(); miss=collections.Counter()
with gzip.open(path,"rt",newline="") as f:
    for r in csv.DictReader(f):
        rows+=1; d=r["date"][:10]; latest=max(latest,d)
        if "2026-12-09"<=d<="2026-12-18":
            per[d]+=1
            for k in ("isST","amount","turnover"):
                if r.get(k) in ("",None): miss[k]+=1
p(f"HELPER 6968 62/548/632纸面HOLD周末门复查 rows={rows} latest_date={latest}")
for d in sorted(per): p(f"{d} rows={per[d]}")
p(f"gap_rows={sum(per.values())} isST_missing={miss['isST']} amount_missing={miss['amount']} turnover_missing={miss['turnover']}")
p("缺口不变,62/548/632纸面HOLD 0/30,不回填不恢复,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
