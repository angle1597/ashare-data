"""735 data-landed recheck32: same local sources/caliber as 720 (local files only,
no repo/PAT leg, no push). True-check whether 12-10/11 full daily
(amount/isST/turnover nonempty) landed in local panel / data-3y, and em59
notice+10d testable-window progress. If not landed, do NOT empty-rerun;
independent spot-check of 727 anchors (732 premise: three plateau widths
0.066862/0.062656/0.060482), recomputed from local 727 output.txt CELL717/
PLATEAU727 lines plus Phi(margin)^200 formula via independent code path.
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



# independent spot-check 727 anchors (732 premise) from local output.txt CELL717/PLATEAU727
import math
t = open(os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1407/727_w4_alpha_ladder/output.txt")).read()
print(f"SPOT727 local_output_chars={len(t)} done727={'DONE727' in t} source=727_w4_alpha_ladder/output.txt CELL717/PLATEAU727")
cells=[]
for m in re.finditer(r"CELL717 (\S+) (\S+) ceiling=(\w+) margin=([\d.]+) same_obs=[\d.]+ flips_obs=\d+/200 Phi=[\d.]+ flip_prob=\S+ expected_flips_per200=[\d.]+ alpha_crit_Phi_pow200=(\S+)", t):
    cells.append(dict(field=m.group(1),seg=m.group(2),ceil=m.group(3),margin=float(m.group(4)),alpha=float(m.group(5))))
print(f"SPOT727 cells={len(cells)}")
def Phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
for c in sorted(cells,key=lambda r:r["alpha"]):
    rec=Phi(c["margin"])**200
    # alpha printed rounded (6dp-ish / sci); compare rel for non-saturated
    rel=abs(rec-c["alpha"])/c["alpha"] if c["alpha"]>0 else float('nan')
    print(f"SPOT727 cell {c['field']} {c['seg']} ceil={c['ceil']} margin={c['margin']:.4f} alpha_stated={c['alpha']:.6g} alpha_recomputed_Phi200={rec:.6g} rel_diff={rel:.2e}")
alphas=sorted(c["alpha"] for c in cells)
inrange=[a for a in alphas if 0.01<=a<=0.20]
print(f"SPOT727 alpha_sorted={[f'{a:.6g}' for a in alphas]} in_[0.01,0.20]={len(inrange)}/6 below={sum(a<0.01 for a in alphas)} above={sum(a>0.20 for a in alphas)} stated in2 below1 above3 jumps0.076862/0.139518 next0.982452")
edges=[0.01]+inrange+[0.20]
widths=[edges[i+1]-edges[i] for i in range(3)]
# stated widths use rounded jumps 0.076862/0.139518
stated_w=[0.066862,0.062656,0.060482]
for i,(w,sw) in enumerate(zip(widths,stated_w)):
    print(f"SPOT727 plateau{i} C={i}/6 width_recomputed={w:.6f} stated={sw:.6f} diff={w-sw:+.6f} share_of_0.19={w/0.19*100:.2f}% stated_share={[35.19,32.98,31.83][i]}")
print(f"SPOT727 widths_sum={sum(widths):.6f} stated_sum={sum(stated_w):.6f} interval_width=0.190000 max_minus_min_width={max(widths)-min(widths):.6f} max_over_min={max(widths)/min(widths):.4f}")
plat=re.findall(r"PLATEAU727 C=(\d)/6 for_A_in_\[([\d.]+),([\d.]+)[\)\]] width=([\d.]+) frac_of_\[0\.01,0\.20\]_width_0\.19=([\d.]+)",t)
print(f"SPOT727 plateau_lines_parsed={len(plat)} {plat}")
def C(A): return sum(0.01<=a<=A for a in alphas)
def Nab(A): return sum(a<A for a in alphas)
grid=[round(0.01*i,2) for i in range(1,21)]
print(f"SPOT727 grid20 C={[C(a) for a in grid]} stated C0x7,C1x6,C2x7")
print(f"SPOT727 grid20 N_above={[Nab(a) for a in grid]} N_minus_C={[Nab(a)-C(a) for a in grid]}")
print(f"SPOT727 C_at 0.01={C(0.01)} 0.05={C(0.05)} 0.10={C(0.10)} 0.20={C(0.20)} stated 0/0/1/2")
lo,hi=inrange
print(f"SPOT727 main_upper_0.10 dist_to_lo_jump={0.10-lo:.6f} stated0.023138 dist_to_hi_jump={hi-0.10:.6f} stated0.039518 pos_in_plateau={(0.10-lo)/(hi-lo)*100:.2f}% stated36.93 hi_over_lo_dist={(hi-0.10)/(0.10-lo):.4f} stated1.7079")
nxt=min(a for a in alphas if a>0.20)
print(f"SPOT727 next_jump={nxt:.6f} stated0.982452 gap_over_0.20={nxt-0.20:.6f} stated0.782452 gap_over_last_jump={nxt-hi:.6f} stated0.842934 ratio={nxt/hi:.4f} stated7.0418")
print("TRIALS 1 recheck (4 local sources) + em59 window progress aggregate + 1 spot-check(727 CELL717/PLATEAU727 anchors, 732 premise), 0 parameter scan, 0新参数格")
print("DONE")
