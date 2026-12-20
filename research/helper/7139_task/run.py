#!/usr/bin/env python3
"""7139: Step2 amount腾讯拉取15:58三连超时停机入账(只读,不续拉不回填)。
核:TODO未勾/尾部门、拉取日志STOP与进度、已拉csv覆盖、done清单、主文件amount缺失复算、执行报告状态、拉取进程。
"""
import collections, csv, gzip, hashlib, pathlib, re, subprocess
HOME = pathlib.Path.home()
todo = HOME / "workspace/goals/goal-4/hidden_files/helper-1607-1220/HELPER_TODO.md"
lines = todo.read_text().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked={unchecked}")
print("todo_tail_gate_wait_step2=", any("待Step2完成报告" in l for l in lines[-5:]))

base = HOME / "workspace/proactivity/hidden_files/data-unblock-20261220"
log = (base / "gap_tencent_pull.log").read_text()
print("pull_log_tail=" + " | ".join(log.strip().splitlines()[-4:]))
print(f"pull_stop_3consec={'STOP: 3 consecutive failures' in log} fails={log.count('FAIL ')}")

done = [l.strip() for l in (base / "gap_tencent_done.txt").read_text().splitlines() if l.strip()]
rows = list(csv.DictReader(open(base / "gap_tencent_20261209_18.csv")))
syms = {r["symbol"] for r in rows}
gap = [r for r in rows if r["date"] >= "2026-12-09"]
print(f"pulled_csv: rows={len(rows)} symbols={len(syms)} dates={min(r['date'] for r in rows)}..{max(r['date'] for r in rows)} "
      f"gap_rows={len(gap)} gap_amount_nonempty={sum(1 for r in gap if r['amount_wan'] not in ('','nan'))} done_list={len(done)}")

rep = HOME / "workspace/proactivity/data-unblock-execution-2026-12-20.md"
txt = rep.read_text()
print(f"exec_report: bytes={rep.stat().st_size} sha256={hashlib.sha256(txt.encode()).hexdigest()[:16]} step2_pending={'Step2 amount（腾讯 newfqkline）：（待补）' in txt}")

p = HOME / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
miss, total, recent = collections.Counter(), 0, 0
with gzip.open(p, "rt") as f:
    for row in csv.DictReader(f):
        total += 1
        if row["date"] >= "2026-12-09":
            recent += 1
            for k in ("isST", "amount", "turnover"):
                if row[k] == "":
                    miss[k] += 1
print(f"main_daily: total={total} gap_window_rows={recent} miss_isST={miss['isST']} miss_amount={miss['amount']} miss_turnover={miss['turnover']}")
ps = subprocess.run(["bash","-c","ps aux | grep -E 'tencent_amount_pull|backfill_step2' | grep -v grep | wc -l"], capture_output=True, text=True)
print(f"pull_process_count={ps.stdout.strip()}")
print("formal_pass=0 step2_pull=STOP_1696of3192 amount_main_still_missing=25526 HOLD不解除")
