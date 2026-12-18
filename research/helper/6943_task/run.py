import gzip,csv,pathlib,statistics
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
ret=lambda r: float(r["close"])/float(r["prev_close"])-1
pos=lambda r: None if float(r["high"])==float(r["low"]) else (float(r["close"])-float(r["low"]))/(float(r["high"])-float(r["low"]))
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
w4="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
by={r["code"]:r for r in rows}
pool=[r for r in rows if ret(r)>=0.098]
def show(sub,label):
    vals=[(pos(r),r["code"]) for r in sub]
    ok=sorted([(v,c) for v,c in vals if v is not None],reverse=True)
    none=[c for v,c in vals if v is None]
    for v,c in ok: print(c,f"{v:.4f}")
    for c in none: print(c,"unverified_high_eq_low")
    nv=[v for v,c in ok]
    print(f"{label}_n={len(sub)} ok={len(ok)} unverified={len(none)} {none} median={statistics.median(nv):.4f} min={min(nv):.4f} max={max(nv):.4f} ge0.9={sum(v>=0.9 for v in nv)} eq1={sum(v==1 for v in nv)}")
    return nv,none
a,_=show([by[c] for c in w4],"w4")
b,none=show([r for r in pool if r["code"] not in w4],"nonw4")
print(f"contrast w4_median={statistics.median(a):.4f} w4_ge0.9={sum(v>=0.9 for v in a)}/{len(a)} nonw4_median={statistics.median(b):.4f} nonw4_ge0.9={sum(v>=0.9 for v in b)}/{len(b)} nonw4_unverified={none}")
