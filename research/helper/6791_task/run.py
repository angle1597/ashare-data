import csv,pathlib,statistics
D=pathlib.Path.home()/"workspace/data-3y"
def load(d):
    return {r["symbol"]:r for r in csv.DictReader(open(D/f"gap_{d}.csv"))}
a,b=load("20261217"),load("20261218"); common=sorted(set(a)&set(b))
above=sum(float(b[s]["close"])>float(a[s]["high"]) for s in common)
below=sum(float(b[s]["close"])<float(a[s]["low"]) for s in common)
inside=len(common)-above-below
print(f"common={len(common)} close_above_prev_high={above} close_below_prev_low={below} inside_prev_range={inside}")
print(f"above_pct={above/len(common)*100:.2f}% below_pct={below/len(common)*100:.2f}%")
print("note descriptive_only isST_missing formal_pass=0")
