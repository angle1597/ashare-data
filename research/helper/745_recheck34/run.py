"""745 data-landed recheck34: same local sources/caliber as 740 (local files only,
no repo push). True-check whether 12-10/11 full daily (amount/isST/turnover
nonempty) landed in local panel / data-3y, sha vs 740, and em59 notice+10d
testable-window progress. If not landed, do NOT empty-rerun; independent
spot-check of 738 anchors (743 prerequisite; 740 already spot-checked 739),
recomputed from local 738 output.txt CELL738 trade lists via independent code.
em59 anchored on 675 EM59_ROW lines (ann parquet bytes compared; ann content
itself = unverified beyond bytes/sha). Paper only, 0 new params."""
import csv, datetime, gzip, hashlib, os, re, statistics, struct
from collections import Counter, defaultdict
import numpy as np
W = os.path.expanduser("~/workspace")
H1217 = f"{W}/goals/goal-4/hidden_files/helper-1217"
H1427 = f"{W}/goals/goal-4/hidden_files/helper-1427"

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
# 740 stated shas, parsed from its output.txt for comparison
t740 = open(f"{H1427}/740_recheck33/output.txt").read()
sha740 = dict(re.findall(r"MANIFEST (\w+) path=\S+ bytes=\d+ sha256=([0-9a-f]{64})", t740))
for k, p in files.items():
    s = sha(p)
    print(f"MANIFEST {k} path={p} bytes={os.path.getsize(p)} sha256={s} same_as_740={s == sha740.get(k)}")
z = np.load(files["panel9y"], allow_pickle=True)
days = [str(d) for d in z["days"]]
print(f"PANEL cache_full5_9y days={len(days)} {days[0]}..{days[-1]} syms={len(z['syms'])}")
pairs = footer_date_range(files["daily_bs"])
print(f"DAILY_BS date_max={max(a for a,_ in pairs)} date_min={min(b for _,b in pairs)} row_groups={len(pairs)}")
print(f"ANN bytes={os.path.getsize(files['ann202612'])} bytes_in_675=279843 same_bytes={os.path.getsize(files['ann202612'])==279843} (content re-read unverified)")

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
print(f"EM59_WINDOW notice={nd} notice+10cal={nd+datetime.timedelta(days=10)} notice+10trading_weekdayproj={add_weekdays(nd,10)} (holiday calendar unverified)")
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
print(f"EM59_PROGRESS modal_complete_days={modal_c} remaining_complete_days_to_10={10-modal_c} modal_price_days={modal_p} remaining_price_days_to_10={10-modal_p} earliest_full_window_needs_complete_daily_through={add_weekdays(nd,10)} (weekday proj, holiday unverified)")

# independent spot-check 738 (743 prerequisite) from CELL738 trade lists
t = open(f"{H1427}/738_gap_day_effect/output.txt").read()
print(f"SPOT738 local_output_chars={len(t)} done738={'DONE738' in t} source=738_gap_day_effect/output.txt CELL738")
cells = {}
for m in re.finditer(r"CELL738 (\d{4}-\d{2}-\d{2}) (NEW|PLAT|PRIOR_NONDEEP) n=(\d+) mean=([+-]?[\d.]+)%(?: med=([+-]?[\d.]+)%)?.*?trades=(\S+)", t):
    day, grp, n, mean_s, med_s, trades_s = m.groups()
    trades = [(c, float(v)) for c, v in re.findall(r"(\w+):([+-]?[\d.]+)%", trades_s)]
    vals = [v for _, v in trades]
    cells[(day, grp)] = vals
    print(f"SPOT738 cell {day} {grp} n={len(vals)} stated_n={n} mean_recomp={statistics.mean(vals):.3f}% stated_mean={mean_s}% med_recomp={statistics.median(vals):.3f}% stated_med={med_s} codes={[c for c,_ in trades]}")
    assert len(vals) == int(n) and abs(statistics.mean(vals) - float(mean_s)) < 0.001
new16 = statistics.mean(cells[("2019-04-16", "NEW")]); plat16 = statistics.mean(cells[("2019-04-16", "PLAT")])
new17 = statistics.mean(cells[("2019-04-17", "NEW")]); plat17 = statistics.mean(cells[("2019-04-17", "PLAT")])
gap16, gap17 = new16 - plat16, new17 - plat17
did = gap17 - gap16
print(f"SPOT738 gap16={gap16:+.3f}pp stated+0.251 gap17={gap17:+.3f}pp stated-3.786 swing_DiD={did:+.3f}pp stated-4.036")
chg_new, chg_plat = new17 - new16, plat17 - plat16
print(f"SPOT738 change_new={chg_new:+.3f}pp stated-4.975 change_plat={chg_plat:+.3f}pp stated-0.939 DiD_alt={chg_new-chg_plat:+.3f}pp")
print(f"SPOT738 plat_share_of_new_deepening={abs(chg_plat)/abs(chg_new)*100:.1f}% stated18.9 residual_share={100-abs(chg_plat)/abs(chg_new)*100:.1f}% stated81.1")
pool_new = statistics.mean(cells[("2019-04-16", "NEW")] + cells[("2019-04-17", "NEW")])
pool_plat = statistics.mean(cells[("2019-04-16", "PLAT")] + cells[("2019-04-17", "PLAT")])
print(f"SPOT738 pooled_new_mean={pool_new:.3f}% stated-15.744 pooled_plat_mean={pool_plat:.3f}% stated-12.800 pooled_gap={pool_new-pool_plat:+.3f}pp stated-2.944")
deep16 = cells[("2019-04-16", "NEW")] + cells[("2019-04-16", "PLAT")] + cells[("2019-04-16", "PRIOR_NONDEEP")]
deep17 = cells[("2019-04-17", "NEW")] + cells[("2019-04-17", "PLAT")]
print(f"SPOT738 deep16 n={len(deep16)} mean={statistics.mean(deep16):.3f}% stated-11.836 deep17 n={len(deep17)} mean={statistics.mean(deep17):.3f}% stated-14.825 delta={statistics.mean(deep17)-statistics.mean(deep16):+.3f}pp stated-2.989")
# paired continuing stocks parsed from cells
def cellmap(day, grp):
    m = re.search(rf"CELL738 {day} {grp} .*?trades=(\S+)", t)
    return {c: float(v) for c, v in re.findall(r"(\w+):([+-]?[\d.]+)%", m.group(1))}
m16 = {**cellmap("2019-04-16", "NEW"), **cellmap("2019-04-16", "PLAT")}
m17 = {**cellmap("2019-04-17", "NEW"), **cellmap("2019-04-17", "PLAT")}
both = sorted(set(m16) & set(m17))
for c in both:
    print(f"SPOT738 paired {c} {m16[c]:.3f}%->{m17[c]:.3f}% delta={m17[c]-m16[c]:+.3f}pp")
plat_both = [c for c in both if c in cellmap("2019-04-16", "PLAT")]
print(f"SPOT738 continuing={both} plat_continuing_mean_delta={statistics.mean([m17[c]-m16[c] for c in plat_both]):+.3f}pp stated-4.906 deepest17={min(m17, key=m17.get)} {min(m17.values()):.3f}%")
# cost invariance: uniform shift from 0.5% base
for cost in (0.25, 0.50, 1.00):
    sh = 0.50 - cost
    print(f"SPOT738 cost={cost:.2f}% new17={new17+sh:.3f}% plat17={plat17+sh:.3f}% gap17={(new17+sh)-(plat17+sh):+.3f}pp DiD_invariant={did:+.3f}pp")
assert abs(gap16 - 0.251) < 0.002 and abs(gap17 + 3.786) < 0.002 and abs(did + 4.036) < 0.002
assert abs(pool_new + 15.744) < 0.002 and abs(pool_plat + 12.800) < 0.002
print("TRIALS 1 recheck (4 local sources, sha vs 740) + em59 window progress aggregate + 1 spot-check(738 CELL738 anchors), 0 parameter scan, 0 new param cells")
print("DONE")
