#!/usr/bin/env python3
"""917 — 912两段178候选开盘分布(复用912/907口径原样,trials=0,只描述不改参数)。
候选=rp60_le05级(次低12周段62+最低15周段116=178);开盘比op=O[t]/Cf[t-1];
距0.97上界距离d=op-0.97(正=在带上方,负=在带下方/带内)。原907:  903的rp60低转化段对照:全部现金段rp60转化分布与15周段
(2024-09-16至2024-12-23)排名、段长与转化关系,只描述不改参数,trials=0。
定义复用898(/tmp/run898.py):W4信号(前日涨停R>=0.095/前2日无涨停/主板valid
非ST价>=3/rp60<=0.5/次日开盘带0.96-0.97)、现金周=0.5%成本中位种子该ISO周
无成交(309周)、主板等权周收益(valid股日R均值连乘,含ST/退市至消失,无成本)。
漏斗五级沿用896:lu_prev/no_lu_prev2/main_valid_nonST_price3/rp60_le05/
open_band_9697(898的n_cand=rp60级,band_hit=open_band级);另加898开盘桶。
周归属=入场日t的ISO周一。无门(gate)概念:898/W4无门状态,本项不设门。"""
import hashlib, json, os
from datetime import date, timedelta
import numpy as np, pandas as pd

W = os.path.expanduser("~/workspace/18w-work"); DATA = W + "/data"
CAPITAL = 10_000.0
EXP_SHA = {f"{DATA}/cache_full5_v2.npz": "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605",
           f"{W}/bs_aligned_v2.npz": "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"}
for p, exp in EXP_SHA.items():
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"SHA {os.path.basename(p)} {h} match={h == exp}", flush=True)
    assert h == exp, "SHA mismatch — STOP"
print("SHA GATE PASSED", flush=True)

d = np.load(f"{DATA}/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
ISST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
assert main.all()
print(f"v2 universe T={T} N={N} {days[0]}..{days[-1]} main_all=True", flush=True)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
s = didx["2021-01-04"]; e = didx["2026-11-30"]
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"): rp60 = (Cf - L60) / (H60 - L60)

# ---- 周框架(898同):309个ISO周一 ----
d0, d1 = date.fromisoformat(days[s]), date.fromisoformat(days[e])
mondays = []; cur = d0 - timedelta(days=d0.weekday())
while cur <= d1: mondays.append(cur); cur += timedelta(days=7)
assert len(mondays) == 309
midx = {m: k for k, m in enumerate(mondays)}
def wk_of(t):
    dd = date.fromisoformat(days[t]); return midx[dd - timedelta(days=dd.weekday())]

# ---- 逐入场日漏斗(896五级+898开盘桶),聚合到周 ----
STAGES = ["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"]
BUCKETS = ["open_missing","lt_0905","band_low_0905_096","band_hit","band_high_097_1095","sealed_ge_1095"]
wk_stage = {k: np.zeros(len(mondays), int) for k in STAGES}
wk_bucket = {k: np.zeros(len(mondays), int) for k in BUCKETS}
wk_entry_days = np.zeros(len(mondays), int); wk_sig_days = np.zeros(len(mondays), int)
wk_cand_days = np.zeros(len(mondays), int)
sig = {}; cand_records = []  # (week_idx, entry_t, op) rp60候选开盘比,917新增采集,不改漏斗
for t in range(s + 1, e):
    k = wk_of(t); wk_entry_days[k] += 1
    a = LU[t-1]; wk_stage["lu_prev"][k] += int(a.sum())
    a = a & ~LU[t-2]; wk_stage["no_lu_prev2"][k] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
    wk_stage["main_valid_nonST_price3"][k] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    wk_stage["rp60_le05"][k] += int(a.sum())
    cand = np.where(a)[0]
    if len(cand):
        wk_cand_days[k] += 1
        op = O[t, cand] / Cf[t-1, cand]
        cand_records.extend((k, t, float(r)) for r in op)
        for r in op:
            if not np.isfinite(r): wk_bucket["open_missing"][k] += 1
            elif r < 0.905: wk_bucket["lt_0905"][k] += 1
            elif r < 0.96: wk_bucket["band_low_0905_096"][k] += 1
            elif r <= 0.97: wk_bucket["band_hit"][k] += 1
            elif r < 1.095: wk_bucket["band_high_097_1095"][k] += 1
            else: wk_bucket["sealed_ge_1095"][k] += 1
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        wk_stage["open_band_9697"][k] += len(keep)
        if len(keep): sig[t] = [int(i) for i in keep]; wk_sig_days[k] += 1
n_sig = sum(len(v) for v in sig.values())
print(f"SIGNALS days={len(sig)} total={n_sig} funnel_total=" +
      " ".join(f"{k}={int(wk_stage[k].sum())}" for k in STAGES), flush=True)
print("BUCKETS total " + " ".join(f"{k}={int(wk_bucket[k].sum())}" for k in BUCKETS), flush=True)
assert n_sig == 247 and len(sig) == 186, "signal anchor mismatch — STOP"
assert int(wk_stage["open_band_9697"].sum()) == 247
assert int(wk_bucket["band_hit"].sum()) == 247
print("SIGNAL ANCHOR PASSED 247/186", flush=True)

# ---- 中位种子成交(898 run_single/exit/lot逐字复用,仅0.5%成本) ----
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op <= 0: return 0.0
    sh = int(CAPITAL // (op * 100)) * 100
    return (sh * op / CAPITAL) if sh > 0 else 0.0
def run_single(cost=0.005, seeds=range(30)):
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = s
        for en in sorted(sig):
            if en < free or en >= e: continue
            idx = [i for i in sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(en, i, en + 1)
            if x is None or x <= en: continue
            tl.append(dict(en=en, ex=x, i=int(i))); free = x + 1
        taken = []; free2 = s
        for tr in tl:
            en, x, i = tr["en"], tr["ex"], tr["i"]
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, sym=syms[i],
                              r=float(C[x, i]/O[en, i]-1), f=float(f), cost=cost, yr=int(yrs[en])))
            free2 = x + 1
        eq = 1.0
        for tr in taken: eq *= (1 + tr["f"] * (tr["r"] - tr["cost"]))
        runs.append(dict(terminal=float(eq), trades=taken))
    return runs
runs = run_single()
terms = np.array([r["terminal"] for r in runs])
med_i = int(np.argsort(terms)[15]); mrun = runs[med_i]
cnt = np.zeros(len(mondays), int); wk_ret = np.ones(len(mondays))
for tr in mrun["trades"]:
    k = wk_of(tr["en"]); cnt[k] += 1; wk_ret[k] *= 1 + tr["f"] * (tr["r"] - tr["cost"])
wk_ret -= 1; cash = cnt == 0
def seg_median(lo, hi):
    vals = []
    for r in runs:
        fac = [1 + t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if lo <= t["yr"] <= hi]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return round(float(np.nanmedian(vals)), 4)
def yearly_median():
    out = {}
    for y in range(2021, 2027):
        vals = []
        for r in runs:
            fac = [1 + t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if t["yr"] == y]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        out[str(y)] = round(float(np.nanmedian(vals)), 4)
    return out
eq_curve = np.concatenate([[1.0], np.cumprod([1 + t["f"]*(t["r"]-t["cost"]) for t in mrun["trades"]])])
maxdd_med = float(np.min(eq_curve / np.maximum.accumulate(eq_curve) - 1))
wk_t = float(np.mean(wk_ret) / (np.std(wk_ret, ddof=1) / np.sqrt(len(wk_ret))))
term_med, term_p10, term_p90 = (round(float(np.median(terms)),4),
    round(float(np.percentile(terms,10)),4), round(float(np.percentile(terms,90)),4))
print(f"MEDIAN_SEED idx={med_i} trades={len(mrun['trades'])} terminal_median={term_med} "
      f"p10={term_p10} p90={term_p90} seg21_23={seg_median(2021,2023)} seg24_26={seg_median(2024,2026)} "
      f"maxdd_median_seed={maxdd_med:.4f} weekly_t={wk_t:.2f} weekly_mean={np.mean(wk_ret):.6f}", flush=True)
print(f"YEARLY median_across_seeds {json.dumps(yearly_median())}", flush=True)
assert (term_med, term_p10, term_p90) == (3.7996, 2.8857, 4.7325), "898 terminal anchor mismatch"
assert (seg_median(2021,2023), seg_median(2024,2026)) == (2.6825, 1.3892)

# ---- 等权周收益(898同) ----
daily_ew = np.zeros(T)
for t in range(s, e + 1):
    m = valid[t]; daily_ew[t] = float(np.mean(R[t, m])) if np.any(m) else 0.0
ew_week = np.zeros(len(mondays)); ew_ndays = np.zeros(len(mondays), int)
for t in range(s, e + 1):
    k = wk_of(t); ew_week[k] = (1 + ew_week[k]) * (1 + daily_ew[t]) - 1; ew_ndays[k] += 1

# ---- 898锚点核对 ----
yearly_cash = {str(y): int(np.sum(cash & np.array([m.year == y for m in mondays]))) for y in range(2021, 2027)}
streaks = []; i = 0
while i < len(mondays):
    if cash[i]:
        j = i
        while j + 1 < len(mondays) and cash[j+1]: j += 1
        streaks.append(dict(start=str(mondays[i]), end=str(mondays[j]), len=int(j-i+1),
                            ew_cum=round(float(np.prod(1+ew_week[i:j+1])-1), 6)))
        i = j + 1
    else: i += 1
streaks_sorted = sorted(streaks, key=lambda z: (-z["len"], z["start"]))
ew_cash_cum = round(float(np.prod(1+ew_week[cash])-1), 6)
ew_trade_cum = round(float(np.prod(1+ew_week[~cash])-1), 6)
print(f"ANCHOR898 cash={int(cash.sum())}/309 trade={int((~cash).sum())} yearly_cash={json.dumps(yearly_cash)} "
      f"ew_cash_cum={ew_cash_cum} ew_trade_cum={ew_trade_cum}", flush=True)
print(f"ANCHOR898 top_streaks={json.dumps(streaks_sorted[:4], ensure_ascii=False)}", flush=True)
assert int(cash.sum()) == 189 and int((~cash).sum()) == 120
assert [yearly_cash[str(y)] for y in range(2021, 2027)] == [33,28,41,33,38,16]
assert round(ew_cash_cum, 4) == 2.0525 and round(ew_trade_cum, 4) == -0.5535, (ew_cash_cum, ew_trade_cum)
assert streaks_sorted[0]["len"] == 21
seg = streaks_sorted[1]
assert seg["start"] == "2024-09-16" and seg["end"] == "2024-12-23" and seg["len"] == 15, seg
print("898 ANCHORS ALL PASSED (189/309, yearly 33/28/41/33/38/16, EW +2.0525/-0.5535, "
      "longest21, 2nd=2024-09-16..2024-12-23 len15)", flush=True)

# ---- 903锚点:15周段转化0.0253 vs全期0.2231、116候选 ----
k0, k1 = midx[date(2024,9,16)], midx[date(2024,12,23)]
seg_main = int(wk_stage["main_valid_nonST_price3"][k0:k1+1].sum())
seg_rp = int(wk_stage["rp60_le05"][k0:k1+1].sum())
all_main = int(wk_stage["main_valid_nonST_price3"].sum()); all_rp = int(wk_stage["rp60_le05"].sum())
seg_conv = seg_rp/seg_main; all_conv = all_rp/all_main
print(f"ANCHOR903 seg15 main={seg_main} rp60_cand={seg_rp} conv={seg_conv:.4f} "
      f"all309 main={all_main} rp60={all_rp} conv={all_conv:.4f} seg_ew_cum={seg['ew_cum']}", flush=True)
assert (seg_main, seg_rp, round(seg_conv,4)) == (4577, 116, 0.0253)
assert (all_main, all_rp, round(all_conv,4)) == (58229, 12993, 0.2231)
print("903 ANCHORS PASSED (conv 0.0253 vs 0.2231, 116 cand, 15wk)", flush=True)

# ---- 全部现金段(连续cash周,898/903同定义)逐段rp60转化 ----
# streaks已按时间序构建;补齐漏斗合计。转化=rp60_le05/main_valid_nonST_price3(903同)。
segs = []
for st in streaks:
    a = midx[date.fromisoformat(st["start"])]; b_ = midx[date.fromisoformat(st["end"])]
    assert b_-a+1 == st["len"] and cash[a:b_+1].all()
    tot = {k: int(wk_stage[k][a:b_+1].sum()) for k in STAGES}
    segs.append(dict(start=st["start"], end=st["end"], len=st["len"], ew_cum=st["ew_cum"],
                     **tot, conv=(tot["rp60_le05"]/tot["main_valid_nonST_price3"]
                                  if tot["main_valid_nonST_price3"] else None),
                     open_conv=(tot["open_band_9697"]/tot["rp60_le05"] if tot["rp60_le05"] else None)))
# ---- 912: 907锚点 + 次低12周段 vs 15周段并排(只描述,trials=0) ----
n_seg=len(segs); tot_weeks=sum(x["len"] for x in segs)
valid_segs=[x for x in segs if x["conv"] is not None]
conv_all=np.array([x["conv"] for x in valid_segs])
med_conv=float(np.median(conv_all))
ranked=sorted(valid_segs,key=lambda x:(x["conv"],x["start"]))
low,second=ranked[0],ranked[1]
print(f"ANCHOR907 n_segs={n_seg} n_valid={len(valid_segs)} total_cash_weeks={tot_weeks} "
      f"conv_median={med_conv:.4f} lowest={low['start']}..{low['end']} len={low['len']} conv={low['conv']:.4f} "
      f"second={second['start']}..{second['end']} len={second['len']} conv={second['conv']:.4f}",flush=True)
assert tot_weeks==189
assert n_seg==57 and len(valid_segs)==53, (n_seg,len(valid_segs))  # 907:53段=转化有效段(分母>0)
assert round(med_conv,4)==0.1786, med_conv
assert (low["start"],low["end"],low["len"],round(low["conv"],4))==("2024-09-16","2024-12-23",15,0.0253), low
assert second["len"]==12 and round(second["conv"],4)==0.0255, second
print("907 ANCHORS PASSED (57 cash segs, 53 valid, median 0.1786, lowest 0.0253 15wk, second 0.0255 12wk)",flush=True)
# 全期/现金合计对照(903口径)
w_main=sum(x["main_valid_nonST_price3"] for x in valid_segs); w_rp=sum(x["rp60_le05"] for x in valid_segs)
print(f"WEIGHTED all_cash main={w_main} rp60={w_rp} conv={w_rp/w_main:.4f}",flush=True)
assert (w_main,w_rp,round(w_rp/w_main,4))==(33790,4341,0.1285)

# ---- 917: 两段178候选开盘比分布 + 距0.97上界距离构成(只描述,trials=0) ----
# 分箱为描述用固定刻度(0.01/0.02等),不试参数、不立规则;分母注明有限值/全部。
def seg_ops(x):
    a = midx[date.fromisoformat(x["start"])]; b_ = midx[date.fromisoformat(x["end"])]
    rec = [(t, op) for (k, t, op) in cand_records if a <= k <= b_]
    return a, b_, rec

OP_BINS = [("<0.905", lambda r: r < 0.905),
           ("[0.905,0.96)", lambda r: 0.905 <= r < 0.96),
           ("[0.96,0.97]hit", lambda r: 0.96 <= r <= 0.97),
           ("(0.97,0.98]", lambda r: 0.97 < r <= 0.98),
           ("(0.98,0.99]", lambda r: 0.98 < r <= 0.99),
           ("(0.99,1.00]", lambda r: 0.99 < r <= 1.00),
           ("(1.00,1.02]", lambda r: 1.00 < r <= 1.02),
           ("(1.02,1.03]", lambda r: 1.02 < r <= 1.03),
           ("(1.03,1.05]", lambda r: 1.03 < r <= 1.05),
           ("(1.05,1.07]", lambda r: 1.05 < r <= 1.07),
           ("(1.07,1.09]", lambda r: 1.07 < r <= 1.09),
           ("(1.09,1.095)", lambda r: 1.09 < r < 1.095),
           (">=1.095sealed", lambda r: r >= 1.095)]
# 距离d=op-0.97分箱(与上表一一对应换算,单列便于读"离上界多远")
D_BINS = [("d<=-0.065", lambda d: d <= -0.065),
          ("-0.065<d<-0.01", lambda d: -0.065 < d < -0.01),
          ("-0.01<=d<=0", lambda d: -0.01 <= d <= 0),
          ("0<d<=0.01", lambda d: 0 < d <= 0.01),
          ("0.01<d<=0.02", lambda d: 0.01 < d <= 0.02),
          ("0.02<d<=0.03", lambda d: 0.02 < d <= 0.03),
          ("0.03<d<=0.05", lambda d: 0.03 < d <= 0.05),
          ("0.05<d<=0.08", lambda d: 0.05 < d <= 0.08),
          ("0.08<d<=0.12", lambda d: 0.08 < d <= 0.12),
          ("0.12<d<0.125", lambda d: 0.12 < d < 0.125),
          ("d>=0.125", lambda d: d >= 0.125)]

def describe(label, rec):
    ops_all = np.array([op for _, op in rec], float)
    ops = ops_all[np.isfinite(ops_all)]; d = ops - 0.97
    n, nf, miss = len(ops_all), len(ops), int(np.sum(~np.isfinite(ops_all)))
    qs = [0, 5, 10, 25, 50, 75, 90, 95, 100]
    qv = np.percentile(ops, qs)
    print(f"DIST {label} n={n} n_finite={nf} missing={miss}", flush=True)
    print(f"  OP mean={ops.mean():.6f} sd={ops.std(ddof=1):.6f} " +
          " ".join(f"p{q}={v:.6f}" for q, v in zip(qs, qv)), flush=True)
    print(f"  D=op-0.97 mean={d.mean():.6f} median={np.median(d):.6f} "
          f"p10={np.percentile(d,10):.6f} p90={np.percentile(d,90):.6f} "
          f"min={d.min():.6f} max={d.max():.6f}", flush=True)
    for name, fn in OP_BINS:
        c = int(np.sum([fn(r) for r in ops]))
        print(f"  OPBIN {label} {name} n={c} share_finite={c/nf:.4f} share_all={c/n:.4f}", flush=True)
    for name, fn in D_BINS:
        c = int(np.sum([fn(v) for v in d]))
        print(f"  DBIN {label} {name} n={c} share_finite={c/nf:.4f}", flush=True)
    above = d[d > 0]
    for w in (0.01, 0.02, 0.03, 0.05, 0.08):
        c = int(np.sum((d > 0) & (d <= w)))
        print(f"  WITHIN_ABOVE {label} 0<d<={w:.2f} n={c} share_finite={c/nf:.4f} "
              f"share_of_above={c/len(above):.4f}" if len(above) else
              f"  WITHIN_ABOVE {label} 0<d<={w:.2f} n={c}", flush=True)
    print(f"  SIDE {label} d<=0 n={int(np.sum(d<=0))} d>0 n={len(above)} "
          f"d>0.05 n={int(np.sum(d>0.05))} d>=0.125 n={int(np.sum(d>=0.125))}", flush=True)
    # 距上界最近的正距离5个(只给日期+op+d,不给个股名)
    pos = sorted([(op - 0.97, days[t], op) for t, op in rec if np.isfinite(op) and op > 0.97])[:5]
    print(f"  CLOSEST_ABOVE {label} " +
          " ".join(f"{dt}:op={op:.6f},d={dv:.6f}" for dv, dt, op in pos), flush=True)
    below = sorted([(op, days[t]) for t, op in rec if np.isfinite(op) and op <= 0.97], reverse=True)
    print(f"  AT_OR_BELOW {label} n={len(below)} " +
          " ".join(f"{dt}:op={op:.6f},d={op-0.97:.6f}" for op, dt in below), flush=True)
    return dict(label=label, n=n, n_finite=nf, missing=miss,
                op_mean=round(float(ops.mean()), 6), op_sd=round(float(ops.std(ddof=1)), 6),
                op_q={f"p{q}": round(float(v), 6) for q, v in zip(qs, qv)},
                d_median=round(float(np.median(d)), 6),
                op_bins={name: int(np.sum([fn(r) for r in ops])) for name, fn in OP_BINS},
                d_bins={name: int(np.sum([fn(v) for v in d])) for name, fn in D_BINS},
                within_above={f"{w:.2f}": int(np.sum((d > 0) & (d <= w)))
                              for w in (0.01, 0.02, 0.03, 0.05, 0.08)},
                n_above=int(len(above)), n_at_or_below=int(np.sum(d <= 0)))

a2, b2, rec_second = seg_ops(second)
a1, b1, rec_low = seg_ops(low)
print(f"SEG917 second12 {second['start']}..{second['end']} cand={len(rec_second)} "
      f"lowest15 {low['start']}..{low['end']} cand={len(rec_low)} total={len(rec_second)+len(rec_low)}",
      flush=True)
assert len(rec_second) == 62 and len(rec_low) == 116
# 与912开盘桶锚点核对
def bucket_counts(rec):
    ops = np.array([op for _, op in rec], float); f = ops[np.isfinite(ops)]
    return dict(missing=int(np.sum(~np.isfinite(ops))), lt_0905=int(np.sum(f < 0.905)),
                low=int(np.sum((f >= 0.905) & (f < 0.96))), hit=int(np.sum((f >= 0.96) & (f <= 0.97))),
                high=int(np.sum((f > 0.97) & (f < 1.095))), sealed=int(np.sum(f >= 1.095)))
bc2, bc1 = bucket_counts(rec_second), bucket_counts(rec_low)
print(f"BUCKET917 second12 {bc2} lowest15 {bc1}", flush=True)
assert bc2 == dict(missing=0, lt_0905=0, low=2, hit=0, high=56, sealed=4), bc2
assert bc1 == dict(missing=1, lt_0905=0, low=0, hit=0, high=92, sealed=23), bc1
print("912 BUCKET ANCHORS PASSED (62=2+56+4, 116=1miss+92+23, hit=0/0)", flush=True)

res_second = describe("second12", rec_second)
res_low = describe("lowest15", rec_low)
res_pool = describe("pooled178", rec_second + rec_low)
# 逐周构成:每周候选数/开盘比中位/最小(描述时间分布)
for label, a, b_ in (("second12", a2, b2), ("lowest15", a1, b1)):
    for kk in range(a, b_ + 1):
        ops = np.array([op for (k, t, op) in cand_records if k == kk], float)
        f = ops[np.isfinite(ops)]
        print(f"  WEEK917 {label} {mondays[kk]} n={len(ops)} n_finite={len(f)} " +
              (f"op_median={np.median(f):.6f} op_min={f.min():.6f} d_median={np.median(f)-0.97:.6f}"
               if len(f) else "op_median=NA"), flush=True)
# 两段差(次低-最低,纯描述)
print(f"DIFF917 op_mean second-lowest={res_second['op_mean']-res_low['op_mean']:.6f} "
      f"op_median={res_second['op_q']['p50']-res_low['op_q']['p50']:.6f} "
      f"d_median={res_second['d_median']-res_low['d_median']:.6f}", flush=True)
print("RESULT_JSON " + json.dumps(dict(second12=res_second, lowest15=res_low,
      pooled178=res_pool), ensure_ascii=False), flush=True)
print("DONE trials=0 descriptive only, no param change, no rule, paper only", flush=True)
