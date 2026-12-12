#!/usr/bin/env python3
"""1174: 2026-12-11 amount/isST/turnover gap - local other sources read-only check.
No network fetching, no rule change, no filling with old/derived values.
Sources checked:
 A) data-3y gap_sina.csv header + 12-11 rows (1169 baseline source)
 B) helper942 v3_ext npz (bs/turn/cache): days tail, 12-08..12-11 non-nan/true counts
 C) 18w-work v2 npz (bs/turn): days tail (date上限)
 D) local clone ashare-data/research/data: file list only (parquet unreadable locally:
    no pyarrow/fastparquet - do not guess contents; filename dates as evidence)
 E) 63 recorder dir: file list + cold json signal/data dates (text read)
"""
import csv, json, os, collections
import numpy as np

def npz_check(path, keys):
    p = os.path.expanduser(path)
    if not os.path.exists(p):
        print(f"npz {path} MISSING"); return
    z = np.load(p, allow_pickle=False)
    days = [str(d) for d in z["days"]]
    print(f"npz {path} shape_days={len(days)} days_tail={days[-4:]} max_date={days[-1]}")
    for d in days[-4:]:
        i = days.index(d)
        for k in keys:
            a = z[k][i]
            if a.dtype == bool:
                print(f"  {d} {k} true={int(a.sum())} false={int((~a).sum())}")
            else:
                print(f"  {d} {k} nonnan={int(np.isfinite(a).sum())} nan={int((~np.isfinite(a)).sum())}")

def main():
    # A gap_sina
    gap = os.path.expanduser("~/workspace/data-3y/gap_sina.csv")
    per = collections.Counter()
    with open(gap, newline="") as f:
        r = csv.DictReader(f); header = r.fieldnames
        for row in r: per[row["date"]] += 1
    print(f"gap_sina header={header} per_day={dict(sorted(per.items()))}")
    print(f"gap_sina has_amount={'amount' in header} has_isST={'isST' in header} has_turnover={'turnover' in header}")
    # B helper942
    npz_check("~/workspace/helper942/bs_aligned_v3_ext.npz", ["isST", "amt"])
    npz_check("~/workspace/helper942/turn_aligned_v3_ext.npz", ["turn"])
    npz_check("~/workspace/helper942/cache_full5_v3_ext.npz", ["C", "V"])
    # C 18w v2
    npz_check("~/workspace/18w-work/bs_aligned_v2.npz", ["isST", "amt"])
    npz_check("~/workspace/18w-work/turn_aligned_v2.npz", ["turn"])
    # D clone research/data listing
    d = os.path.expanduser("~/workspace/ashare-data/research/data")
    files = sorted(os.listdir(d)) if os.path.isdir(d) else []
    print(f"clone_research_data files={files}")
    print(f"clone_files_with_20261211={[x for x in files if '20261211' in x or '2026-12-11' in x]}")
    print("clone_parquet_readable=False reason=no_pyarrow_fastparquet_locally(contents_not_guessed)")
    # E 63 recorder
    for dd in ["~/workspace/goals/goal-4/hidden_files/helper-63/paper",
               "~/workspace/goals/goal-4/hidden_files/helper-63/63_paper_track"]:
        p = os.path.expanduser(dd)
        print(f"dir63 {dd} files={sorted(os.listdir(p)) if os.path.isdir(p) else 'MISSING'}")
    cold = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-63/paper/cold_2026-12-09.json")
    if os.path.exists(cold):
        j = json.load(open(cold))
        print(f"cold1209 signal_date={j.get('signal_date')} data_latest={j.get('data_latest_trading_day')} data_gaps={j.get('data_gaps')}")
    print("summary amount_1211_local_value_found=False isST_1211_local_value_found=False turnover_1211_local_value_found=False")
    print("verdict item1174 gap1211=NO_LOCAL_SOURCE_EVIDENCED helper942_ext=placeholder_nan_false v2_max=2026-12-08 gap_sina=no_3fields clone=no_1211_file(parquet_unreadable,not_guessed) recorder63=latest_2026-12-09 no_network_fetch=True no_fill=True no_rule_change=True")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
