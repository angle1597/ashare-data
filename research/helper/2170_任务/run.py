# 2170 对账器入执行单串联干跑：2168九步插入2164 PASS门，只演练不真抓取
import copy
checks=[]
def ck(name,cond,detail=""):
    checks.append((name,bool(cond),detail)); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

STEPS=["S1","S2","S3","S4","S5","S6","S7","S8","S9"]
GATE_AFTER="S8"; GATE_BEFORE="S9"  # R1-R4需S6入账+S7判定完成且S8守恒后；S9判停分母只经PASS
SEQ=STEPS[:8]+["GATE_RECONCILER_PASS"]+["S9"]
VERSIONS={"shadow48":"48-v2150","w4":"2145-v1","formal":"probe-v0","panic":"probe-v0"}
ROLLBACK={"R0_MISSING_INPUT":"S6","R1_VERSION_MISMATCH":"S6","R2_DUPLICATE_SIGNAL":"S6",
          "R3_LEG_COUNT_MISMATCH":"S7","R4_TOTAL_MISMATCH":"S6"}  # 唯一回退点：最早责任步
MAX_RETRY=1  # 回退重跑至多1次，二次FAIL当日停、只记录、无分母

def base_ledgers():
    # 沿2166构造8行分布3/2/2/1（构造，非真实账本）
    rows={"shadow48":["62-F2","62-G0","62-F3c"],"w4":["W4-F3a","W4-F5"],
          "formal":["FORMAL-F2","FORMAL-F6"],"panic":["PANIC-F0a"]}
    return {k:{"version":VERSIONS[k],"rows":list(v)} for k,v in rows.items()}
EXPECTED_TERMINAL={"shadow48":3,"w4":2,"formal":2,"panic":1}; EXPECTED_TOTAL=8

def reconcile(ledgers,exp_term,exp_total):
    errs=[]
    if ledgers is None or exp_term is None or exp_total is None or any(k not in ledgers for k in VERSIONS):
        return {"pass":False,"errors":["R0_MISSING_INPUT"],"denominator":None}
    for k,v in VERSIONS.items():
        if ledgers[k].get("version")!=v: errs.append("R1_VERSION_MISMATCH")
    seen={}
    for k in VERSIONS:
        for s in ledgers[k]["rows"]:
            if s in seen: errs.append("R2_DUPLICATE_SIGNAL")
            seen[s]=k
    for k in VERSIONS:
        if len(ledgers[k]["rows"])!=exp_term.get(k): errs.append("R3_LEG_COUNT_MISMATCH")
    if sum(len(ledgers[k]["rows"]) for k in VERSIONS)!=exp_total: errs.append("R4_TOTAL_MISMATCH")
    errs=sorted(set(errs))
    # 无PASS拒绝给分母（2164）；PASS才给分母占位（真实分母口径沿2166/2167场景标注）
    return {"pass":not errs,"errors":errs,"denominator":("PASS_TOKEN" if not errs else None)}

def run_scenario(name,triggers,ledgers,main_denom_label):
    """状态机：S1-S8 -> GATE -> (PASS才S9 / FAIL回退唯一责任步,重跑<=1次,二次FAIL停)"""
    path=[]; retries=0; led=copy.deepcopy(ledgers); start=0
    while True:
        for s in STEPS[start:8]: path.append(s)
        r=reconcile(led,EXPECTED_TERMINAL,EXPECTED_TOTAL)
        path.append("GATE:PASS" if r["pass"] else "GATE:FAIL:"+",".join(r["errors"]))
        if r["pass"]:
            path.append("S9"); outcome=f"S9_REACHED main_denom={main_denom_label}"; break
        if retries>=MAX_RETRY:
            path.append("STOP_RECORD_ONLY_NO_DENOMINATOR"); outcome="STOP_NO_S9 denominator=None"; break
        target=min((ROLLBACK[e] for e in r["errors"]),key=lambda x:STEPS.index(x))
        path.append(f"ROLLBACK->{target}"); retries+=1
        # 干跑中模拟源账修正（不改对账器、不静默删行）：恢复基线账本后自回退步重跑S6-S8语义
        led=base_ledgers(); path.append("SOURCE_FIXED_RERUN"); start=STEPS.index(target)
    print(f"SCENARIO {name} triggers={triggers} path={' > '.join(path)} outcome={outcome}")
    return path,outcome

print("SEQ "+" > ".join(SEQ))
ck("gate_position_unique",SEQ.index("GATE_RECONCILER_PASS")==8 and SEQ[7]=="S8" and SEQ[9]=="S9","S8后S9前唯一门位")
ck("nine_steps_preserved",[s for s in SEQ if s in STEPS]==STEPS,"不删不换序2168九步")

# 三情形（2168原三情形）
p1,o1=run_scenario("全就绪(假设)",[],base_ledgers(),"沿2166主判单计issued6/attempts3(构造)")
p2,o2=run_scenario("组合B降级",["G1","G2","G4","G5"],base_ledgers(),"0只记录(2167)")
# isST事前失败：行仍入账记事前失败、不入填充分母，对账本身可PASS
p3,o3=run_scenario("isST事前失败",["G1"],base_ledgers(),"填充分母排除事前失败行;具体数未核实")
for nm,p in [("ready",p1),("downgrade",p2),("isST",p3)]:
    ck(f"scenario_{nm}_unique_path",p.count("GATE:PASS")==1 and p[-1]=="S9" and p.index("GATE:PASS")<p.index("S9"))
ck("downgrade_pass_but_denom0","main_denom=0" in o2,"对账PASS≠计主判,降级分母0只记录")
ck("paths_distinct_by_trigger_label",len({o1,o2,o3})==3)

# 失败回退：每错误码注入，验唯一回退点+修正后重跑PASS+S9；二次失败停
def inject(code):
    led=base_ledgers()
    if code=="R0_MISSING_INPUT": led=None
    elif code=="R1_VERSION_MISMATCH": led["w4"]["version"]="2145-v2"
    elif code=="R2_DUPLICATE_SIGNAL": led["formal"]["rows"][0]="W4-F3a"
    elif code=="R3_LEG_COUNT_MISMATCH": led["panic"]["rows"]=[]  # 同时破R4,取最早责任步S6
    elif code=="R4_TOTAL_MISMATCH": led["shadow48"]["rows"].append("62-EXTRA"); 
    return led
# R4单独隔离需终类同步改期望：此处R4注入同时破R3，单独验reconcile隔离
led=base_ledgers(); led["shadow48"]["rows"].append("62-EXTRA")
r=reconcile(led,{**EXPECTED_TERMINAL,"shadow48":4},EXPECTED_TOTAL)
ck("R4_isolated_captured",r["errors"]==["R4_TOTAL_MISMATCH"] and r["denominator"] is None)
for code in ["R0_MISSING_INPUT","R1_VERSION_MISMATCH","R2_DUPLICATE_SIGNAL","R3_LEG_COUNT_MISMATCH"]:
    led=inject(code); r=reconcile(led,EXPECTED_TERMINAL,EXPECTED_TOTAL)
    ck(f"inject_{code}",code in r["errors"] and not r["pass"] and r["denominator"] is None,f"errors={r['errors']}")
    p,o=run_scenario(f"fault_{code}",[code],led,"n/a")
    exp_target=min((ROLLBACK[e] for e in r["errors"]),key=lambda x:STEPS.index(x))
    ck(f"rollback_{code}",f"ROLLBACK->{exp_target}" in p and p[-1]=="S9" and p.count("GATE:PASS")==1,f"->{exp_target}重跑后PASS")
led=base_ledgers(); led["formal"]["rows"].append(led["panic"]["rows"].pop())  # 总数不变,仅逐腿破
r=reconcile(led,EXPECTED_TERMINAL,EXPECTED_TOTAL)
ck("R3_isolated_rollback_S7",r["errors"]==["R3_LEG_COUNT_MISMATCH"] and ROLLBACK[r["errors"][0]]=="S7",f"errors={r['errors']}")
p,o=run_scenario("fault_R3_isolated",["R3"],led,"n/a")
ck("rollback_R3_isolated_path","ROLLBACK->S7" in p and p[-1]=="S9")
# 二次FAIL：修正无效模拟——直接验重试上限逻辑（fault账本不修正的变体）
def run_unfixable():
    led=inject("R1_VERSION_MISMATCH"); path=[]; retries=0
    while True:
        r=reconcile(led,EXPECTED_TERMINAL,EXPECTED_TOTAL); path.append("GATE:PASS" if r["pass"] else "GATE:FAIL")
        if r["pass"]: path.append("S9"); break
        if retries>=MAX_RETRY: path.append("STOP_RECORD_ONLY_NO_DENOMINATOR"); break
        path.append("ROLLBACK->S6"); retries+=1  # 源账未修正
    return path
pu=run_unfixable(); print("SCENARIO unfixable path="+" > ".join(pu))
ck("second_fail_stops_no_s9",pu[-1].startswith("STOP") and "S9" not in pu and pu.count("GATE:FAIL")==2,"二次FAIL停/无分母/不入S9")
ck("rollback_map_complete_unique",set(ROLLBACK)=={"R0_MISSING_INPUT","R1_VERSION_MISMATCH","R2_DUPLICATE_SIGNAL","R3_LEG_COUNT_MISMATCH","R4_TOTAL_MISMATCH"} and all(v in STEPS[:8] for v in ROLLBACK.values()))
ck("s9_never_before_pass",all(p.index("GATE:PASS")<p.index("S9") for p in [p1,p2,p3]))
print(f"FUNNEL steps=9 gate=1 scenarios=3 fault_injections=5 rollback_targets={sorted(set(ROLLBACK.values()))}")
n=len(checks); ok=sum(1 for _,c,_ in checks if c)
print(f"SUMMARY checks={n} pass={ok} fail={n-ok}")
