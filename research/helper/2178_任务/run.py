# 2178 首日记录最小集执行卡干跑: 2169可记集+2171限定名+2173判据, 只判据不下单
PROBE5={"signal_id","date","code","leg","terminal"}
DENOM_OK={"denom_issued","denom_attempts","denom_main_filled_verified"}
checks=[]
def ck(name,cond,detail=""):
    checks.append(cond); print(("PASS " if cond else "FAIL ")+name+(" "+detail if detail else ""))

def recordable(row,version="probe-v0",ledger_leg=None):
    if version!="probe-v0": return "R1_VERSION_MISMATCH"
    if set(row)-PROBE5: return "EXTRA_FIELD"
    if PROBE5-set(row) or not str(row.get("terminal","")).strip(): return "MISSING"
    if ledger_leg and row["leg"]!=ledger_leg: return "LEG_MISMATCH"
    return "RECORDABLE_IDENTITY_ONLY"  # terminal仅验存在性,枚举未核实

def report_denom(d):
    if set(d)-DENOM_OK: return "REJECT_BARE_OR_UNKNOWN_DENOM"
    if set(d)!=DENOM_OK: return "REJECT_INCOMPLETE_DENOM_SET"
    return "OK_QUALIFIED_TRIPLE"

def verdict(s8_broken,reconciler_pass,gaps,denom_main_filled_verified):
    # 2173有序6行,分母限定为denom_main_filled_verified(2171);issued/attempts不得代入
    if s8_broken: return "NO_GO_STOP_BOOKING"
    if (not reconciler_pass) or denom_main_filled_verified is None: return "NO_GO_REFUSE_DENOM"
    if gaps and denom_main_filled_verified>0: return "NO_GO_INCONSISTENT"
    if gaps and denom_main_filled_verified==0: return "GO_RECORD_ONLY"
    if not gaps and denom_main_filled_verified>0: return "GO_PAPER_MAIN"
    return "GO_PAPER_EMPTY_RECORD"

print("CARD record=probe5(signal_id/date/code/leg/terminal)+version账级+GAP触发+对账PASS/FAIL+三限定分母+逐腿cum分层")
print("CARD no_record=net_ret/nav/counted/data_status/任一额外字段/收益/判定/裸分母/x4/terminal合法性判定")
print("CARD stop=S8守恒破停入账;对账FAIL停分母/汇总/判停;GAP+主判分母>0停纠正重对账;cum未达30/43/97/385不判停不偷看")
base={"signal_id":"X1","date":"2026-12-14","code":"000001","leg":"PANIC","terminal":"WHATEVER"}
ck("identity_only",recordable(base,ledger_leg="PANIC")=="RECORDABLE_IDENTITY_ONLY","terminal任意值仅存在性,枚举未核实")
ck("extra_return_reject",recordable({**base,"net_ret":0.1})=="EXTRA_FIELD")
ck("extra_counted_reject",recordable({**base,"counted":1})=="EXTRA_FIELD")
ck("extra_data_status_reject",recordable({**base,"data_status":"ok"})=="EXTRA_FIELD")
ck("missing_terminal_reject",recordable({**base,"terminal":""})=="MISSING")
ck("leg_mismatch_reject",recordable(base,ledger_leg="FORMAL")=="LEG_MISMATCH","leg码FORMAL/PANIC未核实仅干跑标签")
ck("premature_v1_reject",recordable(base,version="formal-v1")=="R1_VERSION_MISMATCH")
ck("qualified_triple_ok",report_denom({"denom_issued":6,"denom_attempts":3,"denom_main_filled_verified":0})=="OK_QUALIFIED_TRIPLE","2166式6/3与2167式0并列不合并")
ck("bare_denom_reject",report_denom({"判停分母":6})=="REJECT_BARE_OR_UNKNOWN_DENOM")
ck("attempts_substitute_reject",report_denom({"denom_attempts":3})=="REJECT_INCOMPLETE_DENOM_SET","attempts不得冒充主判分母")
# 三情形(构造,非真实发生)
scen=[
 ("A全就绪假设",dict(s8_broken=False,reconciler_pass=True,gaps=[],denom_main_filled_verified=2),"GO_PAPER_MAIN","记身份5+三限定分母;纸面主判计数资格,非下单;现实GAP8仍在不可宣称全就绪"),
 ("B组合B降级",dict(s8_broken=False,reconciler_pass=True,gaps=["G1","G2","G4","G5"],denom_main_filled_verified=0),"GO_RECORD_ONLY","只记身份5与限定分母原值,不计主判不判停"),
 ("C对账器FAIL",dict(s8_broken=False,reconciler_pass=False,gaps=[],denom_main_filled_verified=None),"NO_GO_REFUSE_DENOM","停官方汇总/分母/判停,待重对账;不下单"),
]
acts=[]
for name,kw,exp,act in scen:
    v=verdict(**kw); acts.append(v); print(f"SCEN {name} {kw} -> {v} | 唯一动作:{act}")
    ck("scen_"+name,v==exp)
ck("three_unique",len(set(acts))==3)
ck("s8_priority_stop",verdict(True,True,[],2)=="NO_GO_STOP_BOOKING")
ck("gap_positive_inconsistent",verdict(False,True,["G1"],1)=="NO_GO_INCONSISTENT")
ck("empty_record",verdict(False,True,[],0)=="GO_PAPER_EMPTY_RECORD")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
print("CONCLUSION 执行卡唯一动作由2173有序矩阵首命中决定;2169身份5外一律不记,2171三限定分母分开报裸称禁用;GO仅纸面记录/计数资格,不下单不报过线。")
