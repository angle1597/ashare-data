# 2176 对账门与go/no-go串联唯一路径: 2170 S8后PASS门 + 2173六行矩阵 -> 单状态机
# 只演练不真抓取不下单; GO仅纸面记录/主判计数资格, 非真钱非过线. 纯本地构造.
# 唯一路径: S1..S8 -> [S8守恒?] -> GATE(2170,失败回退<=1次) -> VERDICT(2173六行有序首命中) -> 唯一终态
# S9判停位只在终态GO_*时进入(记录型只记录不计分母); NO_GO_*终态一律不入S9.
GAPS={"G1":"isST留空事前失败(09:25)","G2":"记录器可达性未核实(09:25)","G3":"capture_ts_auction未落盘(09:25)",
"G4":"首分钟bar源未verified(09:31)","G5":"primary_ledger未定(盘后)","G6":"未填充计分子/递补未裁定(盘后)",
"G7":"C1补账/冲减未实现(盘后)","G8":"校验器语义盲区/枚举占位(盘后)"}
STEPS=[f"S{i}" for i in range(1,10)]
SEQ=STEPS[:8]+["GATE_RECONCILER_PASS","VERDICT_6ROW","TERMINAL","S9_if_GO"]
# 2170回退唯一映射(多错误取最早责任步); 重跑上限1次
ROLLBACK={"R0_MISSING_INPUT":"S6","R1_VERSION_MISMATCH":"S6","R2_DUPLICATE_SIGNAL":"S6",
          "R3_LEG_COUNT_MISMATCH":"S7","R4_TOTAL_MISMATCH":"S6"}
MAX_RETRY=1
TERMINALS={"NO_GO_STOP_BOOKING","NO_GO_REFUSE_DENOM","NO_GO_INCONSISTENT",
           "GO_RECORD_ONLY","GO_PAPER_MAIN","GO_PAPER_EMPTY_RECORD"}  # =2173六行结论, 无第七终态

def verdict6(gaps, reconciler_pass, denom_main, conservation_ok):
    """2173六行有序首命中, 原样嵌入状态机VERDICT态."""
    if not conservation_ok: return "NO_GO_STOP_BOOKING"          # 行1
    if (not reconciler_pass) or denom_main is None: return "NO_GO_REFUSE_DENOM"  # 行2
    if gaps and denom_main>0: return "NO_GO_INCONSISTENT"        # 行3
    if gaps and denom_main==0: return "GO_RECORD_ONLY"           # 行4
    if not gaps and denom_main>0: return "GO_PAPER_MAIN"         # 行5
    return "GO_PAPER_EMPTY_RECORD"                               # 行6

def run_machine(name, gaps, denom_if_pass, gate_results, conservation=(True,True)):
    """gate_results: 每次到门的结果列表, True=PASS, False或错误码列表=FAIL.
    conservation: (首跑S8, 重跑S8). 返回(path, terminal). 确定性单状态机, 无分叉选择."""
    gaps=set(gaps); assert gaps<=set(GAPS)
    path=list(STEPS[:8]); retries=0; attempt=0
    while True:
        cons=conservation[min(attempt,len(conservation)-1)]
        if not cons:  # 行1优先于门: 守恒破账不可对账, 不入门不入S9
            path.append("S8:CONSERVATION_BROKEN")
            term=verdict6(gaps,False,None,False); path.append("VERDICT:"+term); break
        res=gate_results[min(attempt,len(gate_results)-1)]; attempt+=1
        if res is True:
            path.append("GATE:PASS")
            term=verdict6(gaps,True,denom_if_pass,True); path.append("VERDICT:"+term); break
        errs=res if isinstance(res,list) else ["R1_VERSION_MISMATCH"]
        path.append("GATE:FAIL:"+",".join(errs))
        if retries>=MAX_RETRY:  # 二次FAIL: 行2终态, 分母None, 不入S9 (2170停+2173行2同终态)
            term=verdict6(gaps,False,None,True); path.append("VERDICT:"+term); break
        target=min((ROLLBACK[e] for e in errs),key=lambda x:STEPS.index(x))
        path.append(f"ROLLBACK->{target}"); retries+=1
        path+=STEPS[STEPS.index(target):8]  # 自责任步重跑至S8再入门; GAP事实不因补账消失
    if term.startswith("GO_"): path.append("S9")  # 判停位: GO_RECORD_ONLY只记录, cum未达30/43/97/385不判停
    print(f"SCENARIO {name} gaps={sorted(gaps)} denom_if_pass={denom_if_pass} "
          f"path={' > '.join(path)} terminal={term}")
    return path,term

checks=[]
def ck(name,cond,detail=""):
    checks.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

print("SEQ "+" > ".join(SEQ))
ck("gate_after_S8_before_verdict_S9", SEQ.index("S8")<SEQ.index("GATE_RECONCILER_PASS")<SEQ.index("VERDICT_6ROW")<SEQ.index("S9_if_GO"))
ck("terminals_equal_2173_six_rows", len(TERMINALS)==6)

# 三情形(2168/2170原三情形) + 二次FAIL情形: 各落唯一终态
p1,t1=run_machine("全就绪(假设)",[],3,[True])                       # 2166型attempts3构造; 现实GAP8仍在
p2,t2=run_machine("组合B降级",["G1","G2","G4","G5"],0,[True])      # 2167分母0
p3,t3=run_machine("isST事前失败",["G1"],0,[True])                   # 事前失败不入填充分母->分母0
p4,t4=run_machine("二次FAIL",[],None,[["R1_VERSION_MISMATCH"],["R1_VERSION_MISMATCH"]])
ck("scenario_ready_terminal", t1=="GO_PAPER_MAIN" and p1[-1]=="S9" and p1.count("GATE:PASS")==1)
ck("scenario_downgrade_terminal", t2=="GO_RECORD_ONLY" and p2[-1]=="S9", "PASS≠计主判,分母0只记录入S9记录位")
ck("scenario_isST_terminal", t3=="GO_RECORD_ONLY" and p3[-1]=="S9", "与组合B同终态不同触发标签,每情形终态唯一")
ck("scenario_second_fail_terminal", t4=="NO_GO_REFUSE_DENOM" and "S9" not in p4
   and sum(x.startswith("GATE:FAIL") for x in p4)==2 and "ROLLBACK->S6" in p4,
   "2173情形C(对账FAIL)在此机为非终态首FAIL回退,二次FAIL才落行2终态")
ck("four_scenarios_single_terminal_each", all(t in TERMINALS for t in (t1,t2,t3,t4)))

# 其余分支: 首FAIL修正后PASS / 守恒破 / GAP误计 / 空账 / PASS但分母None
p5,t5=run_machine("首FAIL修正后PASS(组合B)",["G1","G2","G4","G5"],0,[["R3_LEG_COUNT_MISMATCH"],True])
ck("retry_pass_rollback_S7_then_verdict", t5=="GO_RECORD_ONLY" and "ROLLBACK->S7" in p5 and p5[-1]=="S9")
p6,t6=run_machine("S8守恒破",[],3,[True],conservation=(False,False))
ck("conservation_break_row1_no_gate_no_s9", t6=="NO_GO_STOP_BOOKING" and not any(x.startswith("GATE") for x in p6) and "S9" not in p6)
p7,t7=run_machine("GAP触发误计分母",["G5"],3,[True])
ck("inconsistent_row3_terminal_no_s9", t7=="NO_GO_INCONSISTENT" and "S9" not in p7,
   "纠正须新一轮运行重入门,本轮不循环救活")
p8,t8=run_machine("无GAP空账",[],0,[True])
ck("empty_row6", t8=="GO_PAPER_EMPTY_RECORD" and p8[-1]=="S9")
p9,t9=run_machine("PASS但分母None",[],None,[True])
ck("pass_but_denom_none_row2", t9=="NO_GO_REFUSE_DENOM" and "S9" not in p9)

# 全组合枚举唯一终态: GAP代表类11 x 守恒2 x 门序3(PASS/FAIL后PASS/二次FAIL) x 分母{None,0,3}
gap_cases=[set()]+[{g} for g in GAPS]+[{"G1","G2","G4","G5"},set(GAPS)]
gate_seqs={"PASS_FIRST":[True],"FAIL_THEN_PASS":[["R2_DUPLICATE_SIGNAL"],True],
           "FAIL_TWICE":[["R2_DUPLICATE_SIGNAL"],["R2_DUPLICATE_SIGNAL"]]}
import io,contextlib
counts={}; total=0; s9_iff_go=True; go_implies_pass=True
for gaps in gap_cases:
 for cons in (True,False):
  for gname,gseq in gate_seqs.items():
   for denom in (None,0,3):
    with contextlib.redirect_stdout(io.StringIO()):
        path,term=run_machine("enum",gaps,denom,gseq,conservation=(cons,cons))
    total+=1; counts[term]=counts.get(term,0)+1
    s9_iff_go &= (("S9" in path)==term.startswith("GO_"))
    go_implies_pass &= (not term.startswith("GO_")) or ("GATE:PASS" in path and cons)
print(f"enumerated={total} terminal_counts={counts}")
ck("enum_198_all_single_terminal", total==11*2*3*3==198 and set(counts)==TERMINALS)
ck("enum_s9_iff_go_terminal", s9_iff_go)
ck("enum_go_implies_gate_pass_and_conservation", go_implies_pass)
ck("enum_second_fail_never_go", all(
    verdict6(g,False,None,True)=="NO_GO_REFUSE_DENOM" for g in gap_cases))
print(f"FUNNEL steps=9 gate=1 verdict_rows=6 terminals=6 scenarios=4 enum={total}")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
assert all(checks)
