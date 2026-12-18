import gzip,csv,pathlib
P=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt") as f:
    for r in csv.DictReader(f):
        if r["date"]=="2026-12-18": rows.append(r)
gap=lambda r: float(r["open"])/float(r["prev_close"])-1
ret=lambda r: float(r["close"])/float(r["prev_close"])-1
print(f"rows={len(rows)} isST_missing={sum(1 for r in rows if r['isST'] in ('','None'))}")
big=[r for r in rows if ret(r)>=0.098]; tot=0
for lab,cond in [("<0",lambda g:g<0),("[0,3%)",lambda g:0<=g<0.03),("[3%,5%)",lambda g:0.03<=g<0.05),(">=5%",lambda g:g>=0.05)]:
    s=[r["code"] for r in big if cond(gap(r))]; tot+=len(s); print(lab,len(s),f"{len(s)/len(big):.2%}")
print(f"big={len(big)} total={tot} match={tot==len(big)}")
