#!/usr/bin/env python3
"""5683 armed 补丁与 5648 接线合并副本集成干跑:5678 merge_ready 下两补丁
同副本合入 + 5641 彩排复跑(只副本不合入源不武装不写源账本)。

两补丁(常量 AST 抽取自前置 run.py,不重写不漂移):
  补丁1 armed 收紧(5673,验收 5678):5663 run.py 一行
        `not armed` -> `armed is not True`(OLD_LINE/NEW_LINE 抽自 5678)
  补丁2 5648 接线:5638 run.py 2 hunk(+import os;stub 两行->fetch 接线)
        (OLD_IMPORT/NEW_IMPORT/OLD_STUB/NEW_WIRING/MOCK_OK 抽自 5648)
同副本合入 = 同一临时 merged_copy/ 目录内两份补丁副本并存(目标文件
5663 vs 5638 不重叠,5678 C/A10 已核),另以反序合入第二副本验顺序无关、
反向 patch 验双回滚。集成:补丁版 5638 mock 行(封网+mock 时钟+
SNAP_RECORD_TYPE=EXAMPLE_NOT_MEASURED)解析为 dict -> 补丁版 5663
append_0932(AST 抽取自补丁副本)落滑点副本,登记源路径副本仅字面
armed=True 放行。5641 彩排复跑:C 组 13 项镜像 5641 S0-S9,纸面/滑点
改经补丁版 append_0932(armed=True 仅对副本),548/632 沿 5641 HOLD 逻辑。
真源仅未武装调用,从不传 True/真值;源 SHA 前后全等断言。
formal_pass=0,不推仓库、不改 HELPER_TODO/DAILY、不下单、不真抓、不合入不武装。
"""
import ast, csv, difflib, hashlib, importlib.util, io, os, pathlib, socket, sys, tempfile
from contextlib import redirect_stdout
from datetime import datetime, time

TODAY = "2026-12-17"
DUE = time(9, 32)
SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path.home()

def find_task(name, extra):
    cands = [SCRIPT_DIR.parent / name] + extra + [HOME / "workspace" / name]
    for base in (SCRIPT_DIR.parent, SCRIPT_DIR.parent.parent):
        if base.is_dir():
            cands += sorted(base.glob(f"*/{name}"))
    for c in cands:
        if (c / "run.py").is_file():
            return c
    return None

D5678 = find_task("5678_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-0727-1217/5678_task"])
D5673 = find_task("5673_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-0717-1217/5673_task"])
D5663 = find_task("5663_task", [HOME / "workspace/5663_task"])
D5648 = find_task("5648_task", [HOME / "workspace/goals/goal-4/hidden_files/helper-20261217-0627/5648_task"])
D5641 = find_task("5641_task", [HOME / "workspace/5641_task"])
assert all([D5678, D5673, D5663, D5648, D5641]), \
    f"前置目录未找到(未核实,停) 5678={D5678} 5673={D5673} 5663={D5663} 5648={D5648} 5641={D5641}"
PAPER_SRC = HOME / "workspace/5611_task/paper_ledger.csv"
SLIP_SRC = HOME / "workspace/5630_task/slippage_template.csv"
L548_SRC = HOME / "workspace/5631_task/paper_ledger_548.csv"
L632_SRC = HOME / "workspace/5631_task/paper_ledger_632.csv"
SRC_5638 = HOME / "workspace/5638_task/run.py"
for p in (PAPER_SRC, SLIP_SRC, L548_SRC, L632_SRC, SRC_5638):
    assert p.is_file(), f"源未找到(未核实,停) {p}"

SOURCES = []
for d in (D5678, D5673, D5663, D5648, D5641):
    SOURCES += [d / "run.py", d / "report.md", d / "output.txt"]
SOURCES += [SRC_5638, PAPER_SRC, SLIP_SRC, L548_SRC, L632_SRC]

def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of_local(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))
def header_of(b): return b.decode("utf-8").splitlines()[0].split(",")

src_bytes = {str(p): p.read_bytes() for p in SOURCES}
src_sha_before = {p: sha(b) for p, b in src_bytes.items()}
text = {k: src_bytes[str(p)].decode("utf-8") for k, p in
        [("5678", D5678 / "run.py"), ("5663", D5663 / "run.py"),
         ("5648", D5648 / "run.py"), ("5638", SRC_5638)]}
out5678 = src_bytes[str(D5678 / "output.txt")].decode("utf-8")
out5648 = src_bytes[str(D5648 / "output.txt")].decode("utf-8")
out5641 = src_bytes[str(D5641 / "output.txt")].decode("utf-8")
paper_bytes, slip_bytes = src_bytes[str(PAPER_SRC)], src_bytes[str(SLIP_SRC)]
l548_bytes, l632_bytes = src_bytes[str(L548_SRC)], src_bytes[str(L632_SRC)]

# 补丁常量 AST 抽取(不重写):armed 行抽自 5678,接线常量抽自 5648
def consts(src_text, names):
    out = {}
    for node in ast.parse(src_text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in names:
            out[node.targets[0].id] = ast.literal_eval(node.value)
    assert set(out) == set(names), f"常量抽取缺失 {set(names) - set(out)}"
    return out

c_armed = consts(text["5678"], ["OLD_LINE", "NEW_LINE"])
OLD_LINE, NEW_LINE = c_armed["OLD_LINE"], c_armed["NEW_LINE"]
c_wire = consts(text["5648"], ["OLD_IMPORT", "NEW_IMPORT", "OLD_STUB", "NEW_WIRING", "MOCK_OK"])
MOCK_OK = c_wire["MOCK_OK"]

print(f"SIM today={TODAY} due_time=09:32 merged_copy_only=True merge_applied_to_source=False "
      f"real_source_armed=False network=blocked(socket_guard) order=none")
for p in SOURCES:
    print(f"SOURCE path={p} bytes={len(src_bytes[str(p)])} sha256={src_sha_before[str(p)]}")

checks = []
def check(cid, ok, detail):
    checks.append((cid, bool(ok)))
    print(f"CHECK {cid} ok={bool(ok)} {detail}")
    return bool(ok)

PAPER_HEADER = header_of(paper_bytes)
SLIP_HEADER = header_of(slip_bytes)
SCHEMAS = {"paper9": {"header": PAPER_HEADER, "date_field": "日期"},
           "slip37": {"header": SLIP_HEADER, "date_field": "entry_date"}}

def apply_armed(t):
    assert t.count(OLD_LINE) == 1 and t.count(NEW_LINE) == 0, "armed 锚点前提破裂(停)"
    return t.replace(OLD_LINE, NEW_LINE)

def apply_wiring(t):
    assert t.count(c_wire["OLD_IMPORT"]) == 1 and t.count(c_wire["OLD_STUB"]) == 1, \
        "5648 锚点前提破裂(停)"
    return t.replace(c_wire["OLD_IMPORT"], c_wire["NEW_IMPORT"], 1) \
            .replace(c_wire["OLD_STUB"], c_wire["NEW_WIRING"], 1)

def main_calls(t):
    for n in ast.walk(ast.parse(t)):
        if isinstance(n, ast.FunctionDef) and n.name == "main":
            return {c.func.id for c in ast.walk(n)
                    if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
    return set()

def sig_of(t):
    for node in ast.parse(t).body:
        if isinstance(node, ast.FunctionDef) and node.name == "append_0932":
            return ast.dump(node.args)
    return None

patched5663 = apply_armed(text["5663"])
patched5638 = apply_wiring(text["5638"])

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    merged = td / "merged_copy"; merged.mkdir()
    f5663 = merged / "5663_run_patched.py"; f5663.write_text(patched5663, encoding="utf-8")
    f5638 = merged / "5638_run_patched.py"; f5638.write_text(patched5638, encoding="utf-8")

    # ===== A 同副本合入 =====
    diff1 = [(a, b) for a, b in zip(text["5663"].splitlines(), patched5663.splitlines()) if a != b]
    check("A01_armed_patch_in_merged_copy",
          len(diff1) == 1 and diff1[0] == (OLD_LINE, NEW_LINE)
          and sha(f5663.read_bytes()) == sha(patched5663.encode())
          and sha(patched5663.encode()) in out5678,
          f"diff_lines={len(diff1)} sha_before={sha(text['5663'].encode())} "
          f"sha_patched_copy={sha(patched5663.encode())} matches_5678_record=True")
    diff2 = list(difflib.unified_diff(text["5638"].splitlines(), patched5638.splitlines(),
                                      "5638/run.py", "merged_copy/5638_run_patched.py", lineterm=""))
    added = sum(1 for d in diff2 if d.startswith("+") and not d.startswith("+++"))
    removed = sum(1 for d in diff2 if d.startswith("-") and not d.startswith("---"))
    check("A02_wiring_patch_in_merged_copy",
          added == 26 and removed == 2 and "live path not exercised" not in patched5638
          and "fetch_live_single" not in main_calls(text["5638"])
          and "fetch_live_single" in main_calls(patched5638),
          f"hunks=2 lines_added={added} lines_removed={removed} "
          f"sha_before={sha(text['5638'].encode())} sha_patched_copy={sha(patched5638.encode())} "
          f"fetch_called_in_main_before=False after=True stub_text_gone=True")
    compile_ok = True
    try:
        compile(patched5663, "merged_5663", "exec"); compile(patched5638, "merged_5638", "exec")
    except SyntaxError:
        compile_ok = False
    check("A03_both_copies_compile_signature_kept",
          compile_ok and sig_of(text["5663"]) == sig_of(patched5663)
          and "armed=False" in patched5663 and "SNAP_RECORD_TYPE" in patched5638
          and "SNAP_RECORD_TYPE" not in patched5663,
          f"compile_ok={compile_ok} append_0932_signature_unchanged=True default_armed_False_kept=True "
          f"snap_env_only_in_wiring_copy=True")
    # 反序合入第二副本:先接线后 armed,结果 SHA 应全等(目标不重叠)
    merged2 = td / "merged_copy_reverse"; merged2.mkdir()
    r5638 = merged2 / "5638_run_patched.py"; r5638.write_text(apply_wiring(text["5638"]), encoding="utf-8")
    r5663 = merged2 / "5663_run_patched.py"; r5663.write_text(apply_armed(text["5663"]), encoding="utf-8")
    check("A04_merge_order_independent",
          sha(r5663.read_bytes()) == sha(f5663.read_bytes())
          and sha(r5638.read_bytes()) == sha(f5638.read_bytes()),
          f"reverse_order_sha_5663_equal=True reverse_order_sha_5638_equal=True targets_disjoint=True")
    rolled5663 = patched5663.replace(NEW_LINE, OLD_LINE)
    rolled5638 = patched5638.replace(c_wire["NEW_WIRING"], c_wire["OLD_STUB"]) \
                            .replace(c_wire["NEW_IMPORT"], c_wire["OLD_IMPORT"], 1)
    check("A05_both_rollback_exact",
          rolled5663 == text["5663"] and rolled5638 == text["5638"]
          and sha(rolled5663.encode()) == src_sha_before[str(D5663 / "run.py")]
          and sha(rolled5638.encode()) == src_sha_before[str(SRC_5638)],
          f"rollback_5663_sha={sha(rolled5663.encode())} rollback_5638_sha={sha(rolled5638.encode())} "
          f"both_equal_original=True")
    check("A06_merge_ready_precondition",
          "VERDICT merge_ready=True arm_ready=False" in out5678
          and "patch_merged_to_source=False" in out5648
          and "SUMMARY checks=13 passed=13/13" in out5641,
          "5678 merge_ready=True arm_ready=False 5648 patch_merged_to_source=False "
          "5641 checks=13/13(复跑基准)")

    # ===== 补丁版 append_0932(AST 抽取自合并副本) =====
    tree = ast.parse(patched5663)
    segs = {n.name: ast.get_source_segment(patched5663, n) for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name in ("append_0932", "rows_of")}
    assert set(segs) == {"append_0932", "rows_of"} and NEW_LINE in segs["append_0932"]
    def make_entry(source_paths):
        ns = {"pathlib": pathlib, "csv": csv, "io": io, "os": os, "datetime": datetime,
              "SCHEMAS": SCHEMAS, "DUE": DUE, "TODAY": TODAY,
              "SOURCE_PATHS": {pathlib.Path(p).resolve() for p in source_paths}}
        exec(segs["rows_of"], ns); exec(segs["append_0932"], ns)
        return ns["append_0932"]

    def append_case(cid, target, schema, row, at, expected, expected_reason,
                    armed_marker, register=True):
        entry = make_entry([target] if register else [PAPER_SRC, SLIP_SRC])
        kw = {} if armed_marker[0] == "omit" else {"armed": armed_marker[1]}
        armed_repr = "<omitted>" if armed_marker[0] == "omit" else repr(armed_marker[1])
        before = pathlib.Path(target).read_bytes(); n0 = len(rows_of_local(before))
        verdict, reason, appended = entry(target, schema, row, at_time=at, **kw)
        after = pathlib.Path(target).read_bytes(); n1 = len(rows_of_local(after)) if after else 0
        prefix_ok, unchanged = after[:len(before)] == before, sha(after) == sha(before)
        ok = verdict == expected and reason == expected_reason and prefix_ok and (
            appended == 1 and n1 == n0 + 1 and not unchanged if verdict == "ACCEPT"
            else appended == 0 and n1 == n0 and unchanged)
        check(cid, ok,
              f"schema={schema} armed={armed_repr} sim_time={at.strftime('%H:%M')} verdict={verdict} "
              f"expected={expected} reason={reason} appended={appended} copy_data_rows={n0}->{n1} "
              f"prefix_ok={prefix_ok} sha_unchanged={unchanged}")
        return verdict

    # ===== 补丁版 5638 模块(mock fetch+mock 时钟+封网) =====
    spec = importlib.util.spec_from_file_location("merged_5638_copy", f5638)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

    class FakeDT(datetime):
        _now = datetime(2026, 12, 17, 9, 32, 1)
        @classmethod
        def now(cls, tz=None):
            return cls._now.replace(tzinfo=tz)

    def run_live(name, fetch_fn, fake_now):
        calls = {"n": 0}
        def counting(code):
            calls["n"] += 1
            return fetch_fn(code)
        mod.fetch_live_single = counting
        mod.datetime = FakeDT
        FakeDT._now = fake_now
        old_argv = sys.argv
        sys.argv = ["run.py", "--live", "600000", "buy", "10.4200",
                    "2026-12-16", f"EXAMPLE-5683-{name}"]
        buf = io.StringIO()
        try:
            with redirect_stdout(buf):
                rc = mod.main()
        finally:
            sys.argv = old_argv
        out = buf.getvalue().strip()
        row = next(csv.DictReader(io.StringIO(out))) if out.startswith("leg_id,") else None
        return rc, calls["n"], row

    os.environ["SNAP_RECORD_TYPE"] = "EXAMPLE_NOT_MEASURED"
    orig_conn = socket.create_connection
    socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("network attempted in dry-run"))
    inside, outside = datetime(2026, 12, 17, 9, 32, 1), datetime(2026, 12, 17, 6, 30, 0)
    seq = [0]
    def fresh(data, tag):
        seq[0] += 1
        p = td / f"{tag}_{seq[0]:02d}.csv"; p.write_bytes(data); return p
    try:
        # ===== B 集成端到端:接线行 -> armed 收紧写入口 =====
        rc, ncalls, mock_row = run_live("mock_ok", lambda code: dict(MOCK_OK), inside)
        check("B01_wiring_mock_row_produced",
              rc == 0 and ncalls == 1 and mock_row is not None
              and list(mock_row) == SLIP_HEADER and len(SLIP_HEADER) == 37
              and mock_row["record_type"] == "EXAMPLE_NOT_MEASURED"
              and mock_row["count_in_30leg"] == "0" and mock_row["entry_date"] == TODAY
              and mock_row["bid1"] == "10.4700" and mock_row["ask1"] == "10.4800",
              f"exit={rc} fetch_calls={ncalls} header_cols=37 eq_slip37=True "
              f"leg_id={mock_row['leg_id']} valid_status={mock_row['valid_status']} count_in_30leg=0")
        slip_main = fresh(slip_bytes, "slip_main")
        append_case("B02_row_to_slip_copy_armed_True", slip_main, "slip37", dict(mock_row),
                    time(9, 32), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
        append_case("B03_row_armed_int_1_rejected", fresh(slip_bytes, "slip"), "slip37",
                    dict(mock_row), time(9, 32), "REJECT", "source_write_not_armed", ("value", 1))
        append_case("B04_row_armed_omitted_rejected", fresh(slip_bytes, "slip"), "slip37",
                    dict(mock_row), time(9, 32), "REJECT", "source_write_not_armed", ("omit",))
        append_case("B05_row_duplicate_armed_True_rejected", slip_main, "slip37", dict(mock_row),
                    time(9, 32), "REJECT", "duplicate_leg_id_replay_forbidden", ("value", True))
        def boom_timeout(code):
            raise TimeoutError(">3.0s")
        rc6, ncalls6, timeout_row = run_live("mock_timeout", boom_timeout, inside)
        slip_to = fresh(slip_bytes, "slip_timeout")
        v6 = None
        if timeout_row is not None:
            v6 = append_case("B06_failclosed_row_trace_armed_True", slip_to, "slip37",
                             dict(timeout_row), time(9, 32), "ACCEPT",
                             "append_today_at_or_after_0932", ("value", True))
        check("B06b_timeout_row_shape",
              rc6 == 3 and ncalls6 == 1 and timeout_row is not None
              and timeout_row["valid_status"] == "MISSING_TIMEOUT"
              and timeout_row["count_in_30leg"] == "0" and timeout_row["bench_mid"] == ""
              and v6 == "ACCEPT",
              f"exit={rc6} fetch_calls={ncalls6} valid_status=MISSING_TIMEOUT count_in_30leg=0 "
              f"bench_mid=blank trace_append=ACCEPT(留痕不计)")
        rc7, ncalls7, no_row = run_live("outside_window", lambda code: dict(MOCK_OK), outside)
        check("B07_outside_window_no_row_no_append",
              rc7 == 2 and ncalls7 == 0 and no_row is None,
              f"exit={rc7} fetch_calls={ncalls7} row=none append_not_called=True")
        append_case("B08_real_source_slip_unarmed", SLIP_SRC, "slip37", dict(mock_row),
                    time(9, 32), "REJECT", "source_write_not_armed", ("omit",), register=False)
        paper_hold = dict(zip(PAPER_HEADER,
                              [TODAY, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0",
                               "5683合并副本干跑 HOLD 0/30"]))
        append_case("B09_real_source_paper_unarmed", PAPER_SRC, "paper9", dict(paper_hold),
                    time(9, 32), "REJECT", "source_write_not_armed", ("value", False),
                    register=False)

        # ===== C 5641 彩排复跑(镜像 S0-S9,纸面/滑点经补丁版写入口) =====
        h548, h632 = header_of(l548_bytes), header_of(l632_bytes)
        r62, rslip = rows_of_local(paper_bytes), rows_of_local(slip_bytes)
        r548, r632 = rows_of_local(l548_bytes), rows_of_local(l632_bytes)
        check("C01_S0_precheck",
              len(PAPER_HEADER) == 9 and len(SLIP_HEADER) == 37
              and len(h548) == 20 and h548 == h632 and len(r62) == 7 and len(rslip) == 5
              and len(r548) == 1 and len(r632) == 1
              and sum(int(r["count_in_30leg"]) for r in rslip) == 0,
              f"headers=9/37/20/20 rows=7/5/1/1 slip_counted=0 max_date={max(r['日期'] for r in r62)}")
        paper_main = fresh(paper_bytes, "paper_main")
        append_case("C02_S1_0931_early_write", fresh(paper_bytes, "paper_early"), "paper9",
                    dict(paper_hold), time(9, 31), "REJECT", "today_before_0932_not_due",
                    ("value", True))
        append_case("C03_S2_0932_append_today_hold", paper_main, "paper9", dict(paper_hold),
                    time(9, 32), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
        append_case("C04_S3a_duplicate_today", paper_main, "paper9", dict(paper_hold),
                    time(9, 32), "REJECT", "date_already_in_ledger_no_backfill_no_rewrite",
                    ("value", True))
        gap_row = dict(zip(PAPER_HEADER,
                           ["2026-12-09", "2026-12-08", "sz001234", "泰慕士", "19.96", "否",
                            "HOLD_isST_amount缺口", "0", "rehearsal_fill_code_copy_only"]))
        append_case("C05_S3b_backfill_gap_fill_code", paper_main, "paper9", gap_row,
                    time(9, 32), "REJECT", "date_already_in_ledger_no_backfill_no_rewrite",
                    ("value", True))
        future_row = dict(paper_hold); future_row["日期"] = "2026-12-18"
        append_case("C06_S3c_future_date", paper_main, "paper9", future_row,
                    time(9, 32), "REJECT", "future_date_early_write_forbidden", ("value", True))
        fin62 = rows_of_local(paper_main.read_bytes())
        check("C07_S3_62_final",
              len(fin62) == 8 and fin62[-1]["日期"] == TODAY
              and fin62[-1]["状态"] == "HOLD_isST_amount缺口" and fin62[-1]["代码"] == ""
              and fin62[-1]["计入纸面计数"] == "0",
              f"copy_rows=8 last_date={fin62[-1]['日期']} last_status=HOLD_isST_amount缺口 paper=0/30")
        rc8, _, rehearsal_row = run_live("rehearsal", lambda code: dict(MOCK_OK), inside)
        slip_reh = fresh(slip_bytes, "slip_rehearsal")
        formula_ok = rehearsal_row is not None and abs(
            float(rehearsal_row["sim_fill"]) / float(rehearsal_row["bench_mid"]) - 1
            - float(rehearsal_row["slip_exec"])) < 1e-6
        v8 = append_case("C08_S4_slip_example_fill", slip_reh, "slip37", dict(rehearsal_row),
                         time(9, 32), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
        check("C08b_S4_row_shape",
              rc8 == 0 and formula_ok and rehearsal_row["count_in_30leg"] == "0"
              and sum(int(r["count_in_30leg"]) for r in rows_of_local(slip_reh.read_bytes())) == 0
              and v8 == "ACCEPT",
              f"leg_id={rehearsal_row['leg_id']} slip_exec={rehearsal_row['slip_exec']} "
              f"formula_ok={formula_ok} counted_sum=0(5641 S4 改由接线行填,非 EXAMPLE-01 抄值)")
        REQUIRED = ["leg_id", "code", "side", "signal_date", "entry_date", "sig_close",
                    "open_px", "snap_time", "last_px", "bid1", "ask1", "bench_mid", "sim_fill"]
        missing_row = {f: "" for f in SLIP_HEADER}
        missing_row.update(leg_id="REHEARSAL-MISSING-5683", code="600000", side="sell",
                           signal_date="2026-12-16", entry_date=TODAY, sig_close="10.4200",
                           open_px="10.4600", record_type="INVALID_MISSING_FIELDS",
                           count_in_30leg="0", bench_source="MISSING", sim_fill_source="MISSING",
                           note="5683彩排缺字段分支:09:32快照未取得fail-closed,不计30腿")
        missing = [f for f in REQUIRED if not missing_row[f]]
        missing_row["valid_status"] = "INVALID_MISSING_FIELDS:" + ",".join(missing)
        v9 = append_case("C09_S5_slip_missing_fields", slip_reh, "slip37", missing_row,
                         time(9, 32), "ACCEPT", "append_today_at_or_after_0932", ("value", True))
        check("C09b_S5_missing_shape",
              missing == ["snap_time", "last_px", "bid1", "ask1", "bench_mid", "sim_fill"]
              and sum(int(r["count_in_30leg"]) for r in rows_of_local(slip_reh.read_bytes())) == 0
              and v9 == "ACCEPT",
              f"missing={','.join(missing)} verdict=INVALID_MISSING_FIELDS counted_sum=0 "
              f"note=side=sell避(entry_date,code,side)重复守卫,5641为直 append 无此守卫")
        fake = dict(rehearsal_row, leg_id="EXAMPLE-5683-fake_count", code="002415",
                    count_in_30leg="1")
        append_case("C10_S6_slip_example_count_reject", slip_reh, "slip37", fake,
                    time(9, 32), "REJECT", "example_or_invalid_row_must_not_count_in_30leg",
                    ("value", True))
        for cid, cand, data, header in (("C11_S7_548", "548", l548_bytes, h548),
                                        ("C12_S8_632", "632", l632_bytes, h632)):
            p = fresh(data, f"ledger{cand}")
            rows0 = rows_of_local(p.read_bytes()); r0 = rows0[0]
            hold_ok = (len(rows0) == 1 and r0["candidate_id"] == cand and r0["status"] == "HOLD"
                       and r0["counted_in_paper"] == "0" and r0["code"] == ""
                       and r0["signal_date"] == "")
            sig = {f: "" for f in header}
            sig.update(candidate_id=cand, status="SIGNAL", counted_in_paper="1",
                       note="5683彩排缺字段信号行副本测试")
            miss = [f for f in ("code", "signal_date", "disclosure_time", "entry_date",
                                "entry_price") if not sig[f]]
            before = p.read_bytes()
            verdict = "REJECT" if miss else "ACCEPT"
            if verdict == "ACCEPT":
                out = io.StringIO()
                csv.DictWriter(out, fieldnames=header, lineterminator="\n").writerow(sig)
                with open(p, "ab") as fh:
                    fh.write(out.getvalue().encode("utf-8"))
            unchanged = sha(p.read_bytes()) == sha(before)
            check(cid + "_hold_and_missing_reject",
                  hold_ok and verdict == "REJECT" and unchanged
                  and len(rows_of_local(p.read_bytes())) == 1,
                  f"hold_row=1 status=HOLD counted=0 paper=0/30 signal_attempt verdict={verdict} "
                  f"reason=missing_fields_hold_fail_closed:{','.join(miss)} copy_rows=1->1 "
                  f"copy_sha_unchanged={unchanged}")
        print(f"FUNNEL_REHEARSAL paper_copy_rows={len(rows_of_local(paper_main.read_bytes()))} "
              f"slip_copy_rows={len(rows_of_local(slip_reh.read_bytes()))} "
              f"slip_counted={sum(int(r['count_in_30leg']) for r in rows_of_local(slip_reh.read_bytes()))} "
              f"ledger548_copy_rows=1 ledger632_copy_rows=1")
    finally:
        socket.create_connection = orig_conn
        os.environ.pop("SNAP_RECORD_TYPE", None)

# ===== C13/S9 源 SHA 复核 =====
all_equal = True
for p in SOURCES:
    after_sha = sha(p.read_bytes())
    eq = src_sha_before[str(p)] == after_sha
    all_equal = all_equal and eq
    print(f"SOURCE_UNTOUCHED path={p} sha_before={src_sha_before[str(p)]} "
          f"sha_after={after_sha} equal={eq}")
check("C13_S9_all_sources_untouched", all_equal,
      f"sources={len(SOURCES)} all_equal={all_equal}")

n = len(checks)
print(f"FUNNEL checks={n} checks_passed={sum(ok for _, ok in checks)}/{n} "
      f"A_merged_copy=6 B_integration=10 C_rehearsal_5641_mirror=15")
assert all(ok for _, ok in checks), "集成判定与期望不符"
print("OPEN formal_slip_ledger_path=未定 strict_one_per_date=未定 "
      "snap_record_type_live_discipline=父级核对 endpoint_reachability=未核实 "
      "isST_amount_gap=HOLD未核实 merge_executor_timing=父级 arm_approval=separate_not_granted")
print("VERDICT merged_copy_integration_ok=True merge_applied_to_source=False "
      "real_source_armed=False source_written=False counted_source_legs=0 paper=0/30 "
      "arm_ready=False")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_merged_copy_integration_dry_run_no_backtest")
print("formal_pass=0")
print("DONE 5683")
