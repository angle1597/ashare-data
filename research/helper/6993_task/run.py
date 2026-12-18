#!/usr/bin/env python3
def day3(open_ok, close_state):
    # 收盘段状态单列字段；缺失只标注，不改计日、不作废开盘段
    count = 3 if open_ok else 2
    return {"count_20":count,"open_segment":"OK" if open_ok else "HOLD",
            "close_segment_state":close_state,"close_missing_invalidates_open":False}
cases=[(True,"MISSING",3),(True,"OK",3),(False,"MISSING",2),(False,"OK",2)]
for ok,cs,exp in cases:
    r=day3(ok,cs)
    assert r["count_20"]==exp and r["close_segment_state"]==cs and not r["close_missing_invalidates_open"], r
lines=["HELPER 6993 96项收盘段缺失标注口径冻结","合成4/4 close_segment_state单列字段",
 "收盘段缺失只标注不改计日不作废开盘段 formal_pass=0"]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
