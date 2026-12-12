#!/usr/bin/env python3
"""903 — 898次长15周踏空段(2024-09-16至2024-12-23)构成:逐周等权涨幅+
信号稀缺漏斗级计数,只描述不改参数,trials=0。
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
sig = {}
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

# ---- 15周段逐周 ----
k0, k1 = midx[date(2024,9,16)], midx[date(2024,12,23)]
assert k1 - k0 + 1 == 15 and cash[k0:k1+1].all()
print(f"SEGMENT weeks_idx={k0}..{k1} n=15 all_cash=True prev_week={mondays[k0-1]} cash={bool(cash[k0-1])} "
      f"next_week={mondays[k1+1]} cash={bool(cash[k1+1])} seg_ew_cum={seg['ew_cum']}", flush=True)
rows = []
for k in range(k0, k1+1):
    row = dict(week=str(mondays[k]), ew=round(float(ew_week[k]),6), ew_ndays=int(ew_ndays[k]),
               entry_days=int(wk_entry_days[k]), sig_days=int(wk_sig_days[k]),
               cand_days=int(wk_cand_days[k]), trades=int(cnt[k]))
    for st in STAGES: row[st] = int(wk_stage[st][k])
    for bk in BUCKETS: row[bk] = int(wk_bucket[bk][k])
    rows.append(row)
    print("WEEK " + " ".join(f"{kk}={vv}" for kk, vv in row.items()), flush=True)

# ---- 分布对照:全期309/现金189/交易120/2024年周/段15周 ----
def dist(x):
    x = np.array(x, float)
    return dict(n=int(len(x)), mean=round(float(np.mean(x)),4), median=round(float(np.median(x)),4),
                p10=round(float(np.percentile(x,10)),4), p25=round(float(np.percentile(x,25)),4),
                p75=round(float(np.percentile(x,75)),4), p90=round(float(np.percentile(x,90)),4),
                min=round(float(np.min(x)),4), max=round(float(np.max(x)),4))
mask24 = np.array([m.year == 2024 for m in mondays]); mask_seg = np.zeros(len(mondays), bool); mask_seg[k0:k1+1] = True
groups = dict(all309=np.ones(len(mondays), bool), cash189=cash, trade120=~cash,
              year2024=mask24, seg15=mask_seg)
print(f"GROUP_N " + " ".join(f"{k}={int(v.sum())}" for k, v in groups.items()), flush=True)
for name, arr in [("ew_week", ew_week)] + [(st, wk_stage[st].astype(float)) for st in STAGES] + \
                 [("sig_days", wk_sig_days.astype(float)), ("cand_days", wk_cand_days.astype(float)),
                  ("entry_days", wk_entry_days.astype(float))]:
    print(f"DIST {name} " + " | ".join(f"{g}:{json.dumps(dist(arr[m]))}" for g, m in groups.items()), flush=True)
# 段周均在全期周分布中的分位(<=段周均的周占比)
for name, arr in [("ew_week", ew_week)] + [(st, wk_stage[st].astype(float)) for st in STAGES]:
    seg_mean = float(np.mean(arr[mask_seg])); seg_med = float(np.median(arr[mask_seg]))
    print(f"SEG_PCT {name} seg_weekly_mean={seg_mean:.4f} pct_of_all309_weeks_le_mean="
          f"{float(np.mean(arr <= seg_mean)):.4f} seg_weekly_median={seg_med:.4f} "
          f"pct_le_median={float(np.mean(arr <= seg_med)):.4f}", flush=True)
# 漏斗级间转化:段合计 vs 全期合计 vs 2024合计
for g in ("seg15", "all309", "year2024", "cash189", "trade120"):
    m = groups[g]; tot = {st: int(wk_stage[st][m].sum()) for st in STAGES}
    conv = {f"{STAGES[i+1]}_of_{STAGES[i]}": (round(tot[STAGES[i+1]]/tot[STAGES[i]],4) if tot[STAGES[i]] else None)
            for i in range(len(STAGES)-1)}
    bk = {k2: int(wk_bucket[k2][m].sum()) for k2 in BUCKETS}
    print(f"FUNNEL_TOT {g} weeks={int(m.sum())} " + " ".join(f"{k2}={v}" for k2, v in tot.items()) +
          f" conv={json.dumps(conv)} buckets={json.dumps(bk)}", flush=True)
# 等权段汇总
for g in ("seg15", "all309", "cash189", "trade120", "year2024"):
    x = ew_week[groups[g]]
    print(f"EW_SUM {g} n={len(x)} cum={float(np.prod(1+x)-1):.6f} mean={np.mean(x):.6f} "
          f"median={np.median(x):.6f} pos_share={float(np.mean(x>0)):.4f}", flush=True)
# 段内信号日/成交明细(应为现金段;有信号未成交须列明)
seg_sig = [(days[t], len(sig[t])) for t in sorted(sig) if k0 <= wk_of(t) <= k1]
seg_trades = [(days[t["en"]], t["sym"]) for t in mrun["trades"] if k0 <= wk_of(t["en"]) <= k1]
print(f"SEG_SIGNALS total={sum(v for _, v in seg_sig)} days={len(seg_sig)} detail={seg_sig}", flush=True)
print(f"SEG_TRADES median_seed={len(seg_trades)} detail={seg_trades}", flush=True)
print("RESULT_JSON " + json.dumps(dict(
    segment=seg, rows=rows, yearly_cash=yearly_cash,
    ew_cash_cum=ew_cash_cum, ew_trade_cum=ew_trade_cum,
    top_streaks=streaks_sorted[:4],
    funnel_tot_seg={st: int(wk_stage[st][mask_seg].sum()) for st in STAGES},
    funnel_tot_all={st: int(wk_stage[st].sum()) for st in STAGES},
    buckets_seg={k2: int(wk_bucket[k2][mask_seg].sum()) for k2 in BUCKETS},
    seg_signals=seg_sig, seg_trades=seg_trades), ensure_ascii=False), flush=True)
print("DONE trials=0 descriptive only, no param change, no gate, paper only", flush=True)
