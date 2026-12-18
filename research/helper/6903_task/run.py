import gzip,csv,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
def gap(r): return float(r["open"])/float(r["prev_close"])-1
def ret(r): return float(r["close"])/float(r["prev_close"])-1
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
small=[r for r in rows if ret(r)<=-0.098]
sub=sorted([(r["code"],gap(r),ret(r)) for r in small if -0.098<gap(r)<=-0.03],key=lambda x:x[1])
print(f"small={len(small)} gap_mid={len(sub)} share={len(sub)/len(small):.2%}")
for c,g,t in sub: print(c,f"gap{g*100:+.2f}%",f"ret{t*100:+.2f}%")
