"""740 data-landed recheck33: same local sources/caliber as 720 (local files only,
no repo/PAT leg, no push). True-check whether 12-10/11 full daily
(amount/isST/turnover nonempty) landed in local panel / data-3y, and em59
notice+10d testable-window progress. If not landed, do NOT empty-rerun;
independent spot-check of 739 anchors, recomputed from local 739 output.txt SORT739 line via independent code path.
em59 row set anchored on 675 EM59_ROW lines (ann parquet bytes compared;
ann content itself = 未核实 beyond bytes/sha). Paper only, 0 new params."""
import csv, datetime, gzip, hashlib, os, re, struct
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
H1217 = f"{W}/goals/goal-4/hidden_files/helper-1217"
H1347 = f"{W}/goals/goal-4/hidden_files/helper-20261212-1347"

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def footer_date_range(path, col="date"):
    b = open(path, "rb").read()
    flen = struct.unpack("<I", b[-8:-4])[0]
    foot = b[-8-flen:-8]
    toks = [m.group().decode() for m in re.finditer(rb"[\x20-\x7e]{4,}", foot)]
    return [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1])
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]

files = {
    "panel9y": f"{W}/18w-work/data/cache_full5_9y.npz",
    "daily_bs": f"{W}/18w-work/data/daily_bs.parquet",
    "data3y": f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
    "ann202612": f"{W}/.crawl-tmp/run/ann/data/ann_202612.parquet",
}
shas = {}
for k, p in files.items():
    shas[k] = sha(p)
    print(f"MANIFEST {k} path={p} bytes={os.path.getsize(p)} sha256={shas[k]}")
z = np.load(files["panel9y"], allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]} syms={len(z['syms'])}")
pairs = footer_date_range(files["daily_bs"])
print(f"DAILY_BS date_max={max(a for a,_ in pairs)} date_min={min(b for _,b in pairs)} row_groups={len(pairs)}")
print(f"ANN bytes={os.path.getsize(files['ann202612'])} bytes_in_675=279843 same_bytes={os.path.getsize(files['ann202612'])==279843} (content re-read 未核实)")

em = []
txt675 = open(f"{H1217}/675_recheck20/output.txt").read()
for m in re.finditer(r"EM59_ROW (\d+) code=(\d+) name=(\S+) notice=([\d-]+) display=([\d-]+ [\d:]+) type_name=(\S+)", txt675):
    em.append(dict(idx=int(m.group(1)), code=m.group(2), name=m.group(3),
                   notice=m.group(4), display=m.group(5), type=m.group(6)))
print(f"EM59_ANCHOR rows_parsed_from_675={len(em)} distinct_codes={len(set(r['code'] for r in em))} notice_days={dict(Counter(r['notice'] for r in em))}")
em_codes = set(r["code"] for r in em)

cnt, nonempty = Counter(), defaultdict(Counter)
per_code = defaultdict(dict)
with gzip.open(files["data3y"], "rt") as f:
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
print(f"FUNNEL sources=4 panel_end={days[-1]} daily_bs_max={max(a for a,_ in pairs)} data3y_dates_ge1208={sorted(cnt)} em59_rows={len(em)} em59_codes={len(em_codes)}")
landed = (days[-1] >= "2026-12-11" or
          (nonempty.get("2026-12-10", {}).get("isST", 0) > 0 and
           nonempty.get("2026-12-11", {}).get("isST", 0) > 0))
print(f"LANDED full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'} panel_end={days[-1]} data3y_1210_isST_nonempty={nonempty.get('2026-12-10',{}).get('isST',0)} data3y_1211_isST_nonempty={nonempty.get('2026-12-11',{}).get('isST',0)} data3y_1210_amount_nonempty={nonempty.get('2026-12-10',{}).get('amount',0)} data3y_1211_amount_nonempty={nonempty.get('2026-12-11',{}).get('amount',0)} data3y_1210_turnover_nonempty={nonempty.get('2026-12-10',{}).get('turnover',0)} data3y_1211_turnover_nonempty={nonempty.get('2026-12-11',{}).get('turnover',0)}")

def add_weekdays(d0, n):
    d, added = d0, 0
    while added < n:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            added += 1
    return d
nd = datetime.date.fromisoformat(em[0]["notice"])
print(f"EM59_WINDOW notice={nd} notice+10cal={nd+datetime.timedelta(days=10)} notice+10trading_weekdayproj={add_weekdays(nd,10)} (holiday calendar 未核实)")
comp_dist, price_dist, verdicts = Counter(), Counter(), Counter()
for r in em:
    obs = per_code.get(r["code"], {})
    cd = sorted(d for d, (c, _) in obs.items() if c)
    pd_ = sorted(d for d, (_, pr) in obs.items() if pr)
    comp_dist[len(cd)] += 1; price_dist[len(pd_)] += 1
    verdicts["FULL10" if len(cd) >= 10 else "NOT_FULL"] += 1
    if len(cd) != 1 or len(pd_) != 4:
        print(f"EM59_EXCEPTION row={r['idx']:02d} code={r['code']} name={r['name']} complete_days={len(cd)}{cd} price_days={len(pd_)}{pd_}")
print(f"EM59_PROGRESS verdicts={dict(verdicts)} complete_days_dist={dict(sorted(comp_dist.items()))} price_days_dist={dict(sorted(price_dist.items()))}")
modal_c = comp_dist.most_common(1)[0][0]; modal_p = price_dist.most_common(1)[0][0]
print(f"EM59_PROGRESS modal_complete_days={modal_c} remaining_complete_days_to_10={10-modal_c} modal_price_days={modal_p} remaining_price_days_to_10={10-modal_p} earliest_full_window_needs_complete_daily_through={add_weekdays(nd,10)} (weekday proj, 未核实节假日)")
# independent spot-check 739 anchors from local output.txt SORT739/STEP739 lines
import ast, math
t = open(os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1427/739_drought_peak0/output.txt")).read()
print(f"SPOT739 local_output_chars={len(t)} done739={'DONE739' in t} source=739_drought_peak0/output.txt SORT739")
m = re.search(r"SORT739 dist0_asc=(\[.*\])", t)
rows = ast.literal_eval(m.group(1))
print(f"SPOT739 rows={len(rows)} years={[r[0] for r in rows]}")
dists = [r[1] for r in rows]
assert dists == sorted(dists)
steps = [(rows[i][0], rows[i+1][0], dists[i+1]-dists[i], dists[i+1]/dists[i]) for i in range(len(rows)-1)]
for y0,y1,g,r in steps:
    print(f"SPOT739 step {y0}->{y1} gap={g:.4f}pp ratio={r:.3f}")
ratios = sorted((s[3] for s in steps), reverse=True)
gaps = sorted((s[2] for s in steps), reverse=True)
print(f"SPOT739 max_ratio={ratios[0]:.3f} stated23.072 second_max_ratio={ratios[1]:.3f} stated2.168 first_over_second={ratios[0]/ratios[1]:.3f} stated10.644")
print(f"SPOT739 max_gap={gaps[0]:.4f}pp stated2.7797 first_gap={steps[0][2]:.4f}pp stated0.5231 gap_rank_desc={gaps.index(steps[0][2])+1}of7 stated5of7")
# leave-2021-out: first step becomes 2025->2023
print(f"SPOT739 leave2021out_first_ratio={dists[2]/dists[1]:.3f} stated2.168 nearest_after_removal={rows[1][0]} dist={dists[1]:.4f}")
# anchor 734 ratio from 4dp peaks
print(f"SPOT739 ratio_2025_over_2021={0.5468/0.0237:.3f} stated23.072 anchor_unrounded23.059 diff={0.5468/0.0237-23.059:+.3f}")
assert abs(ratios[0]-23.072)<0.001 and abs(ratios[1]-2.168)<0.001 and abs(gaps[0]-2.7797)<0.0001
print("TRIALS 1 recheck (4 local sources) + em59 window progress aggregate + 1 spot-check(739 SORT739 anchors), 0 parameter scan, 0新参数格")
print("DONE")
