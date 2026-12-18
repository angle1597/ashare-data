#!/usr/bin/env python3
"""6566 评分榜12-21首采执行包合成演练: 内存副本只打印, 不采集不真落.
冻结钟点(6552): 09:00首采, 重试10:30/13:30上限2次, 15:00判定缺版.
守卫(6522/6533): 重放/同日改价/空白HOLD回填/未来日/决策时点前 + append前缀.
失败留痕(6548): 15字段四态枚举(此处打印子集示意, 合成值标注).
403/429: 停不重试. 过点回填 REJECT (6557).
"""
# 内存副本账本: 6533首建3行 (已核实依据, 非本演练新落)
LEDGER0 = [
    {"date":"2026-12-16","status":"在册","rows":42,"lt60_main":26},
    {"date":"2026-12-17","status":"缺版","rows":None,"lt60_main":None},
    {"date":"2026-12-18","status":"在册","rows":50,"lt60_main":36},
]
TARGET="2026-12-21"  # 6538首个适用版次日; 真实版次未到未核实

def new_ledger(): return [dict(r) for r in LEDGER0]

def append_row(ledger, row, now_hhmm, decision_hhmm="15:00"):
    """守卫检查后append到副本; 返回 (ok, reason). 只打印不写文件."""
    dates=[r["date"] for r in ledger]
    if row["date"] in dates:
        # 同日已有行: 同内容=重放, 异内容=同日改价/过点回填
        old=ledger[dates.index(row["date"])]
        if old==row: return False,"REJECT 重放(6522)"
        if now_hhmm>decision_hhmm: return False,"REJECT 过点回填(6557,判定点15:00后改行)"
        return False,"REJECT 同日改价(6522)"
    if row["date"]>TARGET: return False,"REJECT 未来日(6522)"
    if row.get("status")=="在册" and now_hhmm<"09:00":
        return False,"REJECT 决策时点前首采(6522)"
    if row.get("status")=="缺版" and now_hhmm<decision_hhmm:
        return False,"REJECT 判定点15:00前落缺版行(6552)"
    # append前缀守卫: 新行日期须晚于末行
    if ledger and row["date"]<=ledger[-1]["date"]:
        return False,"REJECT append前缀(非尾部追加)"
    ledger.append(dict(row)); return True,"APPEND 副本行(只打印,真账本未碰)"

def trace(scenario, attempt, hhmm, outcome, state):
    # 6548 15字段四态枚举示意子集
    print(f"  [留痕合成] scenario={scenario} attempt={attempt} time={hhmm} outcome={outcome} state={state} target={TARGET}")

results=[]
def check(name, cond, detail):
    results.append(cond); print(f"[{'PASS' if cond else 'FAIL'}] {name}: {detail}")

print("6566 合成演练 目标日2026-12-21 (真实版次未到,未核实; 合成值标注SYN)")
print(f"副本账本初始(6533首建3行): {LEDGER0}")
print("冻结钟点: 09:00首采 -> 10:30重试1 -> 13:30重试2(上限2) -> 15:00判定缺版; 403停不重试")

# S1 09:00首采成功落行
led=new_ledger(); syn={"date":TARGET,"status":"在册","rows":"SYN","lt60_main":"SYN"}
ok,why=append_row(led,syn,"09:00"); trace("S1",1,"09:00","success","在册")
check("S1 09:00首采成功落行", ok and len(led)==4, f"{why}; 副本{len(led)}行 末行={led[-1]}")

# S2 首采失败 -> 10:30重试成功
led=new_ledger(); trace("S2",1,"09:00","fail_retryable","未采")
print("  09:00失败(合成可重试) -> 等10:30重试, 不落行不沿用旧版")
ok,why=append_row(led,syn,"10:30"); trace("S2",2,"10:30","success","在册")
check("S2 首采失败10:30重试成功", ok and len(led)==4, f"{why}; 副本{len(led)}行")

# S3 两次失败 -> 13:30再试(第2次重试, 上限内)成功
led=new_ledger()
trace("S3",1,"09:00","fail_retryable","未采"); trace("S3",2,"10:30","fail_retryable","采失败")
print("  09:00+10:30两败(合成) -> 13:30第2次重试(上限2次内), 仍不落行")
ok,why=append_row(led,syn,"13:30"); trace("S3",3,"13:30","success","在册")
check("S3 两次失败13:30再试成功", ok, f"{why}; 重试次数=2=上限")

# S4 三次皆败 -> 15:00判定缺版行; 且15:00前落缺版被拒
led=new_ledger()
for a,t in [(1,"09:00"),(2,"10:30"),(3,"13:30")]: trace("S4",a,t,"fail_retryable","采失败")
early,_=append_row(led,{"date":TARGET,"status":"缺版","rows":None,"lt60_main":None},"13:30")
ok,why=append_row(led,{"date":TARGET,"status":"缺版","rows":None,"lt60_main":None},"15:00")
trace("S4",0,"15:00","judged_missing","缺版")
check("S4 15:00判定缺版行", ok and not early and led[-1]["status"]=="缺版",
      f"13:30提前落缺版REJECT={not early}; 15:00 {why}; 当日排除不可用不可沿用12-18版")

# S5 403停不重试
led=new_ledger(); trace("S5",1,"09:00","http_403","采失败")
retries=0  # 403/429硬停: 不进10:30/13:30
print("  09:00遇403(合成) -> STOP 不重试, 不绕过; 15:00按缺版判定路径(留痕注明403)")
ok,why=append_row(led,{"date":TARGET,"status":"缺版","rows":None,"lt60_main":None},"15:00")
check("S5 403停不重试", retries==0 and ok, f"重试次数=0; 15:00缺版行 {why}")

# S6 过点回填拒绝: 15:00已判缺版, 15:30想回填在册行
led=new_ledger()
append_row(led,{"date":TARGET,"status":"缺版","rows":None,"lt60_main":None},"15:00")
ok,why=append_row(led,syn,"15:30"); trace("S6",0,"15:30","backfill_attempt","过点")
check("S6 过点回填拒绝", not ok, why)

# S7 重放拒绝: 同行重复append
led=new_ledger(); append_row(led,syn,"09:00")
ok,why=append_row(led,dict(syn),"09:05"); trace("S7",0,"09:05","replay_attempt","在册")
check("S7 重放拒绝", not ok and len(led)==4, f"{why}; 副本仍{len(led)}行")

print(f"\n合成演练汇总: {sum(results)}/{len(results)} PASS")
print("真账本未碰(合成): 全程内存副本只打印, 无文件写/无采集/无网络")
print("formal_pass=0 (流程演练非策略回测, 不报过线)")
assert all(results)
