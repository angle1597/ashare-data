#!/usr/bin/env python3
"""5673 09:32 写入口 armed 真值收紧实证:5668 风险项 C08(armed=1 亦放行)的
收紧补丁副本干跑与回滚(只干跑不武装不写源账本)。

补丁(仅副本,不改 5663 源文件):
  原:    if target.resolve() in SOURCE_PATHS and not armed:
  收紧:  if target.resolve() in SOURCE_PATHS and armed is not True:
即登记源路径仅字面 True 放行,1/1.0/"True"/[1] 等真值一律 REJECT。

方法:AST 从 5663 run.py 原样抽取 append_0932()/rows_of() 源码;对抽取段与
5663 全文各做文本 patch(断言命中恰 1 处)+反向 patch,核 patch 前后 sha256
与反向后与原 sha256 全等(精确回滚)。干跑全部作用于临时目录副本(登记进
SOURCE_PATHS 模拟源账本路径);真实源账本只以未武装(armed=False/省略)调用
收紧版验证拒写,从不以 True 或任一真值调用真源,干跑前后 SHA 断言不变。
对照组:原函数在副本上 armed=1/1.0/"True"/[1] 均 ACCEPT(复现 5668 A16 风险)。
formal_pass=0,不推仓库、不改 HELPER_TODO/DAILY、不下单、不真抓、不武装真源。
"""
import argparse, ast, csv, hashlib, io, os, pathlib, tempfile
from datetime import datetime, time

ap = argparse.ArgumentParser()
ap.add_argument("--today", default="2026-12-17", help="simulated Asia/Shanghai date")
args = ap.parse_args()
TODAY = args.today
DUE = time(9, 32)
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path.home()

def first_existing(cands):
    for c in cands:
        if c.is_file():
            return c
    return None

RUN_5663 = first_existing([SCRIPT_DIR / "src5663" / "run.py",
                           SCRIPT_DIR.parent / "5663_task" / "run.py",
                           HOME / "workspace/5663_task/run.py"])
PAPER_SRC = first_existing([HOME / "workspace/5611_task/paper_ledger.csv",
                            SCRIPT_DIR.parent / "5611_task" / "paper_ledger.csv"])
SLIP_SRC = first_existing([HOME / "workspace/5630_task/slippage_template.csv",
                           SCRIPT_DIR.parent / "5630_task" / "slippage_template.csv"])
assert RUN_5663 is not None, "5663 run.py 未找到(未核实,停)"
assert PAPER_SRC is not None and SLIP_SRC is not None, "源账本未找到(未核实,停)"

def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of_local(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

src5663_text = RUN_5663.read_text(encoding="utf-8")
paper_bytes, slip_bytes = PAPER_SRC.read_bytes(), SLIP_SRC.read_bytes()
src_sha_before = {str(PAPER_SRC): sha(paper_bytes), str(SLIP_SRC): sha(slip_bytes),
                  str(RUN_5663): sha(src5663_text.encode("utf-8"))}
PAPER_HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
SLIP_HEADER = slip_bytes.decode("utf-8").splitlines()[0].split(",")
assert len(SLIP_HEADER) == 37 and paper_bytes.decode("utf-8").splitlines()[0].split(",") == PAPER_HEADER
SCHEMAS = {"paper9": {"header": PAPER_HEADER, "date_field": "日期"},
           "slip37": {"header": SLIP_HEADER, "date_field": "entry_date"}}

# ---- AST 抽取 5663 原函数(不重写) ----
tree = ast.parse(src5663_text)
segs = {}
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in ("append_0932", "rows_of"):
        segs[node.name] = ast.get_source_segment(src5663_text, node)
assert set(segs) == {"append_0932", "rows_of"}, segs.keys()
orig_seg = segs["append_0932"]
print(f"EXTRACT from={RUN_5663.name} append_0932_sha256={sha(orig_seg.encode())} "
      f"rows_of_sha256={sha(segs['rows_of'].encode())} run5663_sha256={src_sha_before[str(RUN_5663)]} "
      f"logic_rewritten=False")
print(f"SIM today={TODAY} due_time=09:32 real_source_armed_ever=False network=none order=none")
for p, b in ((PAPER_SRC, paper_bytes), (SLIP_SRC, slip_bytes)):
    print(f"SOURCE path={p} bytes={len(b)} data_rows={len(rows_of_local(b))} sha256={sha(b)}")

# ---- 收紧补丁副本 + 反向 patch 精确回滚(抽取段与 5663 全文各一遍) ----
OLD_LINE = "    if target.resolve() in SOURCE_PATHS and not armed:"
NEW_LINE = "    if target.resolve() in SOURCE_PATHS and armed is not True:"
patch_checks = []
for label, text in (("segment_append_0932", orig_seg), ("full_5663_run_py", src5663_text)):
    n_old, n_new = text.count(OLD_LINE), text.count(NEW_LINE)
    patched = text.replace(OLD_LINE, NEW_LINE)
    rolled = patched.replace(NEW_LINE, OLD_LINE)
    ok = (n_old == 1 and n_new == 0 and patched != text
          and sha(rolled.encode()) == sha(text.encode()) and rolled == text
          and patched.count(NEW_LINE) == 1 and patched.count(OLD_LINE) == 0)
    patch_checks.append(ok)
    print(f"PATCH {label} old_hits={n_old} new_hits_before={n_new} "
          f"sha_before={sha(text.encode())} sha_patched={sha(patched.encode())} "
          f"sha_after_reverse={sha(rolled.encode())} reverse_equals_original={rolled == text} patch_ok={ok}")
    if label == "segment_append_0932":
        patched_seg = patched
    else:
        # 全文补丁除该行外逐字不变:逐行 diff 恰 1 行
        diff_lines = [(a, b) for a, b in zip(text.splitlines(), patched.splitlines()) if a != b]
        same_len = len(text.splitlines()) == len(patched.splitlines())
        print(f"PATCH full_5663_run_py diff_lines={len(diff_lines)} same_line_count={same_len} "
              f"diff_old={diff_lines[0][0].strip()!r} diff_new={diff_lines[0][1].strip()!r}")
        patch_checks.append(len(diff_lines) == 1 and same_len
                            and diff_lines[0] == (OLD_LINE, NEW_LINE))
# AST 校验补丁段可解析且判定确为 `armed is not True`
patched_tree = ast.parse(patched_seg)
latch = [n for n in ast.walk(patched_tree) if isinstance(n, ast.Compare)
         and isinstance(n.left, ast.Name) and n.left.id == "armed"]
ast_ok = (len(latch) == 1 and isinstance(latch[0].ops[0], ast.IsNot)
          and isinstance(latch[0].comparators[0], ast.Constant)
          and latch[0].comparators[0].value is True)
patch_checks.append(ast_ok)
print(f"PATCH ast_check armed_is_not_True_compare_count={len(latch)} ast_ok={ast_ok} "
      f"patch_checks_passed={sum(patch_checks)}/{len(patch_checks)}")
assert all(patch_checks)

def make_entry(seg, source_paths):
    ns = {"pathlib": pathlib, "csv": csv, "io": io, "os": os, "datetime": datetime,
          "SCHEMAS": SCHEMAS, "DUE": DUE, "TODAY": TODAY, "SOURCE_PATHS": set(source_paths)}
    exec(segs["rows_of"], ns); exec(seg, ns)
    return ns["append_0932"]

HOLD_REMARK = "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
def paper_row(date):
    return dict(zip(PAPER_HEADER, [date, "", "", "", "", "未核实",
                                   "HOLD_isST_amount缺口", "0", HOLD_REMARK]))

def slip_row(leg_id, entry_date, *, code="600000", side="buy", count="0"):
    r = {c: "" for c in SLIP_HEADER}
    bench = (10.4700 + 10.4800) / 2
    r.update(leg_id=leg_id, code=code, side=side, signal_date="2026-12-16", entry_date=entry_date,
             sig_close="10.4200", open_px="10.4600", snap_time="2026-12-17 09:32:02",
             last_px="10.4800", bid1="10.4700", ask1="10.4800", cum_vol="12345600",
             cum_amt="129000000.00", bench_mid=f"{bench:.4f}", sim_fill="10.4800",
             slip_exec=f"{10.48/bench-1:.6f}", notional="10000.00",
             record_type="EXAMPLE_NOT_MEASURED", count_in_30leg=count,
             bench_source="DRYRUN_MOCK_NOT_MEASURED", sim_fill_source="DRYRUN_MOCK_NOT_MEASURED",
             valid_status="EXAMPLE_NOT_MEASURED_EXCLUDED", note="5673副本干跑 mock 值非实测")
    return r

results = []
def case(name, seg, target, schema, row, at_time, expected, expected_reason, armed_marker):
    """armed_marker: ('omit',) 或 ('value', v)。target 须已登记为源路径副本(真源组除外)。"""
    entry = make_entry(seg, {pathlib.Path(target).resolve()})
    kw = {} if armed_marker[0] == "omit" else {"armed": armed_marker[1]}
    armed_repr = "<omitted>" if armed_marker[0] == "omit" else repr(armed_marker[1])
    before = pathlib.Path(target).read_bytes(); n0 = len(rows_of_local(before))
    verdict, reason, appended = entry(target, schema, row, at_time=at_time, **kw)
    after = pathlib.Path(target).read_bytes(); n1 = len(rows_of_local(after)) if after else 0
    prefix_ok, unchanged = after[:len(before)] == before, sha(after) == sha(before)
    ok = verdict == expected and reason == expected_reason and prefix_ok and (
        appended == 1 and n1 == n0 + 1 and not unchanged if verdict == "ACCEPT"
        else appended == 0 and n1 == n0 and unchanged)
    results.append(ok)
    print(f"CASE {name} schema={schema} armed={armed_repr} sim_time={at_time.strftime('%H:%M')} "
          f"verdict={verdict} expected={expected} reason={reason} appended={appended} "
          f"copy_data_rows={n0}->{n1} prefix_ok={prefix_ok} sha_unchanged={unchanged} case_ok={ok}")
    return ok

MATRIX = [("True", ("value", True), "ACCEPT", "append_today_at_or_after_0932"),
          ("int_1", ("value", 1), "REJECT", "source_write_not_armed"),
          ("float_1.0", ("value", 1.0), "REJECT", "source_write_not_armed"),
          ("str_True", ("value", "True"), "REJECT", "source_write_not_armed"),
          ("list_[1]", ("value", [1]), "REJECT", "source_write_not_armed"),
          ("False", ("value", False), "REJECT", "source_write_not_armed"),
          ("int_0", ("value", 0), "REJECT", "source_write_not_armed"),
          ("None", ("value", None), "REJECT", "source_write_not_armed"),
          ("omitted", ("omit",), "REJECT", "source_write_not_armed")]

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    seq = [0]
    def fresh(data, suffix=".csv"):
        seq[0] += 1
        p = td / f"replica_{seq[0]:02d}{suffix}"; p.write_bytes(data); return p

    # ===== M 收紧版矩阵:登记源路径副本(paper9),仅字面 True 放行 =====
    for label, marker, exp, reason in MATRIX:
        case(f"M_patched_paper_armed_{label}", patched_seg, fresh(paper_bytes),
             "paper9", paper_row(TODAY), time(9, 32), exp, reason, marker)
    # slip37 抽查:真值 1 拒、字面 True 放
    case("M_patched_slip_armed_int_1", patched_seg, fresh(slip_bytes), "slip37",
         slip_row("EXAMPLE-5673-M1", TODAY), time(9, 32), "REJECT",
         "source_write_not_armed", ("value", 1))
    case("M_patched_slip_armed_True", patched_seg, fresh(slip_bytes), "slip37",
         slip_row("EXAMPLE-5673-M2", TODAY), time(9, 32), "ACCEPT",
         "append_today_at_or_after_0932", ("value", True))

    # ===== O 原函数对照:真值非 True 亦放行(复现 5668 A16/C08 风险) =====
    for label, marker, _, _ in MATRIX[:5]:
        case(f"O_original_paper_armed_{label}", orig_seg, fresh(paper_bytes),
             "paper9", paper_row(TODAY), time(9, 32), "ACCEPT",
             "append_today_at_or_after_0932", marker)

    # ===== G 收紧版 armed=True 不绕过其它守卫 =====
    g_dup = fresh(paper_bytes)
    case("G_patched_True_first_accept", patched_seg, g_dup, "paper9",
         paper_row(TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
    case("G_patched_True_duplicate_still_reject", patched_seg, g_dup, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT",
         "date_already_in_ledger_no_backfill_no_rewrite", ("value", True))
    case("G_patched_True_backfill_still_reject", patched_seg, fresh(paper_bytes), "paper9",
         paper_row("2026-12-07"), time(9, 32), "REJECT",
         "past_date_backfill_forbidden", ("value", True))
    case("G_patched_True_before_0932_still_reject", patched_seg, fresh(paper_bytes), "paper9",
         paper_row(TODAY), time(9, 31), "REJECT",
         "today_before_0932_not_due", ("value", True))
    case("G_patched_True_example_count1_still_reject", patched_seg, fresh(slip_bytes), "slip37",
         slip_row("EXAMPLE-5673-G5", TODAY, code="002415", count="1"), time(9, 32), "REJECT",
         "example_or_invalid_row_must_not_count_in_30leg", ("value", True))
    case("G_patched_True_header_mismatch_still_reject", patched_seg,
         fresh(b"leg_id,code,side\nEXAMPLE-X,600000,buy\n"), "slip37",
         slip_row("EXAMPLE-5673-G6", TODAY), time(9, 32), "REJECT",
         "header_mismatch_fail_closed", ("value", True))

    # ===== R 真源仅未武装调用收紧版(从不传 True/真值),拒写且字节不变 =====
    case("R_real_source_paper_armed_False", patched_seg, PAPER_SRC, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed", ("value", False))
    case("R_real_source_slip_armed_omitted", patched_seg, SLIP_SRC, "slip37",
         slip_row("EXAMPLE-5673-R2", TODAY), time(9, 32), "REJECT",
         "source_write_not_armed", ("omit",))

print(f"FUNNEL cases={len(results)} passed={sum(results)}/{len(results)} "
      f"patched_matrix_cases=11 original_baseline_cases=5 true_guard_cases=6 real_source_cases=2 "
      f"patch_checks={len(patch_checks)} patch_checks_passed={sum(patch_checks)}")
for path, before_sha in src_sha_before.items():
    after_sha = sha(pathlib.Path(path).read_bytes())
    print(f"SOURCE_UNTOUCHED path={path} sha_before={before_sha} sha_after={after_sha} equal={before_sha == after_sha}")
    assert before_sha == after_sha
assert all(results) and all(patch_checks), "干跑用例/补丁回滚判定与期望不符"
print("TIGHTENING only_literal_True_releases_latch=True truthy_1_1.0_strTrue_list1_rejected=True "
      "reverse_patch_restores_original_sha=True patch_applied_to_source=False")
print("live_measured=False endpoint_reachability=未核实 real_source_armed=False source_written=False "
      "counted_source_legs=0 paper=0/30")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_armed_tightening_dry_run_no_backtest")
print("formal_pass=0")
print("DONE 5673")
