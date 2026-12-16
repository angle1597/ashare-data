"""5152: amt残余27笔逐段成本敏感审计(续5147),只审计不立过滤,formal_pass=0。
5147 P2表已含三段残余三成本净均/胜数;本项新增量:逐段x自然档(amt<1/>=1)x三成本
(0.25/0.5/1%)的净均/净中位/胜数/胜率与档内差(amt<1 减 amt>=1),证明净均/净中位
档内差对成本档平移不变(net=gross-tc,两档同减tc而抵消),并定位胜负翻转笔的毛收益
落点(gross落入(0.25%,0.5%]在0.25->0.5翻转,(0.5%,1%]在0.5->1翻转);并列全池437/
剔三段池404(及三段原池33/2026其余92/10月并列备选残余)同口径对照。
台账/日线/特征/残余27笔定义逐字复用5147(同5142/5132):
 台账 ~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv
 日线 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
 (主板含退市,不复权,PIT isST;只读<=2026-11-30、台账代码;isST缺失fail-closed,amt缺失记NA)
 amt_ratio5_20=mean(amount,E前5行)/mean(amount,E前20行),不含E,末行=T。
 残余=逐段(按exit_date落段)amt可计算原池内,负协方差项(amt秩-均秩)(net05秩-均秩)
 升序(并列seq升序)剔top1+top2后的剩余笔(12/8/7=27);剔除含已实现net05秩,
 事后构成审计,不可事前执行,不是过滤规则。
断言对账5147:残余n=12/8/7、胜2/12,0/8,2/7、净均-0.044500/-0.079364/-0.059545、
 rho-0.0769/-0.0476/+0.0000;池化27胜4/27净均-0.058731;档amt<1 19笔净均-0.068325
 胜2/19、amt>=1 8笔净均-0.035945胜2/8;三成本池化净均-0.056231/-0.058731/-0.063731
 胜4/4/3;全池437/剔三段404净均与胜数(见5147 output.txt RESID/RESIDCOST行)。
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
print(f"ASSERT5147a OK: seg34 n=34 (15/10/9) win=6/34 net_mean={st.mean([r['_net'] for r in seg34]):+.6f} "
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

def features(r):  # 与5147/5132/5127逐字同口径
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
def rho_of(gr):
    pairs = [(r["_f"][K], r["_net"]) for r in aval(gr)]
    return pearson(ranks([a for a, _ in pairs]), ranks([b for _, b in pairs])) if len(pairs) > 2 else float("nan")

# ---- 残余27笔构造(逐字复用5147) + 断言对账5147 ----
EXP_RESID = {"2026-03seg": (12, 2, -0.044500, -0.0769),
             "2026-06seg": (8, 0, -0.079364, -0.0476),
             "2026-10seg": (7, 2, -0.059545, 0.0000)}
resid_by_seg, resid_all, resid_alt10 = {}, [], None
for lab, *_ in SEGS:
    gr = aval(segs[lab]); n = len(gr)
    ar = ranks([r["_f"][K] for r in gr]); nr = ranks([r["_net"] for r in gr])
    m = (n + 1) / 2
    cov = [(a - m) * (b - m) for a, b in zip(ar, nr)]
    neg_idx = sorted([i for i in range(n) if cov[i] < 0], key=lambda i: (cov[i], int(gr[i]["seq"])))
    drop = neg_idx[:2]; keep = [gr[i] for i in range(n) if i not in set(drop)]
    exp = EXP_RESID[lab]
    assert len(keep) == exp[0] and sum(r["_net"] > 0 for r in keep) == exp[1], lab
    assert abs(st.mean([r["_net"] for r in keep]) - exp[2]) < 1.5e-6, lab
    assert abs(rho_of(keep) - exp[3]) < 5.5e-5, (lab, rho_of(keep))
    print(f"RESIDDROP {lab} dropped=" + ",".join(
        f"seq={gr[i]['seq']}:{gr[i]['code']}:amt={gr[i]['_f'][K]:.6f}:net05={gr[i]['_net']:+.6f}"
        for i in drop) + f" resid_n={len(keep)}")
    resid_by_seg[lab] = keep; resid_all += keep
    if len(neg_idx) > 2 and cov[neg_idx[2]] == cov[neg_idx[1]]:
        alt_drop = neg_idx[:1] + [neg_idx[2]]
        alt_keep = [gr[i] for i in range(n) if i not in set(alt_drop)]
        if lab == "2026-10seg": resid_alt10 = alt_keep
assert len(resid_all) == 27 and sum(r["_net"] > 0 for r in resid_all) == 4
assert abs(st.mean([r["_net"] for r in resid_all]) - (-0.058731)) < 1.5e-6
assert abs(st.median([r["_net"] for r in resid_all]) - (-0.049665)) < 1.5e-6
lt = [r for r in resid_all if r["_f"][K] < 1]; ge = [r for r in resid_all if r["_f"][K] >= 1]
assert (len(lt), sum(r["_net"] > 0 for r in lt)) == (19, 2)
assert (len(ge), sum(r["_net"] > 0 for r in ge)) == (8, 2)
assert abs(st.mean([r["_net"] for r in lt]) - (-0.068325)) < 1.5e-6
assert abs(st.mean([r["_net"] for r in ge]) - (-0.035945)) < 1.5e-6
for tc, exp_mean, exp_win in [(0.0025, -0.056231, 4), (0.005, -0.058731, 4), (0.01, -0.063731, 3)]:
    assert abs(st.mean([r["_gross"]-tc for r in resid_all]) - exp_mean) < 1.5e-6, tc
    assert sum(r["_gross"]-tc > 0 for r in resid_all) == exp_win, tc
na_seg = [r for r in seg34c if r["_f"][K] is None]
assert len(na_seg) == 1 and na_seg[0]["seq"] == "812"
print("ASSERT5147resid OK: resid n=12/8/7 win=2/12,0/8,2/7 net_mean=-0.044500/-0.079364/-0.059545 "
      "rho=-0.0769/-0.0476/+0.0000; pooled27 win=4/27 net_mean=-0.058731 net_median=-0.049665; "
      "band amt<1 n=19 win=2 net_mean=-0.068325, amt>=1 n=8 win=2 net_mean=-0.035945; "
      "pooled27 cost net_mean=-0.056231/-0.058731/-0.063731 win=4/4/3; NA seq=812 amt=NA fail-closed")

# 全池/剔三段池断言对账5147 RESID/RESIDCOST
for tag, gr, exp_n, exp_mean, exp_wins in [
        ("comp439", comp, 437, 0.013331, (232, 223, 213)),
        ("rest405_ex_seg34", rest, 404, 0.019093, (226, 217, 208))]:
    g = aval(gr); assert len(g) == exp_n, tag
    assert abs(st.mean([r["_net"] for r in g]) - exp_mean) < 1.5e-6, tag
    assert tuple(sum(r["_gross"]-tc > 0 for r in g) for tc in (0.0025, 0.005, 0.01)) == exp_wins, tag
print("ASSERT5147pool OK: comp amt n=437 net_mean05=+0.013331 win=232/223/213; "
      "rest amt n=404 net_mean05=+0.019093 win=226/217/208")

# ---- (1) 新增量: 逐池 x 自然档 x 三成本 净均/净中位/胜数 + 档内差不变性 ----
TCS = (0.0025, 0.005, 0.01)
POOLS = [(f"{lab}_resid", resid_by_seg[lab]) for lab, *_ in SEGS] + [
    ("2026-10seg_resid_tiealt", resid_alt10),
    ("resid_pooled27", resid_all),
    ("seg33_orig_amt", aval(seg34c)),
    ("comp439_amt437", aval(comp)),
    ("rest405_ex_seg34_amt404", aval(rest)),
    ("rest2026_92", aval(rest26)),
]
print("\n== 5152 band x cost: net=gross-tc; diff = amt<1 minus amt>=1 ==")
for tag, gr in POOLS:
    g = aval(gr)
    bands = [("amt<1", [r for r in g if r["_f"][K] < 1]),
             ("amt>=1", [r for r in g if r["_f"][K] >= 1])]
    gross_diff_mean = st.mean([r["_gross"] for r in bands[0][1]]) - st.mean([r["_gross"] for r in bands[1][1]])
    gross_diff_med = st.median([r["_gross"] for r in bands[0][1]]) - st.median([r["_gross"] for r in bands[1][1]])
    diffs_mean, diffs_med = [], []
    for tc in TCS:
        cells = []
        for bname, bg in bands:
            nm = st.mean([r["_gross"]-tc for r in bg])
            nd = st.median([r["_gross"]-tc for r in bg])
            wn = sum(r["_gross"]-tc > 0 for r in bg)
            cells.append((nm, nd, wn, wn/len(bg)))
            print(f"BANDCOST {tag} {bname} tc={tc:.4f} n={len(bg)} net_mean={nm:+.6f} "
                  f"net_median={nd:+.6f} win={wn}/{len(bg)} win_rate={wn/len(bg):.4f}")
        d_mean = cells[0][0] - cells[1][0]
        d_med = cells[0][1] - cells[1][1]
        d_wr = cells[0][3] - cells[1][3]
        diffs_mean.append(d_mean); diffs_med.append(d_med)
        print(f"BANDDIFF {tag} tc={tc:.4f} diff_net_mean(lt1-ge1)={d_mean:+.6f} "
              f"diff_net_median={d_med:+.6f} diff_win_rate={d_wr:+.4f} "
              f"win_lt1={cells[0][2]}/{len(bands[0][1])} win_ge1={cells[1][2]}/{len(bands[1][1])}")
    # 不变性断言: 三成本档内差恒等于毛收益档内差(浮点误差内)
    assert max(abs(d - gross_diff_mean) for d in diffs_mean) < 1e-12, tag
    assert max(abs(d - gross_diff_med) for d in diffs_med) < 1e-12, tag
    print(f"INVARIANT {tag} gross_diff_mean={gross_diff_mean:+.6f} gross_diff_median={gross_diff_med:+.6f} "
          f"max_abs_dev_mean_across_tc={max(abs(d-gross_diff_mean) for d in diffs_mean):.3e} "
          f"max_abs_dev_median_across_tc={max(abs(d-gross_diff_med) for d in diffs_med):.3e} OK")

# ---- (2) 胜负翻转笔: 毛收益落点 ----
print("\n== win/lose flips across cost steps: gross in (0.0025,0.005] flips 0.25->0.5; (0.005,0.01] flips 0.5->1 ==")
for tag, gr in POOLS:
    g = aval(gr)
    for bname, bg in [("amt<1", [r for r in g if r["_f"][K] < 1]),
                      ("amt>=1", [r for r in g if r["_f"][K] >= 1]),
                      ("all", g)]:
        f1 = [r for r in bg if 0.0025 < r["_gross"] <= 0.005]
        f2 = [r for r in bg if 0.005 < r["_gross"] <= 0.01]
        print(f"FLIPCOUNT {tag} {bname} n={len(bg)} flip_025to05={len(f1)} flip_05to10={len(f2)} "
              f"win025={sum(r['_gross']>0.0025 for r in bg)} win05={sum(r['_gross']>0.005 for r in bg)} "
              f"win10={sum(r['_gross']>0.01 for r in bg)}")
    # 残余类池逐笔列翻转笔(全池/剔三段池只报计数,避免刷屏)
    if "resid" in tag or tag == "seg33_orig_amt":
        for r in sorted(g, key=lambda x: x["_gross"]):
            if 0.0025 < r["_gross"] <= 0.01:
                step = "0.25->0.5" if r["_gross"] <= 0.005 else "0.5->1"
                print(f"FLIP {tag} seq={r['seq']} code={r['code']} seg={seg_of.get(r['seq'],'-')} "
                      f"amt_ratio={r['_f'][K]:.6f} band={'amt<1' if r['_f'][K]<1 else 'amt>=1'} "
                      f"gross={r['_gross']:+.6f} net025={r['_gross']-0.0025:+.6f} "
                      f"net05={r['_gross']-0.005:+.6f} net10={r['_gross']-0.01:+.6f} flips_at={step}")
        # 残余胜笔毛收益全列(证明其余胜笔距1%阈值多远)与最接近阈值的负笔
        wins = sorted([r for r in g if r["_gross"] > 0.0025], key=lambda x: x["_gross"])
        print(f"WINLIST {tag} win@025 n={len(wins)} gross_sorted=" +
              ",".join(f"seq={r['seq']}:{r['_gross']:+.6f}:{'lt1' if r['_f'][K]<1 else 'ge1'}" for r in wins))

# 残余27笔毛收益分布对三阈值的位置(计数对账)
for lo, hi, lab in [(-9, 0.0025, "gross<=0.25% lose@all3"),
                    (0.0025, 0.005, "0.25%<gross<=0.5% flip@0.5"),
                    (0.005, 0.01, "0.5%<gross<=1% flip@1"),
                    (0.01, 9, "gross>1% win@all3")]:
    c = sum(lo < r["_gross"] <= hi for r in resid_all)
    print(f"GROSSBIN resid_pooled27 {lab} n={c}/27")

# ---- P2对照量(同5147) ----
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
for tc in TCS:
    print(f"COST tc={tc:.4f} seg34_net_mean={st.mean([r['_gross']-tc for r in seg34]):+.6f} "
          f"seg34_win={sum(r['_gross']-tc>0 for r in seg34)}/34 "
          f"all913_net_mean={st.mean([r['_gross']-tc for r in closed]):+.6f} "
          f"all913_win={sum(r['_gross']-tc>0 for r in closed)}/913")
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
print("\nNOTE audit only (5152 residual band x cost sensitivity): net=gross-tc with same tc both bands, "
      "so band mean/median diff is algebraically invariant to tc (asserted <1e-12); only win counts flip, "
      "exactly for gross in (0.25%,0.5%] / (0.5%,1%]; dropping top1+top2 negative-cov trades is post-hoc "
      "composition audit, NOT a filter rule; no threshold scanned; control group (mainboard equal-weight + "
      "random) and rolling OOS not rerun, unverified; amt NA for 1 March-seg trade seq=812 (5147)")
print("formal_pass=0")
