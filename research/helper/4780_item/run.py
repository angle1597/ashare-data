#!/usr/bin/env python3
"""4780 preregistration: union-calendar signal_date recompute checklist.
Numbers are frozen inputs from 4775 output; no file modified, no returns."""
frozen=dict(calA=1500,calB=729,overlap=724,union=1505,ext_days=5,
 classified=45598,buyback_increase=9050,union_bucket_changed=0,union_signal_changed=0,
 pureB_bucket_changed=649,pureB_signal_changed=24127,
 seg_overlap_n=21451,seg_overlap_changed=0)
for k,v in frozen.items(): print(f"[frozen_4775] {k}={v}")
checks=[
 ("recompute_scope","only rows disclose_date>2026-12-08 (extension) + new rows after freeze; historical 45598 rows read-only compare"),
 ("zero_rewrite_gate","union vs calA bucket_changed=0 and signal_changed=0 on all 45598; any >0 aborts, no partial write"),
 ("pureB_forbidden","pure data-3y calendar forbidden: would change signal on 24127 rows (pre-2023-12-12 disclosures)"),
 ("extension_entry","post-market disclose on ext day -> next union trading day signal; pre-market -> same day; last union day post -> signal None HOLD"),
 ("new_row_rule","new classified rows appended only with disclose_ts,bucket,signal_date recomputed under union; duplicates by art_code rejected"),
 ("rollback","write to new versioned file, sha256 manifest, old file untouched; mismatch restores old pointer"),
]
for i,(k,v) in enumerate(checks,1): print(f"[rule{i}] {k}: {v}")
print("[gate] recompute_allowed_only_if=zero_rewrite_gate_pass AND extension_rows_present; currently extension classified rows=0 (4775) => HOLD no recompute")
print("[verdict] preregistration only, files_modified=0 returns_tested=0 formal_pass=0 trial=0")
