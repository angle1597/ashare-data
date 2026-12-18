#!/usr/bin/env python3
"""6752 isST缺口25526复算: 2026-12-09~12-18主板日线isST空值行数,核对6711结论25526(22336+3190)"""
import gzip, csv, collections
P="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=collections.Counter(); nulls=collections.Counter(); empty_amt=collections.Counter(); empty_to=collections.Counter()
maxd=""; total=0; cols=None
with gzip.open(P,'rt',encoding='utf-8',errors='replace') as f:
    r=csv.DictReader(f); cols=r.fieldnames
    for row in r:
        total+=1; d=row['date']
        if d>maxd: maxd=d
        if '2026-12-09'<=d<='2026-12-18':
            rows[d]+=1
            if row['isST'] is None or str(row['isST']).strip()=='':
                nulls[d]+=1
            if str(row.get('amount') or '').strip()=='': empty_amt[d]+=1
            if str(row.get('turnover') or '').strip()=='': empty_to[d]+=1
print(f"cols={cols}")
print(f"total_rows={total} max_date={maxd}")
print("date rows isST_null amount_empty turnover_empty")
s_rows=s_null=0
for d in sorted(rows):
    print(f"{d} {rows[d]} {nulls[d]} {empty_amt[d]} {empty_to[d]}")
    s_rows+=rows[d]; s_null+=nulls[d]
print(f"TOTAL_2026-12-09_12-18 rows={s_rows} isST_null={s_null}")
# split
pre=sum(v for d,v in nulls.items() if d<='2026-12-17')
d18=nulls.get('2026-12-18',0)
print(f"isST_null_12-09_to_12-17={pre} (6711前值22336 diff={pre-22336})")
print(f"isST_null_12-18={d18} (6711值3190 diff={d18-3190})")
print(f"isST_null_total={s_null} (6711值25526 diff={s_null-25526})")
print(f"match_25526={s_null==25526}")
print("formal_pass=0 paper_HOLD_0/30")
