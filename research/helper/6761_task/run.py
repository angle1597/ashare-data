import csv, statistics, pathlib
D=pathlib.Path.home()/"workspace/data-3y"
def load(d):
    rows=list(csv.DictReader(open(D/f"gap_{d}.csv")))
    for r in rows:
        for k in ("open","high","low","close","prev_close"): r[k]=float(r[k])
        r["volume_shares"]=float(r["volume_shares"]); r["pct"]=r["close"]/r["prev_close"]-1
    return rows
DAYS=["20261214","20261215","20261216","20261217","20261218"]

for d in DAYS:
    rows=load(d); pos=[]; rng=[]
    for r in rows:
        if r["high"]>r["low"]: pos.append((r["close"]-r["low"])/(r["high"]-r["low"]))
        rng.append((r["high"]-r["low"])/r["prev_close"])
    pos.sort(); rng.sort()
    q=lambda a,p:a[int(p*(len(a)-1))]
    print(d,f"n={len(rows)} pos_n={len(pos)} pos_median={statistics.median(pos):.4f} pos_p10={q(pos,.1):.4f} pos_p90={q(pos,.9):.4f} pos_ge0.9={sum(x>=0.9 for x in pos)} pos_le0.1={sum(x<=0.1 for x in pos)} range_median_pct={statistics.median(rng)*100:.3f}% range_p90_pct={q(rng,.9)*100:.3f}%")
print("note descriptive_only formal_pass=0")
