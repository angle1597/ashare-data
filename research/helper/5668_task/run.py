#!/usr/bin/env python3
"""5668 09:32 写入口武装前实证:5663 append_0932() 武装条件 / strict_one_per_date
两分支 / 源路径安全闩解除清单,副本干跑(只干跑不武装不写源账本)。

方法:用 AST 从 5663_task/run.py 原样抽取 append_0932() 与 rows_of() 源码并 exec
(不重写逻辑,抽取段 sha256 打印留痕),把临时目录里的副本登记为 SOURCE_PATHS
(模拟"源账本路径"),于是 armed=True 分支只作用于副本;真实源账本
(5611 paper_ledger.csv / 5630 slippage_template.csv)只以 armed=False 调用验证
安全闩,从不传 armed=True,干跑前后 SHA 断言不变。
验证三件事:
  A 武装条件:默认/False/0/None 一律拒写源路径;armed=True 只解除安全闩,
    不绕过时点/日期/表头/计数/快照窗任一守卫;别名路径(symlink、../)经
    resolve() 仍被闩住;armed 非 True 的真值(1)亦放行——类型未强制,清单标注。
  B strict_one_per_date 两分支:False(默认)同日第二腿可落但 leg_id 与
    (entry_date,code,side) 唯一仍守;True 同日第二腿一律拒(含 INVALID 留痕行);
    paper9 两取值同为一日一行(日期级守卫在先)。
  C 源路径安全闩解除清单:逐项打印 verified_in_copy / open_parent / 未核实。
formal_pass=0,不推仓库、不改 HELPER_TODO、不下单、不真抓、不武装真源。
"""
import argparse, ast, csv, hashlib, io, os, pathlib, tempfile
from datetime import datetime, time

ap = argparse.ArgumentParser()
ap.add_argument("--today", default="2026-12-17", help="simulated Asia/Shanghai date")
args = ap.parse_args()
TODAY = args.today
DUE = time(9, 32)

HOME = pathlib.Path.home()
PAPER_SRC = HOME / "workspace/5611_task/paper_ledger.csv"
SLIP_SRC = HOME / "workspace/5630_task/slippage_template.csv"
RUN_5663 = HOME / "workspace/5663_task/run.py"
REAL_SOURCES = {PAPER_SRC.resolve(), SLIP_SRC.resolve()}

def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of_local(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

paper_bytes, slip_bytes = PAPER_SRC.read_bytes(), SLIP_SRC.read_bytes()
src_sha_before = {str(PAPER_SRC): sha(paper_bytes), str(SLIP_SRC): sha(slip_bytes),
                  str(RUN_5663): sha(RUN_5663.read_bytes())}
PAPER_HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
SLIP_HEADER = slip_bytes.decode("utf-8").splitlines()[0].split(",")
assert len(SLIP_HEADER) == 37 and paper_bytes.decode("utf-8").splitlines()[0].split(",") == PAPER_HEADER
SCHEMAS = {"paper9": {"header": PAPER_HEADER, "date_field": "日期"},
           "slip37": {"header": SLIP_HEADER, "date_field": "entry_date"}}

# ---- AST 抽取 5663 原函数(不重写) ----
tree = ast.parse(RUN_5663.read_text(encoding="utf-8"))
segs = {}
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in ("append_0932", "rows_of"):
        segs[node.name] = ast.get_source_segment(RUN_5663.read_text(encoding="utf-8"), node)
assert set(segs) == {"append_0932", "rows_of"}, segs.keys()
print(f"EXTRACT from={RUN_5663} append_0932_sha256={sha(segs['append_0932'].encode())} "
      f"rows_of_sha256={sha(segs['rows_of'].encode())} logic_rewritten=False")
print(f"SIM today={TODAY} due_time=09:32 real_source_armed_ever=False network=none order=none")
for p in (PAPER_SRC, SLIP_SRC):
    b = p.read_bytes()
    print(f"SOURCE path={p} bytes={len(b)} data_rows={len(rows_of_local(b))} sha256={sha(b)}")

def make_entry(source_paths):
    """以给定 SOURCE_PATHS 实例化 5663 原函数(副本登记为源路径时武装分支只碰副本)。"""
    ns = {"pathlib": pathlib, "csv": csv, "io": io, "os": os, "datetime": datetime,
          "SCHEMAS": SCHEMAS, "DUE": DUE, "TODAY": TODAY, "SOURCE_PATHS": set(source_paths)}
    exec(segs["rows_of"], ns); exec(segs["append_0932"], ns)
    return ns["append_0932"]

HOLD_REMARK = "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
def paper_row(date, code="", name="", px="", status="HOLD_isST_amount缺口", sig=""):
    return dict(zip(PAPER_HEADER, [date, sig, code, name, px, "未核实", status, "0", HOLD_REMARK]))

def slip_row(leg_id, entry_date, *, code="600000", side="buy", record_type="EXAMPLE_NOT_MEASURED",
             count="0", valid="EXAMPLE_NOT_MEASURED_EXCLUDED", snap="2026-12-17 09:32:02", note=""):
    r = {c: "" for c in SLIP_HEADER}
    bench = (10.4700 + 10.4800) / 2
    r.update(leg_id=leg_id, code=code, side=side, signal_date="2026-12-16", entry_date=entry_date,
             sig_close="10.4200", open_px="10.4600", snap_time=snap, last_px="10.4800",
             bid1="10.4700", ask1="10.4800", cum_vol="12345600", cum_amt="129000000.00",
             bench_mid=f"{bench:.4f}", sim_fill="10.4800", slip_exec=f"{10.48/bench-1:.6f}",
             notional="10000.00", record_type=record_type, count_in_30leg=count,
             bench_source="DRYRUN_MOCK_NOT_MEASURED", sim_fill_source="DRYRUN_MOCK_NOT_MEASURED",
             valid_status=valid, note=note or "5668副本干跑 mock 值非实测")
    return r

results = []
def case(name, entry, target, schema, row, at_time, expected, expected_reason=None, **kw):
    target = pathlib.Path(target)
    before = target.read_bytes(); n0 = len(rows_of_local(before))
    verdict, reason, appended = entry(target, schema, row, at_time=at_time, **kw)
    after = target.read_bytes(); n1 = len(rows_of_local(after)) if after else 0
    prefix_ok, unchanged = after[:len(before)] == before, sha(after) == sha(before)
    ok = verdict == expected and prefix_ok and (
        appended == 1 and n1 == n0 + 1 and not unchanged if verdict == "ACCEPT"
        else appended == 0 and n1 == n0 and unchanged)
    if expected_reason is not None:
        ok = ok and reason == expected_reason
    results.append(ok)
    print(f"CASE {name} schema={schema} armed={kw.get('armed', '<default>')} "
          f"strict={kw.get('strict_one_per_date', '<default>')} sim_time={at_time.strftime('%H:%M')} "
          f"verdict={verdict} expected={expected} reason={reason} appended={appended} "
          f"copy_data_rows={n0}->{n1} prefix_ok={prefix_ok} sha_unchanged={unchanged} case_ok={ok}")
    return ok

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    # 副本登记为"源路径":武装分支只作用于副本
    rep_paper = td / "replica_source_paper.csv"; rep_paper.write_bytes(paper_bytes)
    rep_slip = td / "replica_source_slip.csv"; rep_slip.write_bytes(slip_bytes)
    entry = make_entry({rep_paper.resolve(), rep_slip.resolve()})
    print(f"REPLICA_SOURCE_PATHS paper=<tmp>/{rep_paper.name} slip=<tmp>/{rep_slip.name} "
          f"real_sources_registered_in_this_entry=False")

    # ===== A 武装条件 =====
    case("A01_replica_paper_armed_default_omitted", entry, rep_paper, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed")
    case("A02_replica_paper_armed_False", entry, rep_paper, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed", armed=False)
    case("A03_replica_paper_armed_0", entry, rep_paper, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed", armed=0)
    case("A04_replica_paper_armed_None", entry, rep_paper, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed", armed=None)
    # 别名路径: symlink 与 ../ 均 resolve 回副本源路径,未武装仍被闩
    link = td / "link_to_replica_paper.csv"; link.symlink_to(rep_paper)
    case("A05_replica_paper_symlink_unarmed", entry, link, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed")
    (td / "sub").mkdir()
    alias = td / "sub" / ".." / "replica_source_paper.csv"
    case("A06_replica_paper_dotdot_alias_unarmed", entry, alias, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed")
    case("A07_replica_slip_armed_False", entry, rep_slip, "slip37",
         slip_row("EXAMPLE-5668-A07", TODAY), time(9, 32), "REJECT", "source_write_not_armed", armed=False)
    # 武装只解除安全闩,不绕过任何守卫(新鲜副本逐项)
    def fresh(name, data):
        p = td / name; p.write_bytes(data); return p
    e_armed = make_entry({(td / "armed_paper.csv").resolve(), (td / "armed_slip.csv").resolve(),
                          (td / "armed_early.csv").resolve(), (td / "armed_bad.csv").resolve()})
    ap_ = fresh("armed_paper.csv", paper_bytes)
    case("A08_armed_True_paper_valid_accept_on_replica", e_armed, ap_, "paper9",
         paper_row(TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932", armed=True)
    case("A09_armed_True_paper_duplicate_still_reject", e_armed, ap_, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "date_already_in_ledger_no_backfill_no_rewrite", armed=True)
    case("A10_armed_True_paper_backfill_still_reject", e_armed, ap_, "paper9",
         paper_row("2026-12-07"), time(9, 32), "REJECT", "past_date_backfill_forbidden", armed=True)
    ae = fresh("armed_early.csv", paper_bytes)
    case("A11_armed_True_before_0932_still_reject", e_armed, ae, "paper9",
         paper_row(TODAY), time(9, 31), "REJECT", "today_before_0932_not_due", armed=True)
    as_ = fresh("armed_slip.csv", slip_bytes)
    case("A12_armed_True_slip_valid_accept_on_replica", e_armed, as_, "slip37",
         slip_row("EXAMPLE-5668-A12", TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932", armed=True)
    case("A13_armed_True_slip_example_count1_still_reject", e_armed, as_, "slip37",
         slip_row("EXAMPLE-5668-A13", TODAY, code="002415", count="1"), time(9, 32),
         "REJECT", "example_or_invalid_row_must_not_count_in_30leg", armed=True)
    stale = slip_row("DRYRUN-SIM-STALE-5668", TODAY, code="002415", record_type="MEASURED_0932",
                     count="1", valid="VALID_MEASURED", snap="2026-12-17 09:32:15",
                     note="5668干跑:武装亦不得放行过期快照")
    case("A14_armed_True_slip_stale_snap_still_reject", e_armed, as_, "slip37",
         stale, time(9, 32), "REJECT", "valid_measured_snap_outside_0932_window", armed=True)
    ab = fresh("armed_bad.csv", b"leg_id,code,side\nEXAMPLE-X,600000,buy\n")
    case("A15_armed_True_header_mismatch_still_reject", e_armed, ab, "slip37",
         slip_row("EXAMPLE-5668-A15", TODAY), time(9, 32), "REJECT", "header_mismatch_fail_closed", armed=True)
    # armed 真值非 True:类型未强制(清单标注,非期望行为背书)
    at1 = fresh("armed_truthy.csv", paper_bytes)
    e_truthy = make_entry({at1.resolve()})
    case("A16_armed_1_truthy_not_True_also_releases_latch", e_truthy, at1, "paper9",
         paper_row(TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932", armed=1)
    # 非源路径副本:未武装可写(闩只管登记源路径)
    plain = fresh("plain_copy.csv", paper_bytes)
    case("A17_non_source_copy_unarmed_accept", entry, plain, "paper9",
         paper_row(TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932")
    # 真实源账本:只验未武装拒写,永不传 armed=True
    e_real = make_entry(REAL_SOURCES)
    case("A18_real_source_paper_unarmed_refused", e_real, PAPER_SRC, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "source_write_not_armed")
    case("A19_real_source_slip_unarmed_refused", e_real, SLIP_SRC, "slip37",
         slip_row("EXAMPLE-5668-A19", TODAY), time(9, 32), "REJECT", "source_write_not_armed")

    # ===== B strict_one_per_date 两分支 =====
    sb = fresh("strict_false.csv", slip_bytes)
    case("B01_strict_False_first_leg", entry, sb, "slip37",
         slip_row("EXAMPLE-5668-B01", TODAY), time(9, 32), "ACCEPT",
         "append_today_at_or_after_0932", strict_one_per_date=False)
    case("B02_strict_False_second_leg_same_date", entry, sb, "slip37",
         slip_row("EXAMPLE-5668-B02", TODAY, code="000001", side="sell"), time(9, 32),
         "ACCEPT", "append_today_at_or_after_0932", strict_one_per_date=False)
    case("B03_strict_False_duplicate_leg_id_still_reject", entry, sb, "slip37",
         slip_row("EXAMPLE-5668-B01", TODAY, code="002415"), time(9, 32),
         "REJECT", "duplicate_leg_id_replay_forbidden", strict_one_per_date=False)
    case("B04_strict_False_duplicate_date_code_side_still_reject", entry, sb, "slip37",
         slip_row("EXAMPLE-5668-B04", TODAY, code="600000", side="buy"), time(9, 32),
         "REJECT", "duplicate_entry_date_code_side_forbidden", strict_one_per_date=False)
    sd = fresh("strict_default.csv", slip_bytes)
    case("B05_strict_default_first_leg", entry, sd, "slip37",
         slip_row("EXAMPLE-5668-B05", TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932")
    case("B06_strict_default_second_leg_same_date_eq_False", entry, sd, "slip37",
         slip_row("EXAMPLE-5668-B06", TODAY, code="000001", side="sell"), time(9, 32),
         "ACCEPT", "append_today_at_or_after_0932")
    st = fresh("strict_true.csv", slip_bytes)
    case("B07_strict_True_first_leg", entry, st, "slip37",
         slip_row("EXAMPLE-5668-B07", TODAY), time(9, 32), "ACCEPT",
         "append_today_at_or_after_0932", strict_one_per_date=True)
    case("B08_strict_True_second_leg_same_date_reject", entry, st, "slip37",
         slip_row("EXAMPLE-5668-B08", TODAY, code="000001", side="sell"), time(9, 32),
         "REJECT", "date_already_in_ledger_strict_one_per_date", strict_one_per_date=True)
    inv = slip_row("DRYRUN-INVALID-5668", TODAY, code="600519", record_type="MEASURED_0932",
                   count="0", valid="INVALID_MISSING_FIELDS", snap="",
                   note="5668干跑:strict=True 下同日 INVALID 留痕行亦被拒")
    for c in ("open_px", "last_px", "bid1", "ask1", "bench_mid", "sim_fill", "slip_exec", "cum_vol", "cum_amt"):
        inv[c] = ""
    case("B09_strict_True_invalid_trace_same_date_also_reject", entry, st, "slip37",
         inv, time(9, 32), "REJECT", "date_already_in_ledger_strict_one_per_date", strict_one_per_date=True)
    case("B10_strict_False_invalid_trace_same_date_accept", entry, sb, "slip37",
         inv, time(9, 32), "ACCEPT", "append_today_at_or_after_0932", strict_one_per_date=False)
    pb = fresh("paper_strict.csv", paper_bytes)
    case("B11_paper_strict_False_first", entry, pb, "paper9",
         paper_row(TODAY), time(9, 32), "ACCEPT", "append_today_at_or_after_0932", strict_one_per_date=False)
    case("B12_paper_strict_False_duplicate_reject", entry, pb, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "date_already_in_ledger_no_backfill_no_rewrite",
         strict_one_per_date=False)
    case("B13_paper_strict_True_duplicate_same_reject", entry, pb, "paper9",
         paper_row(TODAY), time(9, 32), "REJECT", "date_already_in_ledger_no_backfill_no_rewrite",
         strict_one_per_date=True)

# ===== C 源路径安全闩解除清单 =====
checklist = [
    ("C01", "armed 默认 False,省略/False/0/None 写源路径一律 REJECT source_write_not_armed", "verified_in_copy", "A01-A04,A07,A18,A19"),
    ("C02", "别名路径(symlink/../)经 resolve() 归一,未武装仍被闩", "verified_in_copy", "A05,A06"),
    ("C03", "armed=True 只解除安全闩:时点/回填/重复/表头/计数/快照窗守卫全部仍生效", "verified_in_copy", "A08-A15"),
    ("C04", "ACCEPT 单行 append:旧字节精确前缀、行数恰+1、末行复读一致;REJECT 字节零改动", "verified_in_copy", "全部 ACCEPT/REJECT 用例 prefix_ok/sha 断言"),
    ("C05", "strict=False(默认)同日多腿可落,leg_id 与 (entry_date,code,side) 唯一仍守", "verified_in_copy", "B01-B06,B10"),
    ("C06", "strict=True 同日第二腿一律拒,含 INVALID 留痕行(留痕需求与严格口径冲突须先定)", "verified_in_copy", "B07-B09"),
    ("C07", "paper9 两 strict 取值同为一日一行,strict 只影响 slip37", "verified_in_copy", "B11-B13"),
    ("C08", "armed 类型未强制:真值 1 亦解除安全闩,调用方必须显式传字面 True(或父级先补 armed is True 校验)", "verified_in_copy_risk", "A16"),
    ("C09", "正式滑点账本路径未定(5630 模板为示例账,武装前须父级定新账本路径并登记 SOURCE_PATHS)", "open_parent", "沿5663,本项未定"),
    ("C10", "同日双腿是否真实出现未核实,决定 strict_one_per_date 取值,武装前须父级确认口径", "open_parent_未核实", "沿5663"),
    ("C11", "5648 补丁合入与 37 列行->dict 接线未发生;新浪 hq 接口可达性/字段序未核实", "open_未核实", "沿5658/5663,本项未真抓"),
    ("C12", "isST/amount 缺口未解:武装后纸面当日行仍只能 HOLD、计入 0,不得填码回填", "open_未核实", "沿5611/5663,本项未重查"),
    ("C13", "武装时点与执行者:仅父级真写时显式 armed=True,干跑/定时任务默认不得武装;武装前快照源 SHA、武装后复核前缀与行数+1,REJECT 记录 reason 停当日追加不重试", "procedure_from_copy", "A08/A12 副本力学"),
]
for cid, desc, status, evidence in checklist:
    print(f"CHECKLIST {cid} status={status} evidence={evidence} item={desc}")
n_verified = sum(s.startswith("verified") for _, _, s, _ in checklist)
n_open = sum(s.startswith("open") for _, _, s, _ in checklist)
print(f"CHECKLIST_SUMMARY items={len(checklist)} verified_in_copy={n_verified} open={n_open} "
      f"procedure={len(checklist)-n_verified-n_open}")

print(f"FUNNEL cases={len(results)} passed={sum(results)}/{len(results)} "
      f"arming_cases=19 strict_cases=13 checklist_items={len(checklist)}")
for path, before_sha in src_sha_before.items():
    after_sha = sha(pathlib.Path(path).read_bytes())
    print(f"SOURCE_UNTOUCHED path={path} sha_before={before_sha} sha_after={after_sha} equal={before_sha == after_sha}")
    assert before_sha == after_sha
assert all(results), "干跑用例判定与期望不符"
print("live_measured=False endpoint_reachability=未核实 real_source_armed=False source_written=False "
      "counted_source_legs=0 paper=0/30 strict_choice=未定 formal_slip_ledger_path=未定")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_arming_dry_run_no_backtest")
print("formal_pass=0")
print("DONE 5668")
