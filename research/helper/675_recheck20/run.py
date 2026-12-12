"""675 data-landed recheck20: same paths/caliber as 670 (repo PAT + panel +
daily_bs footer + data-3y scan + ann parquet). If 12-10/11 full daily landed
-> true rerun due; else: em59 (notice<=2026-12-07, source=em) full category
list + per-row testable-window verdict (notice+10d full?) + independent
spot-check of one 666-670 number (668 funnel/cost-diff/weekly-t arithmetic
parsed from its existing output.txt; no dependence on 671-674).
Window defs stated explicitly: calendar notice+10d; trading notice+10
trading days (weekday projection, holiday calendar 未核实). Observable days
counted per code from data-3y rows after notice_date: complete days =
amount&isST&turnover all nonempty; price days = close nonempty.
Paper only, no push, no HELPER_TODO edit. 0 new params."""
import csv, datetime, gzip, hashlib, json, math, os, re, struct, subprocess, sys
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
GH = f"{W}/custom-connectors/custom.github-pat/bin/gh_pat.py"
H1207 = f"{W}/goals/goal-4/hidden_files/helper-1207"

def footer_col_stats(path, col):
    b = open(path, "rb").read()
    flen = struct.unpack("<I", b[-8:-4])[0]
    foot = b[-8-flen:-8]
    toks = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{4,}", foot)]
    return [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1])
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]

# 1) repo via PAT (same as 670)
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

# 2) local panel + sha (sha cross-checks 666-669 MANIFEST)
pp = f"{W}/18w-work/data/cache_full5_9y.npz"
h = hashlib.sha256()
with open(pp, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
z = np.load(pp, allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]} syms={len(z['syms'])} bytes={os.path.getsize(pp)} sha256={h.hexdigest()}")

# 3) daily_bs footer
p = f"{W}/18w-work/data/daily_bs.parquet"
pairs = footer_col_stats(p, "date")
print(f"DAILY_BS bytes={os.path.getsize(p)} date_max={max(a for a,_ in pairs)} date_min={min(b for _,b in pairs)} row_groups={len(pairs)}")

# 4) ann parquet: em59 set first (codes needed for data-3y per-code scan)
em = []
if os.path.isdir("/tmp/pyarrow_pkg"):
    sys.path.insert(0, "/tmp/pyarrow_pkg")
try:
    import pyarrow.parquet as pq
    ap = f"{W}/.crawl-tmp/run/ann/data/ann_202612.parquet"
    t = pq.read_table(ap)
    rows = t.to_pylist()
    print(f"ANN ann_202612.parquet bytes={os.path.getsize(ap)} rows={len(rows)} cols={t.column_names}")
    print(f"ANN by_notice_day={dict(sorted(Counter(r['notice_date'] for r in rows).items()))}")
    print(f"ANN by_source={dict(Counter(r['source'] for r in rows))}")
    sub = [r for r in rows if r["notice_date"] <= "2026-12-07"]
    print(f"ANN106 n={len(sub)} notice_days={dict(sorted(Counter(r['notice_date'] for r in sub).items()))} source={dict(Counter(r['source'] for r in sub))} distinct_codes={len(set(r['code'] for r in sub))}")
    em = sorted([r for r in sub if r["source"] == "em"],
                key=lambda r: (r["display_time"], r["code"], r["art_code"]))
    print(f"EM59 n={len(em)} distinct_codes={len(set(r['code'] for r in em))} notice_days={dict(sorted(Counter(r['notice_date'] for r in em).items()))} display_date_dist={dict(sorted(Counter(r['display_time'][:10] for r in em).items()))}")
except Exception as e:
    print(f"ANN read failed: {e} (未核实)")
em_codes = set(r["code"] for r in em)

# 5) data-3y scan: daily totals >=12-08 + per-em-code rows after notice
cnt, nonempty = Counter(), defaultdict(Counter)
per_code = defaultdict(dict)  # code -> date -> (complete, price)
with gzip.open(f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            cnt[r["date"]] += 1
            for k in ("amount", "isST", "turnover", "close"):
                if r[k] not in ("", None):
                    nonempty[r["date"]][k] += 1
        if r["code"] in em_codes and r["date"] > "2026-12-07":
            complete = all(r[k] not in ("", None) for k in ("amount", "isST", "turnover"))
            per_code[r["code"]][r["date"]] = (complete, r["close"] not in ("", None))
for d in sorted(cnt):
    print(f"DATA3Y {d} rows={cnt[d]} nonempty_amount={nonempty[d]['amount']} isST={nonempty[d]['isST']} turnover={nonempty[d]['turnover']} close={nonempty[d]['close']}")

landed = (days[-1] >= "2026-12-11" or
          (nonempty.get("2026-12-10", {}).get("isST", 0) > 0 and
           nonempty.get("2026-12-11", {}).get("isST", 0) > 0))
print(f"LANDED full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'} panel_end={days[-1]} data3y_1210_isST_nonempty={nonempty.get('2026-12-10',{}).get('isST',0)} data3y_1211_isST_nonempty={nonempty.get('2026-12-11',{}).get('isST',0)}")

# 6) em59 category list (full, split by |) + full-string list
if em:
    split = Counter(lab for r in em for lab in (r["type_name"] or "(空)").split("|"))
    full = Counter(r["type_name"] or "(空)" for r in em)
    print(f"EM59_CAT split_distinct={len(split)} split_total={sum(split.values())} full_distinct={len(full)} multi_label_rows={sum(1 for r in em if '|' in (r['type_name'] or ''))}")
    for k, v in sorted(split.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"EM59_CAT_SPLIT {v} {k}")
    for k, v in sorted(full.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"EM59_CAT_FULL {v} {k}")

    # 7) per-row testable window: notice+10 calendar / +10 trading (weekday proj)
    def add_weekdays(d0, n):
        d, added = d0, 0
        while added < n:
            d += datetime.timedelta(days=1)
            if d.weekday() < 5:
                added += 1
        return d
    verdicts = Counter()
    for i, r in enumerate(em, 1):
        nd = datetime.date.fromisoformat(r["notice_date"])
        cal_end = nd + datetime.timedelta(days=10)
        trd_end = add_weekdays(nd, 10)
        obs = per_code.get(r["code"], {})
        complete_days = sorted(d for d, (c, _) in obs.items() if c)
        price_days = sorted(d for d, (_, pr) in obs.items() if pr)
        full10 = len(complete_days) >= 10
        verdicts["FULL10" if full10 else "NOT_FULL"] += 1
        print(f"EM59_ROW {i:02d} code={r['code']} name={r['name']} notice={r['notice_date']} "
              f"display={r['display_time']} type_name={r['type_name']} "
              f"notice+10cal={cal_end} notice+10trading_weekdayproj={trd_end} "
              f"complete_days_after_notice={len(complete_days)}{complete_days} "
              f"price_days_after_notice={len(price_days)}{price_days} "
              f"verdict={'FULL10' if full10 else 'NOT_FULL'}")
    print(f"EM59_WINDOW verdicts={dict(verdicts)} (complete=amount&isST&turnover全非空; price=close非空; "
          f"notice+10trading为工作日推算,节假日历未核实; display锚定另见display列,1条display=2026-12-09者窗口更晚)")

# 8) independent spot-check: 668 existing output arithmetic (666-670任一)
try:
    txt = open(f"{H1207}/668_gap_single_weeks/output.txt").read()
    m = re.search(r"FUNNEL gate_open=(\d+) gap_finite=(\d+) low<-3%=(\d+) body-3~\+3%=(\d+) high>3%=(\d+) nan=(\d+)", txt)
    gate, finite, low, body, high, nan = map(int, m.groups())
    print(f"SPOT668 funnel gate={gate} low+body+high={low}+{body}+{high}={low+body+high} nan={nan} sum_ok={low+body+high+nan==gate==finite}")
    for cm in re.finditer(r"COST cost=([\d.]+)% high_net=([+-]?[\d.]+)% body_net=([+-]?[\d.]+)% diff=([+-]?[\d.]+)pp", txt):
        c, hn, bn, diff = map(float, cm.groups())
        print(f"SPOT668 cost={c}% high-body={hn-bn:.3f}pp stated_diff={diff}pp ok={abs(hn-bn-diff)<0.001}")
    m = re.search(r"WEEKLY_PAIRED_DIFF weeks_paired=(\d+) mean=(-?[\d.]+)pp med=(-?[\d.]+)pp sd=([\d.]+)pp neg_weeks=(\d+)/(\d+) t=(-?[\d.]+)", txt)
    wk, mean, med, sd, neg, wk2, t_stated = m.groups()
    t_re = float(mean) / (float(sd) / math.sqrt(int(wk)))
    print(f"SPOT668 weekly weeks={wk} mean={mean}pp sd={sd}pp t_recomputed={t_re:.3f} t_stated={t_stated} neg={neg}/{wk2} neg_pct={100*int(neg)/int(wk2):.1f}")
    man = re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)", txt)
    print(f"SPOT668 panel_sha_in_668={man} matches_this_run={man == [h.hexdigest()]}")
except Exception as e:
    print(f"SPOT668 failed: {e} (未核实)")

print("TRIALS 1 recheck (repo+4 local sources) + em59 category/window per-row + 1 spot-check(668 arithmetic), 0 parameter scan, 0新参数格")
print("DONE")
