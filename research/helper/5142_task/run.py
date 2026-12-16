"""5142: amt_ratio极端笔剔除后三段rho审计(续5137),只审计不立过滤不扫阈值,formal_pass=0。
5137见 amt_ratio5_20 段内 Spearman rho(amt_ratio5_20 vs net05)三段同负
 (-0.2132 n=14 / -0.4667 n=10 / -0.4000 n=9),且负协方差项 top2-3 占负项和
 62.06%~85.24%。本项逐段按段内协方差项 (amt秩-均秩)(net秩-均秩) 升序
 (最负在前;并列按 seq 升序定序并另报并列备选剔除 rho)剔除负协方差
 top1、top1+top2 后,在剩余笔内重排秩重算 Spearman rho,与原段 rho 及
 全池(comp439 amt可计算437)/剔三段池(rest405 amt可计算404)/2026其余92/
 三段池化33 同口径 rho 对照;逐笔列被剔笔 seq/code/amt_ratio/net05/秩/协方差项
 及占负项和份额。剔除仅为构成审计,不是过滤规则,不扫阈值、不做显著性判定。
台账/日线/特征口径与断言对账逐字复用5137(同5132/5127):
 台账 ~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv
 日线 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
 (主板含退市,不复权,PIT isST;只读<=2026-11-30、台账代码;缺失fail-closed记NA)
 amt_ratio5_20 = mean(amount,入场E前5交易行)/mean(amount,E前20交易行),不含E,末行=T;
 任一amount缺失记NA(3月段1笔 seq=812,不入rho)。
断言对账5132/5137:34笔15/10/9、胜6、净均-5.6879%、可计算439/rest405/rest2026 92、
 amt_ratio三段中位0.934653/0.818740/0.978304、<1计数9/14,8/10,5/9、
 rho三段-0.2132/-0.4667/-0.4000、池化-0.3048、段内秩池化-0.1689、胜负中位。
可复跑: cd 本目录 && python3 run.py > output.txt (LEDGER_62/DAILY_3Y可覆盖)"""
import csv, gzip, math, os, statistics as st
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
print(f"ASSERT5132a OK: seg34 n=34 (15/10/9) win=6/34 net_mean={st.mean([r['_net'] for r in seg34]):+.6f} "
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

def features(r):  # 与5132/5127逐字同口径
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
K = "amt_ratio5_20"
def aval(gr): return [r for r in gr if r["_f"][K] is not None]
def vals(gr): return [r["_f"][K] for r in aval(gr)]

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
def spearman_pairs(pairs):
    return pearson(ranks([a for a, _ in pairs]), ranks([b for _, b in pairs])) if len(pairs) > 2 else float("nan")
def rho_of(gr):
    return spearman_pairs([(r["_f"][K], r["_net"]) for r in aval(gr)])

# ---- 断言对账5132 amt_ratio中位/<1计数/rho/胜负中位 ----
EXP_MED = {"2026-03seg": 0.934653, "2026-06seg": 0.818740, "2026-10seg": 0.978304}
EXP_LT1 = {"2026-03seg": (9, 14), "2026-06seg": (8, 10), "2026-10seg": (5, 9)}
EXP_RHO = {"2026-03seg": -0.2132, "2026-06seg": -0.4667, "2026-10seg": -0.4000}
EXP_WL = {"2026-03seg": (1.088662, 0.934653), "2026-06seg": (0.755872, 0.820469),
          "2026-10seg": (0.819665, 1.031990)}
for lab, *_ in SEGS:
    gr, v = segs[lab], vals(segs[lab])
    assert abs(st.median(v) - EXP_MED[lab]) < 1.5e-6, lab
    assert (sum(x < 1 for x in v), len(v)) == EXP_LT1[lab], lab
    assert abs(rho_of(gr) - EXP_RHO[lab]) < 5.5e-5, (lab, rho_of(gr))
    w = vals([r for r in gr if r["_net"] > 0]); l = vals([r for r in gr if r["_net"] < 0])
    assert abs(st.median(w) - EXP_WL[lab][0]) < 1.5e-6, lab
    assert abs(st.median(l) - EXP_WL[lab][1]) < 1.5e-6, lab
pooled_rho = rho_of(seg34c)
rx, ry = [], []
for lab, *_ in SEGS:
    pr = [(r["_f"][K], r["_net"]) for r in aval(segs[lab])]
    rx += ranks([a for a, _ in pr]); ry += ranks([b for _, b in pr])
within_r = pearson(rx, ry)
assert abs(pooled_rho - (-0.3048)) < 5.5e-5 and abs(within_r - (-0.1689)) < 5.5e-5
na_seg = [r for r in seg34c if r["_f"][K] is None]
assert len(na_seg) == 1 and seg_of[na_seg[0]["seq"]] == "2026-03seg"
print(f"ASSERT5132b OK: amt_ratio seg medians 0.934653/0.818740/0.978304, <1 counts 9/14,8/10,5/9, "
      f"rho seg {rho_of(segs['2026-03seg']):+.4f}/{rho_of(segs['2026-06seg']):+.4f}/{rho_of(segs['2026-10seg']):+.4f} "
      f"pooled34={pooled_rho:+.4f}(n=33) within_seg_rank_pooled={within_r:+.4f}, win/lose medians match 5132 SEGWL; "
      f"NA 1 trade seq={na_seg[0]['seq']} code={na_seg[0]['code']} entry={na_seg[0]['entry_date']} net05={na_seg[0]['_net']:+.6f}")

# ---- (1) 逐段剔负协方差 top1 / top1+top2 后 rho(剩余笔内重排秩) ----
print("\n== per-seg rho after dropping most-negative cov_term top1 / top1+top2 (ranks recomputed) ==")
print("ORDER cov_term asc, tie-break seq asc; tie alternatives reported separately when cov_term ties at cut")
for lab, *_ in SEGS:
    gr = aval(segs[lab]); n = len(gr)
    ar = ranks([r["_f"][K] for r in gr]); nr = ranks([r["_net"] for r in gr])
    m = (n + 1) / 2
    cov = [(a - m) * (b - m) for a, b in zip(ar, nr)]
    rho_full = rho_of(gr)
    neg_idx = sorted([i for i in range(n) if cov[i] < 0], key=lambda i: (cov[i], int(gr[i]["seq"])))
    neg_sum = sum(cov[i] for i in neg_idx)
    print(f"SEG {lab} n_amt={n}/{len(segs[lab])} rho_full={rho_full:+.4f} amt_median={st.median(vals(segs[lab])):.6f} "
          f"win={sum(r['_net']>0 for r in segs[lab])}/{len(segs[lab])} net_mean={st.mean([r['_net'] for r in segs[lab]]):+.6f} "
          f"neg_terms={len(neg_idx)}/{n} neg_cov_sum={neg_sum:+.2f} cov_sum={sum(cov):+.2f}")
    for rank_pos, i in enumerate(neg_idx[:3], 1):
        r = gr[i]
        print(f"NEGCOV {lab} rank={rank_pos} seq={r['seq']} code={r['code']} entry={r['entry_date']} exit={r['exit_date']} "
              f"amt_ratio={r['_f'][K]:.6f} net05={r['_net']:+.6f} {'WIN' if r['_net']>0 else 'LOSE'} "
              f"amt_rank={ar[i]:.1f}/{n} net_rank={nr[i]:.1f}/{n} cov_term={cov[i]:+.2f} "
              f"share_of_neg_sum={cov[i]/neg_sum:.4f}")
    for k in (1, 2):
        drop = neg_idx[:k]
        keep = [gr[i] for i in range(n) if i not in set(drop)]
        rho_k = rho_of(keep)
        drop_desc = ",".join(f"seq={gr[i]['seq']}:{gr[i]['code']}:cov={cov[i]:+.2f}" for i in drop)
        print(f"DROP {lab} drop_top{k} dropped=[{drop_desc}] n_keep={len(keep)} rho_after={rho_k:+.4f} "
              f"delta_vs_full={rho_k-rho_full:+.4f} sign={'neg' if rho_k<0 else ('pos' if rho_k>0 else 'zero')} "
              f"win_keep={sum(r['_net']>0 for r in keep)}/{len(keep)} net_mean_keep={st.mean([r['_net'] for r in keep]):+.6f} "
              f"cum_share_of_neg_sum={sum(cov[i] for i in drop)/neg_sum:.4f}")
        # 并列备选: 切割点 cov 与下一名并列时, 换入并列笔的 rho(仅审计定序敏感性)
        if k < len(neg_idx) and cov[neg_idx[k]] == cov[neg_idx[k-1]]:
            alt_drop = neg_idx[:k-1] + [neg_idx[k]]
            alt_keep = [gr[i] for i in range(n) if i not in set(alt_drop)]
            # 全部并列组合: 在并列组内任选所需笔数
            from itertools import combinations
            tied = [i for i in neg_idx if cov[i] == cov[neg_idx[k-1]]]
            fixed = [i for i in neg_idx[:k] if cov[i] < cov[neg_idx[k-1]]]
            need = k - len(fixed)
            for combo in combinations(tied, need):
                d = fixed + list(combo)
                if set(d) == set(drop): continue
                kk = [gr[i] for i in range(n) if i not in set(d)]
                alt_desc=",".join("seq=%s:%s:cov=%+.2f" % (gr[i]["seq"], gr[i]["code"], cov[i]) for i in d)
                print(f"TIEALT {lab} drop_top{k}_alt dropped=[{alt_desc}] "
                      f"n_keep={len(kk)} rho_after={rho_of(kk):+.4f} delta_vs_full={rho_of(kk)-rho_full:+.4f}")
    for r in segs[lab]:
        if r["_f"][K] is None:
            print(f"NA {lab} seq={r['seq']} code={r['code']} entry={r['entry_date']} amt_ratio=NA net05={r['_net']:+.6f} (excluded from rho, fail-closed)")

# 三段合并驱动(段内秩池化口径的构成)
print("\n== pooled33 / within-seg-rank composition ==")
g33 = aval(seg34c)
print(f"POOLED33 n={len(g33)} rho={pooled_rho:+.4f} amt_median={st.median(vals(seg34c)):.6f} "
      f"amt<1={sum(x<1 for x in vals(seg34c))}/{len(g33)} win={sum(r['_net']>0 for r in g33)}/{len(g33)} "
      f"net_mean={st.mean([r['_net'] for r in g33]):+.6f}")
for name, g in [("amt<1", [r for r in g33 if r["_f"][K] < 1]),
                ("amt>=1", [r for r in g33 if r["_f"][K] >= 1])]:
    print(f"BAND pooled33 {name} n={len(g)} win={sum(r['_net']>0 for r in g)}/{len(g)} "
          f"net_mean={st.mean([r['_net'] for r in g]):+.6f} net_median={st.median([r['_net'] for r in g]):+.6f}")

# ---- (3) 全池同档对照 ----
print("\n== full computable pool 439: amt_ratio rho and natural band <1 vs >=1 ==")
def pool_line(name, gr):
    g = aval(gr)
    print(f"POOL {name} n_comp={len(gr)} n_amt={len(g)} na={len(gr)-len(g)} rho={rho_of(gr):+.4f} "
          f"amt_median={st.median([r['_f'][K] for r in g]):.6f} amt<1={sum(r['_f'][K]<1 for r in g)}/{len(g)} "
          f"win={sum(r['_net']>0 for r in g)}/{len(g)} net_mean={st.mean([r['_net'] for r in g]):+.6f} "
          f"net_median={st.median([r['_net'] for r in g]):+.6f}")
    for bname, bg in [("amt<1", [r for r in g if r["_f"][K] < 1]),
                      ("amt>=1", [r for r in g if r["_f"][K] >= 1])]:
        print(f"POOLBAND {name} {bname} n={len(bg)} win={sum(r['_net']>0 for r in bg)}/{len(bg)} "
              f"win_rate={sum(r['_net']>0 for r in bg)/len(bg):.4f} "
              f"net_mean={st.mean([r['_net'] for r in bg]):+.6f} net_median={st.median([r['_net'] for r in bg]):+.6f} "
              f"amt_median={st.median([r['_f'][K] for r in bg]):.6f}")
    w = [r["_f"][K] for r in g if r["_net"] > 0]; l = [r["_f"][K] for r in g if r["_net"] < 0]
    print(f"POOLWL {name} win_n={len(w)} amt_median_win={st.median(w):.6f} lose_n={len(l)} amt_median_lose={st.median(l):.6f}")
pool_line("comp439", comp)
pool_line("rest405_ex_seg34", rest)
pool_line("rest2026_92", rest26)
pool_line("seg34", seg34c)
for yr in ("2024", "2025", "2026"):
    pool_line(f"comp_entry{yr}", [r for r in comp if r["entry_date"][:4] == yr])
    pool_line(f"rest_entry{yr}", [r for r in rest if r["entry_date"][:4] == yr])
# 全池固定四分位档(分位描述,非阈值扫描):全池与剔三段后
def q(v, p):
    s = sorted(v); k = (len(s)-1)*p; lo, hi = int(math.floor(k)), int(math.ceil(k))
    return s[lo] if lo == hi else s[lo]+(s[hi]-s[lo])*(k-lo)
for name, gr in [("comp439", comp), ("rest405_ex_seg34", rest)]:
    g = sorted(aval(gr), key=lambda r: r["_f"][K]); n = len(g)
    cuts = [q([r["_f"][K] for r in g], p) for p in (0.25, 0.5, 0.75)]
    print(f"QUARTILE {name} n_amt={n} cuts_p25_p50_p75={cuts[0]:.6f}/{cuts[1]:.6f}/{cuts[2]:.6f}")
    for qi in range(4):
        bg = g[qi*n//4:(qi+1)*n//4]
        print(f"QUARTILE {name} Q{qi+1} n={len(bg)} amt_range=[{bg[0]['_f'][K]:.6f},{bg[-1]['_f'][K]:.6f}] "
              f"win={sum(r['_net']>0 for r in bg)}/{len(bg)} win_rate={sum(r['_net']>0 for r in bg)/len(bg):.4f} "
              f"net_mean={st.mean([r['_net'] for r in bg]):+.6f} net_median={st.median([r['_net'] for r in bg]):+.6f}")

# ---- P2对照量(同5132) ----
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
for tc in (0.0025, 0.005, 0.01):
    print(f"COST tc={tc:.4f} seg34_net_mean={st.mean([r['_gross']-tc for r in seg34]):+.6f} "
          f"seg34_win={sum(r['_gross']-tc>0 for r in seg34)}/34 all913_net_mean={st.mean([r['_gross']-tc for r in closed]):+.6f}")
    for lab, *_ in SEGS:
        gr = segs[lab]
        print(f"COSTSEG tc={tc:.4f} {lab} net_mean={st.mean([r['_gross']-tc for r in gr]):+.6f} "
              f"win={sum(r['_gross']-tc>0 for r in gr)}/{len(gr)}")
    for name, gr in [("comp439", comp), ("rest405", rest)]:
        g = aval(gr)
        for bname, bg in [("amt<1", [r for r in g if r["_f"][K] < 1]),
                          ("amt>=1", [r for r in g if r["_f"][K] >= 1])]:
            print(f"COSTBAND tc={tc:.4f} {name} {bname} n={len(bg)} "
                  f"net_mean={st.mean([r['_gross']-tc for r in bg]):+.6f} win={sum(r['_gross']-tc>0 for r in bg)}/{len(bg)}")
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
print("\nNOTE audit only: dropping top1/top2 negative-cov trades is composition audit, NOT a filter rule; no threshold scanned; <1 vs >=1 is natural band counting, "
      "quartile bands are fixed-quantile description; rho n=14/10/9 descriptive, no significance test; "
      "control group (mainboard equal-weight + random) and rolling OOS not rerun, unverified; "
      "amt NA for 1 March-seg trade (5132)")
print("formal_pass=0")
