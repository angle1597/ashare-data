import pathlib, re, csv
src = pathlib.Path(__file__).with_name("source_125_report.md").read_text().splitlines()
rows=[]
for l in src:
    m=re.match(r"\| (\d+) \| (否-未核实|是) \|", l)
    if m: rows.append((int(m.group(1)), m.group(2)))
missing=[n for n,s in rows if s.startswith("否")]
# 分类依据: 变体=同一62冷门/W4执行口径; 非策略=汇总/清单/文献; 独立=需自有成本点
variant={30,31,32,33,35,54,65,66,67,68,76,89,90,93,111,113,117,119}
nonstrat={59,61,98,102,105,110,115}
out=[]
for n in missing:
    cls="62/W4变体-继承" if n in variant else ("非策略项-不适用" if n in nonstrat else "独立-仍未核实")
    out.append((n,cls))
from collections import Counter
print("125表行数",len(rows),"未核实",len(missing))
print(Counter(c for _,c in out))
for n,c in out: print(n,c)
with open(pathlib.Path(__file__).with_name("extract.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["item","class","breakeven"]); 
    for n,c in out: w.writerow([n,c,"未核实(继承62/W4者见98表,非独立测算)" if "继承" in c else "未核实"])
