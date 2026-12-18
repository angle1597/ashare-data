#!/usr/bin/env python3
def net(entry, close):
    if entry is None or close is None or entry<=0:
        return None  # 缺任一价整批HOLD，禁替代价
    return close/entry-1-0.005
cases=[(10.0,10.5,0.045),(10.0,9.7,-0.035),(None,10.5,None),(10.0,None,None)]
for e,c,exp in cases:
    got=net(e,c)
    assert (got is None and exp is None) or abs(got-exp)<1e-12, (e,c,got,exp)
# 整批判定：任一触发笔缺价 -> 整批HOLD，不对剩余笔先算收益冒充整批
batch=[net(10,10.5),net(None,9.0)]
state="HOLD" if any(x is None for x in batch) else "RUN"
assert state=="HOLD"
lines=["HELPER 6991 W4收益复算口径冻结","net=close_1222/entry_1221-1-0.5% 合成4/4",
 "缺entry或close任一价整批HOLD禁open/high/昨收替代价 formal_pass=0"]
print("\n".join(lines))
from pathlib import Path
(Path(__file__).parent/"output.txt").write_text("\n".join(lines)+"\n")
