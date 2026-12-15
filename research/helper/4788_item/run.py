# 4788 62快照canonical建置决策清单预注册(续4783):只预注册不创建不改cron,纸面0/30
# 为何可能10日涨50%:62冷票burst日变体为纸面候选,名称快照是点时isST等价验证前提;无快照则纸面无法入账,更谈不上验证10日涨50%——本项只冻结建置决策,不测收益。
# 三项待批:目录创建/08:30调度/失败告警;验收顺序冻结,任一未批=不建置,HOLD。
steps=[
 ("S1_目录创建","research/helper/下canonical目录(路径待批定名)","待批","目录存在且命名合4773规格"),
 ("S2_08:30调度","每交易日08:30采集(09:25前落盘)","待批","连续3交易日盘前落盘"),
 ("S3_失败告警","采集失败/迟到/覆盖不足当日告警","待批","合成失败例触发告警"),
]
order=["S1","S2","S3"]
print("[4788] why_10d50: snapshot is point-in-time isST equivalence prerequisite for 62 paper; no snapshot=no paper ledger, no return test here")
for s in steps: print(f"[step] {s[0]} action={s[1]} status={s[2]} accept={s[3]}")
# 合成判定: 三项全批且按序验收才可建置; 缺一/乱序=HOLD
def judge(approved,accepted_in_order):
    return "BUILD_ALLOWED" if approved==3 and accepted_in_order else "HOLD"
cases=[("none_approved",0,False),("dir_only",1,False),("all_approved_out_of_order",3,False),("all_approved_in_order",3,True)]
for name,a,o in cases: print(f"[case_{name}] approved={a}/3 in_order={o} verdict={judge(a,o)}")
print(f"[4788_real] approved=0/3 built=0 cron_changed=0 paper=0/30 verdict=HOLD")
print("[verdict] preregistration only, no build, no cron change, not a passing candidate, no split-half. formal_pass=0 trial=0")
