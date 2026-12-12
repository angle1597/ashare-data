#!/usr/bin/env python3
"""912 — 907次低段对照(复用907口径原样,trials=0)。原907:  903的rp60低转化段对照:全部现金段rp60转化分布与15周段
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

def detail(x,label):
    a=midx[date.fromisoformat(x["start"])]; b_=midx[date.fromisoformat(x["end"])]
    sl=slice(a,b_+1)
    tot={k:int(wk_stage[k][sl].sum()) for k in STAGES}
    buck={k:int(wk_bucket[k][sl].sum()) for k in BUCKETS}
    ew_w=ew_week[sl]; ew_cum=float(np.prod(1+ew_w)-1)
    d=dict(label=label,start=x["start"],end=x["end"],len=x["len"],**tot,
           conv_rp60=tot["rp60_le05"]/tot["main_valid_nonST_price3"],
           open_conv=tot["open_band_9697"]/tot["rp60_le05"] if tot["rp60_le05"] else None,
           hit_per_main=tot["open_band_9697"]/tot["main_valid_nonST_price3"],
           entry_days=int(wk_entry_days[sl].sum()),cand_days=int(wk_cand_days[sl].sum()),
           sig_days=int(wk_sig_days[sl].sum()),ew_cum=ew_cum,
           ew_week_mean=float(np.mean(ew_w)),ew_week_median=float(np.median(ew_w)),
           ew_pos_weeks=int(np.sum(ew_w>0)),buckets=buck)
    # 逐级留存
    prev=None; retain={}
    for k in STAGES:
        retain[k]= (tot[k]/prev if prev else None); prev=tot[k]
    d["retain_from_prev"]=retain
    print(f"SEG {label} {d['start']}..{d['end']} len={d['len']} entry_days={d['entry_days']} "
          f"cand_days={d['cand_days']} sig_days={d['sig_days']}",flush=True)
    for k in STAGES:
        r=retain[k]
        print(f"  FUNNEL {label} {k}={tot[k]} per_week={tot[k]/d['len']:.2f} "
              f"retain_from_prev={r:.4f}" if r is not None else
              f"  FUNNEL {label} {k}={tot[k]} per_week={tot[k]/d['len']:.2f} retain_from_prev=NA",flush=True)
    print(f"  CONV {label} rp60_conv={d['conv_rp60']:.4f} open_conv={d['open_conv']:.4f} "
          f"hit_per_main={d['hit_per_main']:.4f} signals={tot['open_band_9697']} "
          f"signals_per_week={tot['open_band_9697']/d['len']:.4f}",flush=True)
    print(f"  EW {label} ew_cum={ew_cum:.6f} ew_week_mean={d['ew_week_mean']:.6f} "
          f"ew_week_median={d['ew_week_median']:.6f} pos_weeks={d['ew_pos_weeks']}/{d['len']}",flush=True)
    print(f"  BUCKETS {label} "+" ".join(f"{k}={buck[k]}" for k in BUCKETS),flush=True)
    # 逐周明细(周一,漏斗rp60/main,信号,EW周)
    for kk in range(a,b_+1):
        print(f"  WEEK {label} {mondays[kk]} main={int(wk_stage['main_valid_nonST_price3'][kk])} "
              f"rp60={int(wk_stage['rp60_le05'][kk])} open_band={int(wk_stage['open_band_9697'][kk])} "
              f"ew_week={ew_week[kk]:.6f}",flush=True)
    return d

d_second=detail(second,"second12")
d_low=detail(low,"lowest15")
# 并排差值(次低-最低;比率 次低/最低),纯描述
print("SIDE_BY_SIDE stage second12 lowest15 diff ratio per_week_second per_week_lowest",flush=True)
for k in STAGES:
    ratio=f"{d_second[k]/d_low[k]:.4f}" if d_low[k] else "NA(0/0)"
    print(f"  {k} {d_second[k]} {d_low[k]} diff={d_second[k]-d_low[k]} "
          f"ratio={ratio} pw={d_second[k]/12:.2f}/{d_low[k]/15:.2f}",flush=True)
for k in ["conv_rp60","open_conv","hit_per_main","ew_cum","ew_week_mean","ew_week_median"]:
    print(f"  {k} second={d_second[k]:.6f} lowest={d_low[k]:.6f} diff={d_second[k]-d_low[k]:.6f}",flush=True)
print(f"  signals second={d_second['open_band_9697']} lowest={d_low['open_band_9697']} "
      f"sig_days second={d_second['sig_days']} lowest={d_low['sig_days']} "
      f"cand_days second={d_second['cand_days']} lowest={d_low['cand_days']}",flush=True)
# 两段在53段中排名上下文:最低5段
for i,x in enumerate(ranked[:5],1):
    print(f"LOW{i} {x['start']}..{x['end']} len={x['len']} main={x['main_valid_nonST_price3']} "
          f"rp60={x['rp60_le05']} conv={x['conv']:.4f} ew_cum={x['ew_cum']:.6f}",flush=True)
def clean(d):
    return {k:(round(v,6) if isinstance(v,float) else v) for k,v in d.items() if k!="retain_from_prev"} | \
           {"retain_from_prev":{k:(round(v,4) if v is not None else None) for k,v in d["retain_from_prev"].items()}}
print("RESULT_JSON "+json.dumps(dict(anchor907=dict(n_segs=n_seg,median=round(med_conv,4),
      lowest_conv=round(low["conv"],4),second_conv=round(second["conv"],4)),
      second12=clean(d_second),lowest15=clean(d_low)),ensure_ascii=False),flush=True)
print("DONE trials=0 descriptive only, no param change, no rule, paper only",flush=True)
