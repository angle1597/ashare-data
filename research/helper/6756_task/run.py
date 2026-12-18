#!/usr/bin/env python3
"""6756 gap增量与主文件2026-12-18行逐字段对账
机制: 增量落盘须与原始增量一致, 防追加错位/字段错位/重复遗漏.
"""
import csv, gzip, collections, math

GAP="~/workspace/data-3y/gap_20261218.csv".replace("~","/home/hatch")
MAIN="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
DATE="2026-12-18"
TOL=1e-9

print("=== 6756 gap vs main 2026-12-18 对账 ===")
print(f"gap={GAP}")
print(f"main={MAIN} date={DATE} tol={TOL}")

# gap
gap={}
gap_dup=0; gap_dates=collections.Counter()
with open(GAP, newline='') as f:
    r=csv.DictReader(f)
    print("gap columns:", r.fieldnames)
    for row in r:
        gap_dates[row['date']]+=1
        s=row['symbol']
        if s in gap: gap_dup+=1
        gap[s]=row
print(f"funnel gap_rows={sum(gap_dates.values())} gap_dates={dict(gap_dates)} gap_unique_symbol={len(gap)} gap_dup_symbol={gap_dup}")

# main filtered
main={}
main_dup=0; main_total=0; main_dates_target=0
source_dist=collections.Counter()
with gzip.open(MAIN,'rt',newline='') as f:
    r=csv.DictReader(f)
    print("main columns:", r.fieldnames)
    for row in r:
        main_total+=1
        if row['date']!=DATE: continue
        main_dates_target+=1
        source_dist[row['source']]+=1
        s=row['symbol']
        if s in main: main_dup+=1
        main[s]=row
print(f"funnel main_total_rows={main_total} main_{DATE}_rows={main_dates_target} main_unique_symbol={len(main)} main_dup_symbol={main_dup}")
print(f"main source分布({DATE}): {dict(source_dist)}")

gap_set=set(gap); main_set=set(main)
only_gap=sorted(gap_set-main_set); only_main=sorted(main_set-gap_set); both=sorted(gap_set&main_set)
print(f"funnel both={len(both)} only_gap={len(only_gap)} only_main={len(only_main)}")
print(f"only_gap_sample={only_gap[:20]}")
print(f"only_main_sample={only_main[:20]}")

# field compare
fields=[('open','open'),('high','high'),('low','low'),('close','close'),('prev_close','prev_close'),('volume_shares','volume')]
mismatch={g:0 for g,_ in fields}
mismatch_examples={g:[] for g,_ in fields}
missing={g:0 for g,_ in fields}
for s in both:
    for gf,mf in fields:
        gv=gap[s].get(gf,''); mv=main[s].get(mf,'')
        if gv=='' or mv=='' or gv is None or mv is None:
            missing[gf]+=1
            if len(mismatch_examples[gf])<5: mismatch_examples[gf].append((s,gv,mv,'missing'))
            continue
        try:
            if abs(float(gv)-float(mv))>TOL:
                mismatch[gf]+=1
                if len(mismatch_examples[gf])<5: mismatch_examples[gf].append((s,gv,mv))
        except ValueError:
            mismatch[gf]+=1
            if len(mismatch_examples[gf])<5: mismatch_examples[gf].append((s,gv,mv,'non-numeric'))

for gf,_ in fields:
    print(f"field {gf}: mismatch={mismatch[gf]}/{len(both)} missing={missing[gf]} examples={mismatch_examples[gf]}")

total_mismatch=sum(mismatch.values())+sum(missing.values())
print(f"total_field_mismatch={total_mismatch}")
# extra main fields completeness on both
for mf in ['amount','isST','turnover']:
    miss=sum(1 for s in both if main[s].get(mf,'') in ('',None))
    print(f"main_extra {mf}: missing_in_both={miss}/{len(both)}")
# code vs symbol consistency in main target
code_mismatch=sum(1 for s,row in main.items() if not s.endswith(str(row['code']).zfill(6)))
print(f"main code/symbol suffix mismatch={code_mismatch}/{len(main)}")

print("formal_pass=0")
print("结论: 见 report.md (对账类, 非策略过线候选)")
