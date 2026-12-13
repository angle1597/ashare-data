# -*- coding: utf-8 -*-
"""1803 冻结A/B两案记录器差异预演:1798默认A整包 vs B案,12-14记录字段/判死线判定差异.
机械核对:编码1798九项A/B填法+1790主判/判死线/门槛,在5个构造场景下逐字段比对.
场景为预演构造,非真实12-14数据;不替裁定、不判定、不报过线."""
checks=[]
def ck(name,cond,detail=""):
    checks.append((name,bool(cond),detail)); print(f"[{'PASS' if cond else 'FAIL'}] {name} {detail}")

# 1798九项:字段,类别,A填法(官方preclose未到源时),B填法(同条件)
NINE=[
 ("signal_price","直接","prev_close_raw填值","空/缺失(只认official_preclose)"),
 ("price_source","直接","标记替代源","枚举单一/留空填法未定"),
 ("substitute_used","直接","true","恒false"),
 ("substitute_kind","直接","填kind(可筛除权腿)","删字段/空(schema变更)"),
 ("dev_auction_signal_pct","直接传导","可算+继承substitute标记","缺失(官方到源前整段无值)"),
 ("prev_close","W4分列传导","随A纳入prev_close_raw","同禁则空(待明示,误伤风险)"),
 ("limit_price","W4分列传导","随prev_close派生(公式未核实)","同禁则空(公式未核实)"),
 ("recorder_signal_price","传导","随signal同口径+一致性校验","同禁则空(双空无互校)"),
 ("status/missing_reason/upstream_ref","公共承接","缺失码语义干净,替代行靠标记识别","not_captured语义拉伸"),
]
# 不变项(1798:14项相同含slippage;1790 R2-R4)
UNCHANGED=["auction_price(09:25)","first_min_price(09:31)","slippage_pct主判公式","判死线中位>0.15%严格大于",
 "门槛有效腿>=30且买/卖各>=10且缺失率<=30%","四码不新增","route_unverified不表已用替代源","改定义=新编号"]
# 场景:(名,auction有?,first_min有?,官方preclose有?) 构造预演
SCEN=[("S1 官方未到源,竞价/首分钟通",True,True,False),
      ("S2 官方到源,竞价/首分钟通",True,True,True),
      ("S3 竞价源不通(missing_auction)",False,True,False),
      ("S4 首分钟源不通(missing_first_min)",True,False,False),
      ("S5 除权日且官方未到源(差异未核实)",True,True,False)]

def leg(scen,case):
    name,auc,fm,off=scen
    valid=1 if (auc and fm) else 0  # 1790:valid由竞价/首分钟决定
    slip="可算(auction/first_min)" if valid else "不可算(valid=0)"
    if off:  # 官方到源:A替代停用,与B同填官方值(1798三界:官方到源前)
        fields={f:"官方值/同填" for f,_,_,_ in NINE}
        fields["substitute_used"]="false"; fields["substitute_kind"]="空"
    elif case=="A":
        fields={f:a for f,_,a,_ in NINE}
    else:
        fields={f:b for f,_,_,b in NINE}
    if not auc: fields["dev_auction_signal_pct"]="缺失(无竞价价,两案同)"
    return fields,valid,slip

print("== 九项字段差异(官方未到源时 A vs B) ==")
for f,cat,a,b in NINE: print(f"{f} [{cat}] A={a} | B={b} | 异={a!=b}")
diff_fields=[f for f,_,a,b in NINE if a!=b]
print(f"字段差异数={len(diff_fields)}/9 直接5/传导3/公共1(1798口径);不变项列举={len(UNCHANGED)}项(1798称14项相同,全表未逐项拉取,未核实)")
for u in UNCHANGED: print(f"不变: {u}")

print("\n== 五场景预演(构造,非真实数据) ==")
judge_diff=0
for scen in SCEN:
    fa,va,sa=leg(scen,"A"); fb,vb,sb=leg(scen,"B")
    d=[f for f in fa if fa[f]!=fb[f]]
    jd=(va!=vb) or (sa!=sb); judge_diff+=jd
    print(f"{scen[0]}: 字段异={len(d)}/9 {d} valid A/B={va}/{vb} slippage A/B={sa}/{sb} 主判判定异={jd}")

print("\n== 判死线判定差异 ==")
print("主判输入=auction/first_min(1790 R2),不含signal系字段;A/B同输入=>中位/判死(>0.15%严格)/门槛判定恒同")
print("差异面:dev_auction可比性、缺失语义与缺失率分子解释(B下not_captured拉伸,1798#9)、W4 limit可算性、来源审计")
print("未核实:官方preclose到源时点/除权差异、limit_price公式、6-8项B下是否同禁(待明示)、缺失率分子是否含signal缺失")

ck("九项全列且官方未到源时9/9填法异",len(NINE)==9 and len(diff_fields)==9)
ck("类别计数直接5传导3公共1",sum(1 for _,c,_,_ in NINE if c.startswith("直接"))==5 and sum(1 for _,c,_,_ in NINE if "传导" in c and not c.startswith("直接"))==3 and sum(1 for _,c,_,_ in NINE if c=="公共承接")==1)
ck("五场景主判判定异=0",judge_diff==0,f"judge_diff={judge_diff}")
ck("S2官方到源后九项差异收敛为0",all(leg(SCEN[1],"A")[0][f]==leg(SCEN[1],"B")[0][f] for f,_,_,_ in NINE))
ck("S3/S4源不通两案valid同为0",leg(SCEN[2],"A")[1]==leg(SCEN[2],"B")[1]==0 and leg(SCEN[3],"A")[1]==leg(SCEN[3],"B")[1]==0)
ck("判死线/门槛在不变项内",any("0.15%" in u for u in UNCHANGED) and any(">=30" in u for u in UNCHANGED))
ck("slippage不受传导已编码",any("slippage" in u for u in UNCHANGED))
n=sum(1 for _,ok,_ in checks if ok)
print(f"\nchecks {n}/{len(checks)} {'PASS' if n==len(checks) else 'FAIL'}")
print("结论:差异全在记录字段/解释层(官方未到源9/9异、到源后收敛),判死线判定两案恒同;不替裁定")
