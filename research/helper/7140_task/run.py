#!/usr/bin/env python3
"""7140: Step2 amount腾讯拉取断点续跑入账(只读,不续拉不回填)。
核:TODO未勾/尾部门、续跑日志、已拉csv覆盖、done清单、主文件amount缺失、执行报告、进程。
"""
import collections, csv, gzip, hashlib, pathlib, re, subprocess
HOME = pathlib.Path.home()
todo = HOME / "workspace/goals/goal-4/hidden_files/helper-20261220-1617/HELPER_TODO.md"
lines = todo.read_text().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked={unchecked}")
print("todo_tail_gate_wait_resume=", any("待Step2续跑/完成报告" in l for l in lines[-5:]))
base = HOME / "workspace/proactivity/hidden_files/data-unblock-20261220"
log = (base / "gap_tencent_pull.log").read_text()
print("pull_log_tail=" + " | ".join(log.strip().splitlines()[-5:]))
print(f"resume_line={'done 1696 todo 1496' in log} fails_total={log.count('FAIL ')}")
done = [l.strip() for l in (base / "gap_tencent_done.txt").read_text().splitlines() if l.strip()]
rows = list(csv.DictReader(open(base / "gap_tencent_20261209_18.csv")))
syms = {r["symbol"] for r in rows}
gap = [r for r in rows if r["date"] >= "2026-12-09"]
print(f"pulled_csv: rows={len(rows)} symbols={len(syms)} dates={min(r['date'] for r in rows)}..{max(r['date'] for r in rows)} "
      f"gap_rows={len(gap)} gap_amount_nonempty={sum(1 for r in gap if r['amount_wan'] not in ('','nan'))} done_list={len(done)} done_unique={len(set(done))}")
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
ps = subprocess.run(["bash","-c","ps aux | grep -E 'tencent_amount_pull|backfill_step2' | grep -v grep"], capture_output=True, text=True)
print(f"pull_process_lines={len([l for l in ps.stdout.splitlines() if l.strip()])}")
for l in ps.stdout.splitlines(): print("proc:", l[:160])
print("formal_pass=0 step2_pull=RESUMED HOLD不解除")
