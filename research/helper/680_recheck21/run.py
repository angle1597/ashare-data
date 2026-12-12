"""680 data-landed recheck21: same sources/caliber as 675. True-check whether
12-10/11 full daily (amount/isST/turnover nonempty) landed in local panel /
data-3y, and em59 notice+10d testable-window progress. If not landed, do NOT
empty-rerun; independent spot-check 671 arithmetic/counts (different from
675's 668) parsed from its existing output.txt via independent code path.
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

# 6) independent spot-check 671 (not 668): arithmetic/counts from its output
try:
    t = open(f"{H1217}/671_dedup2025_resid_events/output.txt").read()
    for m in re.finditer(r"ANCHOR641_TRIAL (\S+) n=(\d+) removed=(\d+)", t):
        n, rem = int(m.group(2)), int(m.group(3))
        print(f"SPOT671 trial={m.group(1)} n+removed={n}+{rem}={n+rem} eq7923={n+rem==7923}")
    seg = {m.group(1): int(m.group(2)) for m in re.finditer(r"SEG(2018-20|2021-23|2024-26) INTERVAL_GE10 n=(\d+)", t)}
    print(f"SPOT671 seg_n={seg} sum={sum(seg.values())} eq_ALL2502={sum(seg.values())==2502}")
    yrs = {int(m.group(1)): int(m.group(2)) for m in re.finditer(r"YEAR(\d{4}) INTERVAL_GE10 n=(\d+)", t)}
    print(f"SPOT671 year_n_sum={sum(yrs.values())} years={sorted(yrs)} eq2502={sum(yrs.values())==2502}")
    m = re.search(r"ALL INTERVAL_GE10 n=2502 net@0\.25%=([+-][\d.]+)% net@0\.5%=([+-][\d.]+)% net@1%=([+-][\d.]+)%", t)
    a, b, c = map(float, m.groups())
    print(f"SPOT671 cost_ladder 0.25-0.5={a-b:.3f}pp 0.5-1.0={b-c:.3f}pp expect 0.250/0.500 ok={abs(a-b-0.25)<0.001 and abs(b-c-0.5)<0.001}")
    m = re.search(r"POSNEG_SPLIT pos_n=(\d+) .*?pos_sum=([+-][\d.]+)pp pos_mean=([+-][\d.]+)% neg_n=(\d+) .*?neg_sum=([+-][\d.]+)pp neg_mean=([+-][\d.]+)% resid_sum=([+-][\d.]+)pp resid_mean=([+-][\d.]+)%", t)
    pn, ps, pm, nn, ns, nm, rs, rm = m.groups()
    pn, nn = int(pn), int(nn); ps, pm, ns, nm, rs, rm = map(float, (ps, pm, ns, nm, rs, rm))
    print(f"SPOT671 posneg n={pn}+{nn}={pn+nn} eq210={pn+nn==210} sum={ps}+({ns})={ps+ns:.3f} stated_resid_sum={rs} ok={abs(ps+ns-rs)<0.001} resid_mean_recomputed={rs/210:.3f} stated={rm} pos_mean_recomputed={ps/pn:.3f} stated={pm} neg_mean_recomputed={ns/nn:.3f} stated={nm}")
    months = [(m.group(1), int(m.group(2)), float(m.group(3))) for m in re.finditer(r"MONTH (\d{4}-\d{2}) sign=\w+ n=(\d+) .*?event_sum=([+-][\d.]+)pp", t)]
    print(f"SPOT671 resid_months={len(months)} month_n_sum={sum(n for _,n,_ in months)} eq210={sum(n for _,n,_ in months)==210} month_sum_pp={sum(s for _,_,s in months):.3f} stated_resid_sum={rs} diff={sum(s for _,_,s in months)-rs:+.3f}pp (rounding)")
    for m in re.finditer(r"RESID_TOP(\d+)_BYSUM stocks=\d+ n=\d+ .*?sum_net=([+-][\d.]+)pp share_resid_sum=([+-][\d.]+)%", t):
        k, s, share = int(m.group(1)), float(m.group(2)), float(m.group(3))
        print(f"SPOT671 top{k}_share recomputed={100*s/rs:.1f}% stated={share}% ok={abs(100*s/rs-share)<0.15}")
    man = re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)", t)
    print(f"SPOT671 panel_sha_in_671={man} matches_this_run={man == [shas['panel9y']]}")
except Exception as e:
    print(f"SPOT671 failed: {e} (未核实)")

print("TRIALS 1 recheck (repo+4 local sources) + em59 window progress aggregate + 1 spot-check(671 arithmetic/counts), 0 parameter scan, 0新参数格")
print("DONE")
