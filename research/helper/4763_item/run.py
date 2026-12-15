#!/usr/bin/env python3
"""4763: preregister name_has_ST vs baostock isST equivalence acceptance.
Drill only: 2026-12-15 snapshot vs 2026-12-08 baostock isST (NOT same-day overlap).
Read-only local. No network, no paper entry."""
import csv, glob, os
import numpy as np

WS = os.path.expanduser("~/workspace")

# ---- FROZEN criteria (preregistered 2026-12-16, before any same-day overlap data) ----
CRITERIA = dict(
    min_overlap_days=3,          # distinct trading days, snapshot date == baostock isST date
    min_coverage=0.99,           # snap rows / same-day daily-bar mainboard rows, each day
    min_agreement=0.999,         # each day and pooled, on intersection universe
    max_unexplained_fn=0,        # ref ST but snap non-ST, unexplained -> fail (pool contamination)
    max_fp_per_day=2,            # snap ST but ref non-ST; each must be explained
    max_unexplained_any=0,       # any discrepancy classed unexplained -> fail
    snapshot_fetch_deadline="09:25",  # same-day signal use only if fetched before deadline that day
)
print("== A. frozen criteria ==")
for k, v in CRITERIA.items():
    print(f"  {k}={v}")

# ---- drill inputs ----
snaps = sorted(glob.glob(f"{WS}/*_task/snapshot_*.csv"))
print(f"== B. drill inputs ==\n  snapshot_files={len(snaps)}")
snap_rows, snap_date = {}, None
for f in snaps:
    with open(f, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    dates = sorted({r["date"] for r in rows})
    st = sum(int(r["name_has_ST"]) for r in rows)
    print(f"  {os.path.basename(os.path.dirname(f))}/{os.path.basename(f)} rows={len(rows)} dates={dates} name_has_ST={st}")
    if snap_date is None:
        snap_date = dates[0]
        snap_rows = {r["symbol"]: r for r in rows}
print(f"  drill_snapshot_date={snap_date} symbols={len(snap_rows)}")

z = np.load(f"{WS}/18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(d) for d in z["days"]]; syms = [str(s) for s in z["syms"]]
ref_date = days[-1]; isst = z["isST"][-1]
ref = {s: bool(isst[i]) for i, s in enumerate(syms)}
print(f"  baostock_ref_last_date={ref_date} panel_syms={len(syms)} isST_true={int(isst.sum())}")
print(f"  same_day_overlap_days=0 (snap {snap_date} vs ref {ref_date}: NOT overlap, drill only)")
print(f"  snapshot_dates_available={sorted({snap_date})} gap_days_without_snapshot=2026-12-09,10,11,14 (per 4758)")

# ---- confusion on intersection ----
inter = sorted(set(snap_rows) & set(ref))
both = [s for s in inter if int(snap_rows[s]["name_has_ST"]) and ref[s]]
fp   = [s for s in inter if int(snap_rows[s]["name_has_ST"]) and not ref[s]]   # snap_only
fn   = [s for s in inter if not int(snap_rows[s]["name_has_ST"]) and ref[s]] # ref_only
tn   = [s for s in inter if not int(snap_rows[s]["name_has_ST"]) and not ref[s]]
n = len(inter); agree = (len(both) + len(tn)) / n
recall = len(both) / (len(both) + len(fn)) if both or fn else float("nan")
prec = len(both) / (len(both) + len(fp)) if both or fp else float("nan")
print("== C. drill confusion (intersection universe) ==")
print(f"  intersection={n} panel_not_in_snap={len(set(ref)-set(snap_rows))} snap_not_in_panel={len(set(snap_rows)-set(ref))}")
print(f"  both_ST={len(both)} snap_only_FP={len(fp)} ref_only_FN={len(fn)} both_nonST={len(tn)}")
print(f"  agreement={agree:.6f} ({agree*100:.3f}%) ST_recall={recall:.6f} ST_precision={prec:.6f}")
ref_st_not_in_snap = sorted(s for s in set(ref) - set(snap_rows) if ref[s])
print(f"  ref_ST_not_in_snap={len(ref_st_not_in_snap)} {ref_st_not_in_snap} (missing from snapshot, fail-closed excluded; NOT labelled non-ST)")
for tag, lst in (("FP_snap_only", fp), ("FN_ref_only", fn)):
    for s in lst:
        print(f"  discrepancy {tag} {s} name={snap_rows[s]['name']} name_has_ST={snap_rows[s]['name_has_ST']} ref_isST={ref[s]} cause=unverified")

# coverage denominator: same-day daily rows on snap date (4758: 3191 rows 2026-12-15)
daily_rows_snap_date = 3191  # from 4758 output merged csv 2026-12-15 rows; not re-scanned here
cov = len(snap_rows) / daily_rows_snap_date
print(f"  coverage_vs_same_day_daily_rows={len(snap_rows)}/{daily_rows_snap_date}={cov:.6f} (denominator per 4758, unverified in this run)")

# ---- drill verdict against frozen criteria (expected FAIL: no overlap) ----
print("== D. drill verdict vs frozen criteria ==")
checks = [
    ("overlap_days>=3", 0 >= CRITERIA["min_overlap_days"], "0 true overlap days"),
    ("coverage>=0.99", cov >= CRITERIA["min_coverage"], f"{cov:.4f}"),
    ("agreement>=0.999", agree >= CRITERIA["min_agreement"], f"{agree:.6f}"),
    ("unexplained_FN==0", len(fn) <= CRITERIA["max_unexplained_fn"], f"FN={len(fn)} causes unverified"),
    ("FP_per_day<=2", len(fp) <= CRITERIA["max_fp_per_day"], f"FP={len(fp)}"),
]
for name, ok, note in checks:
    print(f"  {name}: {'PASS' if ok else 'FAIL'} ({note})")
print("  drill_overall=FAIL (non-same-day drill; criteria bite, equivalence NOT established)")
print("  formal_pass=0 paper=0/30 HOLD=1 backfill_allowed=0")
