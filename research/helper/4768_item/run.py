#!/usr/bin/env python3
"""4768: inventory local name-snapshot files/scripts vs 4763 frozen criteria.
Read-only local. No network, no cron change, no paper entry, no backfill."""
import csv, glob, gzip, json, os, re
import numpy as np

WS = os.path.expanduser("~/workspace")
DEADLINE = "09:25"  # 4763 criterion 1: fetch_ts before 09:25 for same-day signal

print("== A. name snapshots *_task/snapshot_2026-*.csv ==")
snaps = sorted(glob.glob(f"{WS}/*_task/snapshot_2026-*.csv"))
print(f"  files={len(snaps)}")
by_date, maps = {}, []
for f in snaps:
    with open(f, encoding="utf-8") as fh:
        rd = csv.DictReader(fh); rows = list(rd); fields = rd.fieldnames
    dates = sorted({r["date"] for r in rows})
    fts = sorted(r["fetch_ts"] for r in rows if r.get("fetch_ts"))
    st = sum(int(r["name_has_ST"]) for r in rows if r["name_has_ST"] != "")
    empty = sum(1 for r in rows if not r["name"])
    dup = len(rows) - len({r["symbol"] for r in rows})
    pre = bool(fts) and fts[-1][11:16] <= DEADLINE and fts[-1][:10] == dates[0]
    print(f"  {os.path.basename(os.path.dirname(f))}/{os.path.basename(f)} rows={len(rows)} "
          f"dates={dates} fields={fields} name_has_ST={st} empty_name={empty} dup={dup} "
          f"fetch_ts={fts[0] if fts else 'NONE'}..{fts[-1] if fts else 'NONE'} "
          f"src={sorted({r['source'] for r in rows})} pre0925_same_day={int(pre)}")
    by_date.setdefault(dates[0], []).append((f, pre))
    maps.append({r["symbol"]: r["name_has_ST"] for r in rows})
print(f"  distinct_snapshot_dates={sorted(by_date)}")
print(f"  dates_with_pre0925_snapshot={[d for d,v in sorted(by_date.items()) if any(p for _,p in v)]}")
print(f"  all_maps_identical={int(all(m == maps[0] for m in maps)) if maps else 0}")

print("== B. other-format snapshot 2697_task (Sina Market_Center dump) ==")
gz = f"{WS}/2697_task/snapshot/snapshot_20261214.csv.gz"
man = f"{WS}/2697_task/snapshot/snapshot_20261214.manifest.json"
if os.path.exists(gz):
    with gzip.open(gz, "rt", encoding="utf-8") as fh:
        rd = csv.DictReader(fh); rows = list(rd); fields = rd.fieldnames
    mb = [r for r in rows if re.match(r"^(sh60|sz00)", r["symbol"])]
    mb_st = sum(1 for r in mb if "ST" in r["name"].upper())
    print(f"  exists=1 rows={len(rows)} fields={fields}")
    print(f"  snapshot_date={sorted({r['snapshot_date'] for r in rows})} "
          f"fetch_time_cst={sorted({r['fetch_time_cst'] for r in rows})[:1]}..{sorted({r['fetch_time_cst'] for r in rows})[-1:]} "
          f"has_fetch_ts_col={int('fetch_ts' in fields)} has_name_has_ST_col={int('name_has_ST' in fields)}")
    print(f"  mainboard_prefix_rows={len(mb)} mainboard_name_ST_derived={mb_st} "
          f"pre0925_same_day=0 (fetch 18:14 post-close; per 4763 crit.1 next-day-signal only, must label)")
    if os.path.exists(man):
        d = json.load(open(man, encoding="utf-8"))
        print(f"  manifest mainboard_prefix_rows={d.get('mainboard_prefix_rows')} "
              f"mainboard_st_name_n={d.get('mainboard_st_name_n')} usable={d.get('usable')} "
              f"fetch={d.get('fetch_start_cst')}..{d.get('fetch_end_cst')}")
else:
    print("  exists=0")

print("== C. collection scripts (local files only) ==")
for rel, markers in [("4033_task/run.py", ["sina_hq_name_snapshot", "fetch_ts", "403/429"]),
                     ("2697_task/run.py", ["No cron wiring", "fetch_time_cst", "sina-snapshot"])]:
    p = f"{WS}/{rel}"
    if os.path.exists(p):
        txt = open(p, encoding="utf-8", errors="ignore").read()
        print(f"  {rel} exists=1 bytes={os.path.getsize(p)} markers=" +
              ",".join(f"{m}:{int(m in txt)}" for m in markers))
    else:
        print(f"  {rel} exists=0")
print(f"  sina_snapshot_canonical_dir_exists={int(os.path.isdir(f'{WS}/sina-snapshot'))} "
      f"(2697 default outdir; absent => that script not run daily into canonical dir)")
print(f"  snapshot_2026-12-16_files={len(glob.glob(f'{WS}/*_task/snapshot_2026-12-16*.csv'))} "
      f"(checked 2026-12-16 pre-open; 09:25 deadline today still ahead at check time, unverified later)")

print("== D. daily auto-landing cron evidence (local cron files only, cron not modified) ==")
cron_files = glob.glob(f"{WS}/goals/*/crons/**/*.md", recursive=True)
hits = [f for f in cron_files
        if re.search(r"snapshot|name_has_ST|4033_task", open(f, encoding="utf-8", errors="ignore").read(), re.I)]
print(f"  cron_files_scanned={len(cron_files)} files_mentioning_snapshot={len(hits)} {hits}")
print("  note: local cron definition files only; live cron registry not checked (per task scope) -> unverified beyond files")

print("== E. baostock reference tail (overlap feasibility) ==")
z = np.load(f"{WS}/18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"  baostock_last_date={days[-1]} panel_syms={len(z['syms'])} isST_true_last={int(z['isST'][-1].sum())}")
snap_dates = set(by_date) | {"2026-12-14"}
print(f"  snapshot_dates_all_formats={sorted(snap_dates)} same_day_overlap_with_baostock="
      f"{sorted(snap_dates & set(days))} overlap_days={len(snap_dates & set(days))}")

print("== F. gap vs 4763 criteria ==")
print("  crit1 overlap>=3 + fetch<09:25: FAIL (overlap_days=0; only 2026-12-15 has pre-09:25 name snapshots x3 of 8; 12-14 is 18:14 post-close, next-day only)")
print("  crit2 coverage>=99%: UNVERIFIED per-day (12-15 drill 3191/3191 per 4758/4763; 12-14 mainboard 3193 vs same-day daily rows not re-scanned here)")
print("  crit3 agreement>=99.9%: UNVERIFIED same-day (only non-same-day drill 99.969% in 4763)")
print("  crit4 unexplained_FN=0: UNVERIFIED same-day (drill FN=0 non-same-day; sh603778 FP cause unverified)")
print("  crit7 forward-only/no-backfill: BLOCKED days 2026-12-09,10,11,14 stay BLOCKED (12-14 post-close snapshot does not revive 12-14 paper)")
print("  auto_daily_landing: NO local cron evidence; snapshots are per-task manual runs scattered in *_task dirs, no canonical daily dir")
print("  formal_pass=0 paper=0/30 HOLD=1 backfill_allowed=0")
