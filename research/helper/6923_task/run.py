import gzip,csv,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
ret=lambda r: float(r["close"])/float(r["prev_close"])-1
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
w4="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
by={r["code"]:r for r in rows}
import statistics
non=[r for r in rows if ret(r)>=0.098 and r["code"] not in w4]
wv=[float(by[c]["close"])/float(by[c]["open"])-1 for c in w4]
nv=[float(r["close"])/float(r["open"])-1 for r in non]
print(f"W4 n={len(wv)} median={statistics.median(wv):.4%} ge8={sum(v>=0.08 for v in wv)}")
print(f"nonW4 n={len(nv)} median={statistics.median(nv):.4%} ge8={sum(v>=0.08 for v in nv)}")
