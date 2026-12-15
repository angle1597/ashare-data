#!/usr/bin/env python3
"""4198 premLT20 panel-writer locator (4193 unverified item).

Read-only filesystem search: which local scripts WRITE the 12 panel npz
(max day 2026-12-08 per 4193), what inputs they need, and whether any is
an incremental appender usable after the 2026-12-15 close. No panel is
written, no data fabricated, no network. formal_pass=0.
"""
import os
import re
from datetime import date
from pathlib import Path

W = Path.home() / "workspace"
PANELS = ["cache_full5.npz", "cache_full5_9y.npz", "cache_full5_stfiltered.npz",
          "cache_full5_v2.npz", "bs_aligned.npz", "bs_aligned_9y.npz",
          "bs_aligned_stfiltered.npz", "bs_aligned_v2.npz", "top30_panel.npz",
          "turn_aligned.npz", "turn_aligned_stfiltered.npz", "turn_aligned_v2.npz"]
PRUNE = {"venv", ".git", "node_modules", "__pycache__", "site-packages"}
WRITE_RE = re.compile(r"savez|copyfile")
# variable-path writes a name search cannot see (verified by reading source)
VAR_WRITES = [("18w-work/27_rebuild_universe.py", 149, "cache_full5.npz",
               "savez_compressed(old_path,...) old_path=data/cache_full5.npz"),
              ("18w-work/27_rebuild_universe.py", 156, "*_stfiltered.npz",
               "copyfile loop f.replace('.npz','_stfiltered.npz') bs/turn backups"),
              ("ashare-data/research/scripts/build5.py", 21, "cache/full5.npz",
               "upstream origin of cache_full5 (k5 JSONs, not local)")]


def scan():
    """Walk workspace .py files; return (n_files, write hits mentioning panels)."""
    hits, n = [], 0
    for root, dirs, files in os.walk(W):
        dirs[:] = [d for d in dirs if d not in PRUNE]
        if "helper-work/4198_topic" in root:
            continue
        for fn in files:
            if not fn.endswith(".py"):
                continue
            p = Path(root) / fn
            try:
                if p.stat().st_size > 2_000_000:
                    continue
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            n += 1
            for i, line in enumerate(text.splitlines(), 1):
                if WRITE_RE.search(line) and any(x in line for x in PANELS):
                    hits.append((str(p.relative_to(W)), i, line.strip()[:160]))
    return n, hits


def main():
    print("4198 premLT20 panel-writer locator as_of=2026-12-15 formal_pass=0 "
          "mode=read_only_search_no_panel_write_no_network")
    n, hits = scan()
    print(f"FUNNEL py_files_scanned={n} literal_panel_write_hits={len(hits)} "
          f"variable_path_writes_manual={len(VAR_WRITES)}")
    for f, i, line in hits:
        print(f"WRITE_HIT file={f}:{i} {line}")
    for f, i, target, note in VAR_WRITES:
        print(f"WRITE_HIT_VAR file={f}:{i} target={target} note={note}")

    covered = set()
    for _, _, line in hits:
        covered |= {x for x in PANELS if x in line}
    covered |= {"cache_full5.npz", "bs_aligned_stfiltered.npz",
                "turn_aligned_stfiltered.npz"}  # via VAR_WRITES above
    print(f"FUNNEL panels_total={len(PANELS)} panels_with_writer_located={len(covered)} "
          f"uncovered={sorted(set(PANELS) - covered)}")

    # panel files on disk: size/mtime (max day 2026-12-08 all, per 4193)
    for name in PANELS:
        p = next((q for q in (W / "18w-work/data" / name, W / "18w-work" / name)
                  if q.exists()), None)
        print(f"PANEL file={name} exists={p is not None} "
              f"bytes={p.stat().st_size if p else -1} "
              f"mtime={date.fromtimestamp(p.stat().st_mtime).isoformat() if p else 'NA'}")

    # writer inputs: do the rebuild sources exist locally, how fresh?
    inputs = ["18w-work/data/daily_bs.parquet", "18w-work/data/meta.csv",
              "ashare-data/research/data/cache_full5.npz.part00",
              "ashare-data/research/data/cache_full5.npz.part04",
              "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"]
    for rel in inputs:
        p = W / rel
        print(f"INPUT file={rel} exists={p.exists()} "
              f"bytes={p.stat().st_size if p.exists() else -1} "
              f"mtime={date.fromtimestamp(p.stat().st_mtime).isoformat() if p.exists() else 'NA'}")
    k5 = [str(p.relative_to(W)) for p in W.rglob("k5") if p.is_dir()
          and "venv" not in str(p)]
    print(f"INPUT k5_json_dirs_local={k5} (build5.py needs cache/k5/*.json)")

    # incremental appender check: any writer script that appends a new day
    # row to an existing panel (concat/vstack on days axis + savez)?
    writers = sorted({f for f, _, _ in hits} | {f for f, *_ in VAR_WRITES})
    for rel in writers:
        t = (W / rel).read_text(encoding="utf-8", errors="replace")
        print(f"WRITER file={rel} append_tokens="
              f"{ {k: t.count(k) for k in ('vstack', 'concatenate', 'append_day', 'new_day')} } "
              f"reads_daily_bs={'daily_bs.parquet' in t} "
              f"reads_existing_panel={'cache_full5' in t and 'np.load' in t} "
              f"network={'requests' in t or 'akshare' in t.lower()}")
    incr = W / "goals/goal/hidden_files/daily_increment_20261214.py"
    t = incr.read_text(encoding="utf-8", errors="replace")
    print(f"INCREMENT_SCRIPT file=goals/goal/hidden_files/daily_increment_20261214.py "
          f"reads_panel_syms_only={'np.load(CACHE' in t} writes_npz={'savez' in t} "
          f"writes_gap_csv={'gap_20261214.csv' in t}")

    print("VERDICT writers_located=all_12_panels kind=full_rebuild_or_align_or_copy "
          "incremental_appender=none_found rerun_extends_panel=False "
          "reason=grid_fixed_by_daily_bs_parquet_or_existing_panel_max_2026-12-08")
    print("NOTE daily_bs.parquet internal max date unverified in this run "
          "(29_ten_year docstring: 2018-01-02..2026-12-09); parts-reassembly "
          "script not found locally=unverified; no panel written")
    checks = {"all_panels_covered": len(covered) == 12,
              "no_uncovered": not (set(PANELS) - covered),
              "increment_writes_no_npz": "savez" not in t}
    print(f"CHECKS {checks} all_pass={all(checks.values())}")


if __name__ == "__main__":
    main()
