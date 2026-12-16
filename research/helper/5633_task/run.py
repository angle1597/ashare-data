#!/usr/bin/env python3
"""5633 守卫接入09:32追加流程实证。
把5628 append_with_guard() 接到5611账本追加路径:5611原路径以键(日期,代码,状态)判重后直接writerow;
接入后每日追加必须先过 daily_append()->append_with_guard(),REJECT不写一字节。
源账本 ~/workspace/5611_task/paper_ledger.csv 只读,全部在临时副本干跑,校验SHA不变。
顺序干跑(模拟2026-12-17):09:31提前写当日(新鲜副本)REJECT;主副本09:32当日HOLD行ACCEPT 7->8;
其后重复当日/回填缺口日填码/提前写未来日/回填过去日均REJECT且副本字节不变。
另对照5611旧键逻辑对缺口日填码行 would_append(证明只靠旧键拦不住,须守卫前置)。
formal_pass=0,不推仓库、不改HELPER_TODO、不动源账本。"""
import argparse, csv, hashlib, io, pathlib, tempfile
from datetime import datetime, time

ap = argparse.ArgumentParser()
ap.add_argument("--today", default="2026-12-17")
ap.add_argument("--ledger", default=str(pathlib.Path.home() / "workspace/5611_task/paper_ledger.csv"))
args = ap.parse_args()
today = args.today
due = time(9, 32)
ledger_path = pathlib.Path(args.ledger)
HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
EXPECTED_SHA = "119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c"
HOLD_REMARK = "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"

def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

src = ledger_path.read_bytes(); sha_before = sha(src); src_rows = rows_of(src)
assert src.decode("utf-8").splitlines()[0].split(",") == HEADER
print(f"SIM today={today} due_time=09:32 source_ledger={ledger_path} bytes={len(src)} data_rows={len(src_rows)}")
print(f"SOURCE_SHA_BEFORE {sha_before} matches_5611_5628={sha_before == EXPECTED_SHA}")
print(f"SOURCE_DATES {','.join(r['日期'] for r in src_rows)} max_date={max(r['日期'] for r in src_rows)}")

# ---- 5628 append_with_guard() 原样接入(guard只判日期与时点,不看代码/状态) ----
def guard(existing_dates, new_date, at_time, today=today):
    if new_date in existing_dates: return "REJECT", "date_already_in_ledger_no_backfill_no_rewrite"
    if new_date < today: return "REJECT", "past_date_backfill_forbidden"
    if new_date > today: return "REJECT", "future_date_early_write_forbidden"
    if at_time < due: return "REJECT", "today_before_0932_not_due"
    return "ACCEPT", "append_today_at_or_after_0932"

def append_with_guard(copy_path, new_row, at_time):
    existing = rows_of(copy_path.read_bytes())
    verdict, reason = guard({r["日期"] for r in existing}, new_row[0], at_time)
    if verdict == "ACCEPT":
        out = io.StringIO(); csv.writer(out, lineterminator="\n").writerow(new_row)
        with open(copy_path, "ab") as f: f.write(out.getvalue().encode("utf-8"))
    return verdict, reason

# ---- 接入点:5611每日09:32追加改走 daily_append(),旧键判重只作对照、不再单独把关 ----
def daily_append(copy_path, new_row, at_time):
    """5611追加路径的守卫版:返回(verdict,reason,appended)。REJECT时appended=0且文件零改动。"""
    verdict, reason = append_with_guard(copy_path, new_row, at_time)
    return verdict, reason, 1 if verdict == "ACCEPT" else 0

def old_5611_key_would_append(existing, new_row):
    keys = {(r["日期"], r["代码"], r["状态"]) for r in existing}
    return (new_row[0], new_row[2], new_row[6]) not in keys

hold_today = [today, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", HOLD_REMARK]
fill_code = ["2026-12-09", "2026-12-08", "sz001234", "泰慕士", "19.96", "否", "HOLD_isST_amount缺口", "0", "fill_code_test_on_copy_only"]
print(f"OLD_5611_KEY fill_code_2026-12-09 would_append={old_5611_key_would_append(src_rows, fill_code)} (旧键拦不住,须守卫前置)")

results = []
def step(name, copy_path, new_row, at_time, expected):
    before = copy_path.read_bytes(); n0 = len(rows_of(before))
    verdict, reason, appended = daily_append(copy_path, new_row, at_time)
    after = copy_path.read_bytes(); n1 = len(rows_of(after))
    prefix_ok = after[:len(before)] == before
    unchanged = sha(after) == sha(before)
    ok = verdict == expected and prefix_ok and (
        appended == 1 and n1 == n0 + 1 and not unchanged if verdict == "ACCEPT"
        else appended == 0 and n1 == n0 and unchanged)
    results.append(ok)
    print(f"STEP {name} new_date={new_row[0]} code={new_row[2] or '(blank)'} sim_time={at_time.strftime('%H:%M')} "
          f"verdict={verdict} expected={expected} reason={reason} appended={appended} "
          f"copy_data_rows={n0}->{n1} prefix_ok={prefix_ok} copy_sha_unchanged={unchanged} step_ok={ok}")
    return ok

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    early = td / "early.csv"; early.write_bytes(src)
    step("step0_today_before_0932", early, hold_today, time(9, 31), "REJECT")
    main = td / "main.csv"; main.write_bytes(src)
    step("step1_0932_append_today_hold", main, hold_today, time(9, 32), "ACCEPT")
    step("step2_duplicate_today_replay", main, hold_today, time(9, 32), "REJECT")
    step("step3_backfill_gap_day_fill_code", main, fill_code, time(9, 32), "REJECT")
    step("step4_future_date_early_write", main, ["2026-12-18", "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", "future_test_on_copy_only"], time(9, 32), "REJECT")
    step("step5_backfill_past_date", main, ["2026-12-07", "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", "backfill_test_on_copy_only"], time(9, 32), "REJECT")
    final_rows = rows_of(main.read_bytes())
    print(f"MAIN_COPY final_data_rows={len(final_rows)} last_row_date={final_rows[-1]['日期']} last_row_status={final_rows[-1]['状态']} "
          f"last_row_code={'(blank)' if not final_rows[-1]['代码'] else final_rows[-1]['代码']} paper_count_row={final_rows[-1]['计入纸面计数']}")

print(f"SUMMARY steps={len(results)} passed={sum(results)}/{len(results)} accept=1 reject={len(results)-1} anomaly_kinds=4(before_0932,duplicate,backfill,future)")
sha_after = sha(ledger_path.read_bytes())
print(f"SOURCE_LEDGER_UNTOUCHED sha_before={sha_before} sha_after={sha_after} equal={sha_before == sha_after}")
assert sha_before == sha_after and all(results)
print("CHECKLIST_0932_LIVE 1核源账本sha与max_date<当日 2核时钟>=09:32(Asia/Shanghai) 3核isST/amount缺口状态(未核实则HOLD行代码/价留空) "
      "4只经daily_append()->append_with_guard()追加当日一行 5ACCEPT后核行数+1/旧字节前缀/新行日期状态计入计数 6REJECT不写不重试不回填并记录reason "
      "7核源账本sha变化仅因当日行且纸面计数仍0/30 8留output日志再推仓库(本项未推)")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_ledger_guard_integration_no_backtest")
print("formal_pass=0")
print("DONE 5633")
