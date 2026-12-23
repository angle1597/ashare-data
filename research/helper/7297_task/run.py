#!/usr/bin/env python3
"""7297: 632今日窗口最终关闭核验(09:28-09:29上海EM新鲜拉取,preview.txt实跑)+门核验。
预览命令(只读不入账):
  .venv-realtime/bin/python funnel632_provisional.py --em-notice-date 2026-12-22
    --em-notice-date 2026-12-23 --confirm-date 2026-12-23
    --candidates-out candidates_preview.csv
本脚本复算账本/manifest/settle干跑并核对preview,不再拉EM(防限流)。"""
import csv, hashlib, json, subprocess, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).parent
LEDGER = "/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
MANIFEST = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0557-1223/7285_task/slot62_manifest.py"
SETTLE = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/settle_all_v4.py"
WRITER = "/home/hatch/workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
checks = []
def chk(name, ok, detail=""):
    checks.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
prev = (HERE / "preview.txt").read_text()
chk("EM行数12-22=913/12-23=831与09:19完全一致无新增无403/429",
    "2026-12-22 em rows 913" in prev and "2026-12-23 em rows 831" in prev
    and "403" not in prev and "429" not in prev)
chk("pending触发仍2只均drop_sequence",
    prev.count("PROV632 drop_sequence") == 2 and "000404" in prev and "600530" in prev
    and "pending_triggers=2" in prev)
chk("632今日候选0(09:25入账窗已过,今日窗口关闭不丢腿)", "PROV632 candidates=0 []" in prev)
chk("日线maxdate=2026-12-22", "daily_maxdate=2026-12-22" in prev)
cand_path = HERE / "candidates_preview.csv"
cand = list(csv.reader(open(cand_path))) if cand_path.exists() else []
chk("候选CSV零行(零候选时漏斗不写文件,runner截断兜底见7273)",
    len(cand) <= 1, f"exists={cand_path.exists()} rows={len(cand)}")
sha_before = hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()
rows = list(csv.DictReader(open(LEDGER)))
chk("账本33行全62全pending_entry入场价0",
    len(rows) == 33 and Counter(r["line"] for r in rows) == {"62": 33}
    and Counter(r["status"] for r in rows) == {"pending_entry": 33}
    and sum(1 for r in rows if r["entry_price"]) == 0)
r = subprocess.run([sys.executable, MANIFEST, "--ledger", LEDGER], capture_output=True, text=True)
summary = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
chk("manifest候选33入选16distinct13闭合0",
    r.returncode == 0 and summary.get("candidates") == 33 and summary.get("slots") == 16
    and summary.get("distinct_slot_codes") == 13 and summary.get("closed_slots") == 0,
    json.dumps(summary, ensure_ascii=False))
r = subprocess.run([sys.executable, SETTLE], capture_output=True, text=True)
chk("settle干跑changed_rows=18(entry_filled18/waiting15/hold0)",
    r.returncode == 0 and "changed_rows=18" in r.stdout
    and "'entry_filled_now': 18" in r.stdout and "'hold': 0" in r.stdout,
    r.stdout.strip().splitlines()[-1][:160] if r.stdout.strip() else r.stderr[:160])
writer = Path(WRITER).read_text()
chk("17:40写者正文仍旧版无settle/--apply/slot62(V7未粘)",
    "settle" not in writer and "--apply" not in writer and "slot62" not in writer)
sha_after = hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()
chk("真实账sha未变", sha_before == sha_after, sha_before[:16])
print(f"TOTAL {sum(checks)}/{len(checks)}")
print("formal_pass=0")
sys.exit(0 if all(checks) else 1)
