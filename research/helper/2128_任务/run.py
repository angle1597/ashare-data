#!/usr/bin/env python3
"""2128 2117填充分母口径定版:唯一口径=单次计数分区,判停表干跑(构造信号)。
张力原文(2117 report.md L29-30,33,64):
  可执行定义含"意向时点未封死涨跌停且未停牌、1万整手>=100股可行";
  填充定义"全部尝试腿数(可执行且到达意向时点的腿;封死/停牌/整手不可行计未填充)";
  填充判停依据">10%未填充且未填充多为封死涨停买不进/封死跌停卖不出",审计"查封死/整手"。
定版(见report取舍依据):封死/停牌/整手三项从可执行定义移出、只归填充阶段;
  可执行=数据齐全未迟到+资格通过+腿前置条件满足(W4带/恐慌空槽/62门);
  尝试腿=可执行且到达意向时点;封死/停牌/整手/不可核实计尝试未填充。
  每信号恰落一终类:不可执行 / 尝试未填充 / 填充;filled<=attempted=executable<=issued。
只干跑构造数,不联网、不下单、不判收益、不报过线。真实率未核实。
"""
import ast, math, os, statistics

# ---- 构造信号:前12条同2123模拟日情形,加3条2123未覆盖情形 ----
# pre_fail: 事前核查失败类(None=通过); fill_fail: 填充阶段失败类(None=填充)
# 2123旧标注 executable_old/filled 沿2123账本,用于三读法对照
def sig(sid, stratum, side, pre_fail, fill_fail, exe_old, filled_old, slip=None):
    return dict(sid=sid, stratum=stratum, side=side, pre_fail=pre_fail,
                fill_fail=fill_fail, exe_old=exe_old, filled_old=filled_old, slip=slip)

SIGNALS = [
    sig("S01","62_entry","buy", None,None,1,1, 0.08),
    sig("S02","62_entry","buy", None,"sealed_limit_up",0,0),          # 封死涨停
    sig("S03","62_entry","buy", "ineligible_ST",None,0,0),             # 资格误纳
    sig("S04","W4","buy", None,None,1,1, 0.20),
    sig("S05","W4","buy", None,None,1,1,-0.05),
    sig("S06","W4","buy", None,None,1,1),                             # 填充但首分钟缺失(滑点缺失)
    sig("S07","W4","buy", "band_outside",None,0,0),                    # W4带外
    sig("S08","PANIC_entry","buy", None,None,1,1, 0.18),
    sig("S09","PANIC_entry","buy", None,"suspended",0,0),             # 停牌
    sig("S10","formal0932","buy", None,None,1,1, 0.04),
    sig("S11","formal0932","buy", None,"unverifiable",1,0),           # 缺竞价快照
    sig("S12","62_exit","sell", None,None,1,1, 0.12),
    # 新增三条(2123未覆盖):
    sig("S13","62_entry","buy", None,"lot_infeasible",0,0),           # 价>100,1万<100股
    sig("S14","62_entry","buy", "ineligible_ST","sealed_limit_up",0,0),# 双失败:事前优先,只记不可执行
    sig("S15","62_exit","sell", None,"sealed_limit_down",0,0),        # 封死跌停卖不出
]

def canonical(s):
    """定版分区:返回终类。事前失败优先于填充失败(不双计)。"""
    if s["pre_fail"]:
        return "non_executable"
    if s["fill_fail"]:
        return "attempted_unfilled"
    return "filled"

def tally(sub):
    issued = len(sub)
    cats = [canonical(s) for s in sub]
    exe = sum(c != "non_executable" for c in cats)       # 尝试=可执行
    filled = sum(c == "filled" for c in cats)
    unfilled = sum(c == "attempted_unfilled" for c in cats)
    return dict(issued=issued, executable=exe, attempted=exe, filled=filled,
                unfilled=unfilled, non_exe=issued-exe,
                exec_rate=exe/issued if issued else None,
                fill_rate=filled/exe if exe else None)

print("== 2128 canonical fill-denominator partition, constructed signals only ==")
print("canonical: executable=pre-checks(data/eligibility/leg-precondition); "
      "attempted=executable&reached_intended_time; sealed/suspended/lot/unverifiable=attempted_unfilled")
print("\n[LEDGER 15 constructed signals]")
for s in SIGNALS:
    print(f"{s['sid']} {s['stratum']:<12} {s['side']:<4} pre_fail={str(s['pre_fail']):<15} "
          f"fill_fail={str(s['fill_fail']):<18} terminal={canonical(s)}")

strata = ["62_entry","W4","PANIC_entry","formal0932","62_exit"]
print("\n[CANONICAL metrics per stratum; ALL descriptive only]")
M = {}
for st in strata + ["ALL12_2123subset","ALL"]:
    if st == "ALL": sub = SIGNALS
    elif st == "ALL12_2123subset": sub = SIGNALS[:12]
    else: sub = [s for s in SIGNALS if s["stratum"] == st]
    m = tally(sub); M[st] = m
    print(f"{st:<18} issued={m['issued']} non_exe={m['non_exe']} executable/attempted={m['executable']} "
          f"unfilled={m['unfilled']} filled={m['filled']} exec_rate={m['exec_rate']:.4f} fill_rate={m['fill_rate']:.4f} "
          f"filled/issued={m['filled']/m['issued']:.4f}")

# ---- 三读法对照(2123前12条) ----
sub12 = SIGNALS[:12]
# A 2123读法:尝试=旧可执行(封死/停牌记不可执行,不入填充分母)
A_exe = sum(s["exe_old"] for s in sub12); A_fill = sum(s["filled_old"] for s in sub12)
# B 字面双计:旧可执行定义不变,填充分母再加封死/停牌/整手未填充
B_extra = sum(1 for s in sub12 if not s["exe_old"] and s["fill_fail"] in
              ("sealed_limit_up","sealed_limit_down","suspended","lot_infeasible"))
B_att = A_exe + B_extra
C = M["ALL12_2123subset"]
print("\n[THREE READINGS on 2123 12-signal subset]")
print(f"A_2123      exec={A_exe}/12={A_exe/12:.4f} fill={A_fill}/{A_exe}={A_fill/A_exe:.4f} attempted={A_exe}<=executable OK; sealed hits exec only")
print(f"B_literal   exec={A_exe}/12={A_exe/12:.4f} fill={A_fill}/{B_att}={A_fill/B_att:.4f} attempted={B_att}>executable={A_exe} INVARIANT_BROKEN; sealed double-counted")
print(f"C_canonical exec={C['executable']}/12={C['exec_rate']:.4f} fill={C['filled']}/{C['attempted']}={C['fill_rate']:.4f} attempted=executable OK; sealed hits fill only")
print(f"all readings filled/issued={A_fill}/12={A_fill/12:.4f} (partition only reallocates failure attribution)")

# ---- 判停表干跑(2117 Wilson里程碑,阈值不变) ----
def wilson(k,n,z=1.96):
    if n==0: return (0.0,1.0)
    ph=k/n; d=1+z*z/n; c=(ph+z*z/(2*n))/d
    h=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d
    return (max(0.0,c-h),min(1.0,c+h))
MILESTONES=(30,43,97,385)
def judge(k,n,thr=0.90):
    if n not in MILESTONES: return "not_milestone_no_verdict"
    lo,hi=wilson(k,n)
    if hi<thr: return "STOP_wilson_upper_lt_0.90"
    if lo>=thr: return "EXEC_OK_wilson_lower_ge_0.90"
    return "inconclusive_continue"
def audit(k,n): return "AUDIT_point_lt_0.95" if n and k/n<0.95 else "no_audit"

print("\n[JUDGE-TABLE dry run: canonical denominators, each rate judged at OWN denominator milestone]")
fixtures=[(23,30),(24,30),(34,43),(43,43),(81,97),(82,97),(94,97),(334,385),(359,385),(0,29),(29,29)]
F={}
for k,n in fixtures:
    lo,hi=wilson(k,n); F[(k,n)]=judge(k,n)
    print(f"k={k} n={n} rate={k/n:.4f} wilson95=[{lo:.4f},{hi:.4f}] judge={F[(k,n)]} audit={audit(k,n)}")

# 分歧场景:同批累计,三读法判停归属不同(构造累计计数)
print("\n[DIVERGENCE scenarios: constructed cumulative counters]")
# 场景1: issued97, 封死/停牌16, 其余填充81, 无事前失败
print("scen1 sealed16/issued97 filled81:")
print(f"  canonical exec 97/97 judge={judge(97,97)} | fill 81/97 judge={judge(81,97)}  -> STOP attributed to fill only")
print(f"  A_2123    exec 81/97 judge={judge(81,97)} | fill 81/81 judge={judge(81,81)}  -> STOP on exec, fill never reaches milestone")
print(f"  B_literal exec 81/97 judge={judge(81,97)} | fill 81/97 judge={judge(81,97)}  -> same 16 failures STOP both rates (double)")
# 场景2: issued97, ST误纳16, 填充81
print("scen2 ST_misinclusion16/issued97 filled81:")
print(f"  canonical exec 81/97 judge={judge(81,97)} | fill 81/81 judge={judge(81,81)}  -> STOP attributed to exec only (pipeline)")
# 场景3: 混合 issued97, 事前失败8 + 封死8 + 填充81
print("scen3 pre_fail8+sealed8/issued97 filled81:")
print(f"  canonical exec 89/97 judge={judge(89,97)} audit={audit(89,97)} | fill 81/89 judge={judge(81,89)} audit={audit(81,89)}")
print("  note fill denominator 89 not milestone: no fill verdict until attempted hits 97 (issued>97 needed)")

# 滑点沿2117/1665不变(定版不触滑点分母),仅复核构造日
slips=sorted(s["slip"] for s in SIGNALS if s["slip"] is not None)
print(f"\nslippage unchanged by this ruling: valid={len(slips)} slips={slips} median={statistics.median(slips):+.4f}% (<30 legs, no verdict)")

# ---- checks(手算写死) ----
checks=[]
def chk(name,cond,detail=""):
    checks.append(bool(cond)); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")
chk("partition_exhaustive_disjoint_15",
    M["ALL"]["non_exe"]+M["ALL"]["unfilled"]+M["ALL"]["filled"]==15
    and (M["ALL"]["non_exe"],M["ALL"]["unfilled"],M["ALL"]["filled"])==(3,5,7),
    "non_exe3=S03/S07/S14 unfilled5=S02/S09/S11/S13/S15 filled7")
chk("invariant_filled_le_attempted_eq_exe_le_issued",
    all(M[st]["filled"]<=M[st]["attempted"]==M[st]["executable"]<=M[st]["issued"] for st in M))
chk("canonical_12subset_handcalc",
    (C["executable"],C["filled"],C["attempted"])==(10,7,10)
    and abs(C["exec_rate"]-10/12)<1e-12 and abs(C["fill_rate"]-0.70)<1e-12,
    "exec10/12=0.8333 fill7/10=0.7000 (2123 was 8/12,7/8)")
chk("canonical_15_handcalc",
    (M["ALL"]["executable"],M["ALL"]["filled"])==(12,7)
    and abs(M["ALL"]["exec_rate"]-12/15)<1e-12 and abs(M["ALL"]["fill_rate"]-7/12)<1e-12,
    "exec12/15=0.8000 fill7/12=0.5833")
chk("per_stratum_handcalc",
    (M["62_entry"]["issued"],M["62_entry"]["executable"],M["62_entry"]["filled"])==(5,3,1)
    and (M["W4"]["executable"],M["W4"]["filled"])==(3,3)
    and (M["PANIC_entry"]["executable"],M["PANIC_entry"]["filled"])==(2,1)
    and (M["62_exit"]["executable"],M["62_exit"]["filled"])==(2,1),
    "62e 3/5 exe 1/3 fill; W4 3/4,3/3; PANIC 2/2,1/2; exit 2/2,1/2")
chk("double_failure_precedence_S14",
    canonical(SIGNALS[13])=="non_executable",
    "ST+sealed counted once as non-executable, not in fill denominator")
chk("lot_and_exit_sealed_in_fill_S13_S15",
    canonical(SIGNALS[12])=="attempted_unfilled" and canonical(SIGNALS[14])=="attempted_unfilled")
chk("readingB_breaks_invariant", B_att>A_exe and (A_exe,B_att,A_fill)==(8,10,7),
    "attempted10>executable8")
chk("filled_over_issued_reading_invariant",
    A_fill==C["filled"]==7, "7/12 under A/B/C")
chk("exec_times_fill_equals_filled_over_issued",
    abs(C["exec_rate"]*C["fill_rate"]-7/12)<1e-12
    and abs(M["ALL"]["exec_rate"]*M["ALL"]["fill_rate"]-7/15)<1e-12)
chk("wilson_boundaries_2117_unchanged",
    F[(23,30)].startswith("STOP") and F[(24,30)]=="inconclusive_continue"
    and F[(34,43)].startswith("STOP") and F[(43,43)].startswith("EXEC_OK")
    and F[(81,97)].startswith("STOP") and F[(82,97)]=="inconclusive_continue"
    and F[(94,97)].startswith("EXEC_OK") and F[(334,385)].startswith("STOP")
    and F[(359,385)].startswith("EXEC_OK"))
chk("no_peeking_off_milestone",
    F[(0,29)]=="not_milestone_no_verdict" and F[(29,29)]=="not_milestone_no_verdict"
    and judge(81,81)=="not_milestone_no_verdict" and judge(81,89)=="not_milestone_no_verdict")
chk("divergence_scen1_attribution",
    judge(97,97).startswith("EXEC_OK") and judge(81,97).startswith("STOP"))
chk("divergence_scen2_attribution", judge(81,97).startswith("STOP"))
chk("slippage_median_unchanged", len(slips)==6 and abs(statistics.median(slips)-0.10)<1e-9)
_imports={a.name.split(".")[0] for n in ast.walk(ast.parse(open(os.path.abspath(__file__),encoding="utf-8").read()))
          if isinstance(n,ast.Import) for a in n.names}
chk("no_network_imports", not (_imports & {"requests","urllib","socket","http"}), f"imports={sorted(_imports)}")

npass=sum(checks)
print(f"\nSUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass}")
print("VERDICT canonical_partition sealed/suspended/lot->fill_only precheck_fail->exec_only "
      "12subset exec=10/12 fill=7/10 (2123:8/12,7/8) filled/issued=7/12 invariant_ok "
      "dry_run_only real_rates=unverified no_pass_claim")
assert npass==len(checks)
