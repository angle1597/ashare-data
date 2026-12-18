import datetime
rate=87/225; need=50; days=need/rate
print(f"band_rate {rate:.4f}/day (6512: 87 band / 225 entry days, 2026 isST-complete) days_to_50 {days:.1f} trading days")
print("monthly band 2026-01..12: 1,2,6,10,2,9,19,14,2,3,16,3 (6512) - rate is clustered, 129d is mean-rate estimate only")
# weekday-only projection from hypothetical isST resolution dates (holidays unverified)
for start in [datetime.date(2026,12,21),datetime.date(2027,1,4),datetime.date(2027,4,1)]:
    d=start; n=0
    while n<130:
        d+=datetime.timedelta(days=1)
        if d.weekday()<5: n+=1
    print(f"if_isST_resolved {start} +130 weekdays -> {d} (holidays unverified, actual later)")
print("judge: do NOT lower 50 threshold - at 0.387/day even 30 needs ~78 trading days and widens CI on a decayed/failed-split-half line (W4 observation only); keep 50, judge when reached, no parameter change")
print("verdict: W4判别50笔按0.387笔/日需约129交易日且自isST解封起算不降门槛,formal_pass=0")
print("formal_pass=0")
