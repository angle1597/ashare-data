#!/usr/bin/env python3
def judge(stamp, expected="2026-12-21", rows=50, lt60=42):
    if stamp!=expected:
        return {"state":"HOLD","exclusion_executed":False,"w4_denominator":16,"reason":f"stale stamp={stamp}"}
    return {"state":"RUN","exclusion_executed":True,"w4_denominator":16,"reason":""}
cases=[("2026-12-18","HOLD",False),("2026-12-16","HOLD",False),("2026-12-21","RUN",True),(None,"HOLD",False)]
for stamp,state,exe in cases:
    r=judge(stamp)
    assert r["state"]==state and r["exclusion_executed"]==exe and r["w4_denominator"]==16, r
lines=["HELPER 6992 评分榜stale判定演练","合成4/4 日期戳12-18冒充12-21整版HOLD",
 "排除线不执行 W4分母16不变 不借旧版 formal_pass=0"]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
