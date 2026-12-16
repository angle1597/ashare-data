#!/usr/bin/env python3
"""5623 纸面账本逐日追加实证:按5611协议核对paper_ledger.csv的append-only/缺口HOLD不回填/当日行到期状态。
只读源账本(~/workspace/5611_task/paper_ledger.csv)与本地data-3y缺口文件;所有追加模拟只在临时副本上做,源账本哈希前后断言不变。
本轮时点固定为任务时点2026-12-17 05:47:14 Asia/Shanghai(可用--now覆盖);09:32前当日行应为未到期/待追加,不得提前写。
另实测5611键(日期,代码,状态)的回填漏洞,并给出日期级守卫的模拟验证。formal_pass=0,账本实证不报过线。"""
import argparse, csv, hashlib, io, pathlib, tempfile
from collections import Counter
from datetime import datetime, time

ap = argparse.ArgumentParser()
ap.add_argument("--now", default="2026-12-17 05:47:14", help="Asia/Shanghai local time, YYYY-MM-DD HH:MM:SS")
ap.add_argument("--ledger", default=str(pathlib.Path.home() / "workspace/5611_task/paper_ledger.csv"))
ap.add_argument("--data3y", default=str(pathlib.Path.home() / "workspace/data-3y"))
args = ap.parse_args()

now = datetime.strptime(args.now, "%Y-%m-%d %H:%M:%S")
today = now.date().isoformat()
due = time(9, 32)
ledger_path = pathlib.Path(args.ledger)
data3y = pathlib.Path(args.data3y)
HEADER = ["日期", "信号日", "代码", "名称", "入场价", "是否涨停买不进", "状态", "计入纸面计数", "备注"]
EXPECTED_GAP = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]
EXPECTED_SHA_5611 = "119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c"

def sha_bytes(b): return hashlib.sha256(b).hexdigest()

src_bytes = ledger_path.read_bytes()
src_sha_before = sha_bytes(src_bytes)
text = src_bytes.decode("utf-8")
lines = text.splitlines()
rows = list(csv.DictReader(io.StringIO(text)))
print(f"NOW {args.now} Asia/Shanghai weekday={now.strftime('%A')} due_time=09:32")
print(f"TODAY {today} today_due={now.time() >= due} today_row_status={'DUE' if now.time() >= due else 'NOT_DUE_PENDING_APPEND'}")
print(f"LEDGER path={ledger_path} bytes={len(src_bytes)} lines={len(lines)} data_rows={len(rows)}")
print(f"LEDGER sha256={src_sha_before}")
print(f"LEDGER sha_matches_5611_report={src_sha_before == EXPECTED_SHA_5611}")
assert lines[0].split(",") == HEADER, "header mismatch"
print(f"HEADER_OK {','.join(HEADER)}")

dates = [r["日期"] for r in rows]
keys = [(r["日期"], r["代码"], r["状态"]) for r in rows]
status_counts = Counter(r["状态"] for r in rows)
paper_sum = sum(int(r["计入纸面计数"]) for r in rows)
print(f"DATES {','.join(dates)}")
print(f"DATES sorted={dates == sorted(dates)} unique_dates={len(set(dates))} unique_keys={len(set(keys))} max_date={max(dates)}")
print(f"STATUS_COUNTS {dict(sorted(status_counts.items()))}")
iso_weeks = sorted({datetime.strptime(d, "%Y-%m-%d").date().isocalendar()[:2] for d in dates})
print(f"INDEPENDENT_ISO_WEEKS n={len(iso_weeks)} weeks={iso_weeks}")
print(f"PAPER_COUNT_SUM {paper_sum} paper=0/30 HOLD")
print(f"TODAY_ROW_PRESENT {today in dates} rows_after_2026-12-16={sum(d > '2026-12-16' for d in dates)}")
print(f"WEEKEND_2026-12-12_13_PRESENT {any(d in dates for d in ('2026-12-12', '2026-12-13'))}")

cand = [r for r in rows if r["代码"]]
for r in cand:
    print(f"CANDIDATE_ROW date={r['日期']} signal={r['信号日']} code={r['代码']} name={r['名称']} entry={r['入场价']} sealed={r['是否涨停买不进']} status={r['状态']} counted={r['计入纸面计数']}")
gap_rows = [r for r in rows if r["状态"] == "HOLD_isST_amount缺口"]
gap_dates = [r["日期"] for r in gap_rows]
gap_blank_ok = all(not r["信号日"] and not r["代码"] and not r["名称"] and not r["入场价"]
                   and r["是否涨停买不进"] == "未核实" and r["计入纸面计数"] == "0" for r in gap_rows)
print(f"GAP_ROWS n={len(gap_rows)} dates={','.join(gap_dates)} matches_expected={gap_dates == EXPECTED_GAP} blank_fields_ok={gap_blank_ok}")

# ---- data-3y 缺口证据:新浪段无 isST/amount 列 ----
def gap_file_stats(p):
    with open(p, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames or []
        cnt = Counter()
        for r in rd:
            cnt[r["date"]] += 1
    return cols, cnt

all_gap_dates = Counter()
for name in ["gap_sina.csv", "gap_20261214.csv", "gap_20261215.csv", "gap_20261216.csv"]:
    p = data3y / name
    if not p.exists():
        print(f"DATA3Y {name} MISSING")
        continue
    cols, cnt = gap_file_stats(p)
    all_gap_dates.update(cnt)
    print(f"DATA3Y {name} cols={','.join(cols)} has_isST={'isST' in cols} has_amount={'amount' in cols} "
          f"rows={sum(cnt.values())} by_date={dict(sorted(cnt.items()))}")
print(f"DATA3Y gap_dates={','.join(sorted(all_gap_dates))} latest={max(all_gap_dates) if all_gap_dates else 'n/a'} "
      f"today_rows={all_gap_dates.get(today, 0)}")
print("LEDGER_SCOPE 62_only 548_632=n/a_not_in_this_ledger")

# ---- append-only 模拟(只在临时副本) ----
def append_5611(buf: bytes, new_rows):
    """5611原逻辑:键(日期,代码,状态)已存在则跳过,否则追加。返回(new_buf, appended, skipped)。"""
    existing = list(csv.DictReader(io.StringIO(buf.decode("utf-8"))))
    ekeys = {(r["日期"], r["代码"], r["状态"]) for r in existing}
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    appended = skipped = 0
    for r in new_rows:
        if (r[0], r[2], r[6]) in ekeys:
            skipped += 1
        else:
            w.writerow(r); appended += 1
    return buf + out.getvalue().encode("utf-8"), appended, skipped

row_lists = [[r[c] for c in HEADER] for r in rows]
# A 重放全部已有行
buf_a, app_a, skip_a = append_5611(src_bytes, row_lists)
print(f"SIM_A_replay_existing appended={app_a} skipped={skip_a} sha_unchanged={sha_bytes(buf_a) == src_sha_before} prefix_ok={buf_a[:len(src_bytes)] == src_bytes}")
# B 模拟09:32后当日缺口HOLD行(缺口未解假设)追加到副本,再重放
today_hold = [today, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0",
              "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"]
buf_b, app_b, skip_b = append_5611(src_bytes, [today_hold])
buf_b2, app_b2, skip_b2 = append_5611(buf_b, [today_hold])
print(f"SIM_B_today_hold_on_copy appended={app_b} skipped={skip_b} old_bytes_exact_prefix={buf_b[:len(src_bytes)] == src_bytes} "
      f"new_data_rows={len(rows) + app_b} rerun_appended={app_b2} rerun_skipped={skip_b2} rerun_sha_stable={sha_bytes(buf_b2) == sha_bytes(buf_b)}")
# C 改价攻击:同键、入场价改99.99
reprice = list(row_lists[0]); reprice[4] = "99.99"
buf_c, app_c, skip_c = append_5611(src_bytes, [reprice])
price_after = list(csv.DictReader(io.StringIO(buf_c.decode("utf-8"))))[0]["入场价"]
print(f"SIM_C_reprice_same_key appended={app_c} skipped={skip_c} price_after={price_after} sha_unchanged={sha_bytes(buf_c) == src_sha_before}")
# D 回填攻击:缺口日2026-12-09填入候选代码(键随之不同)——测5611键是否拦得住
backfill = ["2026-12-09", "2026-12-08", "sz001234", "泰慕士", "19.96", "否",
            "HOLD_isST_amount缺口", "0", "backfill_test_on_copy_only"]
buf_d, app_d, skip_d = append_5611(src_bytes, [backfill])
print(f"SIM_D_backfill_gap_day_filled_code appended={app_d} skipped={skip_d} "
      f"key_guard_blocks={app_d == 0}  # 5611键含代码,填码即新键")

# ---- 日期级守卫(建议09:32追加实现采用):日期已存在一律拒;只许当日且已到09:32 ----
def guard(existing_dates, new_date, at_time):
    if new_date in existing_dates:
        return "REJECT_date_already_in_ledger"
    if new_date != today:
        return "REJECT_not_today_no_backfill_no_future"
    if at_time < due:
        return "REJECT_before_0932_not_due"
    return "ALLOW_append_today"

print(f"GUARD today_before_0932={guard(set(dates), today, now.time())}")
print(f"GUARD today_at_0932={guard(set(dates), today, time(9, 32))}")
print(f"GUARD backfill_2026-12-09={guard(set(dates), '2026-12-09', time(9, 32))}")
print(f"GUARD reprice_2026-12-08={guard(set(dates), '2026-12-08', time(9, 32))}")
print(f"GUARD future_2026-12-18={guard(set(dates), '2026-12-18', time(9, 32))}")

src_sha_after = sha_bytes(ledger_path.read_bytes())
print(f"SOURCE_LEDGER_UNTOUCHED sha_before={src_sha_before} sha_after={src_sha_after} equal={src_sha_before == src_sha_after}")
assert src_sha_before == src_sha_after
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_ledger_audit_no_backtest")
print("formal_pass=0")
print("DONE 5623")
