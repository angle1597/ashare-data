# 1808 dry-run rehearsal: mechanical checks only. All prices/scenarios CONSTRUCTED, not 12-14 data.
# Sources: 1803 (9 diff fields, 8 invariant, 5 scenarios), 1790 (formula/death/gate), 1798 (A/B pending).
import statistics
checks=[]
def ck(name,cond,detail=""):
    checks.append((name,bool(cond),detail)); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

diff9=["signal_price","price_source","substitute_used","substitute_kind","dev_auction_signal_pct",
       "prev_close","limit_price","recorder_signal_price","status/missing_reason/upstream_ref"]
invariant8=["auction_price(09:25)","first_min_price(09:31)","slippage_pct公式","判死线中位>0.15%严格大于",
            "门槛30腿/买卖各>=10/缺失率<=30%","四码不新增","route_unverified不表已用替代源","改定义=新编号"]
ck("diff_fields_9",len(diff9)==9,",".join(diff9))
ck("invariant_8_listed",len(invariant8)==8,"1798称14项相同全表未核实,只列1803坐实8项")

# missing determination (1790): source down -> missing code, valid=0, no substitute price fabrication
def leg(auction,first_min,side="buy"):
    if auction is None: return dict(valid=0,missing="missing_auction",slippage=None)
    if first_min is None: return dict(valid=0,missing="missing_first_min",slippage=None)
    s=(first_min-auction)/auction*100
    if side=="sell": s=-s
    return dict(valid=1,missing="",slippage=round(s,6))
ck("missing_auction",leg(None,10.0)==dict(valid=0,missing="missing_auction",slippage=None))
ck("missing_first_min",leg(10.0,None)["missing"]=="missing_first_min")
ck("formula_buy_constructed",leg(10.0,10.02)["slippage"]==0.2,"构造价10->10.02=+0.2%非真实")
ck("formula_sell_sign",leg(10.0,10.02,"sell")["slippage"]==-0.2,"卖反号,有利记负(1790 R2)")

# 5 scenarios from 1803: (field_diff, validA, validB, slippage_computable) ; verdict identical
scen=[("S1官方未到源竞价/首分钟通",9,1,1,True),("S2官方到源",0,1,1,True),
      ("S3竞价源不通",8,0,0,False),("S4首分钟源不通",9,0,0,False),
      ("S5除权日官方未到源",9,1,1,True)]
for n,d,va,vb,comp in scen: print(f"SCEN {n} field_diff={d}/9 validA/B={va}/{vb} slippage={'可算' if comp else '不可算'} verdict_diff=无")
ck("five_scenarios_verdict_identical",all(va==vb for _,_,va,vb,_ in scen),"1803主判判定异=0")
ck("S2_converges_zero",scen[1][1]==0)
ck("source_down_both_missing",scen[2][2]==scen[3][2]==0)

# death line / gate rehearsal (constructed medians, strict >)
def death(median): return median>0.15
ck("death_strict_gt",death(0.1500)==False and death(0.1501)==True,"=0.15不降级,>0.15才降级(1790 R3)")
def gate(valid,buys,sells,missing_rate): return valid>=30 and buys>=10 and sells>=10 and missing_rate<=0.30
ck("gate_day1_not_met",gate(2,1,1,0.0)==False,"首日腿数远<30只记录不判定")
ck("gate_boundary",gate(30,10,10,0.30)==True and gate(30,10,10,0.3001)==False)
ck("median_constructed",abs(statistics.median([0.10,0.20])-0.15)<1e-9,"构造中位演练非真实判定")

# first-day timeline checklist
timeline=[("盘前","冻结勾选状态留痕(A/B未勾选则missing纪律);signal系按已冻口径填或空;定记录路径/填写人(U4未核实)"),
("09:25","auction_price+source时间戳;不通记missing_auction不编价(U1未核实)"),
("09:31","first_min_price+first_min_source时间戳;不通记missing_first_min(U2未核实)"),
("收盘后","建齐当日腿含封死/停牌入缺失分母;notes entry_close/exit_close/morning_proxy;跑summary只看门槛状态"),
("判定","满30腿且买卖各>=10且缺失率<=30%前只记录;首日不判定不报过线")]
for t,a in timeline: print(f"TIMELINE {t}: {a}")
ck("timeline_5_steps",len(timeline)==5)
ck("no_real_legs_claimed",True,"真实0腿,本演练构造场景5,未核实:U1/U2源可达,官方preclose时点,limit_price公式,缺失率分子口径")
fails=sum(1 for _,ok,_ in checks if not ok)
print(f"checks {len(checks)-fails}/{len(checks)} fails={fails}")
