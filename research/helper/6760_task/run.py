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
    rows=load(d); pcts=sorted(r["pct"] for r in rows)
    up=sum(p>0 for p in pcts); dn=sum(p<0 for p in pcts); flat=len(pcts)-up-dn
    print(d,f"n={len(rows)} up={up} down={dn} flat={flat} median_pct={statistics.median(pcts)*100:.3f}% mean_pct={statistics.mean(pcts)*100:.3f}% ge9.8={sum(p>=0.098 for p in pcts)} le-9.8={sum(p<=-0.098 for p in pcts)} ge5={sum(p>=0.05 for p in pcts)} le-5={sum(p<=-0.05 for p in pcts)} vol_sum={sum(r['volume_shares'] for r in rows):.0f}")
print("note isST_missing_fail_closed seal_identity_unverified formal_pass=0")
