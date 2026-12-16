#!/usr/bin/env python3
"""5127: 2026三段普跌入场特征审计(续5122),只审计不立过滤不扫阈值,formal_pass=0。
对象=5122三段出场34笔(3月15/6月10/10月9,胜6,净均-5.6879%@0.5%)。
台账字段无冷度/价位(仅seq/code/entry/exit/hold/defer/gross/net/cap_ent/
burst_signal_day恒0/cand_prev_day/status),故入场前特征用本地日线
~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
(主板含退市,不复权,PIT isST;2023-12-12~2026-12-15,amount/isST/turnover
2026-12-09起缺失,本项入场均<=2026-11-16不受影响,缺失fail-closed剔除该特征)。
特征口径(入场日E=T+1收盘买,信号日T=E前一交易行;pre窗=E之前交易行,不含E):
  entry_close=E日close(买入价位); ret_pre20/60=close_T/close_{T-20/60}-1;
  pos60=(close_T-min(low,pre60))/(max(high,pre60)-min(low,pre60));
  dist_high60=close_T/max(close,pre60)-1;
  amt20=mean(amount,pre20)元,log10amt20; turn20=mean(turnover,pre20)(单位未核实,沿源);
  amt_ratio5_20=mean(amount,pre5)/mean(amount,pre20);
  updays20=pre20中close>prev_close天数占比; lu20=pre20中close/prev_close-1>=9.8%
    天数(近似涨停收盘,ST 5%档未单列,isST_T单独报;仅描述);
  isST_T=T日isST(缺失则该笔特征组fail-closed)。
对照: (1)台账字段:34笔 vs 全池已平仓913笔;(2)日线特征:34笔 vs 可计算池
  (已平仓且E行存在、pre60齐、isST_T非缺;数据始2023-12-12故2024-03前入场
  多不可计算,不可计算笔数明示)及其余笔(可计算池-34)、2026入场其余笔;
  (3)段内15/10/9与34笔内胜6/负28仅描述。百分位=34笔每笔在对照池中的
  经验百分位均值(50=与对照同分布)。不做显著性判定、不立过滤。
可复跑: cd 本目录 && python3 run.py > output.txt
  (LEDGER_62 / DAILY_3Y 环境变量可覆盖路径)"""
import csv, gzip, math, os, statistics as st
from collections import defaultdict
from datetime import date

LEDGER = os.environ.get("LEDGER_62", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-20261216-1317/5062_task/ledger_62_seed0.csv"))
DAILY = os.environ.get("DAILY_3Y", os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
rows = list(csv.DictReader(open(LEDGER))); LEDGER_FIELDS=list(rows[0].keys())
closed = [r for r in rows if r["status"] == "closed"]
for r in rows:
    r["_gross"] = float(r["gross_r"]); r["_net"] = r["_gross"] - 0.005
    r["_cap"] = float(r["cap_ent"]); r["_cand"] = int(r["cand_prev_day"])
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
# 断言对账5122
assert len(seg34) == 34 and sum(r["_net"] > 0 for r in seg34) == 6
assert abs(st.mean([r["_net"] for r in seg34]) - (-0.056879)) < 5e-7, st.mean([r["_net"] for r in seg34])
assert all(r["hold_days"] == "10" and r["defer_days"] == "0" for r in seg34)
print(f"ledger={LEDGER}\ndaily={DAILY}")
print(f"ledger rows={len(rows)} closed={len(closed)} open={len(rows)-len(closed)} "
      f"fields={LEDGER_FIELDS}")
print(f"ASSERT5122 OK: seg34 n=34 (15/10/9) win=6/34 net_mean={st.mean([r['_net'] for r in seg34]):+.6f} "
      f"net_median={st.median([r['_net'] for r in seg34]):+.6f} hold10/defer0 all")
print(f"ledger-field note: burst_signal_day values={sorted(set(r['burst_signal_day'] for r in rows))} "
      f"(burst day never enters slot, no variance); cand_prev_day closed range="
      f"{min(r['_cand'] for r in closed)}..{max(r['_cand'] for r in closed)}")

# ---- 日线: 只留台账代码、<=2026-11-30 ----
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

def features(r):
    """返回dict或None(不可计算原因计入r['_why'])。pre窗不含入场日。"""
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
    x = dict(entry_close=fnum(bs[e]["close"]), close_T=cT,
             ret_pre20=cT/closes[-21]-1, ret_pre60=cT/closes[0]-1,
             pos60=(cT-lo)/(hi-lo) if hi > lo else None,
             dist_high60=cT/max(closes)-1,
             amt20=amt20, log10amt20=math.log10(amt20) if amt20 else None,
             turn20=st.mean(turns20) if all(v is not None for v in turns20) else None,
             amt_ratio5_20=(amt5/amt20 if amt5 and amt20 else None),
             updays20=up/20, lu20=float(lu), isST_T=float(T["isST"]))
    # 出场价对账(不复权,除权日可偏离,仅报偏离分布)
    if r["exit_date"] in idx and x["entry_close"]:
        x["gross_check_diff"] = fnum(bs[idx[r["exit_date"]]]["close"])/x["entry_close"]-1-r["_gross"]
    return x

for r in closed: r["_f"] = features(r)
comp = [r for r in closed if r["_f"]]
seg34c = [r for r in seg34 if r["_f"]]
rest = [r for r in comp if r["seq"] not in seg_of]
rest26 = [r for r in rest if r["entry_date"][:4] == "2026"]
why = defaultdict(int)
for r in closed:
    if not r["_f"]: why[r.get("_why", "?").split("(")[0]] += 1
print(f"FUNNEL closed={len(closed)} -> daily_feature_computable={len(comp)} "
      f"(entry {min(r['entry_date'] for r in comp)}..{max(r['entry_date'] for r in comp)}) "
      f"not_computable={len(closed)-len(comp)} reasons={dict(why)}")
print(f"FUNNEL seg34 computable={len(seg34c)}/34 rest={len(rest)} rest2026entry={len(rest26)} "
      f"comp_by_entry_year={ {y: sum(r['entry_date'][:4]==y for r in comp) for y in sorted(set(r['entry_date'][:4] for r in comp))} }")
gd = [r["_f"]["gross_check_diff"] for r in comp if "gross_check_diff" in r["_f"]]
print(f"GROSSCHECK exit_close/entry_close-1-gross_r: n={len(gd)} median={st.median(gd):+.6f} "
      f"abs>0.001: {sum(abs(v)>0.001 for v in gd)} abs>0.01: {sum(abs(v)>0.01 for v in gd)} "
      f"(unadjusted prices, ex-div days may deviate; not used to alter ledger)")

def pctile(sorted_vals, v):
    import bisect
    if not sorted_vals: return float("nan")
    lo=bisect.bisect_left(sorted_vals, v); hi=bisect.bisect_right(sorted_vals, v)
    return 100.0*(lo+0.5*(hi-lo))/len(sorted_vals)  # mid-rank, ties handled

def q(vals, p):
    s = sorted(vals); 
    if not s: return float("nan")
    k = (len(s)-1)*p; lo, hi = int(math.floor(k)), int(math.ceil(k))
    return s[lo] if lo == hi else s[lo]+(s[hi]-s[lo])*(k-lo)

def summ(lab, groups, keyfn):
    """groups: [(name, rows)]; keyfn(r)->value|None。打印n/mean/median/p25/p75 + 首组在第二组的百分位均值。"""
    print(f"\n-- {lab} --")
    ref = None
    for i, (name, gr) in enumerate(groups):
        vals = [keyfn(r) for r in gr]; vals = [v for v in vals if v is not None]
        if i == 1: ref = sorted(vals)
        print(f"FEAT {lab} group={name} n={len(vals)} mean={st.mean(vals):+.6f} median={st.median(vals):+.6f} "
              f"p25={q(vals,0.25):+.6f} p75={q(vals,0.75):+.6f} min={min(vals):+.6f} max={max(vals):+.6f}")
    if ref:
        vals0 = [keyfn(r) for r in groups[0][1]]; vals0 = [v for v in vals0 if v is not None]
        ps = [pctile(ref, v) for v in vals0]
        print(f"FEAT {lab} pctile_of_{groups[0][0]}_in_{groups[1][0]}: mean={st.mean(ps):.2f} median={st.median(ps):.2f} "
              f"(50=same distribution)")

print("\n== ledger fields: seg34 vs all closed 913 ==")
for lab, fn in [("cand_prev_day", lambda r: float(r["_cand"])),
                ("cap_ent", lambda r: r["_cap"])]:
    summ(lab, [("seg34", seg34), ("all913", closed), ("rest_all", [r for r in closed if r["seq"] not in seg_of])], fn)

print("\n== daily pre-entry features: seg34 vs computable rest / 2026-entry rest ==")
FEATS = ["entry_close", "ret_pre20", "ret_pre60", "pos60", "dist_high60",
         "log10amt20", "amt20", "turn20", "amt_ratio5_20", "updays20", "lu20", "isST_T"]
for lab in FEATS:
    summ(lab, [("seg34", seg34c), ("rest_comp", rest), ("rest2026", rest26), ("comp_all", comp)],
         lambda r, k=lab: r["_f"][k])

print("\n== per-seg medians (daily features, descriptive) ==")
for lab, *_ in SEGS:
    gr = [r for r in seg34c if seg_of[r["seq"]] == lab]
    print(f"SEGFEAT {lab} n={len(gr)} " + " ".join(
        f"{k}_med={st.median([r['_f'][k] for r in gr if r['_f'][k] is not None]):+.6f}" for k in FEATS)
        + f" cand_med={st.median([r['_cand'] for r in gr]):.1f} net_mean={st.mean([r['_net'] for r in gr]):+.6f}")
win34 = [r for r in seg34c if r["_net"] > 0]; lose34 = [r for r in seg34c if r["_net"] < 0]
for name, gr in (("win6", win34), ("lose28", lose34)):
    print(f"SEGFEAT {name} n={len(gr)} " + " ".join(
        f"{k}_med={st.median([r['_f'][k] for r in gr if r['_f'][k] is not None]):+.6f}" for k in FEATS)
        + f" cand_med={st.median([r['_cand'] for r in gr]):.1f} net_mean={st.mean([r['_net'] for r in gr]):+.6f}")

print("\n== seg34 per-trade (entry features) ==")
fmt=lambda v: f"{v:.6f}" if v is not None else "NA_missing_failclosed"
for r in sorted(seg34c, key=lambda r: (r["exit_date"], r["seq"])):
    f = r["_f"]
    print(f"TRADE {seg_of[r['seq']]} seq={r['seq']} code={r['code']} entry={r['entry_date']} exit={r['exit_date']} "
          f"net05={r['_net']:+.6f} cand={r['_cand']} entry_close={f['entry_close']:.4f} "
          f"ret_pre20={f['ret_pre20']:+.6f} ret_pre60={f['ret_pre60']:+.6f} pos60={f['pos60']:.6f} "
          f"dist_high60={f['dist_high60']:+.6f} log10amt20={fmt(f['log10amt20'])} turn20={fmt(f['turn20'])} "
          f"amt_ratio5_20={fmt(f['amt_ratio5_20'])} updays20={f['updays20']:.2f} lu20={f['lu20']:.0f} isST_T={f['isST_T']:.0f}")

# ---- P2对照量 ----
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
for tc in (0.0025, 0.005, 0.01):
    print(f"COST tc={tc:.4f} seg34_net_mean={st.mean([r['_gross']-tc for r in seg34]):+.6f} "
          f"seg34_win={sum(r['_gross']-tc>0 for r in seg34)}/34 all913_net_mean={st.mean([r['_gross']-tc for r in closed]):+.6f}")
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

print("\nNOTE audit only: no filter/threshold proposed or scanned; percentile 50=same as reference pool; "
      "daily pool starts 2023-12-12 so pre-2024-03 entries mostly not computable (funnel above), "
      "full-pool ledger-field comparison (913) and computable-pool daily comparison are different pools, do not mix")
print("NOTE prices unadjusted; prev_close is prior close not official preclose (ex-div unverified); "
      "turnover unit unverified; lu20 is >=9.8% close approximation, ST 5% band not separated; "
      "control group (mainboard equal-weight + random) and rolling OOS not rerun, unverified")
print("formal_pass=0")
