import gzip,csv,pathlib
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
non=[r for r in rows if ret(r)>=0.098 and r["code"] not in w4]
vals=sorted(((amp(r),r["code"]) for r in non),reverse=True)
sel=[(v,c) for v,c in vals if v>=0.09]
for v,c in sel: print(c,f"{v:.4%}")
print(f"n={len(vals)} ge9={len(sel)} share={len(sel)/len(vals):.4%} max={sel[0][1]} {sel[0][0]:.4%} min_ge9={sel[-1][1]} {sel[-1][0]:.4%}")
