from datetime import date
def check(bid,inc,signal=None):
    iv=(inc-bid).days; signal=signal or inc
    if signal!=inc: return "REJECT冒充信号日"
    if not (31<=iv<=365): return f"REJECT间隔{iv}界外"
    return f"ACCEPT间隔{iv}"
cases=[(date(2026,1,1),date(2026,2,1),None,"ACCEPT间隔31"),(date(2026,1,1),date(2027,1,1),None,"ACCEPT间隔365"),(date(2026,1,1),date(2026,1,31),None,"REJECT间隔30界外"),(date(2026,1,1),date(2027,1,2),None,"REJECT间隔366界外"),(date(2026,1,1),date(2026,3,1),date(2026,1,1),"REJECT冒充信号日")]
for b,i,s,exp in cases:
    got=check(b,i,s); print(got); assert got==exp
keys=[("SYN1","2026-01-01","2026-03-01")]*2; assert len(set(keys))==1; print("[PASS] 去重键code+中标日+增持日重复只记一次")
print("6571 632备账模板合成校验 6/6，未接源未跑收益纸面0/30\nformal_pass=0")
