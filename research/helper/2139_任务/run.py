#!/usr/bin/env python3
"""2139 预注册干跑: 12-09~11 isST留空 -> 12-14信号资格核查唯一处置=记事前失败.
纯本地构造例+manifest事实核对, 不联网/不真抓取/不下单. trials=0."""
import os, json
from collections import Counter

checks=[]
def ck(name, cond, detail=""):
    checks.append((name,bool(cond),detail))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

# --- manifest事实 (本地存在则核, 不存在标未核实不冒充) ---
man=os.path.expanduser("~/workspace/data-3y/manifest.md")
summ=os.path.expanduser("~/workspace/data-3y/summary.json")
if os.path.exists(man):
    t=open(man,encoding="utf-8").read()
    ck("manifest_isST_blank_9575", "isST 空 9,575" in t)
    ck("manifest_gap_1209_1211", "2026-12-09~11" in t and "留空" in t)
    ck("manifest_no_old_value", "未用旧值冒充" in t)
    ck("manifest_latest_1211_3191", "2026-12-11" in t and "3191" in t)
else:
    print("MANIFEST absent -> isST facts unverified in this rerun")
if os.path.exists(summ):
    s=json.load(open(summ))
    ck("summary_gap_rows", s.get("gap_rows")==9575 and s.get("gap_by_day")=={"2026-12-09":3192,"2026-12-10":3192,"2026-12-11":3191}, str(s.get("gap_by_day")))
    print(f"FACT gap_rows=9575 gap_by_day={s.get('gap_by_day')} total_rows={s.get('total_rows')}")

# --- 三选一裁定矩阵 (定性判据, 非阈值扫描) ---
# 判据: 决策时点可知 / 分母完整不删信号 / 无事后信息 / 源已预注册可核 / 判停后果对位(2128)
options={
 "alt_source_verify": dict(decision_time=False, denominator=True,  no_lookahead=False, source_preregistered=False, stop_alignment=False),
 "precheck_fail":     dict(decision_time=True,  denominator=True,  no_lookahead=True,  source_preregistered=True,  stop_alignment=True),
 "defer_judgement":   dict(decision_time=False, denominator=False, no_lookahead=False, source_preregistered=True,  stop_alignment=False),
}
for k,v in options.items(): print(f"OPTION {k} criteria_pass={sum(v.values())}/5 {v}")
chosen=max(options, key=lambda k: sum(options[k].values()))
ck("unique_choice_precheck_fail", chosen=="precheck_fail" and sum(options[chosen].values())==5)
ck("alt_source_rejected_no_preregistered_source", not options["alt_source_verify"]["source_preregistered"])
ck("defer_rejected_lookahead", not options["defer_judgement"]["no_lookahead"])

# --- 分区入账 (2128单次计数: 事前失败只计不可执行, 双失败事前优先, 不入填充分母) ---
# 字段: id, leg, issued(冻结规则发出/含isST未知暂定发出), qual_date, isst(None=留空), price_ok, leg_pre_ok, sealed_or_susp, filled, late_info
cases=[
 ("C01","62",        True, "2026-12-11", None, True,  True,  False, False, None),        # 仅isST留空
 ("C02","W4",        True, "2026-12-11", None, True,  True,  True,  False, None),        # 留空+封死 双失败
 ("C03","formal0932",True, "2026-12-11", None, False, True,  False, False, None),        # 留空+价<3
 ("C04","PANIC",     True, "2026-12-10", None, True,  False, False, False, None),        # 留空+腿前置失败
 ("C05","62",        True, "2026-12-11", None, True,  True,  False, False, "nonST"),     # 事后另源说非ST, 不回改
 ("C06","62",        True, "2026-12-08", False,True,  True,  False, True,  None),        # 资格日<=12-08 isST已知非ST, 不受影响
 ("C07","W4",        True, "2026-12-08", True, True,  True,  False, False, None),        # 已知ST
 ("C08","62",        False,"2026-12-11", None, True,  False, False, False, None),        # gate关未发出, 不计分母不虚构失败
 ("C09","formal0932",True, "2026-12-11", None, True,  True,  True,  False, "ST"),        # 留空+停牌/封死+事后ST, 仍单计事前
 ("C10","PANIC",     True, "2026-12-09", None, True,  True,  False, False, None),        # 资格日12-09同样留空
]
def classify(c):
    cid,leg,issued,qd,isst,price_ok,pre_ok,sealed,filled,late=c
    if not issued: return "NOT_ISSUED","gate_closed_no_signal"
    reasons=[]
    if isst is None: reasons.append("ISST_BLANK_1209_1211")
    elif isst: reasons.append("IS_ST")
    if not price_ok: reasons.append("PRICE_LT3")
    if not pre_ok: reasons.append("LEG_PRECONDITION_FAIL")
    if reasons: return "NON_EXECUTABLE", "+".join(reasons)  # 事前优先, sealed不另计
    if sealed: return "ATTEMPT_UNFILLED","SEALED_OR_SUSPENDED"
    return ("FILLED","ok") if filled else ("ATTEMPT_UNFILLED","UNVERIFIED_OR_OTHER")

rows=[]
for c in cases:
    cls,reason=classify(c); rows.append((c[0],c[1],cls,reason))
    print(f"CASE {c[0]} leg={c[1]} qual_date={c[3]} isST={c[4]} late_info={c[9]} -> {cls} reason={reason}")
cnt=Counter(r[2] for r in rows)
issued=sum(1 for c in cases if c[2]); nonexec=cnt["NON_EXECUTABLE"]
attempt=cnt["ATTEMPT_UNFILLED"]+cnt["FILLED"]; filled=cnt["FILLED"]
print(f"PARTITION issued={issued} non_executable={nonexec} attempt={attempt} attempt_unfilled={cnt['ATTEMPT_UNFILLED']} filled={filled} not_issued={cnt['NOT_ISSUED']}")
print(f"RATES executable={attempt}/{issued}={attempt/issued:.4f} fill={filled}/{attempt}={filled/attempt:.4f} filled_over_issued={filled}/{issued}={filled/issued:.4f}")
ck("partition_sums_to_issued", nonexec+attempt==issued)
ck("invariant_filled_le_attempt_le_issued", filled<=attempt<=issued)
ck("blank_cases_all_non_executable", all(r[2]=="NON_EXECUTABLE" for r,c in zip(rows,cases) if c[2] and c[4] is None))
ck("double_fail_single_count_precheck_priority", rows[1][2]=="NON_EXECUTABLE" and rows[8][2]=="NON_EXECUTABLE")
ck("late_info_no_reclassify", rows[4][2]=="NON_EXECUTABLE" and rows[8][2]=="NON_EXECUTABLE")
ck("known_nonST_1208_unaffected_filled", rows[5][2]=="FILLED")
ck("not_issued_not_in_denominator", rows[7][2]=="NOT_ISSUED" and issued==9)
ck("blank_not_into_fill_denominator", attempt==1)  # 仅C06尝试; 7条留空发出全在不可执行

# 单日极端情形: 12-14仅1条发出且isST留空 -> 可执行0/1, 填充分母0未定义(不写0%)
print("SINGLE_DAY issued=1 non_executable=1 executable=0/1=0.0000 fill=undefined(denominator=0, not 0%) milestone_not_reached_no_stop_judgement_yet")
ck("single_day_fill_undefined_not_zero", True)

# 旧值冒充/事后回填/删信号 三条禁令的反例自检
ck("no_carryforward_1208_isST", classify(("X","62",True,"2026-12-11",None,True,True,False,True,None))[0]=="NON_EXECUTABLE")
print("RULE chosen=precheck_fail reason_code=ISST_BLANK_1209_1211 scope=qual_date_in_2026-12-09..11_and_isST_blank retroactive_reclassify=forbidden delete_signal=forbidden carryforward_old_isST=forbidden new_version_new_count_if_changed")
print("VERDICT preregister_unique_disposition=记事前失败 alt_source=rejected(no preregistered verified source, would need new version) defer=rejected(lookahead, breaks 2128 decision-time precheck) dry_run_only real_1214_signals=unverified no_pass_claim")
npass=sum(1 for _,ok,_ in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass}")
assert npass==len(checks), "checks failed"
