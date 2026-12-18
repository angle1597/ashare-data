import gzip,csv,pathlib,statistics
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
ret=lambda r: float(r["close"])/float(r["prev_close"])-1
amp=lambda r:(float(r["high"])-float(r["low"]))/float(r["prev_close"])
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
w4="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
by={r["code"]:r for r in rows}
pool=[r for r in rows if ret(r)>=0.098]
sub=[r for r in pool if r["code"] not in w4]
vals=sorted(((amp(r),r["code"]) for r in sub if amp(r)<0.09),reverse=True)
for v,c in vals: print(c,f"{v:.4%}")
nv=[v for v,c in vals]
print(f"sub_n={len(sub)} lt9={len(nv)} share={len(nv)/len(sub):.4%} median={statistics.median(nv):.4%} min={min(nv):.4%} max={max(nv):.4%} ge9={len(sub)-len(nv)}")
