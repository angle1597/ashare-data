import csv, statistics, pathlib
D=pathlib.Path.home()/"workspace/data-3y"
def load(d):
    rows=list(csv.DictReader(open(D/f"gap_{d}.csv")))
    for r in rows:
        for k in ("open","high","low","close","prev_close"): r[k]=float(r[k])
        r["volume_shares"]=float(r["volume_shares"]); r["pct"]=r["close"]/r["prev_close"]-1
    return rows
DAYS=["20261214","20261215","20261216","20261217","20261218"]

first={r["symbol"]:r for r in load("20261214")}; last={r["symbol"]:r for r in load("20261218")}
common_syms=sorted(set(first)&set(last))
rets=sorted(((last[s]["close"]/first[s]["prev_close"]-1,s) for s in common_syms),reverse=True)
print(f"common={len(common_syms)} median_5d={statistics.median([x[0] for x in rets])*100:.3f}% ge50={sum(x[0]>=0.5 for x in rets)} ge30={sum(x[0]>=0.3 for x in rets)} le-20={sum(x[0]<=-0.2 for x in rets)}")
for i,(ret,s) in enumerate(rets[:30],1):
    print(f"top{i} {s} ret5d={ret*100:.2f}% pct1218={last[s]['pct']*100:.2f}% close={last[s]['close']:.3f}")
top30=[s for _,s in rets[:30]]
print(f"top30_pct1218_median={statistics.median([last[s]['pct'] for s in top30])*100:.3f}% top30_down1218={sum(last[s]['pct']<0 for s in top30)} top30_ge9.8_1218={sum(last[s]['pct']>=0.098 for s in top30)}")
print("note names_unverified isST_missing chase_not_recommended formal_pass=0")
