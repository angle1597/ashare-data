#!/usr/bin/env python3
"""5132: 三段冷度异质构成审计(续5127),只审计不立过滤不扫阈值,formal_pass=0。
问题:5127见6月段入场前最冷/3月段不冷/10月段居中。本项逐段展开:
 (1)每段冷度特征的完整分布(n/mean/median/p25/p75/min/max)与自然符号构成
    (ret<0、amt_ratio<1、updays<0.5 仅计数描述,非阈值扫描/非过滤);
 (2)每段在对照池(rest_comp405/rest2026 92)中的百分位均值(50=同分布);
 (3)混合构成:34笔池均值=三段均值的n加权,逐段贡献分解;
 (4)段内收益关系:特征 vs net05 的 Spearman 秩相关(逐段n=15/10/9、34笔池化、
    段内秩池化=先段内排名再池化,剥离段间构成),及逐段胜/负中位、最冷一笔结局。
    仅描述,不做显著性判定(小样本、10日重叠),不立过滤。
台账/日线路径与特征口径逐字复用5127:
 台账 ~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv
 日线 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
 (主板含退市,不复权,PIT isST;只读<=2026-11-30、台账代码;缺失fail-closed记NA)
特征(入场日E=T+1收盘买,pre窗=E之前交易行不含E,末行=T):
 entry_close=E日close; ret_pre20/60=close_T/close_{T-20/60}-1;
 pos60=(close_T-min(low,pre60))/(max(high,pre60)-min(low,pre60));
 dist_high60=close_T/max(close,pre60)-1; amt20/log10amt20/turn20(单位未核实)/
 amt_ratio5_20/updays20/lu20(>=9.8%近似)/isST_T; cand=cand_prev_day(台账字段)。
断言对账5127关键数字(34笔15/10/9、胜6、净均-5.6879%、可计算439/rest405/
 rest2026 92、三段ret_pre20/ret_pre60/pos60中位与段净均、成本三列)。
可复跑: cd 本目录 && python3 run.py > output.txt (LEDGER_62/DAILY_3Y可覆盖)"""
import csv, gzip, math, os, statistics as st, bisect
from collections import defaultdict
from datetime import date

LEDGER = os.environ.get("LEDGER_62", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"))
DAILY = os.environ.get("DAILY_3Y", os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
for r in rows:
    r["_gross"] = float(r["gross_r"]); r["_net"] = r["_gross"] - 0.005
    r["_cand"] = int(r["cand_prev_day"])
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])

SEGS = [("2026-03seg", "2026-02-28", "2026-03-31", 15),
        ("2026-06seg", "2026-05-31", "2026-06-30", 10),
        ("2026-10seg", "2026-09-30", "2026-10-31", 9)]
seg34, seg_of = [], {}
for lab, d0, d1, exp_n in SEGS:
    ex = [r for r in closed if d0 < r["exit_date"] <= d1]
    assert len(ex) == exp_n, (lab, len(ex))
    for r in ex: seg_of[r["seq"]] = lab
    seg34 += ex
assert len(seg34) == 34 and sum(r["_net"] > 0 for r in seg34) == 6
assert abs(st.mean([r["_net"] for r in seg34]) - (-0.056879)) < 1.5e-6
assert abs(st.median([r["_net"] for r in seg34]) - (-0.047803)) < 1.5e-6
assert all(r["hold_days"] == "10" and r["defer_days"] == "0" for r in seg34)
print(f"ledger={LEDGER}\ndaily={DAILY}")
print(f"ledger rows={len(rows)} closed={len(closed)} open={len(rows)-len(closed)}")
print(f"ASSERT5127a OK: seg34 n=34 (15/10/9) win=6/34 net_mean={st.mean([r['_net'] for r in seg34]):+.6f} "
      f"net_median={st.median([r['_net'] for r in seg34]):+.6f} hold10/defer0 all")

codes = set(r["code"] for r in rows)
bars = defaultdict(list); nread = 0
with gzip.open(DAILY, "rt") as f:
    for d in csv.DictReader(f):
        nread += 1
        if d["symbol"] in codes and d["date"] <= "2026-11-30":
            bars[d["symbol"]].append(d)
for c in bars: bars[c].sort(key=lambda x: x["date"])
print(f"daily rows_read={nread} codes_kept={len(bars)}/{len(codes)} "
      f"bars_kept={sum(len(v) for v in bars.values())}")

def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def features(r):  # 与5127逐字同口径
    bs = bars.get(r["code"], [])
    idx = {b["date"]: i for i, b in enumerate(bs)}
    if r["entry_date"] not in idx: r["_why"] = "no_entry_bar"; return None
    e = idx[r["entry_date"]]
    if e < 61: r["_why"] = f"pre60_short(e={e})"; return None
    pre = bs[e-60:e]; pre20, pre5, T = pre[-20:], pre[-5:], pre[-1]
    if T["isST"] in ("", None): r["_why"] = "isST_T_missing_failclosed"; return None
    closes = [fnum(b["close"]) for b in pre]
    amts20 = [fnum(b["amount"]) for b in pre20]; amts5 = [fnum(b["amount"]) for b in pre5]
    turns20 = [fnum(b["turnover"]) for b in pre20]
    if any(v is None for v in closes): r["_why"] = "close_missing"; return None
    lo = min(fnum(b["low"]) for b in pre); hi = max(fnum(b["high"]) for b in pre)
    cT = closes[-1]
    amt20 = st.mean(amts20) if all(v is not None for v in amts20) else None
    amt5 = st.mean(amts5) if all(v is not None for v in amts5) else None
    up = lu = 0
    for b in pre20:
        pc, cl = fnum(b["prev_close"]), fnum(b["close"])
        if pc and cl:
            up += cl > pc; lu += (cl/pc - 1 >= 0.098)
    return dict(entry_close=fnum(bs[e]["close"]), close_T=cT,
             ret_pre20=cT/closes[-21]-1, ret_pre60=cT/closes[0]-1,
             pos60=(cT-lo)/(hi-lo) if hi > lo else None,
             dist_high60=cT/max(closes)-1,
             amt20=amt20, log10amt20=math.log10(amt20) if amt20 else None,
             turn20=st.mean(turns20) if all(v is not None for v in turns20) else None,
             amt_ratio5_20=(amt5/amt20 if amt5 and amt20 else None),
             updays20=up/20, lu20=float(lu), isST_T=float(T["isST"]),
             cand=float(r["_cand"]))

for r in closed: r["_f"] = features(r)
comp = [r for r in closed if r["_f"]]
seg34c = [r for r in seg34 if r["_f"]]
rest = [r for r in comp if r["seq"] not in seg_of]
rest26 = [r for r in rest if r["entry_date"][:4] == "2026"]
assert (len(comp), len(seg34c), len(rest), len(rest26)) == (439, 34, 405, 92)
print(f"FUNNEL closed={len(closed)} -> computable={len(comp)} "
      f"(entry {min(r['entry_date'] for r in comp)}..{max(r['entry_date'] for r in comp)}) "
      f"seg34={len(seg34c)}/34 rest={len(rest)} rest2026={len(rest26)}")
segs = {lab: [r for r in seg34c if seg_of[r["seq"]] == lab] for lab, *_ in SEGS}

FEATS = ["ret_pre20", "ret_pre60", "pos60", "dist_high60", "log10amt20",
         "turn20", "amt_ratio5_20", "updays20", "lu20", "cand", "entry_close"]
def vals(gr, k): return [r["_f"][k] for r in gr if r["_f"][k] is not None]
def q(v, p):
    s = sorted(v); k = (len(s)-1)*p; lo, hi = int(math.floor(k)), int(math.ceil(k))
    return s[lo] if lo == hi else s[lo]+(s[hi]-s[lo])*(k-lo)

# 断言对账5127三段中位/段净均/池中位
EXP = {"2026-03seg": (0.048718, -0.032147, 0.245714, -0.048904),
       "2026-06seg": (-0.079972, -0.282096, 0.060518, -0.075997),
       "2026-10seg": (0.046099, -0.214143, 0.296185, -0.048926)}
for lab, (a, b, c, d) in EXP.items():
    gr = segs[lab]
    assert abs(st.median(vals(gr, "ret_pre20")) - a) < 1.5e-6, lab
    assert abs(st.median(vals(gr, "ret_pre60")) - b) < 1.5e-6, lab
    assert abs(st.median(vals(gr, "pos60")) - c) < 1.5e-6, lab
    assert abs(st.mean([r["_net"] for r in gr]) - d) < 1.5e-6, lab
assert abs(st.median(vals(seg34c, "ret_pre60")) - (-0.213947)) < 1.5e-6
assert abs(st.median(vals(seg34c, "pos60")) - 0.238807) < 1.5e-6
print("ASSERT5127b OK: comp439/rest405/rest2026-92; seg medians ret_pre20/ret_pre60/pos60 "
      "and seg net_mean match 5127 SEGFEAT; pooled34 ret_pre60_med=-0.213947 pos60_med=+0.238807")

print("\n== per-seg coldness distribution (full quantiles) ==")
for lab, *_ in SEGS:
    gr = segs[lab]
    print(f"SEG {lab} n={len(gr)} entry {min(r['entry_date'] for r in gr)}..{max(r['entry_date'] for r in gr)} "
          f"exit {min(r['exit_date'] for r in gr)}..{max(r['exit_date'] for r in gr)} "
          f"win={sum(r['_net']>0 for r in gr)}/{len(gr)} net_mean={st.mean([r['_net'] for r in gr]):+.6f} "
          f"net_median={st.median([r['_net'] for r in gr]):+.6f} "
          f"net_min={min(r['_net'] for r in gr):+.6f} net_max={max(r['_net'] for r in gr):+.6f}")
    for k in FEATS:
        v = vals(gr, k)
        print(f"SEGDIST {lab} {k} n={len(v)} mean={st.mean(v):+.6f} median={st.median(v):+.6f} "
              f"p25={q(v,0.25):+.6f} p75={q(v,0.75):+.6f} iqr={q(v,0.75)-q(v,0.25):.6f} "
              f"min={min(v):+.6f} max={max(v):+.6f}")
    # 自然符号构成(计数描述,非阈值)
    for k, cond, name in [("ret_pre20", lambda x: x < 0, "ret_pre20<0"),
                          ("ret_pre60", lambda x: x < 0, "ret_pre60<0"),
                          ("amt_ratio5_20", lambda x: x < 1, "amt_ratio5_20<1"),
                          ("updays20", lambda x: x < 0.5, "updays20<0.5"),
                          ("lu20", lambda x: x > 0, "lu20>0")]:
        v = vals(gr, k)
        print(f"SEGSIGN {lab} {name}: {sum(cond(x) for x in v)}/{len(v)}")

print("\n== per-seg percentile in reference pools (mean of mid-rank pctile, 50=same) ==")
def pctile(sorted_vals, v):
    lo = bisect.bisect_left(sorted_vals, v); hi = bisect.bisect_right(sorted_vals, v)
    return 100.0*(lo+0.5*(hi-lo))/len(sorted_vals)
for refname, ref in [("rest_comp405", rest), ("rest2026_92", rest26)]:
    for k in FEATS:
        rv = sorted(vals(ref, k))
        line = " ".join(f"{lab}={st.mean([pctile(rv, x) for x in vals(segs[lab], k)]):.2f}"
                        for lab, *_ in SEGS)
        pooled = st.mean([pctile(rv, x) for x in vals(seg34c, k)])
        print(f"SEGPCT {k} in_{refname}: {line} pooled34={pooled:.2f}")

print("\n== mixture decomposition: pooled34 mean = sum(n_seg*mean_seg)/34 ==")
for k in FEATS:
    pv = vals(seg34c, k)
    parts = []
    for lab, *_ in SEGS:
        v = vals(segs[lab], k)
        parts.append(f"{lab}:n={len(v)},mean={st.mean(v):+.6f},contrib={len(v)*st.mean(v)/len(pv):+.6f}")
    print(f"MIX {k} pooled34_mean={st.mean(pv):+.6f} pooled34_median={st.median(pv):+.6f} | " + " | ".join(parts))

print("\n== within-seg return relation: Spearman rho(feature, net05), descriptive only ==")
def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i]); rk = [0.0]*len(v); i = 0
    while i < len(order):
        j = i
        while j+1 < len(order) and v[order[j+1]] == v[order[i]]: j += 1
        for t in range(i, j+1): rk[order[t]] = (i+j)/2 + 1
        i = j+1
    return rk
def pearson(x, y):
    mx, my = st.mean(x), st.mean(y)
    den = math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
    return sum((a-mx)*(b-my) for a, b in zip(x, y))/den if den > 0 else float("nan")
def spearman(pairs):
    return pearson(ranks([a for a, _ in pairs]), ranks([b for _, b in pairs])) if len(pairs) > 2 else float("nan")
for k in FEATS:
    per = []
    for lab, *_ in SEGS:
        pairs = [(r["_f"][k], r["_net"]) for r in segs[lab] if r["_f"][k] is not None]
        per.append(f"{lab}:rho={spearman(pairs):+.4f}(n={len(pairs)})")
    pooled_pairs = [(r["_f"][k], r["_net"]) for r in seg34c if r["_f"][k] is not None]
    # 段内秩池化: 特征与net各自段内排名后池化相关(剥离段间构成差异)
    rx, ry = [], []
    for lab, *_ in SEGS:
        pairs = [(r["_f"][k], r["_net"]) for r in segs[lab] if r["_f"][k] is not None]
        rx += ranks([a for a, _ in pairs]); ry += ranks([b for _, b in pairs])
    print(f"SPEARMAN {k}: " + " ".join(per) +
          f" pooled34_rho={spearman(pooled_pairs):+.4f}(n={len(pooled_pairs)}) "
          f"within_seg_rank_pooled_r={pearson(rx, ry):+.4f}(n={len(rx)})")

print("\n== per-seg win/lose medians + coldest trade outcome (descriptive) ==")
for lab, *_ in SEGS:
    gr = segs[lab]; win = [r for r in gr if r["_net"] > 0]; lose = [r for r in gr if r["_net"] < 0]
    for name, g in [("win", win), ("lose", lose)]:
        if g:
            print(f"SEGWL {lab} {name} n={len(g)} " + " ".join(
                f"{k}_med={st.median(vals(g,k)):+.6f}" for k in
                ["ret_pre20", "ret_pre60", "pos60", "log10amt20", "turn20", "amt_ratio5_20", "cand"])
                + f" net_mean={st.mean([r['_net'] for r in g]):+.6f}")
    for k in ["ret_pre60", "pos60", "ret_pre20"]:
        cold = min(gr, key=lambda r: r["_f"][k]); warm = max(gr, key=lambda r: r["_f"][k])
        print(f"SEGEXTREME {lab} by_{k}: coldest seq={cold['seq']} {k}={cold['_f'][k]:+.6f} net={cold['_net']:+.6f} | "
              f"warmest seq={warm['seq']} {k}={warm['_f'][k]:+.6f} net={warm['_net']:+.6f}")

print("\n== range overlap between segs (min..max) ==")
for k in ["ret_pre20", "ret_pre60", "pos60"]:
    print(f"OVERLAP {k}: " + " | ".join(
        f"{lab} [{min(vals(segs[lab],k)):+.6f},{max(vals(segs[lab],k)):+.6f}]" for lab, *_ in SEGS))

# ---- P2对照量(同5127) ----
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
for tc in (0.0025, 0.005, 0.01):
    print(f"COST tc={tc:.4f} seg34_net_mean={st.mean([r['_gross']-tc for r in seg34]):+.6f} "
          f"seg34_win={sum(r['_gross']-tc>0 for r in seg34)}/34 all913_net_mean={st.mean([r['_gross']-tc for r in closed]):+.6f}")
    for lab, *_ in SEGS:
        gr = segs[lab]
        print(f"COSTSEG tc={tc:.4f} {lab} net_mean={st.mean([r['_gross']-tc for r in gr]):+.6f} "
              f"win={sum(r['_gross']-tc>0 for r in gr)}/{len(gr)}")
for lab, gr in [("2021-23", [r for r in closed if r["entry_date"][:4] in ("2021","2022","2023")]),
                ("2024-26", [r for r in closed if r["entry_date"][:4] in ("2024","2025","2026")]),
                ("2026entry", [r for r in closed if r["entry_date"][:4] == "2026"])]:
    wk = defaultdict(list)
    for r in gr: wk[r["_wk"]].append(r["_net"])
    wr = [st.mean(v) for v in wk.values()]
    print(f"SEGMENT {lab} n={len(gr)} win={sum(r['_net']>0 for r in gr)}/{len(gr)} "
          f"net_mean={st.mean([r['_net'] for r in gr]):+.6f} weeks={len(wr)} week_equal_t={tstat(wr):+.4f} "
          f"week_neg={sum(x<0 for x in wr)}/{len(wr)}")
wk = defaultdict(list)
for r in closed: wk[r["_wk"]].append(r["_net"])
wr = [st.mean(v) for v in wk.values()]
print(f"WEEKALL weeks={len(wr)} week_equal_t={tstat(wr):+.4f} week_neg={sum(x<0 for x in wr)}/{len(wr)} "
      f"(10d overlapping holds, descriptive only)")
print("\nNOTE audit only: no filter/threshold proposed or scanned; sign counts use natural zero/1/0.5 "
      "for composition description only; Spearman n=15/10/9 descriptive, no significance test; "
      "control group (mainboard equal-weight + random) and rolling OOS not rerun, unverified; "
      "turnover unit unverified; lu20 >=9.8% approximation; amt/turn NA for 1 March-seg trade (5127)")
print("formal_pass=0")
