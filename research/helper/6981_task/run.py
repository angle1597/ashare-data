#!/usr/bin/env python3
import gzip,csv
from pathlib import Path
codes="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
path=Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
latest=""; close={}
with gzip.open(path,"rt",newline="") as f:
    for r in csv.DictReader(f):
        d=r["date"][:10]; latest=max(latest,d)
        if d=="2026-12-18" and r["code"] in codes and r["close"]: close[r["code"]]=r["close"]
print(f"latest_date={latest} close1218_present={len(close)}/16")
for c in codes: print(f"{c} close1218={close.get(c,'MISSING')}")
# synthetic HOLD rule drill
def exit_state(closes1222):
    return "RUN" if len(closes1222)==16 and all(closes1222.values()) else "HOLD_no_substitute_price"
cases=[({c:1.0 for c in codes},"RUN"),({c:1.0 for c in codes[:15]},"HOLD_no_substitute_price"),({**{c:1.0 for c in codes},codes[0]:""},"HOLD_no_substitute_price")]
ok=sum(exit_state(c)==e for c,e in cases)
print(f"synthetic={ok}/{len(cases)} close1222_missing_any=HOLD open_high_prevclose_substitute=forbidden formal_pass=0")
assert ok==len(cases) and len(close)==16
