"""700 data-landed recheck25: same sources/caliber as 690/685/680/675. True-check whether
12-10/11 full daily (amount/isST/turnover nonempty) landed in local panel /
data-3y, and em59 notice+10d testable-window progress. If not landed, do NOT
empty-rerun; independent spot-check 693 arithmetic/counts parsed from its repo output.txt via independent code path (696-699 in parallel, may be unpushed, so 691-694 already-pushed range used).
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


# 6) independent spot-check 693 (already pushed; 696-699 parallel may be unpushed)
try:
    r3=subprocess.run(["python3",GH,"get-file","angle1597","ashare-data","research/helper/693_gap_main_decomp/output.txt"],capture_output=True,text=True,timeout=60)
    t=json.loads(r3.stdout)["content"]
    print(f"SPOT693 repo_output_chars={len(t)}")
    f=re.search(r"FUNNEL gate_open=(\d+) gap_finite=(\d+) low<-3%=(\d+) body-3~\+3%=(\d+) high>3%=(\d+) nan=(\d+)",t)
    gate,fin,low,body,high,nan=[int(x) for x in f.groups()]
    print(f"SPOT693 funnel gate={gate} low+body+high+nan={low+body+high+nan} eq_gate={low+body+high+nan==gate} gap_finite={fin}")
    rows=re.findall(r"COST_DECOMP cost=([\d.]+)% (MULTI|SINGLE) mean=([+-][\d.]+)% win=([\d.]+)% pos_mean=([+-][\d.]+)% neg_mean=([+-][\d.]+)% payoff=([\d.]+)",t)
    for c,k,m,w,pm,nm,pay in rows:
        m,w,pm,nm,pay=float(m),float(w)/100,float(pm),float(nm),float(pay)
        print(f"SPOT693 cost={c} {k} payoff_recomp={pm/abs(nm):.3f} stated={pay:.3f} mean_from_win_posneg={w*pm+(1-w)*nm:+.3f}% stated_mean={m:+.3f}%")
    for k in ("MULTI","SINGLE"):
        ms=[float(r[2]) for r in rows if r[1]==k]
        print(f"SPOT693 cost_steps {k} means={ms} diffs={[round(ms[i+1]-ms[i],3) for i in range(len(ms)-1)]} expected=[-0.25,-0.5]")
    mb=re.search(r"MULTI_BODY n=(\d+) mean=([+-][\d.]+)% med=([+-][\d.]+)% sd=[\d.]+pp win=([\d.]+)% n_pos=(\d+) n_neg=(\d+) n_zero=(\d+)",t)
    n,mean,med,win,npos,nneg,nz=int(mb.group(1)),float(mb.group(2)),float(mb.group(3)),float(mb.group(4)),int(mb.group(5)),int(mb.group(6)),int(mb.group(7))
    print(f"SPOT693 multi_body n={n} pos+neg+zero={npos+nneg+nz} win_recomp={npos/n*100:.1f}% stated={win}% mean={mean:+.3f}% med={med:+.3f}%")
    pn=re.search(r"MULTI_BODY_POSNEG pos_mean=([+-][\d.]+)% pos_med=[+-][\d.]+% neg_mean=([+-][\d.]+)% neg_med=[+-][\d.]+% payoff_ratio_pos_over_absneg=([\d.]+) contrib_pos=([+-][\d.]+)pp contrib_neg=([+-][\d.]+)pp check_sum=([+-][\d.]+)%",t)
    pm,nm,pay,cp,cn,cs=[float(x) for x in pn.groups()]
    print(f"SPOT693 posneg payoff_recomp={pm/abs(nm):.3f} stated={pay:.3f} contrib_pos_recomp={npos/n*pm:+.3f}pp stated={cp:+.3f}pp contrib_neg_recomp={nneg/n*nm:+.3f}pp stated={cn:+.3f}pp check_sum_recomp={cp+cn:+.3f}% stated={cs:+.3f}%")
    yr=re.findall(r"YEAR_DECOMP (\d+) multi_n=(\d+) multi_mean=([+-][\d.]+)% multi_win=[\d.]+% \| single_n=(\d+) single_mean=([+-][\d.]+)%",t)
    mn=sum(int(r[1]) for r in yr); sn=sum(int(r[3]) for r in yr)
    mw=sum(int(r[1])*float(r[2]) for r in yr)/mn; sw=sum(int(r[3])*float(r[4]) for r in yr)/sn
    print(f"SPOT693 year_decomp years={[r[0] for r in yr]} multi_n_sum={mn} stated499={mn==499} single_n_sum={sn} stated756={sn==756} multi_wtd_mean_from_rounded={mw:+.3f}% stated_multi_mean=+3.498% single_wtd_mean_from_rounded={sw:+.3f}% stated_single_mean=+0.646%")
    tail=re.search(r"MULTI_BODY_TAIL top1pct k=(\d+).*?top_mean=([+-][\d.]+)% share_of_net_sum=\+?([\d.]+)%.*?mean_ex_top=([+-][\d.]+)%",t)
    k,tm,sh,ex=int(tail.group(1)),float(tail.group(2)),float(tail.group(3)),float(tail.group(4))
    print(f"SPOT693 tail_top1pct k={k} share_net_recomp={k*tm/(n*mean)*100:.1f}% stated={sh}% mean_ex_top_recomp={(n*mean-k*tm)/(n-k):+.3f}% stated={ex:+.3f}%")
    man=re.findall(r"MANIFEST .*cache_full5_9y\.npz sha256=([0-9a-f]+)",t)
    print(f"SPOT693 panel9y_sha_in_693={sorted(set(man))} matches_this_run={set(man)=={shas['panel9y']}}")
except Exception as e:
    print(f"SPOT693 failed: {e} (未核实)")
print("TRIALS 1 recheck (repo+4 local sources) + em59 window progress aggregate + 1 spot-check(693 arithmetic/counts; 696-699 parallel/unpushed so 691-694 used), 0 parameter scan, 0新参数格")
print("DONE")
