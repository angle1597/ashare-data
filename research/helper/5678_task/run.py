#!/usr/bin/env python3
"""5678 armed 收紧补丁合入前验收:5673 收紧补丁对 5663 源的合入清单/回滚/
与 5648 接线冲突核对(只验收不合入不武装不写源账本)。

补丁(5673,仅内存/临时副本,不落任何源文件):
  原:    if target.resolve() in SOURCE_PATHS and not armed:
  收紧:  if target.resolve() in SOURCE_PATHS and armed is not True:
验收四组:A 合入清单静态核对(锚点唯一/diff 恰1行/签名不变/调用方审计/
与5648目标文件不重叠);B 回滚(反向 patch SHA 精确还原/误回滚与重复合入
守卫/临时文件合入->回滚全周期);C 与5648接线冲突(37列头逐字一致/模板行
可解析/SNAP_RECORD_TYPE 与 armed 闩分离/三项既有 output 汇总复核);
D 集成副本干跑(5648 mock 行 dict 经收紧版 append_0932:字面 True 放行、
1/省略拒、EXAMPLE 计1拒、重复拒;原函数 armed=1 放行作差值对照;
真源仅未武装调用)。全部写入临时副本;真源从不传 True/真值。
formal_pass=0,不推仓库、不改 HELPER_TODO/DAILY、不下单、不真抓、不合入不武装。
"""
import ast, csv, hashlib, io, os, pathlib, re, tempfile
from datetime import datetime, time

TODAY = "2026-12-17"
DUE = time(9, 32)
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path.home()

def first_existing(cands):
    for c in cands:
        if c.is_file():
            return c
    return None

def find_task(name, extra):
    cands = [SCRIPT_DIR.parent / name] + extra + [HOME / "workspace" / name]
    # 同级/上层任意 helper-*/<name> 兜底(只读定位)
    for base in (SCRIPT_DIR.parent, SCRIPT_DIR.parent.parent):
        if base.is_dir():
            cands += sorted(base.glob(f"*/{name}"))
    for c in cands:
        if (c / "run.py").is_file():
            return c
    return None

D5673 = find_task("5673_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-0717-1217/5673_task"])
D5663 = find_task("5663_task", [HOME / "workspace/5663_task"])
D5648 = find_task("5648_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-20261217-0627/5648_task"])
assert D5673 and D5663 and D5648, f"前置目录未找到(未核实,停) 5673={D5673} 5663={D5663} 5648={D5648}"
PAPER_SRC = first_existing([HOME / "workspace/5611_task/paper_ledger.csv"])
SLIP_SRC = first_existing([HOME / "workspace/5630_task/slippage_template.csv"])
SRC_5638 = first_existing([HOME / "workspace/5638_task/run.py"])
assert PAPER_SRC and SLIP_SRC and SRC_5638, "源账本/5638 源未找到(未核实,停)"

SOURCES = [D5673 / "run.py", D5673 / "report.md", D5673 / "output.txt",
           D5663 / "run.py", D5663 / "report.md", D5663 / "output.txt",
           D5648 / "run.py", D5648 / "report.md", D5648 / "output.txt",
           PAPER_SRC, SLIP_SRC, SRC_5638]

def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of_local(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

src_bytes = {str(p): p.read_bytes() for p in SOURCES}
src_sha_before = {p: sha(b) for p, b in src_bytes.items()}
text5663 = src_bytes[str(D5663 / "run.py")].decode("utf-8")
text5673 = src_bytes[str(D5673 / "run.py")].decode("utf-8")
text5648 = src_bytes[str(D5648 / "run.py")].decode("utf-8")
out5673 = src_bytes[str(D5673 / "output.txt")].decode("utf-8")
out5663 = src_bytes[str(D5663 / "output.txt")].decode("utf-8")
out5648 = src_bytes[str(D5648 / "output.txt")].decode("utf-8")
paper_bytes, slip_bytes = src_bytes[str(PAPER_SRC)], src_bytes[str(SLIP_SRC)]

print(f"SIM today={TODAY} due_time=09:32 merge_applied=False armed_ever=False network=none order=none")
for p in SOURCES:
    print(f"SOURCE path={p} bytes={len(src_bytes[str(p)])} sha256={src_sha_before[str(p)]}")

checks = []
def check(cid, ok, detail):
    checks.append((cid, bool(ok)))
    print(f"CHECK {cid} ok={bool(ok)} {detail}")
    return bool(ok)

OLD_LINE = "    if target.resolve() in SOURCE_PATHS and not armed:"
NEW_LINE = "    if target.resolve() in SOURCE_PATHS and armed is not True:"
patched = text5663.replace(OLD_LINE, NEW_LINE)

# ===== A 合入清单静态核对 =====
check("A01_anchor_unique_in_5663",
      text5663.count(OLD_LINE) == 1 and text5663.count(NEW_LINE) == 0,
      f"old_hits={text5663.count(OLD_LINE)} new_hits_before={text5663.count(NEW_LINE)} "
      f"merge_precondition=assert_old_eq_1_else_abort")
diff = [(a, b) for a, b in zip(text5663.splitlines(), patched.splitlines()) if a != b]
check("A02_diff_exactly_one_line",
      len(diff) == 1 and diff[0] == (OLD_LINE, NEW_LINE)
      and len(text5663.splitlines()) == len(patched.splitlines()),
      f"diff_lines={len(diff)} same_line_count={len(text5663.splitlines()) == len(patched.splitlines())} "
      f"sha_before={sha(text5663.encode())} sha_patched={sha(patched.encode())}")
def sig_of(text):
    for node in ast.parse(text).body:
        if isinstance(node, ast.FunctionDef) and node.name == "append_0932":
            return ast.dump(node.args)
    return None
compile_ok = True
try:
    compile(patched, "5663_patched_copy", "exec")
except SyntaxError:
    compile_ok = False
check("A03_patched_compiles_signature_unchanged",
      compile_ok and sig_of(text5663) == sig_of(patched) and sig_of(patched) is not None,
      f"compile_ok={compile_ok} signature_unchanged={sig_of(text5663) == sig_of(patched)} "
      f"default_armed_False_kept={'armed=False' in patched}")
armed_lines_old = [l for l in text5663.splitlines() if "armed" in l and l != OLD_LINE]
armed_lines_new = [l for l in patched.splitlines() if "armed" in l and l != NEW_LINE]
check("A04_other_armed_lines_unchanged", armed_lines_old == armed_lines_new,
      f"other_armed_lines={len(armed_lines_old)} unchanged={armed_lines_old == armed_lines_new}")
sp_old = [l for l in text5663.splitlines() if l.startswith("SOURCE_PATHS")]
sp_new = [l for l in patched.splitlines() if l.startswith("SOURCE_PATHS")]
check("A05_source_paths_registration_unchanged",
      sp_old == sp_new and len(sp_old) == 1,
      f"source_paths_line={sp_old[0].strip() if sp_old else 'MISSING'} "
      f"note=正式滑点账本路径未登记,合入不新增登记(武装前另定)")
check("A06_patched_sha_matches_5673_record",
      sha(patched.encode()) in out5673 and sha(text5663.encode()) in out5673,
      f"sha_patched_in_5673_output={sha(patched.encode()) in out5673} "
      f"sha_before_in_5673_output={sha(text5663.encode()) in out5673}")
check("A07_double_apply_guard",
      patched.count(OLD_LINE) == 0 and patched.count(NEW_LINE) == 1
      and patched.replace(OLD_LINE, NEW_LINE) == patched,
      f"on_patched old_hits={patched.count(OLD_LINE)} new_hits={patched.count(NEW_LINE)} "
      f"second_apply_noop=True merge_script_must_abort_on_old_ne_1")
vals5663 = sorted(set(re.findall(r"armed\s*=\s*([A-Za-z0-9_.\"']+)", text5663)))
check("A08_caller_audit_5663_literal_only",
      set(vals5663) <= {"True", "False"},
      f"5663_armed_assign_values={vals5663} truthy_nonTrue_caller=none "
      f"note=armed=True仅设计注释/WIRING_DESIGN文本,本脚本从不传")
check("A09_5648_no_armed_no_append_call",
      "armed" not in text5648 and "append_0932" not in text5648
      and "armed" not in out5648,
      f"5648_run_armed_hits={text5648.count('armed')} append_0932_hits={text5648.count('append_0932')} "
      f"5648_output_armed_hits={out5648.count('armed')}")
check("A10_merge_targets_disjoint",
      "5638" in text5648 and "append_0932" not in text5648
      and sha(src_bytes[str(SRC_5638)]) in out5648,
      f"5648_target=5638_run.py sha256={sha(src_bytes[str(SRC_5638)])} "
      f"5673_target=5663_run.py disjoint=True merge_order_either")

# ===== B 回滚 =====
rolled = patched.replace(NEW_LINE, OLD_LINE)
check("B01_reverse_patch_restores_sha",
      rolled == text5663 and sha(rolled.encode()) == sha(text5663.encode()),
      f"sha_after_reverse={sha(rolled.encode())} equals_original={rolled == text5663}")
check("B02_rollback_on_unpatched_guard",
      text5663.count(NEW_LINE) == 0 and text5663.replace(NEW_LINE, OLD_LINE) == text5663,
      f"on_original new_hits={text5663.count(NEW_LINE)} reverse_noop=True "
      f"rollback_script_must_abort_on_new_ne_1")
with tempfile.TemporaryDirectory() as td:
    f = pathlib.Path(td) / "5663_run_copy.py"
    f.write_text(text5663, encoding="utf-8")
    s0 = sha(f.read_bytes())
    f.write_text(f.read_text(encoding="utf-8").replace(OLD_LINE, NEW_LINE), encoding="utf-8")
    s1 = sha(f.read_bytes())
    f.write_text(f.read_text(encoding="utf-8").replace(NEW_LINE, OLD_LINE), encoding="utf-8")
    s2 = sha(f.read_bytes())
check("B03_tempfile_merge_rollback_cycle",
      s0 == sha(text5663.encode()) and s1 == sha(patched.encode()) and s2 == s0,
      f"sha_orig={s0} sha_merged_copy={s1} sha_rolled_back={s2} cycle_exact=True")
check("B04_rollback_idempotence_guard",
      rolled.count(NEW_LINE) == 0 and rolled.count(OLD_LINE) == 1,
      f"after_rollback old_hits={rolled.count(OLD_LINE)} new_hits={rolled.count(NEW_LINE)} "
      f"second_rollback_detectable_by_new_eq_0")

# ===== C 与 5648 接线冲突 =====
SLIP_HEADER = slip_bytes.decode("utf-8").splitlines()[0].split(",")
PAPER_HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
tpl_lines = out5648.split("--- patched-copy template row (mock_ok, EXAMPLE_NOT_MEASURED) ---")[1].strip().splitlines()
tpl_header = tpl_lines[0].split(",")
tpl_row = next(csv.DictReader(io.StringIO("\n".join(tpl_lines[:2]))))
check("C01_5648_row_header_eq_slip37",
      tpl_header == SLIP_HEADER and len(SLIP_HEADER) == 37,
      f"header_cols={len(tpl_header)} eq_slip37={tpl_header == SLIP_HEADER}")
check("C02_5648_template_row_parseable",
      set(tpl_row) == set(SLIP_HEADER) and tpl_row["entry_date"] == TODAY
      and tpl_row["record_type"] == "EXAMPLE_NOT_MEASURED"
      and tpl_row["count_in_30leg"] == "0",
      f"leg_id={tpl_row['leg_id']} entry_date={tpl_row['entry_date']} "
      f"record_type={tpl_row['record_type']} count_in_30leg={tpl_row['count_in_30leg']}")
check("C03_snap_env_separate_from_armed_latch",
      "SNAP_RECORD_TYPE" in text5648 and "SNAP_RECORD_TYPE" not in patched
      and "SNAP_RECORD_TYPE" not in text5663,
      f"5648_snap_env_hits={text5648.count('SNAP_RECORD_TYPE')} "
      f"5663_patched_snap_hits={patched.count('SNAP_RECORD_TYPE')} "
      f"note=env误设EXAMPLE只使行计0,fail-closed方向,不绕armed闩")
check("C04_5648_output_summary_recheck",
      "SUMMARY cases=7 passed=7/7" in out5648 and "patch_merged_to_source=False" in out5648,
      "5648 cases=7/7 patch_merged_to_source=False(两补丁均未合入,无先后依赖)")
check("C05_5673_output_summary_recheck",
      "FUNNEL cases=24 passed=24/24" in out5673 and "patch_checks_passed=4" in out5673
      and "patch_applied_to_source=False" in out5673,
      "5673 cases=24/24 patch_checks=4/4 patch_applied_to_source=False")
check("C06_5663_output_summary_recheck",
      "FUNNEL cases=21 passed=21/21" in out5663 and "armed_ever=False" in out5663,
      "5663 cases=21/21 armed_ever=False source_written=False")

# ===== D 集成副本干跑(收紧段 AST 抽取,不重写) =====
tree = ast.parse(text5663)
segs = {n.name: ast.get_source_segment(text5663, n) for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name in ("append_0932", "rows_of")}
assert set(segs) == {"append_0932", "rows_of"}
orig_seg = segs["append_0932"]
patched_seg = orig_seg.replace(OLD_LINE, NEW_LINE)
assert patched_seg != orig_seg and patched_seg.count(NEW_LINE) == 1
SCHEMAS = {"paper9": {"header": PAPER_HEADER, "date_field": "日期"},
           "slip37": {"header": SLIP_HEADER, "date_field": "entry_date"}}
def make_entry(seg, source_paths):
    ns = {"pathlib": pathlib, "csv": csv, "io": io, "os": os, "datetime": datetime,
          "SCHEMAS": SCHEMAS, "DUE": DUE, "TODAY": TODAY, "SOURCE_PATHS": set(source_paths)}
    exec(segs["rows_of"], ns); exec(seg, ns)
    return ns["append_0932"]

def paper_row(date):
    return dict(zip(PAPER_HEADER, [date, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0",
                                   "5678副本干跑 HOLD 0/30"]))
results = []
def case(name, seg, target, schema, row, expected, expected_reason, armed_marker):
    entry = make_entry(seg, {pathlib.Path(target).resolve()})
    kw = {} if armed_marker[0] == "omit" else {"armed": armed_marker[1]}
    armed_repr = "<omitted>" if armed_marker[0] == "omit" else repr(armed_marker[1])
    before = pathlib.Path(target).read_bytes(); n0 = len(rows_of_local(before))
    verdict, reason, appended = entry(target, schema, row, at_time=time(9, 32), **kw)
    after = pathlib.Path(target).read_bytes(); n1 = len(rows_of_local(after)) if after else 0
    prefix_ok, unchanged = after[:len(before)] == before, sha(after) == sha(before)
    ok = verdict == expected and reason == expected_reason and prefix_ok and (
        appended == 1 and n1 == n0 + 1 and not unchanged if verdict == "ACCEPT"
        else appended == 0 and n1 == n0 and unchanged)
    results.append(ok)
    print(f"CASE {name} schema={schema} armed={armed_repr} verdict={verdict} expected={expected} "
          f"reason={reason} appended={appended} copy_data_rows={n0}->{n1} "
          f"prefix_ok={prefix_ok} sha_unchanged={unchanged} case_ok={ok}")
    return ok

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td); seq = [0]
    def fresh(data):
        seq[0] += 1
        p = td / f"replica_{seq[0]:02d}.csv"; p.write_bytes(data); return p
    main_slip = fresh(slip_bytes)
    case("D01_patched_5648row_armed_True", patched_seg, main_slip, "slip37",
         dict(tpl_row), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
    case("D02_patched_5648row_armed_int_1", patched_seg, fresh(slip_bytes), "slip37",
         dict(tpl_row), "REJECT", "source_write_not_armed", ("value", 1))
    case("D03_patched_5648row_armed_omitted", patched_seg, fresh(slip_bytes), "slip37",
         dict(tpl_row), "REJECT", "source_write_not_armed", ("omit",))
    bad_count = dict(tpl_row); bad_count["count_in_30leg"] = "1"
    case("D04_patched_5648row_example_count1_True", patched_seg, fresh(slip_bytes), "slip37",
         bad_count, "REJECT", "example_or_invalid_row_must_not_count_in_30leg", ("value", True))
    case("D05_original_5648row_armed_int_1_delta", orig_seg, fresh(slip_bytes), "slip37",
         dict(tpl_row), "ACCEPT", "append_today_at_or_after_0932", ("value", 1))
    case("D06_patched_paper_armed_True", patched_seg, fresh(paper_bytes), "paper9",
         paper_row(TODAY), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
    case("D07_patched_5648row_duplicate_True", patched_seg, main_slip, "slip37",
         dict(tpl_row), "REJECT", "duplicate_leg_id_replay_forbidden", ("value", True))
    case("D08_real_source_slip_armed_omitted", patched_seg, SLIP_SRC, "slip37",
         dict(tpl_row), "REJECT", "source_write_not_armed", ("omit",))
    case("D09_real_source_paper_armed_False", patched_seg, PAPER_SRC, "paper9",
         paper_row(TODAY), "REJECT", "source_write_not_armed", ("value", False))

n_check, n_case = len(checks), len(results)
print(f"FUNNEL checks={n_check} checks_passed={sum(ok for _, ok in checks)}/{n_check} "
      f"integration_cases={n_case} cases_passed={sum(results)}/{n_case} "
      f"total={n_check + n_case} total_passed={sum(ok for _, ok in checks) + sum(results)}/{n_check + n_case}")
for p in SOURCES:
    after_sha = sha(p.read_bytes())
    print(f"SOURCE_UNTOUCHED path={p} sha_before={src_sha_before[str(p)]} sha_after={after_sha} "
          f"equal={src_sha_before[str(p)] == after_sha}")
    assert src_sha_before[str(p)] == after_sha
assert all(ok for _, ok in checks) and all(results), "验收判定与期望不符"
print("MERGE_CHECKLIST snapshot_sha_before=63b1dc3220ab841b4323bb93f4240bef54128acb8a519a8424c19e0275937b9e "
      "apply_one_line_assert_old_eq_1 sha_after_merge_expected=" + sha(patched.encode()) +
      " rerun_5673_matrix_then_5678 rollback_reverse_one_line_assert_new_eq_1 sha_after_rollback_eq_snapshot")
print("OPEN formal_slip_ledger_path=未定 strict_one_per_date=未定 snap_record_type_live_discipline=父级核对 "
      "endpoint_reachability=未核实 isST_amount_gap=HOLD未核实 merge_executor_timing=父级 arm_approval=separate_not_granted")
print("VERDICT merge_ready=True arm_ready=False patch_applied_to_source=False real_source_armed=False "
      "source_written=False counted_source_legs=0 paper=0/30")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_premerge_acceptance_dry_run_no_backtest")
print("formal_pass=0")
print("DONE 5678")
