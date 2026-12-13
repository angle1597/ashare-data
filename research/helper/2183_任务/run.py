#!/usr/bin/env python3
"""2183 首日停记触发矩阵: 2178何时停 + 2176二次FAIL + 2174值域盲区.
Pure local dry-run. No network, no orders. Ordered first-hit; blind flag is
orthogonal annotation (2174: existence-only, never flips stop/not-stop)."""
import itertools
from collections import Counter

checks = []
def check(name, ok, note=""):
    checks.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name} {note}".rstrip())

# gate: PASS / FIRST_FAIL / SECOND_FAIL / NO_PASS ; denom=denom_main_filled_verified
# identity: OK / MISSING / LEG_MISMATCH / EXTRA ; blind: terminal/leg value unverified (2174)
def verdict(s8_broken, gate, gaps, denom, identity, blind):
    """Return (stop_binary, code, blind_flag). Scope priority declared in report:
    全日停 > 行级拒记 > 暂缓重跑 > 不停记录. First hit wins, exactly one code."""
    flag = "+UNVERIFIED_VALUE" if blind else ""
    if s8_broken:                                   # 2178行1 / 2176守恒破不入门
        return True, "STOP_BOOKING", flag
    if gate == "SECOND_FAIL":                       # 2176二次FAIL终态
        return True, "STOP_REFUSE_DENOM", flag
    if gate == "NO_PASS":                           # 2178行2 无PASS
        return True, "STOP_REFUSE_DENOM_NO_PASS", flag
    if gate == "PASS" and denom is None:            # 2178行2 PASS但分母None
        return True, "STOP_REFUSE_DENOM", flag
    if gate == "PASS" and gaps and denom and denom > 0:  # 2178行3
        return True, "STOP_INCONSISTENT", flag
    if identity != "OK":                            # 2174 缺失/错账/额外字段: 行级拒记
        return True, f"STOP_RECORD_ROW:{identity}", flag
    if gate == "FIRST_FAIL":                        # 2176首FAIL非终态, 回退重跑<=1
        return False, "NOT_STOP_ROLLBACK_RETRY", flag
    # gate==PASS, denom in {0,>0}, identity OK below; blind never stops (2174)
    if gaps and denom == 0:                         # 2178行4
        return False, "NOT_STOP_RECORD_ONLY", flag
    if not gaps and denom and denom > 0:            # 2178行5
        return False, "NOT_STOP_PAPER_MAIN", flag
    if not gaps and denom == 0:                    # 2178行6
        return False, "NOT_STOP_EMPTY_RECORD", flag
    raise AssertionError((s8_broken, gate, gaps, denom, identity, blind))

print("MATRIX ordered_first_hit: 1 S8守恒破STOP_BOOKING > 2 二次FAIL STOP_REFUSE_DENOM > "
      "3 无PASS STOP_REFUSE_DENOM_NO_PASS > 4 PASS+denomNone STOP_REFUSE_DENOM > "
      "5 GAP+denom>0 STOP_INCONSISTENT > 6 身份无效STOP_RECORD_ROW(行级) > "
      "7 首FAIL NOT_STOP_ROLLBACK_RETRY > 8 GAP+denom0 NOT_STOP_RECORD_ONLY > "
      "9 无GAP+denom>0 NOT_STOP_PAPER_MAIN > 10 无GAP+denom0 NOT_STOP_EMPTY_RECORD; "
      "blind=+UNVERIFIED_VALUE正交标注不翻转停/不停")

scen = [
    # name, args, expected_stop, expected_code
    ("A全就绪假设(2178)", (False,"PASS",False,2,"OK",True), False, "NOT_STOP_PAPER_MAIN"),
    ("B组合B降级G1G2G4G5(2178)", (False,"PASS",True,0,"OK",True), False, "NOT_STOP_RECORD_ONLY"),
    ("C对账器FAIL(2178原情形=2176首FAIL)", (False,"FIRST_FAIL",False,None,"OK",True), False, "NOT_STOP_ROLLBACK_RETRY"),
    ("盲区WHATEVER/FORMAL未核实(2174)", (False,"PASS",False,0,"OK",True), False, "NOT_STOP_EMPTY_RECORD"),
    ("二次FAIL(2176)", (False,"SECOND_FAIL",False,None,"OK",True), True, "STOP_REFUSE_DENOM"),
]
for name, args, exp_stop, exp_code in scen:
    stop, code, flag = verdict(*args)
    print(f"SCEN {name} args={args} -> {'停' if stop else '不停'} {code}{flag}")
    check(f"scen_{name}", stop is exp_stop and code == exp_code)

extra = [
    ("s8_priority_stop", (True,"PASS",False,2,"OK",True), True, "STOP_BOOKING"),
    ("gap_positive_inconsistent", (False,"PASS",True,2,"OK",True), True, "STOP_INCONSISTENT"),
    ("pass_denom_none_stop", (False,"PASS",False,None,"OK",False), True, "STOP_REFUSE_DENOM"),
    ("no_pass_stop", (False,"NO_PASS",False,None,"OK",False), True, "STOP_REFUSE_DENOM_NO_PASS"),
    ("missing_terminal_row_stop", (False,"PASS",False,0,"MISSING",False), True, "STOP_RECORD_ROW:MISSING"),
    ("leg_mismatch_row_stop", (False,"PASS",True,0,"LEG_MISMATCH",True), True, "STOP_RECORD_ROW:LEG_MISMATCH"),
    ("extra_field_row_stop", (False,"PASS",False,2,"EXTRA",True), True, "STOP_RECORD_ROW:EXTRA"),
    ("blind_alone_not_stop_no_main_denom", (False,"PASS",True,0,"OK",True), False, "NOT_STOP_RECORD_ONLY"),
]
for name, args, exp_stop, exp_code in extra:
    stop, code, flag = verdict(*args)
    print(f"EXTRA {name} -> {'停' if stop else '不停'} {code}{flag}")
    check(name, stop is exp_stop and code == exp_code)

# Full enumeration uniqueness: 2*4*2*3*4*2 = 384
combos = list(itertools.product([False,True],
    ["PASS","FIRST_FAIL","SECOND_FAIL","NO_PASS"], [False,True],
    [None,0,2], ["OK","MISSING","LEG_MISMATCH","EXTRA"], [False,True]))
results = [(c, verdict(*c)) for c in combos]
counts = Counter(code for _, (_, code, _) in results)
print(f"enumerated={len(combos)} code_counts={dict(sorted(counts.items()))}")
print(f"stop={sum(1 for _,(s,_,_) in results if s)} not_stop={sum(1 for _,(s,_,_) in results if not s)}")
check("enum_384_all_single_code", len(combos) == 384 and all(code for _,(_,code,_) in results))
# Blind invariance: flipping blind alone never flips stop or base code (2174 existence-only)
blind_inv = all(verdict(*c[:5], False)[:2] == verdict(*c[:5], True)[:2] for c in combos)
check("blind_never_flips_stop_or_code", blind_inv, "盲区只加UNVERIFIED标注,不验合法性不归一化不进判停分母")
check("second_fail_always_stop", all(verdict(*c)[0] for c in combos if c[1]=="SECOND_FAIL"))
check("s8_always_stop_booking", all(verdict(*c)[1]=="STOP_BOOKING" for c in combos if c[0]))
check("first_fail_no_higher_trigger_not_terminal_stop",
      all(verdict(*c)[1]=="NOT_STOP_ROLLBACK_RETRY" for c in combos
          if c[1]=="FIRST_FAIL" and not c[0] and c[4]=="OK"))
check("not_stop_implies_pass_or_first_fail_and_identity_ok_and_no_s8",
      all(c[1] in ("PASS","FIRST_FAIL") and c[4]=="OK" and not c[0]
          for c,(s,_,_) in results if not s))
check("paper_main_implies_pass_no_gap_denom_pos",
      all(c[1]=="PASS" and not c[2] and c[3] and c[3]>0
          for c,(_,code,_) in results if code=="NOT_STOP_PAPER_MAIN"))
print("NOTE 停记!=策略判停: cum未达30/43/97/385不判停不偷看(2178),不触发停记; GO仅纸面记录/计数资格非下单")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
