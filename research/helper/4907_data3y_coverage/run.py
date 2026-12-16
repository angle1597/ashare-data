#!/usr/bin/env python3
"""HELPER 4907: data-3y coverage audit by year (continuing 4901). Coverage only, no backfill, no returns."""
import csv, gzip, hashlib, collections, os
P=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
MISS={"","na","nan","none","null","n/a","--"}
def miss(v): return v is None or str(v).strip().lower() in MISS
h=hashlib.sha256()
with open(P,'rb') as f:
    for c in iter(lambda:f.read(1<<20),b""): h.update(c)
print(f"file={P}\nbytes={os.path.getsize(P)} sha256={h.hexdigest()}")
years={}
total=0; dmin=None; dmax=None; dup=collections.Counter()
# dup check via set of (date,symbol) may be memory heavy but 2.3M ok
seen=set(); dupn=0
with gzip.open(P,'rt',newline='') as f:
    r=csv.DictReader(f); print("columns="+",".join(r.fieldnames))
    for row in r:
        total+=1; d=row['date']; y=d[:4]
        dmin=d if dmin is None or d<dmin else dmin
        dmax=d if dmax is None or d>dmax else dmax
        k=(d,row['symbol'])
        if k in seen: dupn+=1
        else: seen.add(k)
        s=years.setdefault(y,dict(rows=0,codes=set(),dates=set(),isST=0,amount=0,turnover=0,close=0,volume=0,isST1=0,src=collections.Counter()))
        s['rows']+=1; s['codes'].add(row['code']); s['dates'].add(d); s['src'][row.get('source','')]+=1
        for col in ('isST','amount','turnover','close','volume'):
            if miss(row.get(col)): s[col]+=1
        if not miss(row.get('isST')) and str(row['isST']).strip() in ('1','1.0','True','true'): s['isST1']+=1
print(f"total_rows={total} date_range={dmin}..{dmax} dup_date_symbol={dupn}")
print("year rows uniq_codes trading_days miss_isST miss_isST_pct miss_amount miss_amount_pct miss_turnover miss_turnover_pct miss_close miss_close_pct miss_volume isST1 date_min date_max sources")
tot={k:0 for k in ('rows','isST','amount','turnover','close','volume','isST1')}
allcodes=set(); alldates=set()
for y in sorted(years):
    s=years[y]; allcodes|=s['codes']; alldates|=s['dates']
    for k in tot: tot[k]+=s[k]
    pct=lambda n: f"{100*n/s['rows']:.4f}" if s['rows'] else "NA"
    print(f"{y} {s['rows']} {len(s['codes'])} {len(s['dates'])} {s['isST']} {pct(s['isST'])} {s['amount']} {pct(s['amount'])} {s['turnover']} {pct(s['turnover'])} {s['close']} {pct(s['close'])} {s['volume']} {s['isST1']} {min(s['dates'])} {max(s['dates'])} {dict(s['src'])}")
pct=lambda n: f"{100*n/tot['rows']:.4f}"
print(f"ALL {tot['rows']} {len(allcodes)} {len(alldates)} {tot['isST']} {pct(tot['isST'])} {tot['amount']} {pct(tot['amount'])} {tot['turnover']} {pct(tot['turnover'])} {tot['close']} {pct(tot['close'])} {tot['volume']} {tot['isST1']} {dmin} {dmax}")
# gap verdict: 2026 isST missing >0 means gap not cleared (4901 window)
gap = years.get('2026',{}).get('isST',0)>0
print(f"gap_cleared={not gap}")
print("conclusion=" + ("gap NOT cleared; 62/548/632 paper HOLD continues (fail-closed)" if gap else "gap cleared"))
print("formal_pass=0")
assert total==tot['rows'] and dupn==0
assert sum(s['rows'] for s in years.values())==total
print("ALL_ASSERTIONS=PASS")
