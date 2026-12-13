#!/usr/bin/env python3
"""2166 首日B案入账演练: 2158四腿混合日(8事件)按B分腿四账+对账器R1-R4重演.
来源(2026-12-14 PAT拉取, status200): 2158 report c5d50d09, 2160 report bec712cf.
2158: issued6=事前失败3+attempts3, filled2, 8事件分区 issued6+not_issued1+zero_day1,
判停位未达里程碑30/43/97/385. 2160: B分腿四账+对账器R1版本矩阵/R2 signal_id跨账唯一/
R3逐腿守恒/R4总行数守恒, 首日探针级可落地. 2154 B四账48字段不动(背景, 本演练不改字段).
只演练不真抓取不下单; trials=0.
对账器扩展说明: filled一致并入R3逐腿守恒; 判停分母只计主判账并入R4总守恒
(每腿分母只从其主判账计一次, 四账重复汇总即x4须被拒).
"""
import copy

# 2158八事件 -> B四账 (每事件恰入一账; 主判账=该腿自己的账)
# terminal: precheck_fail/attempt_filled/attempt_unfilled/not_issued/zero_day
ACCOUNTS = {
 "acct62_shadow48": {"version":"48-v2150","leg":"62冷门","rows":[
   {"signal_id":"62-F2","terminal":"precheck_fail","note":"isST留空ISST_BLANK"},
   {"signal_id":"62-G0","terminal":"not_issued","note":"gate关未发出不计分母"},
   {"signal_id":"62-F3c","terminal":"attempt_filled","note":"09:31填充已证"}]},
 "acctW4_2145": {"version":"2145-v1","leg":"W4","rows":[
   {"signal_id":"W4-F3a","terminal":"attempt_filled","note":"填充已证capture_ts坏"},
   {"signal_id":"W4-F5","terminal":"attempt_unfilled","note":"可执行填充未证C2b"}]},
 "acctFormal_probe": {"version":"probe-v0","leg":"正式09:32","rows":[
   {"signal_id":"FORMAL-F2","terminal":"precheck_fail","note":"资格源缺口"},
   {"signal_id":"FORMAL-F6","terminal":"precheck_fail","note":"事前核查未证C2a"}]},
 "acctPanic_probe": {"version":"probe-v0","leg":"恐慌","rows":[
   {"signal_id":"PANIC-F0a","terminal":"zero_day","note":"无信号+心跳zero_days=1"}]},
}
VERSION_MATRIX = {k:v["version"] for k,v in ACCOUNTS.items()}
# 2158真值(逐腿终类计数)
EXPECTED = {"acct62_shadow48":{"precheck_fail":1,"not_issued":1,"attempt_filled":1},
 "acctW4_2145":{"attempt_filled":1,"attempt_unfilled":1},
 "acctFormal_probe":{"precheck_fail":2},
 "acctPanic_probe":{"zero_day":1}}
TOTAL_EVENTS=8; ISSUED=6; PRE=3; ATTEMPTS=3; FILLED=2
MILESTONES=[30,43,97,385]  # 2158判停里程碑, 本日cum均未达

def counts(rows):
    c={}
    for r in rows: c[r["terminal"]]=c.get(r["terminal"],0)+1
    return c
def issued(c): return c.get("precheck_fail",0)+c.get("attempt_filled",0)+c.get("attempt_unfilled",0)
def attempts(c): return c.get("attempt_filled",0)+c.get("attempt_unfilled",0)
def filled(c): return c.get("attempt_filled",0)

def reconcile(accts, reported_denom=None):
    """返回错误列表; 空=通过. reported_denom={'issued':x,'attempts':y}为外部上报判停分母."""
    errs=[]
    # R1 版本矩阵
    for name,acc in accts.items():
        if VERSION_MATRIX.get(name)!=acc["version"]:
            errs.append(f"R1 version mismatch {name} {acc['version']}!={VERSION_MATRIX.get(name)}")
    if set(accts)!=set(VERSION_MATRIX): errs.append(f"R1 account set {sorted(accts)}")
    # R2 signal_id跨账唯一
    seen={}
    for name,acc in accts.items():
        for r in acc["rows"]:
            if r["signal_id"] in seen:
                errs.append(f"R2 duplicate {r['signal_id']} in {seen[r['signal_id']]}+{name}")
            seen[r["signal_id"]]=name
    # R3 逐腿守恒+filled一致
    for name,exp in EXPECTED.items():
        got=counts(accts.get(name,{"rows":[]})["rows"])
        if got!=exp: errs.append(f"R3 leg conservation {name} got={got} exp={exp}")
        if filled(got)>attempts(got): errs.append(f"R3 filled>attempts {name}")
    # R4 总守恒 + 判停分母只计主判账(每腿只从自己账计一次)
    total_rows=sum(len(a["rows"]) for a in accts.values())
    if total_rows!=TOTAL_EVENTS: errs.append(f"R4 total rows {total_rows}!={TOTAL_EVENTS}")
    per_leg={name:counts(a["rows"]) for name,a in accts.items()}
    denom_issued=sum(issued(c) for c in per_leg.values())   # 每信号只在其主判账出现一次
    denom_attempts=sum(attempts(c) for c in per_leg.values())
    tot_pre=sum(c.get("precheck_fail",0) for c in per_leg.values())
    tot_filled=sum(filled(c) for c in per_leg.values())
    if denom_issued!=ISSUED or tot_pre!=PRE or denom_attempts!=ATTEMPTS:
        errs.append(f"R4 issued partition {denom_issued}!={tot_pre}+{denom_attempts} (exp {ISSUED}={PRE}+{ATTEMPTS})")
    if tot_filled!=FILLED: errs.append(f"R4 filled total {tot_filled}!={FILLED}")
    if reported_denom is not None:
        if reported_denom.get("issued")!=denom_issued:
            errs.append(f"R4 denom issued reported={reported_denom.get('issued')} primary-only={denom_issued}")
        if reported_denom.get("attempts")!=denom_attempts:
            errs.append(f"R4 denom attempts reported={reported_denom.get('attempts')} primary-only={denom_attempts}")
    return errs, {"rows":total_rows,"issued":denom_issued,"pre":tot_pre,
                  "attempts":denom_attempts,"filled":tot_filled,"per_leg":per_leg}

checks=[]
def chk(name,cond,detail=""):
    checks.append(cond); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

errs,agg=reconcile(ACCOUNTS,{"issued":6,"attempts":3})
for name,acc in ACCOUNTS.items():
    c=agg["per_leg"][name]
    print(f"LEDGER {name} leg={acc['leg']} version={acc['version']} rows={len(acc['rows'])} "
          f"issued={issued(c)} attempts={attempts(c)} filled={filled(c)} terminals={c}")
print(f"TOTAL rows={agg['rows']} issued={agg['issued']}={agg['pre']}pre+{agg['attempts']}attempts filled={agg['filled']}")
print(f"DENOM primary-only issued={agg['issued']} attempts={agg['attempts']} (x4-wrong would be {agg['issued']*4}/{agg['attempts']*4})")
print(f"MILESTONES {MILESTONES} cum_issued_per_leg={[issued(agg['per_leg'][k]) for k in ACCOUNTS]} all<min30 -> 未达里程碑不偷看")

chk("baseline_R1R4_zero_errors",errs==[],str(errs))
chk("total_rows_8",agg["rows"]==8)
chk("issued_partition_6eq3plus3",agg["issued"]==6 and agg["pre"]==3 and agg["attempts"]==3)
chk("filled_2_le_attempts_3",agg["filled"]==2 and agg["filled"]<=agg["attempts"])
chk("partition_8_no_double_no_leak",agg["issued"]+1+1==8)  # +not_issued1+zero_day1
ids=[r["signal_id"] for a in ACCOUNTS.values() for r in a["rows"]]
chk("each_signal_exactly_one_account",len(ids)==len(set(ids))==8,str(ids))
chk("denom_primary_only_not_x4",agg["issued"]==6 and agg["issued"]!=24 and agg["attempts"]==3 and agg["attempts"]!=12)
chk("milestone_not_reached",all(issued(c)<30 for c in agg["per_leg"].values()))
chk("versions_R1",VERSION_MATRIX=={"acct62_shadow48":"48-v2150","acctW4_2145":"2145-v1",
    "acctFormal_probe":"probe-v0","acctPanic_probe":"probe-v0"})

# 负测试1 重复入账: W4-F3a再入62账
bad=copy.deepcopy(ACCOUNTS); bad["acct62_shadow48"]["rows"].append({"signal_id":"W4-F3a","terminal":"attempt_filled"})
e,_=reconcile(bad); chk("neg_duplicate_entry_caught",any(x.startswith("R2") for x in e),str(e))
# 负测试2 漏账: 删恐慌zero_day行
bad=copy.deepcopy(ACCOUNTS); bad["acctPanic_probe"]["rows"]=[]
e,_=reconcile(bad); chk("neg_missing_entry_caught",any(x.startswith("R3") for x in e) and any(x.startswith("R4") for x in e),str(e))
# 负测试3 分母x4: 四账重复汇总上报
e,_=reconcile(ACCOUNTS,{"issued":24,"attempts":12})
chk("neg_denom_x4_caught",sum(x.startswith("R4 denom") for x in e)==2,str(e))
# 负测试4 filled不一致: W4-F5改filled (filled 2->3)
bad=copy.deepcopy(ACCOUNTS); bad["acctW4_2145"]["rows"][1]["terminal"]="attempt_filled"
e,_=reconcile(bad); chk("neg_filled_mismatch_caught",len(e)>0,str(e))
# 负测试5 版本不符
bad=copy.deepcopy(ACCOUNTS); bad["acctW4_2145"]["version"]="2145-vX"
e,_=reconcile(bad); chk("neg_version_mismatch_caught",any(x.startswith("R1") for x in e),str(e))

print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
