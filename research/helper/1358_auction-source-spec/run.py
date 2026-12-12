#!/usr/bin/env python3
"""1358 auction source/executor spec validation. No network (Sunday, no auction).
Validates spec-field coverage + local-source evidence strings + recorder columns."""
import csv, hashlib, pathlib
BASE = pathlib.Path(__file__).resolve().parent
H = BASE.parent
WS = pathlib.Path.home() / "workspace"

SPEC = {
 # source chain (local existing first)
 "primary_source": "sina_hq_batch",          # https://hq.sinajs.cn/list=<20 codes,comma> 1 request
 "primary_url_template": "https://hq.sinajs.cn/list={codes_csv}",
 "primary_headers": {"Referer": "https://finance.sina.com.cn"},
 "primary_fields": {"name": 0, "open": 1, "prev_close": 2, "current": 3,
                    "volume_raw": 8, "date": 30, "time": 31},  # idx1/8 not in local parser: unverified
 "fallback_source": "tencent_qt_batch",      # https://qt.gtimg.cn/q=<codes> 1 request, current price only
 "fallback_fields": {"name": 1, "current": 3, "prev_close": 4, "datetime": 30},
 "excluded_primary": "akshare_push2",        # rate-limited 2026-12-11 (realtime_local_test.py), not for 09:25
 "audit_source_postclose": "sina_getKLineData_scale240",  # daily open audit only, never retroactive entry
 # timing (Asia/Shanghai, 2026-12-14)
 "prep_at": "09:20:00", "first_fetch_at": "09:25:10",
 "retry_at": ["09:25:40", "09:26:10"], "max_attempts_primary": 3,
 "min_interval_s": 10, "judge_deadline": "09:29:30", "hard_stop": "09:30:00",
 "stale_check": "row date==2026-12-14 and time>=09:25:00 else stale_retry_or_missing",
 "cross_check": "abs(open-current)<=0.005 pre-09:30 expected; mismatch -> record both, judge on open, flag notes",
 # failure handling
 "on_403_429_primary": "stop_primary_no_retry_record_then_one_fallback_attempt",
 "on_403_429_fallback": "stop_all_record_missing",
 "on_timeout_or_empty": "retry_within_cap_then_fallback_once_then_missing",
 "no_bypass": True, "no_proxy_rotation": True, "batch_single_request": True,
 # missing registration
 "missing_reject_reason": "no_open_price",
 "missing_data_status": "missing_auction",
 "partial_missing": "judge_present_only_missing_not_out_of_band",
 "all_missing_daily": "w4_band_events_today=blank(not 0)+notes=auction_missing_all",
 "late_fetch_after_0930": "audit_only_no_entry_judgement_no_backfill",
 "source_snapshot_fmt": "{source}_20261214_auction_{HHMM}",   # 1353 fmt
 "record_fields": ["auction_time", "auction_price", "auction_volume", "open_ratio",
                   "pass_open_band", "reject_reason", "selected", "source",
                   "fetched_at", "data_status", "notes"],
 # executor placeholder (parent must fill before 09:20 on 2026-12-14)
 "executor": "UNASSIGNED_PARENT_TO_FILL",
 "executor_backup": "UNASSIGNED_PARENT_TO_FILL",
 "executor_fill_deadline": "2026-12-14 09:20 Asia/Shanghai",
 "suggested_trigger": "one_off_0924_prep (existing 09:32 daily pick is too late for auction)",
 "rng_seed": 0,  # frozen in 1353
}
REQUIRED = ["primary_source","fallback_source","first_fetch_at","retry_at","max_attempts_primary",
 "judge_deadline","on_403_429_primary","on_403_429_fallback","missing_reject_reason",
 "missing_data_status","partial_missing","all_missing_daily","late_fetch_after_0930",
 "source_snapshot_fmt","record_fields","executor","executor_backup","executor_fill_deadline"]

checks = []
def ck(name, ok, detail=""):
    checks.append(ok); print(f"CHECK1358 {name}={'PASS' if ok else 'FAIL'} {detail}")

for k in REQUIRED:
    ck(f"spec_field_{k}", k in SPEC and SPEC[k] not in (None, "", []), str(SPEC.get(k))[:90])
ck("retry_cap_le3", SPEC["max_attempts_primary"] <= 3 and len(SPEC["retry_at"]) == SPEC["max_attempts_primary"]-1)
ck("deadline_before_0930", SPEC["judge_deadline"] < SPEC["hard_stop"] <= "09:30:00")
ck("403_stop_no_retry_primary", "stop_primary_no_retry" in SPEC["on_403_429_primary"])
ck("executor_is_placeholder_not_fabricated", SPEC["executor"].startswith("UNASSIGNED"))
ck("rng_seed_frozen_1353", SPEC["rng_seed"] == 0)

# local evidence (string presence in existing files, no network)
brief = (WS/"ashare-data/research/all/brief.py").read_text(errors="ignore")
ck("evidence_brief_sina_batch", "hq.sinajs.cn/list=" in brief and 'f[2]' in brief and 'f[3]' in brief and 'f[30]' in brief)
ck("evidence_brief_tencent_fallback", "qt.gtimg.cn/q=" in brief)
ck("evidence_brief_open_idx1_absent_unverified", "f[1]" not in brief.split("def tencent")[0],
   "sina open idx1 not parsed locally -> must cross-check live, unverified")
rt = (WS/"ashare-data/research/crawl_draft/realtime_local_test.py").read_text(errors="ignore")
ck("evidence_push2_ratelimited_1211", "Push2RateLimitError" in rt and "hq.sinajs.cn" in rt)
col = (WS/"data-3y/collect_3y.py").read_text(errors="ignore")
ck("evidence_collect3y_403_stop", "status_code in (403, 429)" in col and "getKLineData" in col)

# recorder template: 20 candidates, required record fields present, bands recompute
tpl = H/"1356_w4-auction-recorder-dryrun/recorder_template.csv"
rows = list(csv.DictReader(open(tpl)))
ck("recorder_rows20", len(rows) == 20, f"rows={len(rows)} codes={[r['code'] for r in rows]}")
cols = list(rows[0].keys())
missing_cols = [f for f in SPEC["record_fields"] if f not in cols]
ck("recorder_cols_cover_record_fields", not missing_cols, f"cols={len(cols)} missing={missing_cols}")
bad = [r["code"] for r in rows
       if abs(float(r["band_low_price"]) - round(float(r["prev_close"])*0.960, 4)) > 0.001
       or abs(float(r["band_high_price"]) - round(float(r["prev_close"])*0.970, 4)) > 0.001]
ck("band_recompute_0960_0970", not bad, f"bad={bad}")
ck("recorder_auction_blank_prefetch",
   all(not r["auction_price"] and not r["fetched_at"] for r in rows), "20/20 blank as expected pre-12-14")
print(f"INPUT1358 recorder_template sha256={hashlib.sha256(tpl.read_bytes()).hexdigest()}")
print(f"SUMMARY1358 checks={sum(checks)}/{len(checks)} PASS candidates=20 primary=sina_hq_batch(1req) "
      f"fallback=tencent_qt_batch(1req) attempts<={SPEC['max_attempts_primary']} deadline={SPEC['judge_deadline']} "
      f"executor={SPEC['executor']} trials=0 paper_only no_network no_repo_push TODO_untouched")
print("DONE1358" if all(checks) else "FAIL1358")
