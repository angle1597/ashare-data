#!/usr/bin/env python3
"""4203 premLT20 panel incremental-appender SPEC (design only, preregistered).

4198 located all 12 panel writers: full rebuild/align/copy only, grid
pinned at 2026-12-08, no incremental appender. This run re-measures the
4198 inventory read-only (12 panels / writers / inputs) and prints the
frozen appender specification constants. It writes NO panel, fetches
nothing, fabricates nothing, tests no returns. formal_pass=0.
"""
import csv
import gzip
from datetime import date
from pathlib import Path

import numpy as np

W = Path.home() / "workspace"
PANELS = ["cache_full5.npz", "cache_full5_9y.npz", "cache_full5_stfiltered.npz",
          "cache_full5_v2.npz", "bs_aligned.npz", "bs_aligned_9y.npz",
          "bs_aligned_stfiltered.npz", "bs_aligned_v2.npz", "top30_panel.npz",
          "turn_aligned.npz", "turn_aligned_stfiltered.npz", "turn_aligned_v2.npz"]
WRITERS = ["18w-work/03_align_bs.py", "18w-work/10_build_panel.py",
           "18w-work/27_c3_filters.py", "18w-work/27_rebuild_universe.py",
           "18w-work/28a_rebuild.py", "18w-work/29_ten_year.py",
           "ashare-data/research/scripts/build5.py"]
INPUTS = ["18w-work/data/daily_bs.parquet", "18w-work/data/meta.csv",
          "ashare-data/research/data/cache_full5.npz.part00",
          "ashare-data/research/data/cache_full5.npz.part04",
          "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
          "data-3y/gap_20261214.csv",
          "goals/goal/hidden_files/daily_increment_20261214.py"]


def meta(p):
    return (f"exists={p.exists()} bytes={p.stat().st_size if p.exists() else -1} "
            f"mtime={date.fromtimestamp(p.stat().st_mtime).isoformat() if p.exists() else 'NA'}")


def main():
    print("4203 premLT20 panel-appender SPEC as_of=2026-12-15 formal_pass=0 "
          "mode=spec_only_read_only_no_panel_write_no_network_no_returns")

    # 1) 12-panel inventory re-measured (4198 list, fields for alignment spec)
    maxes = {}
    for name in PANELS:
        p = next((q for q in (W / "18w-work/data" / name, W / "18w-work" / name)
                  if q.exists()), None)
        if p is None:
            print(f"PANEL file={name} exists=False")
            continue
        d = np.load(p, allow_pickle=True)
        days = [str(x)[:10] for x in d["days"]]
        maxes[name] = days[-1]
        fields = ",".join(f"{k}:{d[k].shape[0]}x{d[k].shape[1] if d[k].ndim > 1 else 1}"
                          f"/{d[k].dtype}" for k in d.files if k not in ("days", "syms"))
        print(f"PANEL file={name} {meta(p)} T={len(days)} N={len(d['syms'])} "
              f"range={days[0]}..{days[-1]} fields={fields}")
    print(f"FUNNEL panels_total={len(PANELS)} panels_found={len(maxes)} "
          f"max_day_all={sorted(set(maxes.values()))}")

    # 2) writer conclusion re-measured: exist? any append-new-day logic?
    n_appender = 0
    for rel in WRITERS:
        p = W / rel
        t = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        toks = {k: t.count(k) for k in ("vstack", "append_day", "new_day")}
        n_appender += int(any(toks.values()))
        print(f"WRITER file={rel} exists={p.exists()} append_tokens={toks} "
              f"concatenate={t.count('concatenate')}")
    print(f"FUNNEL writers_checked={len(WRITERS)} incremental_appenders={n_appender} "
          f"conclusion_4198=full_rebuild_or_align_or_copy_grid_pinned_2026-12-08")

    # 3) appender candidate inputs: existence/mtime + headers (field coverage)
    for rel in INPUTS:
        print(f"INPUT file={rel} {meta(W / rel)}")
    with gzip.open(W / INPUTS[4], "rt", encoding="utf-8") as f:
        daily_hdr = next(csv.reader(f))
    gap_hdr = open(W / INPUTS[5], encoding="utf-8").readline().strip().split(",")
    meta_hdr = open(W / INPUTS[1], encoding="utf-8").readline().strip().split(",")
    print(f"HEADER daily_csv_gz={daily_hdr}")
    print(f"HEADER gap_csv={gap_hdr}")
    print(f"HEADER meta_csv={meta_hdr}")
    k5 = [str(p.relative_to(W)) for p in W.rglob("k5") if p.is_dir()
          and "venv" not in str(p)]
    print(f"INPUT k5_json_dirs_local={k5}")
    gap_missing = [c for c in ("amount", "isST", "turnover") if c not in gap_hdr]
    print(f"FUNNEL gap_missing_fields={gap_missing} "
          f"daily_has_amount_isST_turnover_cols="
          f"{all(c in daily_hdr for c in ('amount', 'isST', 'turnover'))} "
          f"(new-day values in daily=unverified_per_4193_left_blank)")

    # 4) frozen spec constants (design decision, not measurement)
    print("SPEC scope=append_new_trading_days_only_to_11_grid_panels "
          "top30_panel=derived_rebuild_only_not_appended")
    print("SPEC idempotent_key=(panel,days_max,target_day) rerun_noop_if_day_present "
          "missing_day=abort_no_forward_fill_gap_in_grid")
    print("SPEC write=backup_sha256_then_tmp_savez_then_os_replace_atomic "
          "old_segment_hash_must_be_unchanged")
    print("SPEC reconcile=R1_T_plus_k_R2_days_strictly_increasing_no_dup "
          "R3_syms_identical_R4_old_block_bitwise_equal_R5_new_row_valid_close_band "
          "R6_sample_vs_daily_csv_R7_isST_amt_turn_coverage_reported_not_faked")
    print("SPEC rollback=any_R_fail_restore_backup_delete_tmp_HOLD_stays")
    print("VERDICT spec_frozen=True appender_built=False panel_written=False "
          "hold_release=only_after_real_append_passes_R1_R7_and_4193_C1_C4")
    checks = {"panels_12_found": len(maxes) == 12,
              "max_day_all_2026_12_08": set(maxes.values()) == {"2026-12-08"},
              "no_incremental_appender": n_appender == 0,
              "gap_lacks_amount_isST_turnover": gap_missing == ["amount", "isST", "turnover"]}
    print(f"CHECKS {checks} all_pass={all(checks.values())}")


if __name__ == "__main__":
    main()
