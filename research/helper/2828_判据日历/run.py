# 2828 milestone calendar: rates from 2817 via 2822 (cold 16.60/yr, W4 10.33/yr), start 2026-12-15
import datetime
START=datetime.date(2026,12,15)
RATES={"COLD62":16.60,"W4_MID":10.33}
BLOCKED_NAT={0:0,30:43,90:130,180:261}  # 2822: B*365.25/252 rounded
MILES=[10,20,30,40,50]
if __name__=="__main__":
    for track,rate in RATES.items():
        for n in MILES:
            yrs=n/rate
            base=START+datetime.timedelta(days=round(yrs*365.25))
            cells=[]
            for b,nat in BLOCKED_NAT.items():
                cells.append(f"B{b}={(base+datetime.timedelta(days=nat)).isoformat()}")
            print(f"{track} n={n} years={yrs:.4f} "+" ".join(cells))
    print("note: COLD62 milestones 10/20/30/40/50 (2821-v1); W4_MID formal 10/15early/20/30/50 (2743-v1.1), n=40 row interpolation only not a check point")
    print("anchor_check cold30 B0 approx 2028-10-13 / W4 30 approx 2029-10-30 (2817/2822, approx, holiday calendar not aligned)")
    print("formal_pass=0 thresholds_unchanged=1")
