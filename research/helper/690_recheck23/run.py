"""690 data-landed recheck23: same sources/caliber as 685/680/675. True-check whether
12-10/11 full daily (amount/isST/turnover nonempty) landed in local panel /
data-3y, and em59 notice+10d testable-window progress. If not landed, do NOT
empty-rerun; independent spot-check 682 arithmetic/counts parsed from its existing output.txt via independent code path.
em59 row set anchored on 675 EM59_ROW lines (ann parquet bytes compared;
pyarrow unavailable this run, so ann content itself = 未核实 beyond bytes),
per-code observable days re-scanned from data-3y. Paper only, no repo push,
0 new params. 403/429: record and stop that leg, no bypass."""
import csv, datetime, gzip, hashlib, json, os, re, struct, subprocess
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
GH = f"{W}/custom-connectors/custom.github-pat/bin/gh_pat.py"
H1217 = f"{W}/goals/goal-4/hidden_files/helper-1217"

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
    pairs = [(toks[i+1], toks[i+2]) for i in range(len(toks)-2) if toks[i] == col
             and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+1])
             and re.fullmatch(r"\d{4}-\d{2}-\d{2}", toks[i+2])]
    return pairs

# 1) repo via PAT read-only (403/429 -> record, stop leg)
try:
    r = subprocess.run(["python3", GH, "get-repo", "angle1597", "ashare-data"],
                       capture_output=True, text=True, timeout=60)
    blob = (r.stdout or "") + (r.stderr or "")
    if "403" in blob or "429" in blob:
        print("REPO check stopped: 403/429 recorded, no bypass (未核实)")
    else:
        repo = json.loads(r.stdout)["payload"]
        print(f"REPO angle1597/ashare-data pushed_at={repo['pushed_at']} updated_at={repo['updated_at']} size_kb={repo['size']}")
        r2 = subprocess.run(["python3", GH, "get-file", "angle1597", "ashare-data",
                             "research/data/v2/README.md"],
                            capture_output=True, text=True, timeout=60)
        blob2 = (r2.stdout or "") + (r2.stderr or "")
        if "403" in blob2 or "429" in blob2:
            print("REPO_V2 check stopped: 403/429 recorded, no bypass (未核实)")
        else:
            for line in json.loads(r2.stdout)["content"].splitlines():
                if re.search(r"cache_full5_(9y|v2)\.npz \|", line):
                    print("REPO_V2", line.strip())
except Exception as e:
    print(f"REPO check failed: {e} (未核实)")

# 2) manifest + panel + daily_bs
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
print(f"ANN bytes={os.path.getsize(files['ann202612'])} bytes_in_675=279843 same_bytes={os.path.getsize(files['ann202612'])==279843} (content re-read 未核实: pyarrow unavailable)")

# 3) em59 anchor rows from 675 output (code/name/notice/display/type)
em = []
try:
    txt675 = open(f"{H1217}/675_recheck20/output.txt").read()
    for m in re.finditer(r"EM59_ROW (\d+) code=(\d+) name=(\S+) notice=([\d-]+) display=([\d-]+ [\d:]+) type_name=(\S+)", txt675):
        em.append(dict(idx=int(m.group(1)), code=m.group(2), name=m.group(3),
                       notice=m.group(4), display=m.group(5), type=m.group(6)))
    print(f"EM59_ANCHOR rows_parsed_from_675={len(em)} distinct_codes={len(set(r['code'] for r in em))} notice_days={dict(Counter(r['notice'] for r in em))}")
except Exception as e:
    print(f"EM59_ANCHOR failed: {e} (未核实)")
em_codes = set(r["code"] for r in em)

# 4) data-3y scan: totals >=12-08 + per-em-code days after notice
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
print(f"LANDED full_daily_1210_1211_with_isST_amount={'YES' if landed else 'NO'} panel_end={days[-1]} data3y_1210_isST_nonempty={nonempty.get('2026-12-10',{}).get('isST',0)} data3y_1211_isST_nonempty={nonempty.get('2026-12-11',{}).get('isST',0)} data3y_1210_amount_nonempty={nonempty.get('2026-12-10',{}).get('amount',0)} data3y_1211_amount_nonempty={nonempty.get('2026-12-11',{}).get('amount',0)}")

# 5) em59 window progress (aggregate; exceptions listed)
def add_weekdays(d0, n):
    d, added = d0, 0
    while added < n:
        d += datetime.timedelta(days=1)
        if d.weekday() < 5:
            added += 1
    return d
if em:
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
    print(f"EM59_PROGRESS modal_complete_days=1 remaining_complete_days_to_10={10-1} modal_price_days=4 remaining_price_days_to_10={10-4} earliest_full_window_needs_complete_daily_through={add_weekdays(nd,10)} (weekday proj, 未核实节假日)")


# 6) independent spot-check 682: arithmetic/counts from its output lines
try:
    t682=open(f"{W}/goals/goal-4/hidden_files/helper-20261212-1237/682_w4_tail_perm_robust/output.txt").read()
    def grab(pat):
        m=re.search(pat,t682); return m.groups() if m else None
    fa=[int(x) for x in grab(r"FUNNEL adj lu_prev=(\d+) no_lu_prev2=(\d+) main_valid_nonST_price3=(\d+) rp60_le05=(\d+) open_band_9697=(\d+)")]
    fp=[int(x) for x in grab(r"FUNNEL preclose_raw lu_prev=(\d+) no_lu_prev2=(\d+) main_valid_nonST_price3=(\d+) rp60_le05=(\d+) open_band_9697=(\d+)")]
    print(f"SPOT682 funnel_adj={fa} monotone={fa==sorted(fa,reverse=True)} funnel_pre={fp} monotone={fp==sorted(fp,reverse=True)}")
    s=grab(r"SETS adj=(\d+) preclose_excl_first=(\d+) adj_subset_pre=(\w+) extra=(\d+) adj_only=(\d+)")
    print(f"SPOT682 sets adj={s[0]} pre_excl={s[1]} subset={s[2]} extra={s[3]} diff_check={int(s[1])-int(s[0])==int(s[3])} adj_only={s[4]} first_excluded_check={fp[-1]-5==int(s[1])}")
    g=[int(x) for x in grab(r"distinct_signal_days=(\d+) gate_on_events=(\d+) gate_off_events=(\d+) gate_on_signal_days=(\d+) gate_off_signal_days=(\d+)")]
    print(f"SPOT682 gate distinct_days={g[0]} on+off_events={g[1]+g[2]} eq_adj220={g[1]+g[2]==220} on+off_days={g[3]+g[4]} eq_distinct={g[3]+g[4]==g[0]}")
    b=grab(r"RECENT2024-26_BEST5 .*sum_pp=\+([\d.]+) share_of_seg_sum=([\d.]+)% seg_days=(\d+) seg_dayEW=\+([\d.]+)%")
    seg_sum=float(b[2])*float(b[3]); share=100*float(b[0])/seg_sum
    print(f"SPOT682 recent_best5 sum_pp=+{b[0]} seg_days={b[2]} seg_dayEW=+{b[3]}% seg_sum_recomputed={seg_sum:.4f}pp share_recomputed={share:.2f}% stated_share={b[1]}%")
    r=grab(r"RECENT2024-26_REST days=(\d+) dayEW=([+-][\d.]+)%")
    rest_sum=int(r[0])*float(r[1]); tot=float(b[0])+rest_sum
    print(f"SPOT682 recent_rest days={r[0]} dayEW={r[1]}% rest_sum={rest_sum:.4f}pp best5+rest={tot:.4f}pp vs_seg_sum={seg_sum:.4f}pp diff={tot-seg_sum:+.4f}pp days_check={5+int(r[0])==int(b[2])}")
    man=re.findall(r"FILE daily_bs\.parquet .*sha256=([0-9a-f]+)",t682)
    print(f"SPOT682 daily_bs_sha_in_682={man} matches_this_run={man==[shas['daily_bs']]}")
except Exception as e:
    print(f"SPOT682 failed: {e} (未核实)")
print("TRIALS 1 recheck (repo+4 local sources) + em59 window progress aggregate + 1 spot-check(682 arithmetic/counts), 0 parameter scan, 0新参数格")
print("DONE")
