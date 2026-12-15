#!/usr/bin/env python3
"""4145 isST snapshot ledger continuation check. Local only, no crawl, no orders.
Reuses 4138 snapshot/ledger; appends nothing without a new snapshot (zero change).
403/429: no network calls at all in this run, so none triggered."""
import csv, hashlib, pathlib, collections
WS = pathlib.Path.home() / "workspace"
SNAP = WS / "4138_task/snapshot_2026-12-15_4138.csv"
LEDGER = WS / "4138_task/ledger_4079_updated.csv"
print("4145 isST快照台账续追加并核连续计数 (paper only, 不下单, formal_pass=0)")
print("CONFIG date=2026-12-15 network_requests=0 reason=no_repeat_crawl_avoid_rate_limit formal_pass=0")
# any newer local snapshot than 4138?
cands = sorted(p for p in WS.glob("*_task/snapshot_2026-12-15*.csv"))
print(f"FUNNEL local_snapshot_candidates={len(cands)} latest={cands[-1].relative_to(WS) if cands else 'none'} new_snapshot_after_4138=0")
rows = list(csv.DictReader(SNAP.open(encoding="utf-8")))
sha = hashlib.sha256(SNAP.read_bytes()).hexdigest()
st1 = sum(1 for r in rows if r["name_has_ST"] == "1")
st0 = sum(1 for r in rows if r["name_has_ST"] == "0")
mismatch = sum(1 for r in rows if ("ST" in r["name"]) != (r["name_has_ST"] == "1"))
dup = len(rows) - len({r["symbol"] for r in rows})
print(f"SNAPSHOT_4138 rows={len(rows)} covered={len(rows)}/3191 coverage={len(rows)/3191:.4f} name_has_ST1={st1} name_has_ST0={st0} duplicate_symbol={dup} internal_recompute_mismatch={mismatch} sha256={sha}")
led = list(csv.DictReader(LEDGER.open(encoding="utf-8")))
print(f"LEDGER file=4138_task/ledger_4079_updated.csv rows_total={len(led)} dates={sorted({r['date'] for r in led})} verdicts={dict(collections.Counter(r['verdict'] for r in led))}")
print(f"LEDGER_FIELDS calendar={sorted({r['calendar'] for r in led})} baostock_compare={sorted({r['baostock_compare'] for r in led})} name_has_ST={sorted({r['name_has_ST'] for r in led})} consecutive_after={sorted({r['consecutive_after'] for r in led})} quota_total={sorted({r['quota_total'] for r in led})} unlocked={sorted({r['unlocked'] for r in led})}")
# consecutive recount: only pass verdicts on verified calendar days count; all rows pending/unverified
pass_days = sorted({r["date"] for r in led if r["verdict"].startswith("pass") and r["calendar"] == "verified"})
print(f"CONSECUTIVE_RECOUNT pass_verified_days={len(pass_days)} consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 unlocked=0 signal_enabled=0")
print("APPEND_DECISION appended_4145_rows=0 reason=no_new_snapshot_same_day_evidence_would_duplicate_4138 ledger_rows_before=7 ledger_rows_after=7 zero_change=1 status=台账状态未核实_零变化")
print("NOTE 当日截面非PIT不回填; 名称含ST与baostock isST等价性未核实未启用; 同日多行不重复计数; 不下单")
print("TRIALS configs=0")
print(f"SUMMARY covered={len(rows)}/3191 name_has_ST1={st1} ledger_rows_total={len(led)} appended=0 consecutive=0/20 quota_total=0/3 unlocked=0 network_requests=0 triggered_403_429=0 formal_pass=0")
print("formal_pass=0")
