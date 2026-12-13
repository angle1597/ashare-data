# 2181 执行卡与单状态机一致性: 2178三情形动作 vs 2176单状态机终态逐情形对表 + 198枚举全量重演
# 任一不一致判执行卡失效. 纯本地构造, 不联网不下单不报过线. 源: 2176/2178 report PAT status200且与本地逐字一致(见report.md)
GAPS=["G1","G2","G3","G4","G5","G6","G7","G8"]
ROLLBACK={"R0_MISSING_INPUT":"S6","R1_VERSION_MISMATCH":"S6","R2_DUPLICATE_SIGNAL":"S6",
          "R3_LEG_COUNT_MISMATCH":"S7","R4_TOTAL_MISMATCH":"S6"}
TERMINALS={"NO_GO_STOP_BOOKING","NO_GO_REFUSE_DENOM","NO_GO_INCONSISTENT",
           "GO_RECORD_ONLY","GO_PAPER_MAIN","GO_PAPER_EMPTY_RECORD"}
checks=[]
def ck(name,cond,detail=""):
    checks.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

def card_verdict(s8_broken,reconciler_pass,gaps,denom_main):
    """2178执行卡何时停表(2173有序6行首命中), 原样重建. 无回退/重试概念: 输入快照->唯一动作码."""
    if s8_broken: return "NO_GO_STOP_BOOKING"
    if (not reconciler_pass) or denom_main is None: return "NO_GO_REFUSE_DENOM"
    if gaps and denom_main>0: return "NO_GO_INCONSISTENT"
    if gaps and denom_main==0: return "GO_RECORD_ONLY"
    if not gaps and denom_main>0: return "GO_PAPER_MAIN"
    return "GO_PAPER_EMPTY_RECORD"

def machine(gaps,denom_if_pass,gate_results,conservation=True):
    """2176单状态机重建: S1..S8->[守恒?]->GATE(FAIL回退<=1次)->VERDICT六行->唯一终态, S9只经GO.
    返回(path,terminal,interim) interim=首FAIL时是否非终态回退."""
    gaps=set(gaps); path=[f"S{i}" for i in range(1,9)]; retries=0; attempt=0; interim=False
    while True:
        if not conservation:
            path.append("S8:CONSERVATION_BROKEN"); term=card_verdict(True,False,[],None)
            path.append("VERDICT:"+term); break
        res=gate_results[min(attempt,len(gate_results)-1)]; attempt+=1
        if res is True:
            path.append("GATE:PASS"); term=card_verdict(False,True,gaps,denom_if_pass)
            path.append("VERDICT:"+term); break
        errs=res if isinstance(res,list) else ["R1_VERSION_MISMATCH"]
        path.append("GATE:FAIL:"+",".join(errs))
        if retries>=1:
            term=card_verdict(False,False,gaps,None); path.append("VERDICT:"+term); break
        interim=True  # 首FAIL非终态: 必须回退重跑, 不得落终态(2176定版)
        target=min((ROLLBACK[e] for e in errs),key=lambda x:int(x[1]))
        path.append(f"ROLLBACK->{target}"); retries+=1
        path+=[f"S{i}" for i in range(int(target[1]),9)]
    if term.startswith("GO_"): path.append("S9")
    return path,term,interim

def consistent(card_actions,machine_terminals):
    """一致性判据: 逐情形动作码==终态码, 任一格不等即失效."""
    return len(card_actions)==len(machine_terminals) and all(a==t for a,t in zip(card_actions,machine_terminals))

# --- 三情形逐情形对表 ---
# A全就绪: 2178 denom=2, 2176 denom=3 (值不同, 同为>0类); B组合B: 两边同输入; C对账FAIL: 2178单快照FAIL/None,
# 2176对应二次FAIL才落终态, 首FAIL为非终态回退.
scen=[
 ("A全就绪假设",dict(s8_broken=False,reconciler_pass=True,gaps=[],denom_main=2),
  dict(gaps=[],denom_if_pass=3,gate_results=[True])),
 ("B组合B降级",dict(s8_broken=False,reconciler_pass=True,gaps=["G1","G2","G4","G5"],denom_main=0),
  dict(gaps=["G1","G2","G4","G5"],denom_if_pass=0,gate_results=[True])),
 ("C对账器FAIL",dict(s8_broken=False,reconciler_pass=False,gaps=[],denom_main=None),
  dict(gaps=[],denom_if_pass=None,gate_results=[["R1_VERSION_MISMATCH"],["R1_VERSION_MISMATCH"]])),
]
card_acts=[]; mach_terms=[]; rows=[]
for name,ckw,mkw in scen:
    act=card_verdict(**ckw); path,term,interim=machine(**mkw)
    card_acts.append(act); mach_terms.append(term); rows.append((name,act,term,path,interim))
    print(f"TABLE {name} card_action={act} machine_terminal={term} label_match={act==term} path={' > '.join(path)}")
ck("A_label_match",rows[0][1]==rows[0][2]=="GO_PAPER_MAIN","denom值2 vs 3不同但同>0类,终态同")
ck("A_denom_sign_class_same",(2>0)==(3>0))
ck("B_label_match",rows[1][1]==rows[1][2]=="GO_RECORD_ONLY","同输入同终态")
ck("C_label_match_only_after_second_fail",rows[2][1]==rows[2][2]=="NO_GO_REFUSE_DENOM" and rows[2][4],
   "标签须二次FAIL才对上")
# 时序层: 2178 C在首FAIL快照即给出终态码NO_GO_REFUSE_DENOM; 2176首FAIL是非终态回退, 禁落终态.
# 执行卡无'首FAIL停汇总+回退<=1次'中间态表示 -> 字面读法下时序不一致.
first_fail_card=card_verdict(False,False,[],None)
_,_,first_fail_interim=machine([],0,[["R1_VERSION_MISMATCH"],True])
timing_mismatch = first_fail_card in TERMINALS and first_fail_interim
ck("C_timing_mismatch_detected",timing_mismatch,
   f"卡首FAIL即终态码{first_fail_card}, 状态机首FAIL非终态回退interim={first_fail_interim} -> 任一不一致判执行卡失效(未加注版)")
# 加注读法模拟: 首FAIL=停汇总+回退, 二次FAIL才终态 -> 与状态机全程一致(修订建议的可行性)
clarified_seq=["STOP_SUMMARY_ROLLBACK","NO_GO_REFUSE_DENOM"]
ck("clarified_reading_would_match",clarified_seq[-1]==rows[2][2] and rows[2][4],
   "加注'首FAIL非终态回退<=1,二次FAIL才NO_GO'后C全程一致")

# --- 198枚举全量重演: GAP代表类11 x 守恒2 x 门序3 x 分母{None,0,3} (2176原枚举) ---
gap_cases=[set()]+[{g} for g in GAPS]+[{"G1","G2","G4","G5"},set(GAPS)]
gate_seqs={"PASS_FIRST":[True],"FAIL_THEN_PASS":[["R2_DUPLICATE_SIGNAL"],True],
           "FAIL_TWICE":[["R2_DUPLICATE_SIGNAL"],["R2_DUPLICATE_SIGNAL"]]}
counts={}; total=0; label_all=True; s9_iff_go=True; interim_cases=0; card_terminal_at_interim=0
enum_card=[]; enum_mach=[]
for gaps in gap_cases:
 for cons in (True,False):
  for gname,gseq in gate_seqs.items():
   for denom in (None,0,3):
    path,term,interim=machine(gaps,denom,gseq,conservation=cons)
    # 卡快照取终局事实: 守恒破/最终PASS与否/终局分母(二次FAIL分母None)
    final_pass = cons and gname!="FAIL_TWICE"
    act=card_verdict(not cons,final_pass,gaps,denom if final_pass else None)
    total+=1; counts[term]=counts.get(term,0)+1
    label_all &= (act==term); enum_card.append(act); enum_mach.append(term)
    s9_iff_go &= (("S9" in path)==term.startswith("GO_"))
    if interim:
        interim_cases+=1
        # 中间态时刻卡快照(FAIL/None)给出的码恒为终态码, 状态机此时非终态
        if card_verdict(False,False,gaps,None) in TERMINALS: card_terminal_at_interim+=1
print(f"enumerated={total} terminal_counts={counts} interim_first_fail_cases={interim_cases}")
ck("enum_198_total",total==11*2*3*3==198)
ck("enum_198_label_all_match",label_all and consistent(enum_card,enum_mach),"终局快照下卡动作==机终态 198/198")
ck("enum_counts_match_2176",counts=={"NO_GO_STOP_BOOKING":99,"NO_GO_REFUSE_DENOM":55,"NO_GO_INCONSISTENT":20,
   "GO_RECORD_ONLY":20,"GO_PAPER_MAIN":2,"GO_PAPER_EMPTY_RECORD":2})
ck("enum_s9_iff_go",s9_iff_go)
ck("enum_interim_gap_quantified",interim_cases==66 and card_terminal_at_interim==66,
   "198中66组含首FAIL中间态(守恒ok且门序含FAIL: 11x1x2x3), 卡在该时刻恒给终态码而机非终态")

# --- 负测试: 故意篡改一格应判失效 ---
tampered=list(card_acts); tampered[1]="GO_PAPER_MAIN"  # B格篡改
ck("negative_tamper_scenario_cell_invalid",not consistent(tampered,mach_terms),
   f"篡改B格{card_acts[1]}->{tampered[1]}判失效={not consistent(tampered,mach_terms)}")
tampered_enum=list(enum_card); tampered_enum[0]="GO_PAPER_MAIN" if enum_mach[0]!="GO_PAPER_MAIN" else "GO_RECORD_ONLY"
ck("negative_tamper_enum_cell_invalid",not consistent(tampered_enum,enum_mach),"篡改枚举一格判失效")
ck("terminals_six_no_seventh",len(TERMINALS)==6 and set(counts)==TERMINALS)

verdict_card = "INVALID_UNANNOTATED" if timing_mismatch else "VALID"
print(f"CARD_VERDICT {verdict_card} label_layer=198/198+三情形标签全对 timing_layer=C首FAIL时序不一致")
print("CONCLUSION 标签层全一致但C情形时序不一致(卡首FAIL即终态码 vs 机首FAIL非终态回退),按任一不一致判执行卡失效;加注首FAIL回退条款后复验方有效,不下单不报过线。")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
