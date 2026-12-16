#!/usr/bin/env python3
"""5628 账本日期级守卫落地实证:把5623 guard()写成可复跑追加脚本,副本干跑五情形,源账本不动。
5623结论:5611键(日期,代码,状态)拦不住缺口日填码回填(副本appended=1),须日期级守卫。
守卫规则(5623):日期已在账本一律拒;非当日(过去回填/未来提前写)拒;当日但未到09:32拒;当日且>=09:32才许追加。
五情形(每情形从源账本字节新建临时副本,绝不动源账本):
 1 正常追加当日行(模拟时钟2026-12-17 09:32,HOLD行) 期望ACCEPT
 2 回填过去日(2026-12-07,不在账本的过去日) 期望REJECT
 3 重复日期(2026-12-16原HOLD行重放) 期望REJECT
 4 改历史行填码(2026-12-09缺口日填sz001234,5623漏洞) 期望REJECT
 5 提前写未来日(2026-12-18) 期望REJECT
每情形核:ACCEPT则副本行数7->8且旧字节为精确前缀;REJECT则副本sha与源一致、行数不变。
源账本sha干跑前后断言不变。formal_pass=0,账本实证不报过线。"""
import argparse, csv, hashlib, io, pathlib, tempfile
from datetime import datetime, time

ap = argparse.ArgumentParser()
ap.add_argument("--now", default="2026-12-17 05:57:14", help="Asia/Shanghai local time, YYYY-MM-DD HH:MM:SS")
ap.add_argument("--ledger", default=str(pathlib.Path.home() / "workspace/5611_task/paper_ledger.csv"))
args = ap.parse_args()

now = datetime.strptime(args.now, "%Y-%m-%d %H:%M:%S")
today = now.date().isoformat()
due = time(9, 32)
ledger_path = pathlib.Path(args.ledger)
HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
EXPECTED_SHA_5611 = "119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c"

def sha_bytes(b): return hashlib.sha256(b).hexdigest()

src_bytes = ledger_path.read_bytes()
src_sha_before = sha_bytes(src_bytes)
rows = list(csv.DictReader(io.StringIO(src_bytes.decode("utf-8"))))
dates = [r["日期"] for r in rows]
print(f"NOW {args.now} Asia/Shanghai weekday={now.strftime('%A')} due_time=09:32 today={today} today_due={now.time() >= due}")
print(f"SOURCE_LEDGER path={ledger_path} bytes={len(src_bytes)} data_rows={len(rows)}")
print(f"SOURCE_LEDGER sha256_before={src_sha_before} sha_matches_5611_report={src_sha_before == EXPECTED_SHA_5611}")
print(f"SOURCE_DATES {','.join(dates)} max_date={max(dates)}")
assert src_bytes.decode("utf-8").splitlines()[0].split(",") == HEADER

# ---- 日期级守卫(5623 guard()落地):只判日期与时点,不看代码/状态,填码改状态也绕不过 ----
def guard(existing_dates, new_date, at_time, today=today):
    """返回(ACCEPT/REJECT, 原因)。existing_dates为账本已有日期集合。"""
    if new_date in existing_dates:
        return "REJECT", "date_already_in_ledger_no_backfill_no_rewrite"
    if new_date < today:
        return "REJECT", "past_date_backfill_forbidden"
    if new_date > today:
        return "REJECT", "future_date_early_write_forbidden"
    if at_time < due:
        return "REJECT", "today_before_0932_not_due"
    return "ACCEPT", "append_today_at_or_after_0932"

def append_with_guard(copy_path, new_row, at_time):
    """对副本文件执行守卫追加:ACCEPT才真追加一行,REJECT不写一字节。返回(判定,原因)。"""
    buf = copy_path.read_bytes()
    existing = list(csv.DictReader(io.StringIO(buf.decode("utf-8"))))
    verdict, reason = guard({r["日期"] for r in existing}, new_row[0], at_time)
    if verdict == "ACCEPT":
        out = io.StringIO()
        csv.writer(out, lineterminator="\n").writerow(new_row)
        with open(copy_path, "ab") as f:
            f.write(out.getvalue().encode("utf-8"))
    return verdict, reason

HOLD_REMARK = "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"
CASES = [
    ("case1_normal_append_today", [today, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", HOLD_REMARK], time(9, 32), "ACCEPT"),
    ("case2_backfill_past_date", ["2026-12-07", "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", "backfill_test_on_copy_only"], time(9, 32), "REJECT"),
    ("case3_duplicate_date", ["2026-12-16", "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", HOLD_REMARK], time(9, 32), "REJECT"),
    ("case4_fill_code_history_row", ["2026-12-09", "2026-12-08", "sz001234", "泰慕士", "19.96", "否", "HOLD_isST_amount缺口", "0", "fill_code_test_on_copy_only"], time(9, 32), "REJECT"),
    ("case5_future_date_early", ["2026-12-18", "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", "future_test_on_copy_only"], time(9, 32), "REJECT"),
]

results = []
with tempfile.TemporaryDirectory() as td:
    for name, new_row, at_time, expected in CASES:
        copy_path = pathlib.Path(td) / f"{name}.csv"
        copy_path.write_bytes(src_bytes)  # 每情形全新副本
        verdict, reason = append_with_guard(copy_path, new_row, at_time)
        copy_bytes = copy_path.read_bytes()
        copy_rows = list(csv.DictReader(io.StringIO(copy_bytes.decode("utf-8"))))
        prefix_ok = copy_bytes[:len(src_bytes)] == src_bytes
        unchanged = sha_bytes(copy_bytes) == src_sha_before
        ok = (verdict == expected
              and (len(copy_rows) == len(rows) + 1 and prefix_ok and not unchanged if verdict == "ACCEPT"
                   else len(copy_rows) == len(rows) and unchanged))
        results.append(ok)
        print(f"CASE {name} new_date={new_row[0]} code={new_row[2] or '(blank)'} sim_time={at_time.strftime('%H:%M')} "
              f"verdict={verdict} expected={expected} reason={reason} "
              f"copy_data_rows={len(rows)}->{len(copy_rows)} prefix_ok={prefix_ok} copy_sha_unchanged={unchanged} case_ok={ok}")

print(f"SUMMARY cases={len(CASES)} passed={sum(results)}/{len(CASES)} accept={sum(1 for c in CASES if c[3]=='ACCEPT')} reject={sum(1 for c in CASES if c[3]=='REJECT')}")
src_sha_after = sha_bytes(ledger_path.read_bytes())
print(f"SOURCE_LEDGER_UNTOUCHED sha_before={src_sha_before} sha_after={src_sha_after} equal={src_sha_before == src_sha_after}")
assert src_sha_before == src_sha_after
assert all(results), "五情形判定与期望不符"
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_ledger_guard_audit_no_backtest")
print("formal_pass=0")
print("DONE 5628")
