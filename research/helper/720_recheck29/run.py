"""720 data-landed recheck29: same local sources/caliber as 715 (local files only,
no repo/PAT leg this run). True-check whether 12-10/11 full daily
(amount/isST/turnover nonempty) landed in local panel / data-3y, and em59
notice+10d testable-window progress. If not landed, do NOT empty-rerun;
independent spot-check of 711 key numbers NOT covered by 715 (BREADTH711
effective weeks / deeper counts / shares, GROUP711 bench+net means,
CONTRAST711 diffs, DROP two-deepest, EVENT711 cost ladder/win count,
lift_pp sign convention), recomputed from local 711 output.txt weekly rows
via independent code path. 716-719 not present locally at run time, so the
spot-check target is 711 per task fallback. em59 row set anchored on 675
EM59_ROW lines (ann parquet bytes compared; ann content itself = 未核实
beyond bytes/sha). Paper only, 0 new params."""
import csv, datetime, gzip, hashlib, os, re, struct
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
H1217 = f"{W}/goals/goal-4/hidden_files/helper-1217"
H1337 = f"{W}/goals/goal-4/hidden_files/helper-1337"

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

# 1) manifest + panel + daily_bs (local only)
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

# 2) em59 anchor rows from 675 output
em = []
txt675 = open(f"{H1217}/675_recheck20/output.txt").read()
for m in re.finditer(r"EM59_ROW (\d+) code=(\d+) name=(\S+) notice=([\d-]+) display=([\d-]+ [\d:]+) type_name=(\S+)", txt675):
    em.append(dict(idx=int(m.group(1)), code=m.group(2), name=m.group(3),
                   notice=m.group(4), display=m.group(5), type=m.group(6)))
print(f"EM59_ANCHOR rows_parsed_from_675={len(em)} distinct_codes={len(set(r['code'] for r in em))} notice_days={dict(Counter(r['notice'] for r in em))}")
em_codes = set(r["code"] for r in em)

# 3) data-3y scan: totals >=12-08 + per-em-code days after notice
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

# 4) em59 window progress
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

# 5) independent spot-check 711 numbers NOT covered by 715, from local output.txt
t = open(f"{H1337}/711_low_n_rest6/output.txt").read()
print(f"SPOT711 local_output_chars={len(t)} done711={'DONE711' in t}")
rows = []
for m in re.finditer(r"WEEK711_REST6_DEEP_RANK rank=(\d+)/6 (\S+) seq=\d+/27 \d{4}-\d{2}-\d{2}\.\.\d{4}-\d{2}-\d{2} primary_month=([\d-]+) n=(\d+) week_excess=([+-][\d.]+)% week_net=([+-][\d.]+)% bench=([+-][\d.]+)% share_rest6_abs_sum=([\d.]+)% cum_share=([\d.]+)%", t):
    rows.append(dict(rank=int(m.group(1)), wk=m.group(2), month=m.group(3), n=int(m.group(4)),
                     exc=float(m.group(5)), net=float(m.group(6)), bench=float(m.group(7)),
                     share=float(m.group(8)), cum=float(m.group(9))))
exc = np.array([r["exc"] for r in rows]); shares = np.abs(exc) / np.abs(exc).sum()
print(f"SPOT711 rest6_rows={len(rows)} eff_weeks_recompute={1/float((shares**2).sum()):.4f} stated=4.89 top1_share={shares.max()*100:.3f}% stated=27.3 top2_share={np.sort(shares)[-2:].sum()*100:.3f}% stated=52.0")
print(f"SPOT711 cum_share_recompute={[round(float(x),1) for x in np.cumsum(shares)*100]} stated={[r['cum'] for r in rows]}")
print(f"SPOT711 primary_months={sorted(set(r['month'] for r in rows))} n_months={len(set(r['month'] for r in rows))} stated=5 pos_net_weeks={sum(1 for r in rows if r['net']>0)}/6 stated=3/6")
print(f"SPOT711 bench_mean_recompute={np.mean([r['bench'] for r in rows]):+.3f}% stated=+0.606 week_net_mean_recompute={np.mean([r['net'] for r in rows]):+.3f}% stated=-1.357 net_minus_bench_vs_exc_max_abs_diff={float(np.max(np.abs(np.array([r['net']-r['bench'] for r in rows])-exc))):.3f}pp")
# thresholds / denominators parsed from GROUP711 lines (stated), counts recomputed
def grp(name):
    m = re.search(rf"GROUP711 {name} weeks=(\d+) events=(\d+).*?exc_mean=([+-][\d.]+)% exc_med=([+-][\d.]+)%.*?exc_sum=([+-][\d.]+)pp", t)
    return dict(weeks=int(m.group(1)), events=int(m.group(2)), mean=float(m.group(3)),
                med=float(m.group(4)), ssum=float(m.group(5)))
g = {k: grp(k) for k in ("rest6_q1_ex_deepest", "tie8_n_le_4_all", "tie8_ex_deepest_rest6_plus_W44",
                          "rest20_Q2Q3Q4", "neg_ex_Q1", "all27", "neg21")}
for label, thr, stated in [("rest20_mean", g["rest20_Q2Q3Q4"]["mean"], "5/6"),
                           ("neg_ex_q1_mean", g["neg_ex_Q1"]["mean"], "4/6"),
                           ("neg21_mean", g["neg21"]["mean"], "3/6"),
                           ("all27_med", g["all27"]["med"], "4/6")]:
    print(f"SPOT711 deeper_than_{label}({thr:+.3f}%)={int((exc<thr).sum())}/6 stated={stated}")
print(f"SPOT711 rest6_share_all_neg_sum={np.abs(exc).sum()/abs(g['neg21']['ssum'])*100:.3f}% stated=29.0 rest6_week_share={6/g['all27']['weeks']*100:.3f}% stated=22.2 rest6_event_share={sum(r['n'] for r in rows)/g['all27']['events']*100:.3f}% stated=8.6")
r6m = float(exc.mean())
print(f"SPOT711 contrast rest6_vs_rest20={r6m-g['rest20_Q2Q3Q4']['mean']:+.3f}pp stated=-0.984 abs_ratio={abs(r6m)/abs(g['rest20_Q2Q3Q4']['mean']):.3f} stated=2.00 rest6_vs_neg_ex_q1={r6m-g['neg_ex_Q1']['mean']:+.3f}pp stated=-0.394 rest6_vs_neg21={r6m-g['neg21']['mean']:+.3f}pp stated=-0.028")
print(f"SPOT711 contrast rest6_vs_tie8={r6m-g['tie8_n_le_4_all']['mean']:+.3f}pp stated=+0.639 rest6_vs_tie8_ex_deepest={r6m-g['tie8_ex_deepest_rest6_plus_W44']['mean']:+.3f}pp stated=+0.026 tie8_vs_rest20={g['tie8_n_le_4_all']['mean']-g['rest20_Q2Q3Q4']['mean']:+.3f}pp stated=-1.623")
# drop two deepest (rows are deep-ranked) + lift sign convention
rest4 = exc[2:]; rest5 = exc[1:]
print(f"SPOT711 drop_two_deepest rest4_mean={rest4.mean():.3f}% stated=-1.413 rest4_med={np.median(rest4):.3f}% stated=-1.409 rest4_sum={rest4.sum():.3f}pp stated=-5.651 rest4_events={sum(r['n'] for r in rows[2:])} stated=12 pos={int((rest4>0).sum())}/4 vs_rest20={rest4.mean()-g['rest20_Q2Q3Q4']['mean']:+.3f}pp stated=-0.433")
print(f"SPOT711 lift_sign rest5_mean={rest5.mean():.3f}% full_mean={r6m:.3f}% lift_rest5_minus_full={rest5.mean()-r6m:+.3f}pp output_lift_pp=-0.250 (711 code defines lift=full-ex_deepest; report wording 抬升0.250pp, sign convention only)")
# EVENT711 rest6 cost ladder + win count implied
m = re.search(r"EVENT711 rest6 events=(\d+) exc_mean=([+-][\d.]+)% exc_med=([+-][\d.]+)% net_mean@0\.25%=([+-][\d.]+)% @0\.5%=([+-][\d.]+)% @1%=([+-][\d.]+)% win@0\.5%=([\d.]+)% bench_mean=([+-][\d.]+)%", t)
ev, eexc, emed, n25, n50, n100, win, ebench = int(m.group(1)), *map(float, m.groups()[1:])
print(f"SPOT711 event_rest6 events={ev} cost_ladder_diffs_pp 0.25to0.5={n25-n50:+.3f} 0.5to1={n100-n50:+.3f} (expect +0.250/-0.500) net50_minus_bench={n50-ebench:+.3f}pp vs exc_mean={eexc:+.3f} diff={abs((n50-ebench)-eexc):.3f}pp win_stated={win}% implied_wins={win/100*ev:.3f} nearest_int={round(win/100*ev)} recompute_win={round(win/100*ev)/ev*100:.3f}%")
man = re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)", t)
print(f"SPOT711 panel9y_sha_in_711={sorted(set(man))} matches_this_run={set(man)=={shas['panel9y']}}")
print("TRIALS 1 recheck (4 local sources, no repo leg) + em59 window progress aggregate + 1 spot-check(711 BREADTH/CONTRAST/DROP2/EVENT lines, not 715-covered), 0 parameter scan, 0新参数格")
print("DONE")
