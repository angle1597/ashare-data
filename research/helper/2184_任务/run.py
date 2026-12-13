# 2184 执行卡加注版复验: 2178卡加注「首FAIL停汇总+回退<=1次、二次FAIL才终态」后
# 对2176单状态机重演三情形 + 198枚举时序层. 任一不一致维持失效.
# 背景: 2181标签层198/198全一致但C情形时序不一致(卡首FAIL即终态码 vs 机首FAIL非终态回退),
# 判2178未加注版失效. 本项只验加注后时序层是否补齐. 纯本地构造, 不联网不真抓取不下单不报过线.
# 回退责任步沿2170/2176既有映射(R3->S7, 其余->S6, 多错误取最早); 加注只改首/二次FAIL时序语义.
GAPS = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"]
ROLLBACK = {"R0_MISSING_INPUT": "S6", "R1_VERSION_MISMATCH": "S6",
            "R2_DUPLICATE_SIGNAL": "S6", "R3_LEG_COUNT_MISMATCH": "S7",
            "R4_TOTAL_MISMATCH": "S6"}
TERMINALS = {"NO_GO_STOP_BOOKING", "NO_GO_REFUSE_DENOM", "NO_GO_INCONSISTENT",
             "GO_RECORD_ONLY", "GO_PAPER_MAIN", "GO_PAPER_EMPTY_RECORD"}  # 2173六行, 无第七终态
INTERIM = "INTERIM:STOP_SUMMARY_ROLLBACK"  # 首FAIL中间态: 停汇总/分母/判停, 非终态, 不入S9
ANNOTATION = "首FAIL停汇总+回退≤1次、二次FAIL才终态"
MAX_ROLLBACK = 1
checks = []
def ck(name, cond, detail=""):
    checks.append(bool(cond))
    print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

def verdict6(s8_broken, reconciler_pass, gaps, denom_main):
    """2173有序六行首命中(2178卡何时停表/2176机VERDICT共用原义)."""
    if s8_broken: return "NO_GO_STOP_BOOKING"                    # 行1
    if (not reconciler_pass) or denom_main is None: return "NO_GO_REFUSE_DENOM"  # 行2
    if gaps and denom_main > 0: return "NO_GO_INCONSISTENT"      # 行3
    if gaps and denom_main == 0: return "GO_RECORD_ONLY"         # 行4
    if not gaps and denom_main > 0: return "GO_PAPER_MAIN"       # 行5
    return "GO_PAPER_EMPTY_RECORD"                               # 行6

def rollback_target(errs):
    return min((ROLLBACK[e] for e in errs), key=lambda x: int(x[1]))

def annotated_card(gaps, denom_if_pass, gate_results, conservation=True):
    """2178加注版执行卡(状态化读法): 守恒破行1即终态不入门; 首FAIL只停汇总+回退<=1次
    (中间态, 不给终态码/不入S9/不发分母); 回退后PASS按行3-6(或PASS但分母None行2)定终态;
    二次FAIL才落行2终态NO_GO_REFUSE_DENOM. 返回(trace, terminal, rollbacks)."""
    gaps = set(gaps); trace = []; rollbacks = 0; attempt = 0
    while True:
        if not conservation:
            term = verdict6(True, False, gaps, None)
            trace.append("TERMINAL:" + term); break
        res = gate_results[min(attempt, len(gate_results) - 1)]; attempt += 1
        if res is True:
            trace.append("GATE:PASS")
            term = verdict6(False, True, gaps, denom_if_pass)
            trace.append("TERMINAL:" + term); break
        errs = res if isinstance(res, list) else ["R1_VERSION_MISMATCH"]
        trace.append("GATE:FAIL")
        if rollbacks >= MAX_ROLLBACK:  # 二次FAIL才终态
            term = verdict6(False, False, gaps, None)
            trace.append("TERMINAL:" + term); break
        trace.append(f"{INTERIM}->{rollback_target(errs)}:NO_DENOM_NO_S9")
        rollbacks += 1
    if term.startswith("GO_"): trace.append("S9")
    return trace, term, rollbacks

def machine(gaps, denom_if_pass, gate_results, conservation=True):
    """2176单状态机重建: S1..S8->[守恒?]->GATE(首FAIL非终态回退<=1)->VERDICT六行->唯一终态,
    S9只经GO终态. 返回(path, trace, terminal, rollbacks); trace为与卡可比的归一事件列."""
    gaps = set(gaps); path = [f"S{i}" for i in range(1, 9)]; trace = []
    rollbacks = 0; attempt = 0
    while True:
        if not conservation:
            path.append("S8:CONSERVATION_BROKEN")
            term = verdict6(True, False, gaps, None)
            path.append("VERDICT:" + term); trace.append("TERMINAL:" + term); break
        res = gate_results[min(attempt, len(gate_results) - 1)]; attempt += 1
        if res is True:
            path.append("GATE:PASS"); trace.append("GATE:PASS")
            term = verdict6(False, True, gaps, denom_if_pass)
            path.append("VERDICT:" + term); trace.append("TERMINAL:" + term); break
        errs = res if isinstance(res, list) else ["R1_VERSION_MISMATCH"]
        path.append("GATE:FAIL:" + ",".join(errs)); trace.append("GATE:FAIL")
        if rollbacks >= MAX_ROLLBACK:  # 二次FAIL: 行2终态, 分母None, 不入S9
            term = verdict6(False, False, gaps, None)
            path.append("VERDICT:" + term); trace.append("TERMINAL:" + term); break
        target = rollback_target(errs)
        path.append(f"ROLLBACK->{target}")
        trace.append(f"{INTERIM}->{target}:NO_DENOM_NO_S9")
        rollbacks += 1
        path += [f"S{i}" for i in range(int(target[1]), 9)]
    if term.startswith("GO_"): path.append("S9"); trace.append("S9")
    return path, trace, term, rollbacks

def old_card_first_fail_terminal():
    """2178未加注版单快照读法(2181判失效的原义): FAIL/None即终态码."""
    return verdict6(False, False, [], None)

def consistent(card_traces, mach_traces):
    """逐格判据: 归一事件列全等(标签+时序), 任一格不等即维持失效."""
    return len(card_traces) == len(mach_traces) and all(
        a == b for a, b in zip(card_traces, mach_traces))

def trace_valid(trace):
    """单条trace时序合法性: 回退<=1; 中间态后不得已有终态; 终态恰一且在S9之前."""
    rb = sum(t.startswith(INTERIM) for t in trace)
    terms = [i for i, t in enumerate(trace) if t.startswith("TERMINAL:")]
    if rb > MAX_ROLLBACK or len(terms) != 1: return False
    if any(t.startswith(INTERIM) for t in trace[terms[0]:]): return False
    if "S9" in trace and trace.index("S9") < terms[0]: return False
    return True

print(f"ANNOTATION {ANNOTATION} (首FAIL中间态={INTERIM}, 非终态不入S9; 二次FAIL才NO_GO_REFUSE_DENOM)")
ck("annotation_semantics_encoded",
   MAX_ROLLBACK == 1 and INTERIM not in TERMINALS
   and "首FAIL" in ANNOTATION and "二次FAIL才终态" in ANNOTATION)

# --- 三情形重演(2178 A/B/C 对 2176机; A分母2178构造2 vs 2176构造3同>0类, 沿2181标注) ---
scen = [
    ("A全就绪假设", dict(gaps=[], denom_if_pass=2, gate_results=[True]),
     dict(gaps=[], denom_if_pass=3, gate_results=[True]), "GO_PAPER_MAIN"),
    ("B组合B降级", dict(gaps=["G1", "G2", "G4", "G5"], denom_if_pass=0, gate_results=[True]),
     dict(gaps=["G1", "G2", "G4", "G5"], denom_if_pass=0, gate_results=[True]), "GO_RECORD_ONLY"),
    ("C对账器FAIL", dict(gaps=[], denom_if_pass=None,
                         gate_results=[["R1_VERSION_MISMATCH"], ["R1_VERSION_MISMATCH"]]),
     dict(gaps=[], denom_if_pass=None,
          gate_results=[["R1_VERSION_MISMATCH"], ["R1_VERSION_MISMATCH"]]), "NO_GO_REFUSE_DENOM"),
]
rows = []
for name, ckw, mkw, exp in scen:
    ctrace, cterm, crb = annotated_card(**ckw)
    path, mtrace, mterm, mrb = machine(**mkw)
    rows.append((name, ctrace, cterm, crb, mtrace, mterm, mrb, exp))
    print(f"TABLE {name} card_trace={' > '.join(ctrace)} card_terminal={cterm} rollbacks={crb} "
          f"machine_terminal={mterm} trace_match={ctrace == mtrace} path={' > '.join(path)}")
ck("A_label_and_timing_match",
   rows[0][1] == rows[0][4] and rows[0][2] == rows[0][5] == "GO_PAPER_MAIN"
   and rows[0][3] == rows[0][6] == 0, "分母2 vs 3同>0类, PASS后定终态入S9")
ck("B_label_and_timing_match",
   rows[1][1] == rows[1][4] and rows[1][2] == rows[1][5] == "GO_RECORD_ONLY"
   and rows[1][3] == rows[1][6] == 0, "同输入同终态, 只记录不计主判")
c_ctrace, c_mtrace = rows[2][1], rows[2][4]
ck("C_first_fail_nonterminal_both",
   c_ctrace[1].startswith(INTERIM) and c_mtrace[1].startswith(INTERIM)
   and not any(t.startswith("TERMINAL:") for t in c_ctrace[:2])
   and "S9" not in c_ctrace[:2],
   "加注卡首FAIL停汇总+回退中间态, 不再首FAIL即终态码(2181失效点已补)")
ck("C_second_fail_terminal_both",
   rows[2][2] == rows[2][5] == "NO_GO_REFUSE_DENOM"
   and c_ctrace[-1] == "TERMINAL:NO_GO_REFUSE_DENOM" and "S9" not in c_ctrace,
   "二次FAIL才终态, 不入S9")
ck("C_rollback_exactly_once_both",
   rows[2][3] == rows[2][6] == 1 and "->S6:" in c_ctrace[1],
   "回退恰1次至责任步S6(R1)")
ck("three_scenarios_trace_all_match",
   consistent([r[1] for r in rows], [r[4] for r in rows])
   and all(r[2] == r[7] for r in rows))

# 附带分支: 首FAIL修正后PASS不得被加注卡误杀(2181指出的误杀路径)
ct, cterm, crb = annotated_card(["G1", "G2", "G4", "G5"], 0,
                                [["R3_LEG_COUNT_MISMATCH"], True])
_, mt, mterm, mrb = machine(["G1", "G2", "G4", "G5"], 0,
                            [["R3_LEG_COUNT_MISMATCH"], True])
print(f"TABLE 首FAIL修正后PASS card_trace={' > '.join(ct)} terminal={cterm} rollbacks={crb}")
ck("fail_then_pass_not_miskilled",
   ct == mt and cterm == mterm == "GO_RECORD_ONLY" and crb == mrb == 1
   and "->S7:" in ct[1], "R3回退S7修正后PASS落GO_RECORD_ONLY, 首FAIL未落终态")

# --- 198枚举时序层全量: GAP代表类11 x 守恒2 x 门序3(PASS首过/FAIL后PASS/二次FAIL) x 分母{None,0,3} ---
gap_cases = [set()] + [{g} for g in GAPS] + [{"G1", "G2", "G4", "G5"}, set(GAPS)]
gate_seqs = {"PASS_FIRST": [True],
             "FAIL_THEN_PASS": [["R2_DUPLICATE_SIGNAL"], True],
             "FAIL_TWICE": [["R2_DUPLICATE_SIGNAL"], ["R2_DUPLICATE_SIGNAL"]]}
counts = {}; total = 0
card_traces, mach_traces = [], []
interim_card = interim_mach = 0
first_fail_terminal_card = 0
rollback_hist = {}
second_fail_cases = second_fail_ok = 0
s9_iff_go = True
cons_broken_cases = cons_broken_clean = 0
old_timing_mismatch = 0
for gaps in gap_cases:
    for cons in (True, False):
        for gname, gseq in gate_seqs.items():
            for denom in (None, 0, 3):
                ct, cterm, crb = annotated_card(gaps, denom, gseq, conservation=cons)
                _, mt, mterm, mrb = machine(gaps, denom, gseq, conservation=cons)
                total += 1; counts[mterm] = counts.get(mterm, 0) + 1
                card_traces.append(ct); mach_traces.append(mt)
                rollback_hist[crb] = rollback_hist.get(crb, 0) + 1
                has_interim_c = any(t.startswith(INTERIM) for t in ct)
                has_interim_m = any(t.startswith(INTERIM) for t in mt)
                interim_card += has_interim_c; interim_mach += has_interim_m
                if has_interim_c:
                    i = next(i for i, t in enumerate(ct) if t.startswith(INTERIM))
                    # 首FAIL时刻(中间态及之前)卡不得已给终态码/S9, 且中间态含停汇总语义
                    if any(t.startswith("TERMINAL:") or t == "S9" for t in ct[:i + 1]) \
                            or "STOP_SUMMARY" not in ct[i]:
                        first_fail_terminal_card += 1
                    # 未加注旧卡在同一时刻恒给终态码 -> 时序不一致(回归对照)
                    if old_card_first_fail_terminal() in TERMINALS:
                        old_timing_mismatch += 1
                if cons and gname == "FAIL_TWICE":
                    second_fail_cases += 1
                    second_fail_ok += (cterm == mterm == "NO_GO_REFUSE_DENOM"
                                       and "S9" not in ct and crb == mrb == 1)
                if not cons:
                    cons_broken_cases += 1
                    cons_broken_clean += (cterm == mterm == "NO_GO_STOP_BOOKING"
                                          and crb == mrb == 0 and not has_interim_c
                                          and "GATE:FAIL" not in ct and "S9" not in ct)
                s9_iff_go &= (("S9" in ct) == cterm.startswith("GO_")
                              and ("S9" in mt) == mterm.startswith("GO_"))
print(f"enumerated={total} terminal_counts={counts} interim_card={interim_card} "
      f"interim_machine={interim_mach} rollback_hist={rollback_hist} "
      f"second_fail_cases={second_fail_cases} old_card_timing_mismatch={old_timing_mismatch}")
ck("enum_198_total", total == 11 * 2 * 3 * 3 == 198)
ck("enum_terminal_label_198_match",
   all(ct[-1] if ct[-1] != "S9" else ct[-2] for ct in card_traces)
   and consistent([ [t for t in ct if t.startswith("TERMINAL:")] for ct in card_traces],
                  [ [t for t in mt if t.startswith("TERMINAL:")] for mt in mach_traces]),
   "终态标签198/198")
ck("enum_timing_trace_198_match", consistent(card_traces, mach_traces),
   "归一事件列(标签+首FAIL中间态+回退+二次FAIL终态+S9)198/198全等")
ck("enum_counts_match_2176",
   counts == {"NO_GO_STOP_BOOKING": 99, "NO_GO_REFUSE_DENOM": 55,
              "NO_GO_INCONSISTENT": 20, "GO_RECORD_ONLY": 20,
              "GO_PAPER_MAIN": 2, "GO_PAPER_EMPTY_RECORD": 2})
ck("enum_interim_66_both", interim_card == interim_mach == 66,
   "守恒ok且门序含FAIL: 11x1x2x3=66, 卡机中间态组数同")
ck("enum_first_fail_never_terminal_card", first_fail_terminal_card == 0,
   "66组首FAIL时刻卡均停汇总中间态, 无一给终态码/S9")
ck("enum_rollback_le1_all", rollback_hist == {0: 132, 1: 66},
   "回退0次132组/1次66组/>1次0组")
ck("enum_second_fail_terminal_all",
   second_fail_cases == 33 and second_fail_ok == 33,
   "二次FAIL 33组全落NO_GO_REFUSE_DENOM终态不入S9(11x1x1x3)")
ck("enum_s9_iff_go_both", s9_iff_go)
ck("enum_conservation_broken_no_gate_no_interim",
   cons_broken_cases == 99 and cons_broken_clean == 99,
   "守恒破99组行1终态, 不入门/不回退/无中间态, 加注不影响行1优先序")
ck("old_unannotated_still_invalid_regression", old_timing_mismatch == 66,
   "未加注旧卡同66组首FAIL仍给终态码, 维持失效; 加注确改变时序语义非空转")
ck("all_traces_timing_valid",
   all(trace_valid(t) for t in card_traces + mach_traces))

# --- 负测试: 篡改任一格/时序/回退次数应被判据抓住(任一不一致维持失效) ---
tampered = [list(r[1]) for r in rows]; tampered[1][-2] = "TERMINAL:GO_PAPER_MAIN"
ck("negative_tamper_scenario_cell_invalid",
   not consistent(tampered, [r[4] for r in rows]), "篡改B格终态判维持失效")
tampered_enum = [list(t) for t in card_traces]
idx = next(i for i, t in enumerate(tampered_enum)
           if any(x.startswith(INTERIM) for x in t))
j = next(i for i, x in enumerate(tampered_enum[idx]) if x.startswith(INTERIM))
tampered_enum[idx][j] = "TERMINAL:NO_GO_REFUSE_DENOM"  # 把首FAIL中间态篡回终态码
ck("negative_tamper_enum_timing_invalid",
   not consistent(tampered_enum, mach_traces), "篡改枚举一格首FAIL时序判维持失效")
double_rb = ["GATE:FAIL", f"{INTERIM}->S6:NO_DENOM_NO_S9", "GATE:FAIL",
             f"{INTERIM}->S6:NO_DENOM_NO_S9", "GATE:PASS", "TERMINAL:GO_RECORD_ONLY", "S9"]
ck("negative_double_rollback_rejected", not trace_valid(double_rb),
   "回退2次的trace被时序合法性判据拒绝")
ck("terminals_six_interim_not_terminal",
   len(TERMINALS) == 6 and set(counts) == TERMINALS
   and all(INTERIM not in t for t in TERMINALS))

all_match = consistent([r[1] for r in rows], [r[4] for r in rows]) \
    and consistent(card_traces, mach_traces)
print(f"CARD_VERDICT {'VALID_ANNOTATED' if all_match else 'INVALID_MAINTAINED'} "
      f"label_layer=198/198 timing_layer=198/198 interim=66/66 rollback_max=1")
print("CONCLUSION 加注版执行卡与2176单状态机三情形+198枚举标签与时序全一致(首FAIL停汇总非终态回退<=1次、"
      "二次FAIL才终态), 2181时序失效点已补; 未加注版仍失效. 只演练不下单不报过线, 正式过线0.")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks) - sum(checks)}")
assert all(checks)
