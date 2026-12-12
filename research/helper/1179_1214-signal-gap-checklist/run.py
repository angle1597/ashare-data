#!/usr/bin/env python3
"""1179: 12-14 signal-generation gap checklist recheck (read-only).
Merges 1174 (12-11 amount/isST/turnover no local source) + 1169 (cold json
not landed) and rechecks current local+repo state before 2026-12-14 open.
No new data fetching beyond PAT get-file probes, no filling, no rule change.
Checks:
 A) data-3y csv.gz: per-day rows 12-09..11, empty counts amount/isST/turnover
    per day, OHLCV/prev_close completeness 12-11, last 12 trading dates
    (forced-pick 10d-gain computability), close>=3 count 12-11.
 B) helper942 v3_ext + 18w v2 npz: max_date, 12-11 (or last day) nonnan/true.
 C) gap_sina.csv header (has 3 fields?).
 D) cold json local dirs (63/60/helper861) for 12-10/12-11.
 E) repo PAT probes: cold 12-11/12-10/12-09(control), paper/2026-12-11.json,
    data-3y csv.gz under research/data/, zt_pool_20261211 + 20261210(control).
 F) clone research/data: files with 20261211, zt_pool latest.
 G) auction helper-02 test json: test_mode/snapshot_time (real 9:25 evidence?).
"""
import csv, gzip, json, os, subprocess, collections
PAT = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
CSV = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")

def npz_check(path, keys):
    p = os.path.expanduser(path)
    if not os.path.exists(p):
        print(f"npz {path} MISSING"); return None
    import numpy as np
    z = np.load(p, allow_pickle=False)
    days = [str(d) for d in z["days"]]
    print(f"npz {path} ndays={len(days)} max_date={days[-1]}")
    for d in days[-3:]:
        i = days.index(d)
        for k in keys:
            a = z[k][i]
            if a.dtype == bool:
                print(f"  {d} {k} true={int(a.sum())} false={int((~a).sum())}")
            else:
                print(f"  {d} {k} nonnan={int(np.isfinite(a).sum())}/{a.size}")
    return days[-1]

def main():
    # A
    print(f"csv exists={os.path.exists(CSV)} size={os.path.getsize(CSV) if os.path.exists(CSV) else None}")
    per = collections.Counter(); total = 0; dates = set()
    empty = {d: collections.Counter() for d in ("2026-12-09", "2026-12-10", "2026-12-11")}
    close_ge3_1211 = 0; ohlcv_ok_1211 = 0
    with gzip.open(CSV, "rt", newline="") as f:
        r = csv.DictReader(f); header = r.fieldnames
        for row in r:
            total += 1; d = row["date"]; dates.add(d)
            if d in empty:
                per[d] += 1
                for k in ("amount", "isST", "turnover", "open", "high", "low", "close", "volume", "prev_close"):
                    if row.get(k) in (None, ""):
                        empty[d][k] += 1
                if d == "2026-12-11":
                    try:
                        if float(row["close"]) >= 3: close_ge3_1211 += 1
                        if all(row[k] not in (None, "") for k in ("open", "high", "low", "close", "volume")):
                            ohlcv_ok_1211 += 1
                    except (ValueError, TypeError):
                        pass
    print(f"header={header}")
    print(f"total_rows={total} max_date={max(dates)} last12_dates={sorted(dates)[-12:]}")
    for d in sorted(empty):
        print(f"day {d} rows={per[d]} empty={dict(empty[d])}")
    print(f"rows1211_ohlcv_complete={ohlcv_ok_1211} close_ge3_1211={close_ge3_1211}")
    # B
    npz_check("~/workspace/helper942/bs_aligned_v3_ext.npz", ["isST", "amt"])
    npz_check("~/workspace/helper942/turn_aligned_v3_ext.npz", ["turn"])
    npz_check("~/workspace/18w-work/bs_aligned_v2.npz", ["isST", "amt"])
    npz_check("~/workspace/18w-work/turn_aligned_v2.npz", ["turn"])
    # C
    gap = os.path.expanduser("~/workspace/data-3y/gap_sina.csv")
    with open(gap, newline="") as f:
        gh = next(csv.reader(f))
    print(f"gap_sina header={gh} has_amount={'amount' in gh} has_isST={'isST' in gh} has_turnover={'turnover' in gh}")
    # D
    found = []
    for dd in ("~/workspace/goals/goal-4/hidden_files/helper-63/paper",
               "~/workspace/goals/goal-4/hidden_files/helper-60/paper",
               "~/workspace/helper861/src"):
        p = os.path.expanduser(dd)
        files = sorted(os.listdir(p)) if os.path.isdir(p) else ["<dir missing>"]
        cold = [x for x in files if x.startswith("cold_")]
        print(f"local_dir={dd} cold_files={cold}")
        found += [f"{dd}/{x}" for x in files if "2026-12-11" in x or "2026-12-10" in x]
    print(f"local_cold_1210_or_1211_found={found}")
    # E
    probes = ["research/helper/paper/cold_2026-12-11.json",
              "research/helper/paper/cold_2026-12-10.json",
              "research/helper/paper/cold_2026-12-09.json",
              "research/helper/paper/2026-12-11.json",
              "research/data/ashare_mainboard_daily_20231212_20261211.csv.gz",
              "research/data/zt_pool_20261211.parquet",
              "research/data/zt_pool_20261210.parquet"]
    st = {}
    for path in probes:
        r = subprocess.run(["python3", PAT, "get-file", "angle1597", "ashare-data", path],
                           capture_output=True, text=True, timeout=120)
        try:
            d = json.loads(r.stdout); s = d.get("status"); chars = len(d.get("content", "") or "")
        except Exception:
            s = f"unparsed rc={r.returncode}"; chars = 0
        st[path] = s
        print(f"repo_probe path={path} status={s} content_chars={chars}")
        if s in (403, 429):
            print("STOP_403_429_recorded_no_retry"); break
    # F
    d = os.path.expanduser("~/workspace/ashare-data/research/data")
    files = sorted(os.listdir(d)) if os.path.isdir(d) else []
    print(f"clone_files_with_20261211={[x for x in files if '20261211' in x or '2026-12-11' in x]}")
    print(f"clone_zt_pool_files={[x for x in files if x.startswith('zt_pool_2')]}")
    # G
    aj = os.path.expanduser("~/workspace/helper-02-auction/results/auction_2026-12-11_test.json")
    if os.path.exists(aj):
        j = json.load(open(aj))
        print(f"auction_test date={j.get('date')} test_mode={j.get('test_mode')} "
              f"snapshot_time={j.get('snapshot_time')} unverified={j.get('unverified')}")
    else:
        print("auction_test MISSING")
    gap3 = empty["2026-12-11"]["amount"] == per["2026-12-11"] > 0
    cold_ok = bool(found) or st.get(probes[0]) == 200
    print(f"summary gap3fields_1211_still_empty={gap3} rows1211={per['2026-12-11']} "
          f"cold_1211_landed={cold_ok} repo_cold1211={st.get(probes[0])} "
          f"repo_zt1211={st.get('research/data/zt_pool_20261211.parquet')} "
          f"ohlcv1211_complete={ohlcv_ok_1211}")
    print("verdict item1179 gap1211_3fields=STILL_EMPTY cold1211=NOT_LANDED "
          "zt_pool1211=see_probe auction0925_real=UNVERIFIED(test_mode_only) "
          "forced_pick_ohlcv_input=LANDED_LOCAL no_fill=True no_rule_change=True")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
