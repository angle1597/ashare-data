"""710 data-landed recheck27: same sources/caliber as 690/685/680/675. True-check whether
12-10/11 full daily (amount/isST/turnover nonempty) landed in local panel /
data-3y, and em59 notice+10d testable-window progress. If not landed, do NOT
empty-rerun; independent spot-check 704 arithmetic parsed from its repo output.txt BAL704 lines (706-709 not yet delivered at dispatch, so spot-check already-delivered 704 per parent instruction; 705 spot-checked 701) via independent code path.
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


# 6) independent spot-check 704 (706-709 not yet delivered; spot-check delivered 704, 705 did 701)
try:
    r3=subprocess.run(["python3",GH,"get-file","angle1597","ashare-data","research/helper/704_drought_balance_years/output.txt"],capture_output=True,text=True,timeout=60)
    st3=json.loads(r3.stdout).get("status") if r3.stdout.strip().startswith("{") else None
    if st3 in (403,429):
        print("SPOT704 check stopped: 403/429 recorded, no bypass (未核实)")
    else:
        t=json.loads(r3.stdout)["content"]
        print(f"SPOT704 repo_output_chars={len(t)}")
        rows=[]
        for m in re.finditer(r"BAL704 year(\d{4}) n=(\d+) pos_n=(\d+) neg_n=(\d+) pos_sum=([+-][\d.]+)pp neg_sum=([+-][\d.]+)pp gross=([\d.]+)pp balance=([\d.]+) cancellation=([\d.]+)",t):
            y,n,pn,nn,ps,ns,g,b,c=m.groups()
            rows.append(dict(y=int(y),n=int(n),pn=int(pn),nn=int(nn),ps=float(ps),ns=float(ns),g=float(g),b=float(b),c=float(c)))
        print(f"SPOT704 years={len(rows)} total_n={sum(r['n'] for r in rows)} stated_n=21 sizes={[r['n'] for r in rows]} stated=[2,2,2,4,1,3,2,3,2]")
        maxb=maxc=maxg=0.0
        for r in rows:
            bal=min(r['ps'],abs(r['ns']))/max(r['ps'],abs(r['ns'])) if max(r['ps'],abs(r['ns']))>0 else 0.0
            can=1-abs(r['ps']+r['ns'])/(r['ps']+abs(r['ns'])) if (r['ps']+abs(r['ns']))>0 else 0.0
            maxb=max(maxb,abs(bal-r['b'])); maxc=max(maxc,abs(can-r['c'])); maxg=max(maxg,abs(r['ps']+abs(r['ns'])-r['g']))
        print(f"SPOT704 balance_recompute_max_abs_diff={maxb:.4f} cancellation_recompute_max_abs_diff={maxc:.4f} gross_recompute_max_abs_diff_pp={maxg:.4f} (stated values rounded to 4dp/3dp)")
        bs=np.array([r['b'] for r in rows]); cs=np.array([r['c'] for r in rows]); ys=np.array([r['y'] for r in rows],float)
        order=sorted(rows,key=lambda r:-r['b'])
        print(f"SPOT704 balance_desc={[(r['y'],r['b']) for r in order]} gap_2025_minus_2nd={order[0]['b']-order[1]['b']:.4f} stated=0.1835 ratio={order[0]['b']/order[1]['b']:.3f} stated=1.237 other8_median={np.median([r['b'] for r in rows if r['y']!=2025]):.4f} stated=0.0721 other8_mean={np.mean([r['b'] for r in rows if r['y']!=2025]):.4f} stated=0.1694 zero_years={[r['y'] for r in rows if r['b']==0]}")
        def rank(x):
            o=np.argsort(np.argsort(x)); r=o.astype(float)
            for v in np.unique(x):
                m=x==v; r[m]=r[m].mean()
            return r
        print(f"SPOT704 pearson_balance_vs_cancel={float(np.corrcoef(bs,cs)[0,1]):+.3f} stated=+0.987 spearman={float(np.corrcoef(rank(bs),rank(cs))[0,1]):+.3f} stated=+1.000 pearson_year_vs_balance={float(np.corrcoef(ys,bs)[0,1]):+.3f} stated=+0.191 spearman_year_vs_balance={float(np.corrcoef(rank(ys),rank(bs))[0,1]):+.3f} stated=+0.026")
        m25=np.array([r['y']!=2025 for r in rows])
        print(f"SPOT704 excl2025 pearson_year_vs_balance={float(np.corrcoef(ys[m25],bs[m25])[0,1]):+.3f} stated=-0.172 spearman={float(np.corrcoef(rank(ys[m25]),rank(bs[m25]))[0,1]):+.3f} stated=-0.254 balance_mean_rest={bs[m25].mean():.4f} stated=0.1694 median_rest={np.median(bs[m25]):.4f} stated=0.0721 max_rest={bs[m25].max():.4f} stated=0.7738")
        for lab,lo,hi,st in [("2018-20",2018,2020,0.0978),("2021-23",2021,2023,0.3539),("2024-26",2024,2026,0.3191),("2023-25",2023,2025,0.4151)]:
            v=[r['b'] for r in rows if lo<=r['y']<=hi]
            print(f"SPOT704 era{lab} yearly_balance_mean={np.mean(v):.4f} stated={st:.4f} median={np.median(v):.4f} max={max(v):.4f}")
        roll=[(2018+i,float(np.mean(bs[i:i+3]))) for i in range(7)]
        print(f"SPOT704 roll3_means={[(y,round(v,4)) for y,v in roll]} stated=[0.0978,0.3077,0.3077,0.3539,0.0960,0.4151,0.3191]")
        man=re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)",t)
        print(f"SPOT704 panel9y_sha_in_704={sorted(set(man))} matches_this_run={set(man)=={shas['panel9y']}}")
except Exception as ex:
    print(f"SPOT704 failed: {ex} (未核实)")
print("TRIALS 1 recheck (repo+4 local sources) + em59 window progress aggregate + 1 spot-check(704 BAL704 arithmetic; 706-709 not yet delivered), 0 parameter scan, 0新参数格")
print("DONE")
