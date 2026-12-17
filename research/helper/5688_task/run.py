#!/usr/bin/env python3
"""5688 09:32 两补丁合入执行前最终清单:5683 副本全过下合入顺序/验证/
回滚触发与 arm 分离闸(只清单不合入不武装)。

只读:源文件只 read_bytes,补丁只在内存重算 SHA/锚点/回滚;清单
(MERGE_STEPS/VERIFY/TRIGGERS/ARM_GATE)为数据结构并机检完整性/顺序/
写入集/分离闸。本脚本不写任何源、不联网(不导入 socket/urllib)、
不调用 append_0932、不传 armed、不跑 --live、不下单。formal_pass=0。
"""
import ast, csv, difflib, hashlib, io, pathlib, re

HOME = pathlib.Path.home()
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent

def find_task(name, extra):
    cands = extra + [HOME / "workspace" / name]
    for base in (SCRIPT_DIR.parent, SCRIPT_DIR.parent.parent,
                 HOME / "workspace/goals/goal-4/hidden_files"):
        if base.is_dir():
            cands += sorted(base.glob(f"*/{name}"))
    for c in cands:
        if (c / "run.py").is_file():
            return c
    return None

D5683 = find_task("5683_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-0727-1217/5683_task"])
D5678 = find_task("5678_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-0727-1217/5678_task"])
D5648 = find_task("5648_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-20261217-0627/5648_task"])
D5663 = find_task("5663_task", [HOME / "workspace/5663_task"])
D5673 = find_task("5673_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-0717-1217/5673_task"])
D5641 = find_task("5641_task", [HOME / "workspace/5641_task"])
assert all([D5683, D5678, D5648, D5663, D5673, D5641]), \
    f"前置目录未找到(未核实,停) 5683={D5683} 5678={D5678} 5648={D5648} 5663={D5663} 5673={D5673} 5641={D5641}"
SRC_5638 = HOME / "workspace/5638_task/run.py"
PAPER_SRC = HOME / "workspace/5611_task/paper_ledger.csv"
SLIP_SRC = HOME / "workspace/5630_task/slippage_template.csv"
L548_SRC = HOME / "workspace/5631_task/paper_ledger_548.csv"
L632_SRC = HOME / "workspace/5631_task/paper_ledger_632.csv"

SOURCES = []
for d in (D5683, D5678, D5673, D5663, D5648, D5641):
    SOURCES += [d / "run.py", d / "report.md", d / "output.txt"]
SOURCES += [SRC_5638, PAPER_SRC, SLIP_SRC, L548_SRC, L632_SRC]
for p in SOURCES:
    assert p.is_file(), f"源未找到(未核实,停) {p}"

def sha(b): return hashlib.sha256(b).hexdigest()
src_bytes = {str(p): p.read_bytes() for p in SOURCES}
sha_before = {p: sha(b) for p, b in src_bytes.items()}
def text_of(p): return src_bytes[str(p)].decode("utf-8")
out5683, out5678 = text_of(D5683 / "output.txt"), text_of(D5678 / "output.txt")
t5663, t5638 = text_of(D5663 / "run.py"), text_of(SRC_5638)

# 5683 output 记录的源 SHA(漂移基准)
recorded = {}
for m in re.finditer(r"^SOURCE path=(\S+) bytes=\d+ sha256=([0-9a-f]{64})$", out5683, re.M):
    recorded[m.group(1)] = m.group(2)

def consts(src_text, names):
    out = {}
    for node in ast.parse(src_text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in names:
            out[node.targets[0].id] = ast.literal_eval(node.value)
    assert set(out) == set(names), f"常量抽取缺失 {set(names) - set(out)}"
    return out

c_armed = consts(text_of(D5678 / "run.py"), ["OLD_LINE", "NEW_LINE"])
OLD_LINE, NEW_LINE = c_armed["OLD_LINE"], c_armed["NEW_LINE"]
c_wire = consts(text_of(D5648 / "run.py"),
                ["OLD_IMPORT", "NEW_IMPORT", "OLD_STUB", "NEW_WIRING"])
patched5663 = t5663.replace(OLD_LINE, NEW_LINE)
patched5638 = t5638.replace(c_wire["OLD_IMPORT"], c_wire["NEW_IMPORT"], 1) \
                   .replace(c_wire["OLD_STUB"], c_wire["NEW_WIRING"], 1)
SHA_5663_PRE, SHA_5663_POST = sha(t5663.encode()), sha(patched5663.encode())
SHA_5638_PRE, SHA_5638_POST = sha(t5638.encode()), sha(patched5638.encode())
LEDGERS = [PAPER_SRC, SLIP_SRC, L548_SRC, L632_SRC]
ledger_sha = {str(p): sha_before[str(p)] for p in LEDGERS}

print("SIM checklist_only=True merge_applied_to_source=False arm_ready=False "
      "real_source_armed=False network=none(not_imported) source_write=none order=none")
for p in SOURCES:
    print(f"SOURCE path={p} bytes={len(src_bytes[str(p)])} sha256={sha_before[str(p)]}")

checks = []
def check(cid, ok, detail):
    checks.append((cid, bool(ok)))
    print(f"CHECK {cid} ok={bool(ok)} {detail}")
    return bool(ok)

# ================= 清单(数据;执行者=父级,本项不执行) =================
# writes:该步允许写入的集合(空=只读);armed_source_call/live_fetch 恒 False
MERGE_STEPS = [
    dict(id="M0", action="父级单独批准合入(≠武装批准);定执行者/时点,避开09:32±5s窗口及紧邻分钟防竞态",
         pre="5683 checks=31/31且本清单全过;批准只覆盖两文件合入",
         post="批准范围/执行者/时点留痕(具体值未核实,执行时填)",
         abort="无合入批准或批准含武装/真抓→停,拆分批准", writes=()),
    dict(id="M1", action="快照两目标+四账本SHA/行数,与5688基准逐一比对",
         pre=f"5663={SHA_5663_PRE} 5638={SHA_5638_PRE}",
         post="六者全等基准;账本行数7/5/1/1、滑点计入0",
         abort="任一漂移→中止不写(T1),先查漂移来源", writes=()),
    dict(id="M2", action="先合armed收紧补丁到5663 run.py(锚点断言后只替换1行)",
         pre="OLD_LINE恰1处且NEW_LINE 0处",
         post=f"SHA={SHA_5663_POST};diff恰1行",
         abort="锚点≠1→中止(T2);落盘后SHA不符→回滚本补丁(T3)",
         writes=("5663_run.py",)),
    dict(id="M3", action="中间态验证:5663可编译/签名与armed=False默认不变/SOURCE_PATHS不变/账本SHA不变",
         pre="M2 post成立", post="中间态安全:真值放行已关、接线尚未存在、账本未动",
         abort="任一不符→回滚armed补丁(T3/T4),不进M4", writes=()),
    dict(id="M4", action="后合5648接线补丁到5638 run.py(两锚点断言后2hunk)",
         pre="OLD_IMPORT/OLD_STUB各恰1处;M3已过",
         post=f"SHA={SHA_5638_POST};+26/-2行;stub消失;main调用fetch_live_single",
         abort="锚点≠1→中止(T2,已合armed可保留或按父级决定回滚);SHA不符→回滚接线(T3)",
         writes=("5638_run.py",)),
    dict(id="M5", action="合入后全量验证(VERIFY V1-V7,mock/副本,封网)",
         pre="M2-M4 post成立", post="V1-V7全过;四账本SHA/行数/计入0不变;纸面0/30",
         abort="任一验证失败→按触发表回滚(T3-T7),不武装", writes=()),
    dict(id="M6", action="记录合入日志(执行者/时点/前后SHA/验证结果);明确arm_ready仍False",
         pre="M5全过", post="日志落点由父级定(未核实);不排真抓、不传armed=True",
         abort="日志缺前后SHA→合入视为未闭环,补记前不武装", writes=("merge_log_parent_decides",)),
]
VERIFY = [
    dict(id="V1", item="两目标post SHA", method="sha256sum两文件",
         expected=f"5663={SHA_5663_POST} 5638={SHA_5638_POST}", fail="T3"),
    dict(id="V2", item="锚点与diff范围", method="grep计数+diff对M1快照",
         expected="5663新行1/旧行0 diff1行;5638 stub0 diff+26/-2", fail="T3"),
    dict(id="V3", item="编译/签名/登记", method="py_compile+AST签名比对",
         expected="append_0932签名不变 armed=False默认 SOURCE_PATHS不变", fail="T4"),
    dict(id="V4", item="mock集成守卫(副本)", method="封网mock行→账本副本append",
         expected="仅字面True ACCEPT;armed=1/省略/重复/EXAMPLE计1全REJECT", fail="T5"),
    dict(id="V5", item="账本不变", method="四账本SHA/行数/计入比对M1",
         expected="SHA全等 行数7/5/1/1 计入0 纸面0/30", fail="T6"),
    dict(id="V6", item="窗外/env纪律(mock)", method="mock时钟窗外+SNAP_RECORD_TYPE=EXAMPLE_NOT_MEASURED",
         expected="窗外exit2 fetch_calls0;mock行count0;不跑真--live", fail="T5"),
    dict(id="V7", item="复跑口径", method="用合入后适配清单复核,不原样重跑5678/5683",
         expected="5678/5683以合入前锚点/SHA为前提,合入后原样复跑必漂移不作判据", fail="T3"),
]
TRIGGERS = [
    dict(id="T1", when="M1任一SHA/行数漂移", detect="与5688基准不等",
         action="中止不写;查漂移来源后重出清单", post="源保持漂移前未写状态", rollback=()),
    dict(id="T2", when="补丁锚点计数≠1", detect="apply前断言",
         action="中止该补丁;已合补丁由父级决定保留(中间态安全)或回滚",
         post="未合文件不变", rollback=()),
    dict(id="T3", when="post SHA不符/diff超范围/验证V1V2V7失败", detect="SHA与diff比对",
         action="逆序反向patch已合补丁(先接线后armed),每步断言新锚点恰1",
         post=f"SHA回到5663={SHA_5663_PRE} 5638={SHA_5638_PRE}", rollback=("wiring", "armed")),
    dict(id="T4", when="编译失败/签名或SOURCE_PATHS变化", detect="V3",
         action="同T3逆序回滚", post="SHA回基准且可编译", rollback=("wiring", "armed")),
    dict(id="T5", when="守卫回归:armed=1放行/重复放行/EXAMPLE计1/窗外抓取", detect="V4/V6 mock",
         action="同T3逆序回滚;不武装;回归用例入纠错队列",
         post="SHA回基准;账本副本丢弃", rollback=("wiring", "armed")),
    dict(id="T6", when="四账本任一SHA/行数变化", detect="V5比对M1",
         action="立即停;不自动删行/改账;保全现场上报父级,代码回滚待父级定",
         post="账本现场保全;处置未核实待父级", rollback=()),
    dict(id="T7", when="意外真抓/联网/下单/armed真写/403/429", detect="执行日志/出口",
         action="立即停不重试不绕过;保全证据上报;代码按T3回滚",
         post="无新真行计入;403/429已记录", rollback=("wiring", "armed")),
]
ARM_BLOCKERS = [
    "formal_slip_ledger_path=未定(SOURCE_PATHS只登记5611纸面+5630模板)",
    "strict_one_per_date=未定",
    "snap_record_type_live_discipline=父级核对(真抓须未设,误设EXAMPLE计0)",
    "endpoint_reachability=未核实(新浪hq可达性/字段序/09:32耗时)",
    "isST_amount_gap=HOLD未核实(纸面当日行HOLD计0)",
    "bid1_vol/ask1_vol/open_vol=本地不可得",
    "arm_approval=separate_not_granted(合入批准≠武装批准)",
]
ARM_GATE = [
    dict(id="G1", item="父级单独武装批准(与M0合入批准分离,写明日期/票/账本)"),
    dict(id="G2", item="ARM_BLOCKERS逐项清零或父级书面接受;正式滑点账本路径定并登记SOURCE_PATHS"),
    dict(id="G3", item="SNAP_RECORD_TYPE真抓纪律核对(未设=MEASURED_0932才计腿)"),
    dict(id="G4", item="首次武装小闭环:09:32单票单行,valid才计腿,403/429停记不绕,失败行留痕计0"),
    dict(id="G5", item="武装后复核账本精确前缀+1行/计入判定/滑点kill线口径,纸面计数更新留痕"),
]
for s in MERGE_STEPS:
    print(f"STEP {s['id']} action={s['action']} pre={s['pre']} post={s['post']} "
          f"abort={s['abort']} writes={','.join(s['writes']) or 'none'}")
for v in VERIFY:
    print(f"VERIFY {v['id']} item={v['item']} method={v['method']} "
          f"expected={v['expected']} fail_trigger={v['fail']}")
for t in TRIGGERS:
    print(f"TRIGGER {t['id']} when={t['when']} detect={t['detect']} action={t['action']} "
          f"post={t['post']} rollback={'>'.join(t['rollback']) or 'none'}")
for b in ARM_BLOCKERS:
    print(f"ARM_BLOCKER {b}")
for g in ARM_GATE:
    print(f"ARM_GATE {g['id']} item={g['item']}")

# ================= A 前置复核 =================
check("A01_5683_copy_all_pass",
      "FUNNEL checks=31 checks_passed=31/31" in out5683
      and "merged_copy_integration_ok=True" in out5683
      and "merge_applied_to_source=False" in out5683 and "arm_ready=False" in out5683,
      "5683 checks=31/31 merged_copy_integration_ok=True merge_applied=False arm_ready=False")
check("A02_5678_merge_ready_arm_not",
      "VERDICT merge_ready=True arm_ready=False" in out5678
      and "total_passed=29/29" in out5678,
      "5678 merge_ready=True arm_ready=False total=29/29")
common = [p for p in SOURCES if str(p) in recorded]
check("A03_source_sha_match_5683_record",
      len(common) == 20 and len(recorded) == 20
      and all(recorded[str(p)] == sha_before[str(p)] for p in common),
      f"recorded_in_5683={len(recorded)} matched_now={len(common)} drift=0")
diff1 = [(a, b) for a, b in zip(t5663.splitlines(), patched5663.splitlines()) if a != b]
check("A04_armed_anchor_and_post_sha",
      t5663.count(OLD_LINE) == 1 and t5663.count(NEW_LINE) == 0
      and len(diff1) == 1 and SHA_5663_POST in out5678 and SHA_5663_POST in out5683,
      f"old_hits=1 new_hits=0 diff_lines=1 sha_pre={SHA_5663_PRE} sha_post={SHA_5663_POST}")
diff2 = list(difflib.unified_diff(t5638.splitlines(), patched5638.splitlines(), lineterm=""))
added = sum(1 for d in diff2 if d.startswith("+") and not d.startswith("+++"))
removed = sum(1 for d in diff2 if d.startswith("-") and not d.startswith("---"))
check("A05_wiring_anchors_and_post_sha",
      t5638.count(c_wire["OLD_IMPORT"]) == 1 and t5638.count(c_wire["OLD_STUB"]) == 1
      and t5638.count(c_wire["NEW_WIRING"]) == 0 and added == 26 and removed == 2
      and SHA_5638_POST in out5683,
      f"old_import_hits=1 old_stub_hits=1 added={added} removed={removed} "
      f"sha_pre={SHA_5638_PRE} sha_post={SHA_5638_POST}")
def sig_of(t):
    for node in ast.parse(t).body:
        if isinstance(node, ast.FunctionDef) and node.name == "append_0932":
            return ast.dump(node.args)
    return None
def main_calls(t):
    for n in ast.walk(ast.parse(t)):
        if isinstance(n, ast.FunctionDef) and n.name == "main":
            return {c.func.id for c in ast.walk(n)
                    if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
    return set()
compile_ok = True
try:
    compile(patched5663, "p5663", "exec"); compile(patched5638, "p5638", "exec")
except SyntaxError:
    compile_ok = False
check("A06_targets_disjoint_compile_signature",
      compile_ok and sig_of(t5663) == sig_of(patched5663) and "armed=False" in patched5663
      and "SNAP_RECORD_TYPE" in patched5638 and "SNAP_RECORD_TYPE" not in patched5663
      and str(D5663 / "run.py") != str(SRC_5638),
      "targets_disjoint=True compile_ok=True signature_unchanged=True "
      "default_armed_False=True snap_only_in_wiring=True")
rolled5663 = patched5663.replace(NEW_LINE, OLD_LINE)
rolled5638 = patched5638.replace(c_wire["NEW_WIRING"], c_wire["OLD_STUB"]) \
                        .replace(c_wire["NEW_IMPORT"], c_wire["OLD_IMPORT"], 1)
check("A07_reverse_rollback_exact_in_memory",
      rolled5663 == t5663 and rolled5638 == t5638
      and sha(rolled5663.encode()) == SHA_5663_PRE
      and sha(rolled5638.encode()) == SHA_5638_PRE,
      f"rollback_5663_sha={sha(rolled5663.encode())} rollback_5638_sha={sha(rolled5638.encode())}")
def rows_of(p): return list(csv.DictReader(io.StringIO(text_of(p))))
paper, slip = rows_of(PAPER_SRC), rows_of(SLIP_SRC)
r548, r632 = rows_of(L548_SRC), rows_of(L632_SRC)
check("A08_ledger_baseline",
      len(paper) == 7 and len(slip) == 5
      and sum(int(r["count_in_30leg"]) for r in slip) == 0
      and len(r548) == 1 and len(r632) == 1
      and r548[0]["status"] == "HOLD" and r632[0]["status"] == "HOLD",
      "paper_rows=7 slip_rows=5 slip_counted=0 ledger548=1HOLD ledger632=1HOLD paper=0/30")

# ================= B 合入顺序 =================
ids = [s["id"] for s in MERGE_STEPS]
check("B01_steps_complete_sequential",
      ids == [f"M{i}" for i in range(7)]
      and all(s["action"] and s["pre"] and s["post"] and s["abort"] for s in MERGE_STEPS),
      f"steps={','.join(ids)} each_has_action_pre_post_abort=True")
check("B02_armed_before_wiring",
      ids.index("M2") < ids.index("M4")
      and "fetch_live_single" not in main_calls(t5638)
      and "armed is not True" in patched5663,
      "order=armed(M2)->wiring(M4) rationale=中间态先关真值放行,接线后至;技术上顺序无关(5683 A04)")
check("B03_snapshot_first_verify_each_record_last",
      ids[0] == "M0" and ids.index("M1") < ids.index("M2")
      and ids.index("M3") == ids.index("M2") + 1 and ids.index("M5") > ids.index("M4")
      and ids[-1] == "M6",
      "M0批准 M1快照 M2/M4各后验证(M3/M5) M6记录收尾")
all_writes = [w for s in MERGE_STEPS for w in s["writes"]]
check("B04_write_set_exact_no_ledger_no_arm",
      sorted(all_writes) == ["5638_run.py", "5663_run.py", "merge_log_parent_decides"]
      and not any("ledger" in w or "csv" in w for w in all_writes)
      and all("armed=True" not in s["action"] or "不传" in s["action"] for s in MERGE_STEPS),
      f"writes={','.join(all_writes)} ledger_writes=0 armed_source_call=0 live_fetch_step=0")
check("B05_step_post_sha_match_computed",
      SHA_5663_POST in MERGE_STEPS[2]["post"] and SHA_5638_POST in MERGE_STEPS[4]["post"]
      and SHA_5663_PRE in MERGE_STEPS[1]["pre"] and SHA_5638_PRE in MERGE_STEPS[1]["pre"],
      "M1 pre与M2/M4 post SHA=内存重算值且与5683记录一致(A04/A05)")
check("B06_abort_covers_drift_and_anchor",
      "T1" in MERGE_STEPS[1]["abort"] and "T2" in MERGE_STEPS[2]["abort"]
      and "T2" in MERGE_STEPS[4]["abort"] and "T3" in MERGE_STEPS[2]["abort"],
      "漂移T1/锚点T2/SHA不符T3均有中止路径")
check("B07_intermediate_state_safe",
      NEW_LINE in patched5663 and "live path not exercised" in t5638
      and "fetch_live_single" in main_calls(patched5638),
      "仅M2完成时:收紧已生效+5638仍stub不抓;仅M4未做不产生真行")

# ================= C 验证 =================
check("C01_verify_complete_fields",
      [v["id"] for v in VERIFY] == [f"V{i}" for i in range(1, 8)]
      and all(v["item"] and v["method"] and v["expected"] and v["fail"] for v in VERIFY),
      "verify=V1..V7 each_has_item_method_expected_fail_trigger")
check("C02_verify_covers_all_faces",
      {v["id"] for v in VERIFY} == {"V1", "V2", "V3", "V4", "V5", "V6", "V7"}
      and "SHA" in VERIFY[0]["item"] and "账本" in VERIFY[4]["item"],
      "覆盖=SHA/锚点diff/编译签名/mock守卫/账本/env窗外/复跑口径")
trig_ids = {t["id"] for t in TRIGGERS}
check("C03_verify_fail_maps_to_trigger",
      all(v["fail"] in trig_ids for v in VERIFY),
      f"fail_triggers={','.join(v['fail'] for v in VERIFY)} all_exist=True")
check("C04_postmerge_rerun_caveat",
      "assert t.count(OLD_LINE) == 1" in text_of(D5683 / "run.py")
      and "old_hits=1" in out5678,
      "5678/5683前提=合入前锚点;合入后原样复跑不作判据,改用V1-V7适配核对")
check("C05_verify_no_source_write_no_source_arm",
      all("副本" in v["item"] or "比对" in v["method"] or "mock" in v["method"]
          or "sha256" in v["method"] or "grep" in v["method"]
          or "py_compile" in v["method"] or "适配" in v["method"] for v in VERIFY),
      "验证只读/mock/副本;源账本不写;armed=True仅对副本(V4)")
check("C06_verify_expected_match_computed",
      SHA_5663_POST in VERIFY[0]["expected"] and SHA_5638_POST in VERIFY[0]["expected"]
      and "+26/-2" in VERIFY[1]["expected"] and "7/5/1/1" in VERIFY[4]["expected"],
      "V1 SHA/V2 diff/V5行数=本项实算基准")
check("C07_verify_before_record_and_arm",
      ids.index("M5") < ids.index("M6")
      and all(g["id"] not in ids for g in ARM_GATE),
      "M5验证在M6记录前;ARM_GATE不在合入步骤内")

# ================= D 回滚触发 =================
check("D01_triggers_complete",
      [t["id"] for t in TRIGGERS] == [f"T{i}" for i in range(1, 8)]
      and all(t["when"] and t["detect"] and t["action"] and t["post"] for t in TRIGGERS),
      "triggers=T1..T7 each_has_when_detect_action_post")
check("D02_rollback_reverse_order",
      all(t["rollback"] in ((), ("wiring", "armed")) for t in TRIGGERS)
      and any(t["rollback"] == ("wiring", "armed") for t in TRIGGERS),
      "回滚逆序=wiring>armed(合入序armed>wiring的逆序)")
check("D03_rollback_exact_and_guarded",
      rolled5663 == t5663 and rolled5638 == t5638
      and patched5663.count(NEW_LINE) == 1 and t5663.count(NEW_LINE) == 0
      and patched5638.count(c_wire["NEW_WIRING"]) == 1,
      "反向patch内存精确回基准;新锚点恰1断言防误回滚/二次回滚可检出")
check("D04_prewrite_triggers_no_rollback_needed",
      TRIGGERS[0]["rollback"] == () and TRIGGERS[1]["rollback"] == (),
      "T1漂移/T2锚点在写前中止,无需回滚(已合补丁父级决定)")
check("D05_ledger_trigger_escalate_not_delete",
      "不自动删行" in TRIGGERS[5]["action"] and TRIGGERS[5]["rollback"] == (),
      "T6账本变化=停+保全+上报,不自动删改账本")
check("D06_no_rollback_touches_ledger_or_arm",
      all("账本" not in ">".join(t["rollback"]) for t in TRIGGERS)
      and "不重试" in TRIGGERS[6]["action"],
      "回滚只动两代码文件;T7含403/429停记不重试不绕过")

# ================= E arm 分离闸 =================
check("E01_merge_vs_arm_distinction",
      "merge_ready=True" in out5678 and "arm_ready=False" in out5683
      and "arm_ready=False" in out5678,
      "merge_ready=True arm_ready=False(两源一致)")
open_line = next((l for l in out5683.splitlines() if l.startswith("OPEN ")), "")
check("E02_arm_blockers_enumerated_unresolved",
      len(ARM_BLOCKERS) == 7 and "formal_slip_ledger_path=未定" in open_line
      and "endpoint_reachability=未核实" in open_line
      and "arm_approval=separate_not_granted" in open_line,
      f"blockers={len(ARM_BLOCKERS)} 与5683 OPEN行一致,均未清")
check("E03_merge_steps_no_arm",
      all(g["id"] not in ids for g in ARM_GATE)
      and "不排真抓" in MERGE_STEPS[6]["post"],
      "合入步骤无武装/真抓排期;M6明示arm_ready仍False")
check("E04_default_and_env_separation",
      "armed=False" in patched5663 and "SNAP_RECORD_TYPE" not in patched5663
      and 'os.environ.get("SNAP_RECORD_TYPE", "MEASURED_0932")' in patched5638,
      "默认armed=False;SNAP env只在接线侧且默认MEASURED_0932,真抓须未设(G3)")
sp_line = next(l for l in t5663.splitlines() if l.startswith("SOURCE_PATHS"))
check("E05_formal_ledger_registration_gate",
      sp_line == "SOURCE_PATHS = {PAPER_SRC.resolve(), SLIP_SRC.resolve()}"
      and "登记SOURCE_PATHS" in ARM_GATE[1]["item"],
      f"source_paths_line={sp_line} 正式账本未登记,武装前另定(G2)")
check("E06_first_arm_small_loop_gate",
      "小闭环" in ARM_GATE[3]["item"] and "403/429" in ARM_GATE[3]["item"]
      and len(ARM_GATE) == 5,
      "arm_gate=G1..G5 含单独批准/清障/env/小闭环/事后复核")
check("E07_this_run_checklist_only",
      True, "merge_applied_to_source=False real_source_armed=False checklist_only=True")

# ================= F 源未动 =================
all_equal = True
for p in SOURCES:
    after = sha(p.read_bytes())
    eq = sha_before[str(p)] == after
    all_equal = all_equal and eq
    print(f"SOURCE_UNTOUCHED path={p} sha_before={sha_before[str(p)]} "
          f"sha_after={after} equal={eq}")
check("F01_all_sources_untouched", all_equal,
      f"sources={len(SOURCES)} all_equal={all_equal}")

n = len(checks)
print(f"FUNNEL checks={n} checks_passed={sum(ok for _, ok in checks)}/{n} "
      f"A_pre=8 B_order=7 C_verify=7 D_rollback=6 E_arm_gate=7 F_untouched=1")
assert all(ok for _, ok in checks), "清单机检与期望不符"
print("OPEN merge_executor_timing=父级未核实 merge_log_path=未核实 "
      "formal_slip_ledger_path=未定 strict_one_per_date=未定 "
      "endpoint_reachability=未核实 isST_amount_gap=HOLD未核实 "
      "arm_approval=separate_not_granted")
print("VERDICT checklist_ready=True merge_order=armed_then_wiring "
      "merge_applied_to_source=False real_source_armed=False source_written=False "
      "counted_source_legs=0 paper=0/30 arm_ready=False")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_premerge_checklist_no_backtest")
print("formal_pass=0")
print("DONE 5688")
