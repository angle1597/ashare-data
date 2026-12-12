"""730 data-landed recheck31: same local sources/caliber as 720 (local files only,
no repo/PAT leg, no push). True-check whether 12-10/11 full daily
(amount/isST/turnover nonempty) landed in local panel / data-3y, and em59
notice+10d testable-window progress. If not landed, do NOT empty-rerun;
independent spot-check of 726 anchors (top2 bench share 80.4% etc),
recomputed from local 726 output.txt WEEK726 rows via independent code path.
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


# independent spot-check 726 anchors from local output.txt WEEK726/GROUP726/DECOMP726
t = open(os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1407/726_posnet_top2/output.txt")).read()
print(f"SPOT726 local_output_chars={len(t)} done726={'DONE726' in t} source=726_posnet_top2/output.txt WEEK726/GROUP726/DECOMP726")
rows=[]
for m in re.finditer(r"WEEK726 (\S+) (\S+) [\d-]+\.\.[\d-]+ n=(\d+) week_net=([+-][\d.]+)% bench=([+-][\d.]+)% week_excess=([+-][\d.]+)% net_over_bench=([\d.]+)", t):
    rows.append(dict(grp=m.group(1),wk=m.group(2),n=int(m.group(3)),net=float(m.group(4)),bench=float(m.group(5)),exc=float(m.group(6)),ratio=float(m.group(7))))
print(f"SPOT726 week_rows={len(rows)} groups={dict(Counter(r['grp'] for r in rows))} net_minus_bench_vs_exc_max_abs_diff={max(abs((r['net']-r['bench'])-r['exc']) for r in rows):.3f}pp ratio_recompute_max_abs_diff={max(abs(r['net']/r['bench']-r['ratio']) for r in rows):.4f}")
def agg(grp,stated):
    rs=[r for r in rows if r['grp']==grp] or [r for r in rows if grp=='posnet3' and r['grp'] in ('top2','rem1')]
    net=np.array([r['net'] for r in rs]);bench=np.array([r['bench'] for r in rs]);exc=np.array([r['exc'] for r in rs])
    print(f"SPOT726 {grp} weeks={len(rs)} events={sum(r['n'] for r in rs)} net_mean={net.mean():+.3f}% net_sum={net.sum():+.3f}pp bench_mean={bench.mean():+.3f}% bench_sum={bench.sum():+.3f}pp exc_mean={exc.mean():+.3f}% exc_sum={exc.sum():+.3f}pp capture={net.sum()/bench.sum():.3f} stated={stated}")
    return net,bench,exc
tn,tb,te=agg('top2',"net+1.969/+3.937 bench+4.543/+9.086 exc-2.575/-5.149 capture0.433 events6")
rn,rb,re_=agg('rem1',"net+1.612 bench+2.214 exc-0.602 capture0.728 events4")
pn,pb,pe=agg('posnet3',"net+1.850/+5.549 bench+3.767/+11.300 exc-1.917/-5.751 capture0.491 events10")
nn,nb,ne=agg('negnet3',"net-4.564/-13.693 bench-2.554/-7.661 exc-2.010/-6.031 capture1.787 events7")
print(f"SPOT726 shares top2_of_posnet bench={tb.sum()/pb.sum()*100:.1f}% stated80.4 net={tn.sum()/pn.sum()*100:.1f}% stated71.0 abs_exc={abs(te.sum())/abs(pe.sum())*100:.1f}% stated89.5")
print(f"SPOT726 decomp top2-rem1 exc_diff={te.mean()-re_.mean():+.3f}pp stated-1.973 net_diff={tn.mean()-rn.mean():+.3f} stated+0.357 bench_diff={tb.mean()-rb.mean():+.3f} stated+2.329 bench_side_share={-(tb.mean()-rb.mean())/(te.mean()-re_.mean())*100:.1f}% stated118.1 net_side_share={(tn.mean()-rn.mean())/(te.mean()-re_.mean())*100:.1f}% stated-18.1 net_ratio={tn.mean()/rn.mean():.3f} stated1.221 bench_ratio={tb.mean()/rb.mean():.3f} stated2.052")
print(f"SPOT726 ratios top2={[round(r['net']/r['bench'],3) for r in rows if r['grp']=='top2']} rem1={[round(r['net']/r['bench'],3) for r in rows if r['grp']=='rem1']} negnet3={sorted(round(r['net']/r['bench'],3) for r in rows if r['grp']=='negnet3')} stated top2[0.426,0.443] rem1[0.728] neg[1.227,1.830,4.749]")
man=re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)",t)
print(f"SPOT726 panel9y_sha_in_726={sorted(set(man))} matches_this_run={set(man)=={shas['panel9y']}}")
print("TRIALS 1 recheck (4 local sources, no repo leg) + em59 window progress aggregate + 1 spot-check(726 WEEK/GROUP/DECOMP anchors), 0 parameter scan, 0新参数格")
print("DONE")
