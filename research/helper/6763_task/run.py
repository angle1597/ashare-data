import csv, statistics, pathlib
D=pathlib.Path.home()/"workspace/data-3y"
def load(d):
    rows=list(csv.DictReader(open(D/f"gap_{d}.csv")))
    for r in rows:
        for k in ("open","high","low","close","prev_close"): r[k]=float(r[k])
        r["volume_shares"]=float(r["volume_shares"]); r["pct"]=r["close"]/r["prev_close"]-1
    return rows
DAYS=["20261214","20261215","20261216","20261217","20261218"]

prior={}
for d in DAYS[:4]:
    for r in load(d): prior.setdefault(r["symbol"],[]).append(r["volume_shares"])
rows=[r for r in load("20261218") if len(prior.get(r["symbol"],[]))==4 and statistics.median(prior[r["symbol"]])>0]
ratios=sorted(r["volume_shares"]/statistics.median(prior[r["symbol"]]) for r in rows)
q=lambda a,p:a[int(p*(len(a)-1))]
print(f"n={len(rows)} vol_ratio_median={statistics.median(ratios):.4f} p10={q(ratios,.1):.4f} p90={q(ratios,.9):.4f} ge2={sum(x>=2 for x in ratios)} ge3={sum(x>=3 for x in ratios)} le0.5={sum(x<=0.5 for x in ratios)}")
for lo,hi,label in [(-9,-0.05,"le-5%"),(-0.05,0,"-5~0%"),(0,0.05,"0~5%"),(0.05,9,"ge5%")]:
    sub=[r["volume_shares"]/statistics.median(prior[r["symbol"]]) for r in rows if lo<=r["pct"]<hi]
    print(label,f"n={len(sub)} vol_ratio_median={statistics.median(sub):.4f}" if sub else "n=0")
print("note amount_missing_volume_shares_only formal_pass=0")
