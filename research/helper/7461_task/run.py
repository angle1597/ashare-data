#!/usr/bin/env python3
"""7461 门核验:核 HELPER_TODO 未勾项与 62 正式账本状态,不改账不入账。"""
import csv, hashlib, pathlib, re, collections, os, time

base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
todo = (base / "helper-20261224-1717/HELPER_TODO.md").read_text(errors="ignore").splitlines()
unchecked = [l for l in todo if re.match(r"^\d+\.\s", l) and "✅" not in l]
print(f"unchecked={len(unchecked)} ids={[re.match(r'^(\d+)',l).group(1) for l in unchecked]}")
numbered = [l for l in todo if re.match(r"^\d+\.\s", l)]
print("last_numbered=" + numbered[-1][:20])

p = base / "paper-formal/formal_ledger.csv"
b = p.read_bytes()
rows = list(csv.DictReader(b.decode("utf-8-sig").splitlines()))
print(f"ledger_rows={len(rows)} sha256={hashlib.sha256(b).hexdigest()[:8]}")
print("status", dict(collections.Counter(r["status"] for r in rows)))
print("signal_dates", sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("closed", sum(1 for r in rows if r["net_ret"]))

cutoff = time.mktime(time.strptime("2026-12-24 16:57:00", "%Y-%m-%d %H:%M:%S"))  # 本机 UTC,仅相对比较目录 mtime 亦为 UTC 存储
# 目录文件 mtime 与 cutoff 同为 epoch;16:57 CST = 08:57 UTC,故用 UTC 基准
cutoff_utc = cutoff - 8 * 3600
new = []
for d in ("paper-formal", "disclosure-wiring"):
    for f in (base / d).rglob("*"):
        if f.is_file() and f.stat().st_mtime > cutoff_utc:
            new.append(str(f))
print(f"new_files_since_1657_CST={new}")
print("formal_pass=0 next_gate=2026-12-24 17:40 CST 结算首跑验收")
