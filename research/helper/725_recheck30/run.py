"""725 data-landed recheck30: same local sources/caliber as 720 (local files only,
no repo/PAT leg, no push). True-check whether 12-10/11 full daily
(amount/isST/turnover nonempty) landed in local panel / data-3y, and em59
notice+10d testable-window progress. If not landed, do NOT empty-rerun;
independent spot-check of 716 anchors (posnet3 bench_mean +3.767% etc),
recomputed from local 716 output.txt WEEK716 rows via independent code path.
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

# independent spot-check 716 anchors from local output.txt WEEK716 rows
t = open(f"{H1347}/716_rest6_posnet/output.txt").read()
print(f"SPOT716 local_output_chars={len(t)} done716={'DONE716' in t} source=716_rest6_posnet/output.txt WEEK716/GROUP716/DECOMP716/CONTRAST716/DROP716/EVENT716")
rows = []
for m in re.finditer(r"WEEK716 (\S+) seq=\d+/27 [\d-]+\.\.[\d-]+ primary_month=([\d-]+) n=(\d+) type=(\S+) week_net=([+-][\d.]+)% bench=([+-][\d.]+)% week_excess=([+-][\d.]+)% net_minus_bench_check=([+-][\d.]+)% net_over_bench=([\d.]+) share_rest6_abs_exc_sum=([\d.]+)%", t):
    rows.append(dict(wk=m.group(1), month=m.group(2), n=int(m.group(3)), typ=m.group(4),
                     net=float(m.group(5)), bench=float(m.group(6)), exc=float(m.group(7)),
                     chk=float(m.group(8)), ratio=float(m.group(9)), share=float(m.group(10))))
pos = [r for r in rows if r["net"] > 0]; neg = [r for r in rows if r["net"] < 0]
def agg(rs, label, stated):
    net = np.array([r["net"] for r in rs]); bench = np.array([r["bench"] for r in rs]); exc = np.array([r["exc"] for r in rs])
    print(f"SPOT716 {label} weeks={len(rs)} events={sum(r['n'] for r in rs)} wks={sorted(r['wk'] for r in rs)} net_mean={net.mean():+.3f}% net_sum={net.sum():+.3f}pp bench_mean={bench.mean():+.3f}% bench_sum={bench.sum():+.3f}pp exc_mean={exc.mean():+.3f}% exc_med={np.median(exc):+.3f}% exc_sum={exc.sum():+.3f}pp share_abs={np.abs(exc).sum()/np.abs(np.array([r['exc'] for r in rows])).sum()*100:.1f}% stated={stated}")
    return net, bench, exc
print(f"SPOT716 week_rows={len(rows)} posnet={len(pos)} negnet={len(neg)} net_minus_bench_vs_exc_max_abs_diff={max(abs((r['net']-r['bench'])-r['exc']) for r in rows):.3f}pp chk_vs_exc_max={max(abs(r['chk']-r['exc']) for r in rows):.3f}pp")
pn, pb, pe = agg(pos, "posnet3", "net+1.850/+5.549 bench+3.767/+11.300 exc-1.917/-5.751 share48.8 events10")
nn, nb, ne = agg(neg, "negnet3", "net-4.564/-13.693 bench-2.554/-7.661 exc-2.010/-6.031 share51.2 events7")
an, ab, ae = agg(rows, "rest6", "net-1.357/-8.144 bench+0.606/+3.639 exc-1.964/-11.782 events17")
print(f"SPOT716 ordering pos_bench_gt_net_gt0={sum(1 for r in pos if r['bench']>r['net']>0)}/3 stated=3/3 neg_net_lt_bench_lt0={sum(1 for r in neg if r['net']<r['bench']<0)}/3 stated=3/3 ratios_pos={[r['ratio'] for r in pos]} ratio_recompute={[round(r['net']/r['bench'],3) for r in pos]}")
print(f"SPOT716 contrast exc_mean_diff={pe.mean()-ne.mean():+.3f}pp stated=+0.093 net_mean_diff={pn.mean()-nn.mean():+.3f}pp stated=+6.414 bench_mean_diff={pb.mean()-nb.mean():+.3f}pp stated=+6.320 decomp_pos_net_minus_bench={pn.mean()-pb.mean():+.3f}% vs exc_mean={pe.mean():+.3f}% decomp_neg={nn.mean()-nb.mean():+.3f}% vs {ne.mean():+.3f}%")
for label, rs, stated in [("posnet_drop_deepest", pos, "deepest2026-W01 left_exc-1.416 left_net+1.692 left_bench+3.109"),
                          ("negnet_drop_deepest", neg, "deepest2025-W38 left_exc-1.409 left_net-4.811 left_bench-3.402")]:
    deep = min(rs, key=lambda r: r["exc"]); left = [r for r in rs if r is not deep]
    print(f"SPOT716 {label} deepest={deep['wk']} exc={deep['exc']:+.3f}% left_exc_mean={np.mean([r['exc'] for r in left]):+.3f}% left_net_mean={np.mean([r['net'] for r in left]):+.3f}% left_bench_mean={np.mean([r['bench'] for r in left]):+.3f}% stated={stated}")
# EVENT716 cost ladder / sign-cross arithmetic (stated lines, internal consistency)
for name in ("posnet3", "negnet3", "rest6"):
    m = re.search(rf"EVENT716 {name} events=(\d+) exc_mean=([+-][\d.]+)% exc_med=([+-][\d.]+)% net_mean@0\.25%=([+-][\d.]+)% @0\.5%=([+-][\d.]+)% @1%=([+-][\d.]+)% win@0\.5%=([\d.]+)% bench_mean=([+-][\d.]+)% events_net_pos_exc_neg=(\d+)/(\d+) events_net_pos_exc_pos=(\d+)/\d+ events_net_neg_exc_neg=(\d+)/\d+ events_net_neg_exc_pos=(\d+)/\d+", t)
    ev, eexc, n25, n50, n100, win, ebench = int(m.group(1)), float(m.group(2)), float(m.group(4)), float(m.group(5)), float(m.group(6)), float(m.group(7)), float(m.group(8))
    cross = [int(m.group(i)) for i in (9, 11, 12, 13)]
    print(f"SPOT716 event_{name} events={ev} ladder_diffs 0.25to0.5={n25-n50:+.3f}pp 0.5to1={n100-n50:+.3f}pp net50_minus_bench={n50-ebench:+.3f}pp vs exc_mean={eexc:+.3f} diff={abs((n50-ebench)-eexc):.3f}pp win={win}% implied={win/100*ev:.2f} cross_sum={sum(cross)} cross={cross}")
man = re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)", t)
print(f"SPOT716 panel9y_sha_in_716={sorted(set(man))} matches_this_run={set(man)=={shas['panel9y']}}")
print("TRIALS 1 recheck (4 local sources, no repo leg) + em59 window progress aggregate + 1 spot-check(716 WEEK/GROUP/DECOMP/CONTRAST/DROP/EVENT anchors), 0 parameter scan, 0新参数格")
print("DONE")
