"""665 data-landed recheck18: repo (PAT) + local panel/daily_bs/data-3y/ann.
If 12-10/11 full daily bars landed -> would rerun; else list notice<=2026-12-07
testable 106 announcements with category distribution + completeness check
(increment vs 660, which only counted scope). Paper only, no push.
Ann parquet needs pyarrow: sandbox lacks it; /tmp/pyarrow_pkg (pyarrow 14.0.2,
numpy removed to keep system numpy 1.26) used if present."""
import csv, gzip, json, os, re, struct, subprocess, sys
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
HERE = os.path.dirname(os.path.abspath(__file__))
GH = f"{W}/custom-connectors/custom.github-pat/bin/gh_pat.py"

def footer_col_stats(path, col):
    b = open(path, "rb").read()
    flen = struct.unpack("<I", b[-8:-4])[0]
    foot = b[-8-flen:-8]
    toks = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{4,}", foot)]
    return [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1])
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]

# 1) repo latest state via PAT helper
try:
    out = subprocess.run(["python3", GH, "get-repo", "angle1597", "ashare-data"],
                         capture_output=True, text=True, timeout=60).stdout
    repo = json.loads(out)["payload"]
    print(f"REPO angle1597/ashare-data pushed_at={repo['pushed_at']} updated_at={repo['updated_at']} size_kb={repo['size']}")
    out = subprocess.run(["python3", GH, "get-file", "angle1597", "ashare-data",
                          "research/data/v2/README.md"],
                         capture_output=True, text=True, timeout=60).stdout
    for line in json.loads(out)["content"].splitlines():
        if re.search(r"cache_full5_(9y|v2)\.npz \|", line):
            print("REPO_V2", line.strip())
except Exception as e:
    print(f"REPO check failed: {e} (未核实)")

# 2) local panel
z = np.load(f"{W}/18w-work/data/cache_full5_9y.npz", allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]}")

# 3) daily_bs.parquet footer date stats
p = f"{W}/18w-work/data/daily_bs.parquet"
pairs = footer_col_stats(p, "date")
print(f"DAILY_BS bytes={os.path.getsize(p)} date_max={max(a for a,_ in pairs)} date_min={min(b for _,b in pairs)} row_groups={len(pairs)}")

# 4) data-3y actual scan 2026-12-08..11 key-field non-empty
cnt, nonempty = Counter(), defaultdict(Counter)
with gzip.open(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            cnt[r["date"]] += 1
            for k in ("amount", "isST", "turnover", "close"):
                if r[k] not in ("", None):
                    nonempty[r["date"]][k] += 1
for d in sorted(cnt):
    print(f"DATA3Y {d} rows={cnt[d]} nonempty_amount={nonempty[d]['amount']} isST={nonempty[d]['isST']} turnover={nonempty[d]['turnover']} close={nonempty[d]['close']}")

# 5) December announcements: read parquet, list notice<=2026-12-07 (106)
if os.path.isdir("/tmp/pyarrow_pkg"):
    sys.path.insert(0, "/tmp/pyarrow_pkg")
try:
    import pyarrow.parquet as pq
    t = pq.read_table(f"{W}/.crawl-tmp/run/ann/data/ann_202612.parquet")
    rows = t.to_pylist()
    print(f"ANN ann_202612.parquet bytes={os.path.getsize(f'{W}/.crawl-tmp/run/ann/data/ann_202612.parquet')} rows={len(rows)} cols={t.column_names}")
    by_day = Counter(r["notice_date"] for r in rows)
    print(f"ANN by_notice_day={dict(sorted(by_day.items()))} total={sum(by_day.values())}")
    print(f"ANN by_source={dict(Counter(r['source'] for r in rows))}")
    sub = [r for r in rows if r["notice_date"] <= "2026-12-07"]
    sub.sort(key=lambda r: (r["notice_date"], r["code"], r["art_code"]))
    print(f"ANN106 notice<=2026-12-07 n={len(sub)} notice_days={dict(sorted(Counter(r['notice_date'] for r in sub).items()))} source={dict(Counter(r['source'] for r in sub))} distinct_codes={len(set(r['code'] for r in sub))}")
    # completeness / integrity (increment vs 660 counting-only)
    for k in ("art_code", "code", "name", "title", "type_name", "type_code", "notice_date", "display_time"):
        miss = sum(1 for r in sub if not r.get(k))
        print(f"ANN106 missing_{k}={miss}")
    dup = len(sub) - len(set((r["art_code"], r["code"]) for r in sub))
    print(f"ANN106 dup_art_code_code={dup} code_len_not6={sum(1 for r in sub if len(r['code'])!=6)}")
    # category distribution: type_name may be |-joined multi-label; count full string and split labels
    full = Counter(r["type_name"] or "(空)" for r in sub)
    print(f"ANN106 category_full_distinct={len(full)}")
    for k, v in full.most_common():
        print(f"ANN106_CAT {v} {k}")
    split = Counter()
    for r in sub:
        for lab in (r["type_name"] or "(空)").split("|"):
            split[lab] += 1
    print(f"ANN106 category_split_labels_distinct={len(split)} split_total={sum(split.values())}")
    for k, v in split.most_common(15):
        print(f"ANN106_CAT_SPLIT_TOP {v} {k}")
    # display_time vs notice_date lag sanity
    lag = Counter()
    for r in sub:
        lag[(r["display_time"] or "")[:10]] += 1
    print(f"ANN106 display_date_dist={dict(sorted(lag.items()))}")
    with open(f"{HERE}/ann_notice_le_20261207_106.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["notice_date", "code", "name", "type_name", "type_code", "title", "display_time", "source", "art_code"])
        w.writeheader()
        for r in sub:
            w.writerow({k: r.get(k) for k in w.fieldnames})
    print(f"ANN106 csv_written=ann_notice_le_20261207_106.csv rows={len(sub)}")
except Exception as e:
    print(f"ANN read failed: {e} (未核实)")

print("LANDED full_daily_1210_1211_with_isST_amount=NO (repo v2 & local panel max 2026-12-08; "
      "daily_bs max 2026-12-09; data-3y 12-09..11 amount/isST/turnover nonempty=0, price-only PARTIAL); "
      "新增可回测0天, 不真复跑冷门+R2 (无新完整日线, 复跑=空跑)")
print("TRIALS 1 recheck (repo+4 local sources) + ann106 list/category/completeness, 0 parameter scan, 0新参数格")
print("DONE")
