import gzip,csv,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
def gap(r): return float(r["open"])/float(r["prev_close"])-1
def ret(r): return float(r["close"])/float(r["prev_close"])-1
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
w4="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
by={r["code"]:r for r in rows}
sub=sorted([(c,gap(by[c])) for c in w4 if 0.01<=gap(by[c])<0.03],key=lambda x:x[1])
print(f"W4=16 gap_1_3={len(sub)} share={len(sub)/16:.2%}")
for c,g in sub: print(c,f"{g*100:+.2f}%")
