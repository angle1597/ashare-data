import gzip,csv,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
gap=lambda r: float(r["open"])/float(r["prev_close"])-1
ret=lambda r: float(r["close"])/float(r["prev_close"])-1
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
w4="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
by={r["code"]:r for r in rows}
non=[r for r in rows if ret(r)>=0.098 and r["code"] not in w4]; tot=0
for lab,cond in [("<0",lambda g:g<0),("[0,3%)",lambda g:0<=g<0.03),("[3%,5%)",lambda g:0.03<=g<0.05),(">=5%",lambda g:g>=0.05)]:
    s=[r["code"] for r in non if cond(gap(r))]; tot+=len(s); print(lab,len(s),f"{len(s)/len(non):.2%}")
print(f"nonW4={len(non)} total={tot} match={tot==len(non)}")
