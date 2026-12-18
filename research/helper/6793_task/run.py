import csv,pathlib,collections
D=pathlib.Path.home()/"workspace/data-3y"
days=["20261214","20261215","20261216","20261217","20261218"]
sign={}
for d in days:
    for r in csv.DictReader(open(D/f"gap_{d}.csv")):
        pct=float(r["close"])/float(r["prev_close"])-1
        sign.setdefault(r["symbol"],[]).append(1 if pct>0 else -1 if pct<0 else 0)
streaks=[]
for s,v in sign.items():
    if len(v)<5 or v[-1]==0: continue
    n=1
    for x in reversed(v[:-1]):
        if x==v[-1]: n+=1
        else: break
    streaks.append(v[-1]*n)
c=collections.Counter(streaks)
print("n_streaked",len(streaks),"flat_or_missing",len(sign)-len(streaks))
for k in sorted(c): print(f"streak={k:+d} count={c[k]}")
print("note window_truncated_at_5d descriptive_only formal_pass=0")
