#!/usr/bin/env python3
"""4773 pre-registration drill: frozen 09:25 name-snapshot landing spec + validator.
Synthetic cases only + read-only local inventory. No network, no backfill, no cron change."""
import csv, hashlib, os, re
from datetime import datetime, timedelta
from pathlib import Path

# ---- FROZEN SPEC (4773, pre-registered before any new snapshot is seen) ----
CANON_DIR = Path.home() / "workspace/data-3y/name-snapshot"
CANON_NAME_RE = re.compile(r"^snapshot_(\d{4}-\d{2}-\d{2})\.csv$")
MANIFEST_NAME_RE = re.compile(r"^snapshot_(\d{4}-\d{2}-\d{2})\.manifest\.json$")
FIELDS = ["date", "symbol", "name", "name_has_ST", "fetch_ts", "source"]
SOURCE = "sina_hq_name_snapshot"
MAINBOARD_RE = re.compile(r"^(sh60[0135]\d{3}|sz00[0123]\d{3})$")  # sh600/601/603/605, sz000/001/002/003
DEADLINE = "09:25:00"          # every row fetch_ts time must be < deadline, same date
MAX_SPAN_S = 1800              # fetch window span cap
ROWS_MIN, ROWS_MAX = 3000, 3400
ST_MIN, ST_MAX = 50, 300       # sanity band only; outside -> fail-closed review, never auto-fix
COVERAGE_MIN = 0.99            # vs same-day mainboard daily-bar rows (4763 crit.2), when denominator known
MANIFEST_KEYS = ["date", "rows", "st_count", "fetch_min", "fetch_max", "sha256", "source", "validator", "verdict"]
VALIDATOR = "4773-v1"

def validate(rows, fields, file_date, denominator=None):
    """Return (verdict, reasons). Any reason -> FAIL_CLOSED (no same-day signal use)."""
    r = []
    if fields != FIELDS: r.append(f"fields_mismatch:{fields}")
    if not (ROWS_MIN <= len(rows) <= ROWS_MAX): r.append(f"rows_out_of_band:{len(rows)}")
    if denominator and len(rows) / denominator < COVERAGE_MIN:
        r.append(f"coverage_low:{len(rows)}/{denominator}={len(rows)/denominator:.4f}")
    syms = [x.get("symbol", "") for x in rows]
    if len(set(syms)) != len(syms): r.append(f"dup_symbol:{len(syms)-len(set(syms))}")
    bad_sym = [s for s in syms if not MAINBOARD_RE.match(s or "")]
    if bad_sym: r.append(f"non_mainboard_symbol:{len(bad_sym)}:{bad_sym[:3]}")
    empty = sum(1 for x in rows if not (x.get("name") or "").strip())
    if empty: r.append(f"empty_name:{empty}")
    dates = sorted({x.get("date", "") for x in rows})
    if dates != [file_date]: r.append(f"row_date_mismatch:{dates}!={file_date}")
    srcs = sorted({x.get("source", "") for x in rows})
    if srcs != [SOURCE]: r.append(f"source_mismatch:{srcs}")
    st = 0; inconsistent = 0
    for x in rows:
        flag = str(x.get("name_has_ST", "")).strip()
        derived = "1" if "ST" in (x.get("name") or "") else "0"
        if flag not in ("0", "1") or flag != derived: inconsistent += 1
        st += 1 if flag == "1" else 0
    if inconsistent: r.append(f"st_flag_inconsistent:{inconsistent}")
    if not (ST_MIN <= st <= ST_MAX): r.append(f"st_count_out_of_band:{st}")
    ts = []
    for x in rows:
        try: ts.append(datetime.fromisoformat(x.get("fetch_ts", "")))
        except Exception: r.append("fetch_ts_unparseable"); break
    if ts and len(ts) == len(rows):
        if any(t.strftime("%Y-%m-%d") != file_date for t in ts): r.append("fetch_date_mismatch")
        if any(t.utcoffset() != timedelta(hours=8) for t in ts): r.append("fetch_tz_not_plus08")
        mx, mn = max(ts), min(ts)
        if mx.strftime("%H:%M:%S") >= DEADLINE: r.append(f"late_fetch_max:{mx.isoformat()}>={DEADLINE}")
        if (mx - mn).total_seconds() > MAX_SPAN_S: r.append(f"fetch_span_too_long:{int((mx-mn).total_seconds())}s")
    return ("PASS_PRE0925" if not r else "FAIL_CLOSED"), r

def manifest_ok(manifest, csv_sha256):
    if manifest is None: return "FAIL_CLOSED", ["manifest_missing"]
    r = [f"manifest_key_missing:{k}" for k in MANIFEST_KEYS if k not in manifest]
    if manifest.get("sha256") != csv_sha256: r.append("manifest_sha256_mismatch")
    if manifest.get("verdict") != "PASS_PRE0925": r.append(f"manifest_verdict:{manifest.get('verdict')}")
    return ("PASS_PRE0925" if not r else "FAIL_CLOSED"), r

# ---- synthetic base: 3191 rows shaped like 2026-12-15 snapshot (4768), all invented ----
def base_rows(n=3191, date="2026-12-16"):
    rows = []
    pool = [f"sh60{p}{i:03d}" for p in "0135" for i in range(1000)] + \
           [f"sz00{p}{i:03d}" for p in "0123" for i in range(1000)]
    for i, s in enumerate(pool[:n]):
        is_st = i < 139
        rows.append({"date": date, "symbol": s, "name": ("ST合成" if is_st else "合成") + str(i),
                     "name_has_ST": "1" if is_st else "0",
                     "fetch_ts": f"{date}T08:30:{i % 60:02d}+08:00", "source": SOURCE})
    return rows

def clone(rows): return [dict(x) for x in rows]

print("== A. frozen spec constants ==")
print(f"  canon_dir={CANON_DIR} exists={int(CANON_DIR.exists())}")
print(f"  canon_name=snapshot_YYYY-MM-DD.csv manifest=snapshot_YYYY-MM-DD.manifest.json fields={FIELDS}")
print(f"  deadline_fetch_ts<{DEADLINE} same_date tz=+08:00 max_span_s={MAX_SPAN_S}")
print(f"  rows_band=[{ROWS_MIN},{ROWS_MAX}] st_band=[{ST_MIN},{ST_MAX}] coverage_min={COVERAGE_MIN} source={SOURCE}")
print(f"  manifest_keys={MANIFEST_KEYS} validator={VALIDATOR}")

print("== B. synthetic validator drill (expected vs got) ==")
cases = []
def case(name, rows, fields, expect, denominator=None, file_date="2026-12-16"):
    v, r = validate(rows, fields, file_date, denominator)
    ok = int(v == expect); cases.append(ok)
    print(f"  {name}: verdict={v} expect={expect} match={ok} reasons={r}")

b = base_rows()
case("normal_pre0925", clone(b), FIELDS, "PASS_PRE0925", denominator=3191)
x = clone(b); x[0]["fetch_ts"] = "2026-12-16T09:25:00+08:00"; case("late_exactly_092500", x, FIELDS, "FAIL_CLOSED")
x = clone(b); [r.update(fetch_ts="2026-12-16T10:00:00+08:00") for r in x]; case("late_intraday_1000", x, FIELDS, "FAIL_CLOSED")
case("field_missing_source", clone(b), FIELDS[:-1], "FAIL_CLOSED")
case("field_order_swapped", clone(b), [FIELDS[1], FIELDS[0]] + FIELDS[2:], "FAIL_CLOSED")
case("rows_low_2500", clone(b)[:2500], FIELDS, "FAIL_CLOSED")
case("rows_high_3500", base_rows(3500), FIELDS, "FAIL_CLOSED")
x = clone(b); x[1]["symbol"] = x[0]["symbol"]; case("dup_symbol", x, FIELDS, "FAIL_CLOSED")
x = clone(b); x[5]["name"] = ""; x[5]["name_has_ST"] = "0"; case("empty_name", x, FIELDS, "FAIL_CLOSED")
x = clone(b); x[200]["name_has_ST"] = "1"; case("st_flag_inconsistent", x, FIELDS, "FAIL_CLOSED")
case("row_date_mismatch", clone(b), FIELDS, "FAIL_CLOSED", file_date="2026-12-17")
x = clone(b); [r.update(fetch_ts=r["fetch_ts"].replace("2026-12-16", "2026-12-15")) for r in x]
case("fetch_prev_day", x, FIELDS, "FAIL_CLOSED")
x = clone(b); x[3]["symbol"] = "sz300001"; case("non_mainboard_chinext", x, FIELDS, "FAIL_CLOSED")
x = clone(b)
for r in x: r["name"] = r["name"].replace("ST", ""); r["name_has_ST"] = "0"
case("st_count_zero", x, FIELDS, "FAIL_CLOSED")
case("coverage_low_denom3300", clone(b), FIELDS, "FAIL_CLOSED", denominator=3300)
x = clone(b); x[0]["fetch_ts"] = "2026-12-16T06:00:00+08:00"; x[1]["fetch_ts"] = "2026-12-16T09:20:00+08:00"
case("fetch_span_too_long", x, FIELDS, "FAIL_CLOSED")
x = clone(b); [r.update(source="unknown") for r in x]; case("source_wrong", x, FIELDS, "FAIL_CLOSED")
print(f"  synthetic_cases={len(cases)} matched={sum(cases)}")

print("== C. naming + manifest drill ==")
for fn in ["snapshot_2026-12-16.csv", "snapshot_2026-12-15_run2.csv", "snapshot_2026-12-15_midday.csv",
           "snapshot_20261214.csv.gz", "snapshot_2026-12-16.csv.tmp"]:
    print(f"  name={fn} canonical={int(bool(CANON_NAME_RE.match(fn)))}")
sha = hashlib.sha256(b"synthetic").hexdigest()
good = {"date": "2026-12-16", "rows": 3191, "st_count": 139, "fetch_min": "2026-12-16T08:30:00+08:00",
        "fetch_max": "2026-12-16T08:30:59+08:00", "sha256": sha, "source": SOURCE,
        "validator": VALIDATOR, "verdict": "PASS_PRE0925"}
for name, m, s in [("manifest_good", good, sha), ("manifest_missing", None, sha),
                   ("manifest_sha_mismatch", good, "0" * 64)]:
    v, r = manifest_ok(m, s); print(f"  {name}: verdict={v} reasons={r}")

print("== D. real local inventory (read-only, no network) ==")
root = Path.home() / "workspace"; found = []
for dirpath, dirnames, filenames in os.walk(root):
    depth = len(Path(dirpath).relative_to(root).parts)
    dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules")] if depth < 7 else []
    for fn in filenames:
        if re.match(r"snapshot_2026-.*\.csv$", fn): found.append(Path(dirpath) / fn)
found.sort()
print(f"  snapshot_2026_csv_files={len(found)} canon_dir_exists={int(CANON_DIR.exists())} "
      f"canon_files={len(list(CANON_DIR.glob('*'))) if CANON_DIR.exists() else 0}")
n_pass = n_canon = 0
for p in found:
    with open(p, newline="", encoding="utf-8", errors="replace") as f:
        rd = csv.DictReader(f); rows = list(rd); fields = rd.fieldnames or []
    m = re.search(r"snapshot_(\d{4}-\d{2}-\d{2})", p.name)
    v, r = validate(rows, fields, m.group(1) if m else "")
    n_pass += v == "PASS_PRE0925"; n_canon += bool(CANON_NAME_RE.match(p.name))
    print(f"  {p.relative_to(root)} rows={len(rows)} canonical_name={int(bool(CANON_NAME_RE.match(p.name)))} verdict={v} reasons={r}")
print(f"  real_files_pass_pre0925={n_pass} canonical_named={n_canon} "
      f"note=legacy *_task files judged by frozen 4773 spec; PASS here does not revive any BLOCKED day (4763 crit.7)")
print("== E. verdict ==")
print("  preregistration_only=1 backfill=0 paper=0/30 HOLD=1 formal_pass=0")
print("  next_trigger=first trading day with canonical PASS_PRE0925 landing + baostock overlap>=3 per 4763")
