"""715 data-landed recheck28: same sources/caliber as 710/705/700. True-check whether
12-10/11 full daily (amount/isST/turnover nonempty) landed in local panel /
data-3y, and em59 notice+10d testable-window progress. If not landed, do NOT
empty-rerun; independent spot-check 711 arithmetic parsed from its repo output.txt
(711-714 delivered this round; spot-check 711) via independent code path.
em59 row set anchored on 675 EM59_ROW lines (ann parquet bytes compared;
pyarrow unavailable this run, so ann content itself = 未核实 beyond bytes),
per-code observable days re-scanned from data-3y. Paper only, 0 new params.
403/429: record and stop that leg, no bypass."""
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


# 6) independent spot-check 711 (parse repo output.txt WEEK711/GROUP711 lines, recompute)
try:
    r3=subprocess.run(["python3",GH,"get-file","angle1597","ashare-data","research/helper/711_low_n_rest6/output.txt"],capture_output=True,text=True,timeout=60)
    st3=json.loads(r3.stdout).get("status") if r3.stdout.strip().startswith("{") else None
    if st3 in (403,429):
        print("SPOT711 check stopped: 403/429 recorded, no bypass (未核实)")
    else:
        t=json.loads(r3.stdout)["content"]
        print(f"SPOT711 repo_output_chars={len(t)}")
        rows=[]
        for m in re.finditer(r"WEEK711_REST6_DEEP_RANK rank=(\d+)/6 (\S+) .*? n=(\d+) week_excess=([+-][\d.]+)% week_net=([+-][\d.]+)% bench=([+-][\d.]+)% share_rest6_abs_sum=([\d.]+)%",t):
            rows.append(dict(rank=int(m.group(1)),wk=m.group(2),n=int(m.group(3)),exc=float(m.group(4)),net=float(m.group(5)),bench=float(m.group(6)),share=float(m.group(7))))
        exc=np.array([r['exc'] for r in rows]); ns=np.array([r['n'] for r in rows])
        print(f"SPOT711 rest6_rows={len(rows)} weeks={[r['wk'] for r in rows]} events={int(ns.sum())} stated=17 pos_weeks={int((exc>0).sum())}/6")
        print(f"SPOT711 rest6 exc_mean={exc.mean():.3f}% stated=-1.964 exc_med={np.median(exc):.3f}% stated=-1.993 exc_sum={exc.sum():.3f}pp stated=-11.782 exc_min={exc.min():.3f} exc_max={exc.max():.3f}")
        shares=np.abs(exc)/np.abs(exc).sum()*100
        print(f"SPOT711 share_recompute={[round(float(x),1) for x in shares]} stated={[r['share'] for r in rows]} max_abs_diff_pp={float(np.max(np.abs(shares-np.array([r['share'] for r in rows])))):.3f}")
        print(f"SPOT711 net_minus_bench_vs_exc_max_abs_diff={float(np.max(np.abs(np.array([r['net']-r['bench'] for r in rows])-exc))):.3f}pp (rounded inputs)")
        loo=[float(np.mean(np.delete(exc,i))) for i in range(len(exc))]
        print(f"SPOT711 loo_means={[round(x,3) for x in loo]} loo_range={min(loo):.3f}..{max(loo):.3f} stated=-2.236..-1.714 all_neg={all(x<0 for x in loo)}")
        tie=[]
        for m in re.finditer(r"WEEK711_TIE8_DEEP_RANK (\S+) .*? n=(\d+) week_excess=([+-][\d.]+)%",t):
            tie.append((m.group(1),int(m.group(2)),float(m.group(3))))
        te=np.array([x[2] for x in tie])
        print(f"SPOT711 tie8_rows={len(tie)} events={sum(x[1] for x in tie)} stated=24 pos={int((te>0).sum())}/8 exc_mean={te.mean():.3f}% stated=-2.603 exc_med={np.median(te):.3f}% stated=-2.189 exc_sum={te.sum():.3f}pp stated=-20.825")
        man=re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)",t)
        print(f"SPOT711 panel9y_sha_in_711={sorted(set(man))} matches_this_run={set(man)=={shas['panel9y']}}")
        print(f"SPOT711 done711={'DONE711' in t} trials0={'0' in t and 'TRIALS' in t}")
except Exception as ex:
    print(f"SPOT711 failed: {ex} (未核实)")
print("TRIALS 1 recheck (repo+4 local sources) + em59 window progress aggregate + 1 spot-check(711 repo output lines), 0 parameter scan, 0新参数格")
print("DONE")
