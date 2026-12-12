#!/usr/bin/env python3
"""907 — 903的rp60低转化段对照:全部现金段rp60转化分布与15周段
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
n_seg = len(segs); tot_weeks = sum(x["len"] for x in segs)
print(f"CASH_SEGS n={n_seg} total_weeks={tot_weeks} len_dist=" +
      json.dumps({str(L): int(sum(1 for x in segs if x['len']==L)) for L in sorted(set(x['len'] for x in segs))}), flush=True)
assert tot_weeks == 189
valid_segs = [x for x in segs if x["conv"] is not None]
print(f"CONV_VALID n={len(valid_segs)} denom_zero={n_seg-len(valid_segs)}", flush=True)
for x in segs:
    print(f"SEG start={x['start']} end={x['end']} len={x['len']} ew_cum={x['ew_cum']:.6f} "
          f"main={x['main_valid_nonST_price3']} rp60={x['rp60_le05']} "
          f"conv={x['conv']:.4f}" if x['conv'] is not None else
          f"SEG start={x['start']} end={x['end']} len={x['len']} ew_cum={x['ew_cum']:.6f} main=0 rp60={x['rp60_le05']} conv=None", flush=True)

def dist(x):
    x = np.array(x, float)
    return dict(n=int(len(x)), mean=round(float(np.mean(x)),4), median=round(float(np.median(x)),4),
                p5=round(float(np.percentile(x,5)),4), p10=round(float(np.percentile(x,10)),4),
                p25=round(float(np.percentile(x,25)),4), p75=round(float(np.percentile(x,75)),4),
                p90=round(float(np.percentile(x,90)),4), p95=round(float(np.percentile(x,95)),4),
                min=round(float(np.min(x)),4), max=round(float(np.max(x)),4))
conv_all = np.array([x["conv"] for x in valid_segs]); len_all = np.array([x["len"] for x in valid_segs], float)
print(f"DIST conv_all_cash_segs {json.dumps(dist(conv_all))}", flush=True)
print(f"DIST len_all_cash_segs {json.dumps(dist(len_all))}", flush=True)
print(f"DIST denom_main {json.dumps(dist([x['main_valid_nonST_price3'] for x in valid_segs]))}", flush=True)
# 加权(按分母main合计)对照:全部现金段合计转化=903现金189周0.1285
w_main = sum(x["main_valid_nonST_price3"] for x in valid_segs); w_rp = sum(x["rp60_le05"] for x in valid_segs)
print(f"WEIGHTED all_cash_segs main={w_main} rp60={w_rp} conv={w_rp/w_main:.4f} (903 cash189 conv=0.1285)", flush=True)
assert (w_main, w_rp, round(w_rp/w_main,4)) == (33790, 4341, 0.1285)

# ---- 15周段排名/分位(升序:转化越低排名越前) ----
target = [x for x in valid_segs if x["start"]=="2024-09-16"][0]
assert target["len"]==15 and round(target["conv"],4)==0.0253
def rank_of(pool, label):
    cs = sorted(x["conv"] for x in pool)
    n_le = sum(1 for c in cs if c <= target["conv"]); n_lt = sum(1 for c in cs if c < target["conv"])
    print(f"RANK {label} pool_n={len(pool)} target_conv={target['conv']:.4f} "
          f"n_strictly_lower={n_lt} n_le={n_le} rank_asc={n_lt+1} pct_le={n_le/len(pool):.4f} "
          f"dist={json.dumps(dist(cs))}", flush=True)
    return n_lt+1, round(n_le/len(pool),4)
rank_all = rank_of(valid_segs, "all_cash_segs")
for L in (2,3,4,5,8,10):
    pool = [x for x in valid_segs if x["len"]>=L]
    if any(x["start"]=="2024-09-16" for x in pool): rank_of(pool, f"len_ge_{L}")
# 最低转化段表(升序前15)与最长段表
low15 = sorted(valid_segs, key=lambda x:(x["conv"], x["start"]))[:15]
for i,x in enumerate(low15,1):
    print(f"LOW{i} start={x['start']} end={x['end']} len={x['len']} main={x['main_valid_nonST_price3']} "
          f"rp60={x['rp60_le05']} conv={x['conv']:.4f} ew_cum={x['ew_cum']:.6f}", flush=True)
long10 = sorted(valid_segs, key=lambda x:(-x["len"], x["start"]))[:10]
for i,x in enumerate(long10,1):
    print(f"LONG{i} start={x['start']} end={x['end']} len={x['len']} main={x['main_valid_nonST_price3']} "
          f"rp60={x['rp60_le05']} conv={x['conv']:.4f} ew_cum={x['ew_cum']:.6f}", flush=True)

# ---- 段长与转化关系:相关(描述,非因果)+分段长组分布 ----
def pearson(a,b): return float(np.corrcoef(a,b)[0,1])
def spearman(a,b):
    ra = pd.Series(a).rank().to_numpy(); rb = pd.Series(b).rank().to_numpy()
    return float(np.corrcoef(ra,rb)[0,1])
print(f"CORR len_vs_conv n={len(valid_segs)} pearson={pearson(len_all,conv_all):.4f} "
      f"spearman={spearman(len_all,conv_all):.4f} pearson_loglen={pearson(np.log(len_all),conv_all):.4f}", flush=True)
for L in (2,3,5):
    pool=[x for x in valid_segs if x["len"]>=L]
    la=np.array([x["len"] for x in pool],float); ca=np.array([x["conv"] for x in pool])
    print(f"CORR len_ge_{L} n={len(pool)} pearson={pearson(la,ca):.4f} spearman={spearman(la,ca):.4f}", flush=True)
# 去掉15周段本身的敏感性(只描述,不立规则)
pool=[x for x in valid_segs if x["start"]!="2024-09-16"]
la=np.array([x["len"] for x in pool],float); ca=np.array([x["conv"] for x in pool])
print(f"CORR excl_target15 n={len(pool)} pearson={pearson(la,ca):.4f} spearman={spearman(la,ca):.4f}", flush=True)
GROUPS = [("len1",lambda L:L==1),("len2_3",lambda L:2<=L<=3),("len4_6",lambda L:4<=L<=6),
          ("len7plus",lambda L:L>=7),("len10plus",lambda L:L>=10)]
for name,f in GROUPS:
    pool=[x for x in valid_segs if f(x["len"])]
    if not pool: print(f"GROUP {name} n=0", flush=True); continue
    gm=sum(x["main_valid_nonST_price3"] for x in pool); gr=sum(x["rp60_le05"] for x in pool)
    print(f"GROUP {name} n_segs={len(pool)} weeks={sum(x['len'] for x in pool)} "
          f"conv_dist={json.dumps(dist([x['conv'] for x in pool]))} weighted_conv={gr/gm:.4f} "
          f"main={gm} rp60={gr}", flush=True)
# 转化阈值计数(纯描述分箱,非规则):<=0.0253/0.05/0.10
for th in (target["conv"],0.05,0.10,0.1285,0.2231):
    pool=[x for x in valid_segs if x["conv"]<=th]
    print(f"THRESH conv_le_{th:.4f} n_segs={len(pool)} share={len(pool)/len(valid_segs):.4f} "
          f"weeks={sum(x['len'] for x in pool)} len_median={float(np.median([x['len'] for x in pool])) if pool else None}", flush=True)
print("RESULT_JSON " + json.dumps(dict(n_segs=n_seg, n_valid=len(valid_segs),
      conv_dist=dist(conv_all), target=dict(start=target["start"],end=target["end"],len=15,
      conv=round(target["conv"],4), rank_asc=rank_all[0], pct_le=rank_all[1]),
      corr=dict(pearson=round(pearson(len_all,conv_all),4), spearman=round(spearman(len_all,conv_all),4)),
      low15=[dict(start=x["start"],len=x["len"],conv=round(x["conv"],4)) for x in low15],
      long10=[dict(start=x["start"],len=x["len"],conv=round(x["conv"],4)) for x in long10]),
      ensure_ascii=False), flush=True)
print("DONE trials=0 descriptive only, no param change, no rule, paper only", flush=True)
