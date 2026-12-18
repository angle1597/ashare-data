import datetime
holidays={datetime.date(2027,1,1)}
d=datetime.date(2026,12,18); n=2; rows=[]
while n<20:
    d+=datetime.timedelta(days=1)
    if d.weekday()<5 and d not in holidays:
        n+=1; rows.append((n,d.isoformat(),d.strftime("%a")))
for r in rows: print(r)
print("earliest_20th",rows[-1][1],"holiday_removed=2027-01-01(Fri) formal_pass=0")
