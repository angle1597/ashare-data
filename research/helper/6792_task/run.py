import csv,pathlib,statistics
D=pathlib.Path.home()/"workspace/data-3y"
rows=list(csv.DictReader(open(D/"gap_20261218.csv")))
hi=sorted(float(r["high"])/float(r["prev_close"])-1 for r in rows)
lo=sorted(float(r["low"])/float(r["prev_close"])-1 for r in rows)
def q(x,p): return x[min(len(x)-1,int(p*len(x)))]
print(f"n={len(rows)} high_median={statistics.median(hi)*100:.3f}% high_p90={q(hi,0.9)*100:.3f}% high_ge9.8={sum(x>=0.098 for x in hi)}")
print(f"low_median={statistics.median(lo)*100:.3f}% low_p10={q(lo,0.1)*100:.3f}% low_le-9.8={sum(x<=-0.098 for x in lo)} low_le-5={sum(x<=-0.05 for x in lo)}")
print("note seal_identity_unverified isST_missing formal_pass=0")
