import gzip,csv,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
def gap(r): return float(r["open"])/float(r["prev_close"])-1
def ret(r): return float(r["close"])/float(r["prev_close"])-1
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
big=[r for r in rows if ret(r)>=0.098]
sub=sorted([(r["code"],gap(r)) for r in big if 0.03<=gap(r)<0.05],key=lambda x:-x[1])
print(f"big={len(big)} gap_3_5={len(sub)} share={len(sub)/len(big):.2%}")
for c,g in sub: print(c,f"{g*100:+.2f}%")
