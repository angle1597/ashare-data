# 三线时序冻结:评分榜新版(09:05采集/09:27读) -> W4判定(09:25竞价后) -> 96项第3日(开盘段/收盘段)
lines=[
 ("scoreboard","09:05","当日版缺失或过期","HOLD该线,不借12-18版"),
 ("W4","09:25后","16只open缺任一","整批HOLD,分母16不删"),
 ("auc96_day3","开盘段后","开盘段资产缺失","不计日,HOLD该线"),
]
# 合成演练:任一线缺数据只HOLD该线
for missing in [None,"scoreboard","W4","auc96_day3"]:
    state={n:("HOLD" if n==missing else "RUN") for n,_,_,_ in lines}
    assert sum(v=="HOLD" for v in state.values())==(0 if missing is None else 1), state
    print(f"missing={missing} state={state}")
print("order=scoreboard>W4>auc96_day3 no_cross_hold=1 synthetic=4/4 formal_pass=0")
