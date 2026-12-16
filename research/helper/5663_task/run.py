#!/usr/bin/env python3
"""5663 09:32 账本真写入口副本干跑:5658 写入口缺口的 append+日期级守卫接线设计与验收。

缺口(5658):5638/5648 只把 37 列滑点行 print 到 stdout,无文件落点;5633 的
daily_append()->append_with_guard() 只在临时副本干跑,无真写源账本入口。
本项设计统一真写入口 append_0932(),只在临时副本干跑验收,不真抓、不写源账本:

  append_0932(target, schema, row, *, today, at_time, armed=False,
              strict_one_per_date=False) -> (verdict, reason, appended)

接线(父级未来实装,本项未执行):
  滑点:5648 补丁打印的 37 列行 -> 解析为 dict -> append_0932(滑点正式账本,"slip37",row,armed=True)
  纸面:每日 09:32 当日行     -> append_0932(5611 paper_ledger.csv,"paper9",row,armed=True)
安全闩:target 解析为已登记源账本路径且 armed=False -> REJECT source_write_not_armed,
干跑误接源路径也写不进去;armed=True 只许父级在真写时显式传,本脚本从不传。
守卫:
  paper9(9列):5628 日期级守卫原样——日期已在账本/过去/未来/当日未到09:32 一律 REJECT,
    一日一行(填码改状态绕不过)。
  slip37(37列):日期级窗口守卫(entry_date 必须=当日且>=09:32,过去回填/未来提前写 REJECT)
    + leg_id 唯一 + (entry_date,code,side) 唯一。默认不做一日一行:买/卖腿同日可能并存
    (是否真会出现同日双腿未核实,父级确认);若口径为一日一腿,strict_one_per_date=True
    即切严格日期级(本项一并干跑该分支)。
  计数纪律:EXAMPLE_NOT_MEASURED 或 INVALID_*/MISSING_* 行 count_in_30leg=1 -> REJECT;
    INVALID 留痕行 count=0 可落账(沿 5641 S5);VALID_MEASURED 行 snap_time 须为当日
    09:32:00+-5s,否则 REJECT(过期快照不得冒充有效实测落账)。
  落账力学:表头逐字核对 -> 守卫 -> 单行 append(ab+flush+fsync) -> 复读核旧字节精确
    前缀/行数恰+1/末行逐字一致;REJECT 不写一字节。源账本 SHA 干跑前后断言不变。
formal_pass=0,不推仓库、不改 HELPER_TODO/DAILY、不下单、不真抓。
"""
import argparse, csv, hashlib, io, os, pathlib, tempfile
from datetime import datetime, time

ap = argparse.ArgumentParser()
ap.add_argument("--today", default="2026-12-17", help="simulated Asia/Shanghai date")
args = ap.parse_args()
TODAY = args.today
DUE = time(9, 32)

HOME = pathlib.Path.home()
PAPER_SRC = HOME / "workspace/5611_task/paper_ledger.csv"      # 9 列纸面账本源(只读)
SLIP_SRC = HOME / "workspace/5630_task/slippage_template.csv"  # 37 列滑点模板源(只读)
SRC_5638 = HOME / "workspace/5638_task/run.py"                 # 只核 SHA 未漂移
SOURCE_PATHS = {PAPER_SRC.resolve(), SLIP_SRC.resolve()}

PAPER_HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
SLIP_HEADER = SLIP_SRC.read_text(encoding="utf-8").splitlines()[0].split(",")
assert len(SLIP_HEADER) == 37
SCHEMAS = {
    "paper9": {"header": PAPER_HEADER, "date_field": "日期"},
    "slip37": {"header": SLIP_HEADER, "date_field": "entry_date"},
}

def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

# ================= 真写入口(设计本体;本项只对临时副本调用,armed 恒 False) =================
def append_0932(target, schema, row, *, today=TODAY, at_time, armed=False,
                strict_one_per_date=False):
    """09:32 账本真写入口。row 为 dict(字段名->字符串)。返回 (verdict, reason, appended)。
    REJECT 时不写一字节;ACCEPT 时单行 append 并复读自检,自检失败抛 AssertionError。"""
    target = pathlib.Path(target)
    # 安全闩:源账本路径未武装一律拒写(干跑/误接线保护)
    if target.resolve() in SOURCE_PATHS and not armed:
        return "REJECT", "source_write_not_armed", 0
    spec = SCHEMAS[schema]; header = spec["header"]; date_field = spec["date_field"]
    if set(row) != set(header):
        return "REJECT", f"row_fields_mismatch_missing={sorted(set(header)-set(row))}_extra={sorted(set(row)-set(header))}", 0
    before = target.read_bytes()
    lines = before.decode("utf-8").splitlines()
    if not lines or lines[0].split(",") != header:
        return "REJECT", "header_mismatch_fail_closed", 0
    existing = rows_of(before)
    new_date = row[date_field]
    # ---- 日期级守卫:只判日期与时点,不看代码/状态,填码改状态绕不过(5628) ----
    if schema == "paper9" and new_date in {r[date_field] for r in existing}:
        return "REJECT", "date_already_in_ledger_no_backfill_no_rewrite", 0
    if new_date < today:
        return "REJECT", "past_date_backfill_forbidden", 0
    if new_date > today:
        return "REJECT", "future_date_early_write_forbidden", 0
    if at_time < DUE:
        return "REJECT", "today_before_0932_not_due", 0
    if schema == "slip37":
        if strict_one_per_date and new_date in {r[date_field] for r in existing}:
            return "REJECT", "date_already_in_ledger_strict_one_per_date", 0
        if row["leg_id"] in {r["leg_id"] for r in existing}:
            return "REJECT", "duplicate_leg_id_replay_forbidden", 0
        if (new_date, row["code"], row["side"]) in {(r["entry_date"], r["code"], r["side"]) for r in existing}:
            return "REJECT", "duplicate_entry_date_code_side_forbidden", 0
        # 计数纪律:示例/无效行禁计 30 腿;有效实测行快照须在窗内
        if row["count_in_30leg"] == "1" and (row["record_type"] == "EXAMPLE_NOT_MEASURED"
                                             or row["valid_status"].startswith(("INVALID_", "MISSING_"))):
            return "REJECT", "example_or_invalid_row_must_not_count_in_30leg", 0
        if row["valid_status"] == "VALID_MEASURED":
            try:
                snap = datetime.strptime(row["snap_time"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return "REJECT", "valid_measured_missing_snap_time", 0
            target_dt = snap.replace(hour=9, minute=32, second=0)
            if snap.date().isoformat() != new_date or abs((snap - target_dt).total_seconds()) > 5:
                return "REJECT", "valid_measured_snap_outside_0932_window", 0
    # ---- 单行 append + 复读自检 ----
    out = io.StringIO()
    csv.DictWriter(out, fieldnames=header, lineterminator="\n").writerow(row)
    payload = (b"" if before.endswith(b"\n") or not before else b"\n") + out.getvalue().encode("utf-8")
    with open(target, "ab") as f:
        f.write(payload); f.flush(); os.fsync(f.fileno())
    after = target.read_bytes()
    assert after[:len(before)] == before, "append broke byte prefix"
    after_rows = rows_of(after)
    assert len(after_rows) == len(existing) + 1, "row count must grow by exactly 1"
    assert after_rows[-1] == {k: str(v) for k, v in row.items()}, "last row mismatch after append"
    return "ACCEPT", "append_today_at_or_after_0932", 1

# ================= 干跑验收(全部临时副本;源只读) =================
paper_bytes = PAPER_SRC.read_bytes(); slip_bytes = SLIP_SRC.read_bytes()
src_sha_before = {str(PAPER_SRC): sha(paper_bytes), str(SLIP_SRC): sha(slip_bytes),
                  str(SRC_5638): sha(SRC_5638.read_bytes())}
paper_rows, slip_rows = rows_of(paper_bytes), rows_of(slip_bytes)
print(f"SIM today={TODAY} due_time=09:32 armed=False(干跑从不武装) network=none order=none")
print(f"SOURCE paper9 path={PAPER_SRC} bytes={len(paper_bytes)} data_rows={len(paper_rows)} "
      f"max_date={max(r['日期'] for r in paper_rows)} sha256={src_sha_before[str(PAPER_SRC)]}")
print(f"SOURCE slip37 path={SLIP_SRC} bytes={len(slip_bytes)} data_rows={len(slip_rows)} "
      f"example_rows={sum(r['record_type']=='EXAMPLE_NOT_MEASURED' for r in slip_rows)} "
      f"counted={sum(r['count_in_30leg']=='1' for r in slip_rows)} sha256={src_sha_before[str(SLIP_SRC)]}")
print(f"SOURCE src5638 sha256={src_sha_before[str(SRC_5638)]} (5658 记录 56e14a6b...acf82, match="
      f"{src_sha_before[str(SRC_5638)] == '56e14a6bb68582e695aecfb85032d64bd7a8cb74141441e557450125962acf82'})")

HOLD_REMARK = "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
def paper_row(date, code="", name="", px="", status="HOLD_isST_amount缺口", remark=HOLD_REMARK, sig=""):
    return dict(zip(PAPER_HEADER, [date, sig, code, name, px, "未核实", status, "0", remark]))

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
             valid_status=valid, note=note or "5663副本干跑 mock 值(沿5638 MOCK_OK)非实测")
    return r

results = []
def case(name, target, schema, row, at_time, expected, **kw):
    before = pathlib.Path(target).read_bytes(); n0 = len(rows_of(before))
    verdict, reason, appended = append_0932(target, schema, row, at_time=at_time, **kw)
    after = pathlib.Path(target).read_bytes(); n1 = len(rows_of(after)) if after else 0
    prefix_ok = after[:len(before)] == before
    unchanged = sha(after) == sha(before)
    ok = verdict == expected and prefix_ok and (
        appended == 1 and n1 == n0 + 1 and not unchanged if verdict == "ACCEPT"
        else appended == 0 and n1 == n0 and unchanged)
    results.append(ok)
    date_v = row[SCHEMAS[schema]["date_field"]]
    print(f"CASE {name} schema={schema} new_date={date_v} sim_time={at_time.strftime('%H:%M')} "
          f"verdict={verdict} expected={expected} reason={reason} appended={appended} "
          f"copy_data_rows={n0}->{n1} prefix_ok={prefix_ok} copy_sha_unchanged={unchanged} case_ok={ok}")
    return ok

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    # ---- paper9:5628/5633 守卫经新入口复验 ----
    p_main = td / "paper_main.csv"; p_main.write_bytes(paper_bytes)
    case("P1_paper_normal_append_today_hold", p_main, "paper9", paper_row(TODAY), time(9, 32), "ACCEPT")
    case("P2_paper_duplicate_today_replay", p_main, "paper9", paper_row(TODAY), time(9, 32), "REJECT")
    case("P3_paper_backfill_past_date", p_main, "paper9", paper_row("2026-12-07"), time(9, 32), "REJECT")
    case("P4_paper_fill_code_gap_day", p_main, "paper9",
         paper_row("2026-12-09", code="sz001234", name="泰慕士", px="19.96", sig="2026-12-08"), time(9, 32), "REJECT")
    case("P5_paper_future_date_early_write", p_main, "paper9", paper_row("2026-12-18"), time(9, 32), "REJECT")
    p_early = td / "paper_early.csv"; p_early.write_bytes(paper_bytes)
    case("P6_paper_today_before_0932", p_early, "paper9", paper_row(TODAY), time(9, 31), "REJECT")
    p_nonl = td / "paper_no_trailing_newline.csv"; p_nonl.write_bytes(paper_bytes.rstrip(b"\n"))
    case("P7_paper_no_trailing_newline_append", p_nonl, "paper9", paper_row(TODAY), time(9, 32), "ACCEPT")

    # ---- slip37:5658 无落点缺口的新接线 ----
    s_main = td / "slip_main.csv"; s_main.write_bytes(slip_bytes)
    case("S1_slip_normal_append_today_example", s_main, "slip37",
         slip_row("EXAMPLE-5663-01", TODAY), time(9, 32), "ACCEPT")
    case("S2_slip_duplicate_leg_id_replay", s_main, "slip37",
         slip_row("EXAMPLE-5663-01", TODAY), time(9, 32), "REJECT")
    case("S3_slip_backfill_past_fill_code", s_main, "slip37",
         slip_row("EXAMPLE-5663-02", "2026-12-16", snap="2026-12-16 09:32:02"), time(9, 32), "REJECT")
    case("S4_slip_future_date_early_write", s_main, "slip37",
         slip_row("EXAMPLE-5663-03", "2026-12-18", snap="2026-12-18 09:32:02"), time(9, 32), "REJECT")
    s_early = td / "slip_early.csv"; s_early.write_bytes(slip_bytes)
    case("S5_slip_today_before_0932", s_early, "slip37",
         slip_row("EXAMPLE-5663-04", TODAY), time(9, 31), "REJECT")
    case("S6_slip_example_count1_forbidden", s_main, "slip37",
         slip_row("EXAMPLE-5663-05", TODAY, code="002415", count="1"), time(9, 32), "REJECT")
    inv = slip_row("DRYRUN-INVALID-5663", TODAY, code="600519", record_type="MEASURED_0932", count="0",
                   valid="INVALID_MISSING_FIELDS", snap="", note="5663干跑:缺字段留痕行计0(沿5641 S5)")
    for c in ("open_px", "last_px", "bid1", "ask1", "bench_mid", "sim_fill", "slip_exec", "cum_vol", "cum_amt"):
        inv[c] = ""
    case("S7_slip_invalid_trace_count0_append", s_main, "slip37", inv, time(9, 32), "ACCEPT")
    # 模拟 VALID_MEASURED 形状(副本内、leg_id/note 明标模拟,非实测不计源账本):
    sim = slip_row("DRYRUN-SIM-MEASURED-5663", TODAY, code="000001", side="sell",
                   record_type="MEASURED_0932", count="1", valid="VALID_MEASURED",
                   note="5663副本干跑模拟实测形状非真抓,副本删除不计30腿")
    case("S8_slip_sim_measured_second_leg_same_date", s_main, "slip37", sim, time(9, 32), "ACCEPT")
    case("S9_slip_strict_one_per_date_variant", s_main, "slip37",
         slip_row("EXAMPLE-5663-06", TODAY, code="002415"), time(9, 32), "REJECT",
         strict_one_per_date=True)
    stale = slip_row("DRYRUN-SIM-STALE-5663", TODAY, code="002415",
                     record_type="MEASURED_0932", count="1", valid="VALID_MEASURED",
                     snap="2026-12-17 09:32:15", note="5663干跑:过期快照冒充有效须拒")
    case("S10_slip_stale_snap_valid_measured", s_main, "slip37", stale, time(9, 32), "REJECT")
    s_bad = td / "slip_bad_header.csv"
    s_bad.write_bytes(b"leg_id,code,side\nEXAMPLE-X,600000,buy\n")
    case("S11_slip_header_mismatch", s_bad, "slip37",
         slip_row("EXAMPLE-5663-07", TODAY), time(9, 32), "REJECT")
    s_fresh = td / "slip_header_only.csv"
    s_fresh.write_bytes((",".join(SLIP_HEADER) + "\n").encode("utf-8"))
    case("S12_slip_header_only_formal_ledger_first_row", s_fresh, "slip37",
         slip_row("EXAMPLE-5663-08", TODAY), time(9, 32), "ACCEPT")
    final_slip = rows_of(s_main.read_bytes())
    print(f"SLIP_MAIN_COPY final_data_rows={len(final_slip)} "
          f"counted_in_copy={sum(r['count_in_30leg']=='1' for r in final_slip)}"
          f"(仅S8模拟行,副本删除) example_rows={sum(r['record_type']=='EXAMPLE_NOT_MEASURED' for r in final_slip)}")

    # ---- 安全闩:入口直指源账本且未武装 -> REJECT 且源字节不变 ----
    case("G1_source_paper_unarmed_refused", PAPER_SRC, "paper9", paper_row(TODAY), time(9, 32), "REJECT")
    case("G2_source_slip_unarmed_refused", SLIP_SRC, "slip37",
         slip_row("EXAMPLE-5663-09", TODAY), time(9, 32), "REJECT")

print(f"FUNNEL cases={len(results)} passed={sum(results)}/{len(results)} "
      f"paper_cases=7 slip_cases=12 source_guard_cases=2")
for path, before_sha in src_sha_before.items():
    after_sha = sha(pathlib.Path(path).read_bytes())
    print(f"SOURCE_UNTOUCHED path={path} sha_before={before_sha} sha_after={after_sha} equal={before_sha == after_sha}")
    assert before_sha == after_sha
assert all(results), "干跑用例判定与期望不符"
print("WIRING_DESIGN slip:5648打印37列行->dict->append_0932(正式滑点账本路径未定,armed=True父级显式) "
      "paper:当日行->append_0932(5611 paper_ledger.csv,armed=True);REJECT不写不重试不回填,记录reason停当日追加")
print("live_measured=False endpoint_reachability=未核实 armed_ever=False source_written=False "
      "counted_source_legs=0 paper=0/30")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_write_entry_dry_run_no_backtest")
print("formal_pass=0")
print("DONE 5663")
