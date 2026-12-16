#!/usr/bin/env python3
"""5193: 冷门池62按月滚动样本外重算, formal_pass=0审计项.
口径: 爆发日变体引擎(ref3071/5017冻结口径, 非62定稿原数字——原定稿数字含
同日收盘lookahead已被推翻, 不引用): 主板前缀, 含退市, PIT逐日isST剔除,
上市>=120日, 价>=3, 近60日无|单日收益|>25%; 候选=20日涨幅分位>0.6+
20日均成交额分位<=0.2+相对60日高回撤分位<=0.2; T日信号, T+1收盘买
(复核资格/有成交/非封涨停, T+1可执行), 8槽等权, 持10日收盘卖,
封跌停/停牌顺延, 成本往返比例(主口径0.5%), 30种子.
按月滚动: OOS月2023-01..2026-11共47月; 每月仅用此前数据(扩张窗
2021-01-04..上月末)在两个预注册冻结版本间定参数——基线(爆发日照常进槽)
vs 爆发日不进槽(信号日候选>20则T+1不进槽)——取训练窗终值中位(0.5%,
30种子)高者用于该月入场; 其余参数(0.6/0.2/0.2/8槽/持10日/爆发阈值20)
全程冻结, 不扫阈值、不重选。OOS为连续组合(持仓跨月, 版本只影响当月
新入场), 逐月收益=30种子月收益中位, 累计=逐月中位连乘(另报终值中位).
保留: 爆发日规则本身系样本内启发(2026-12提出), 故本项是伪样本外/
滚动重选审计, 非真OOS, 不产生新过线候选, formal_pass=0.
数据: ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
(环境变量 DATA18W 可覆盖目录). 可复跑: cd 本目录 && python3 run.py > output.txt
"""
import sys, os, math, datetime, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np

W = pathlib.Path(os.environ.get("DATA18W", os.path.expanduser("~/workspace/18w-work")))
d = np.load(W/"data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 信号层 (ref3071 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
sig = list(range(s, e)); cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
print(f"BURST_DAYS n={int((cn>20).sum())}/{len(cn)} share={float((cn>20).mean()):.4f}")

# ---------- 组合引擎 (ref3071 verbatim; cand_lists加chosen月度版) ----------
def cand_lists(s_, e_, random=False, skip_burst=False, chosen=None):
    out = {}
    for t in range(s_, e_):
        skip = skip_burst or (chosen is not None and chosen.get(days[t][:7]) == "burst")
        if skip and int(mask[t-1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curves=np.array(curves), terms=terms)

seeds = list(range(30))
# 锚点复现: 全期基线/爆发版终值中位(5017/ref3071)
rb_full = stats(seeds, 0.005, s, e, cand_lists(s, e), P_coarse)
rv_full = stats(seeds, 0.005, s, e, cand_lists(s, e, skip_burst=True), P_coarse)
print(f"REPLICA base_med={rb_full['med']:.4f} target=2.3811 burst_med={rv_full['med']:.4f} target=2.7307")
assert abs(rb_full['med']-2.3811) < 0.0001 and abs(rv_full['med']-2.7307) < 0.0001, "replica failed, stop"

# ---------- 按月滚动定参数: 扩张窗训练, 二冻结版本选一 ----------
months = []; y, m = 2023, 1
while (y, m) <= (2026, 11):
    months.append(f"{y:04d}-{m:02d}"); m += 1
    if m > 12: m, y = 1, y+1
chosen, train_info = {}, {}
for mon in months:
    ee = max(i for i, x in enumerate(days) if x < mon+"-01")
    rb = stats(seeds, 0.005, s, ee, cand_lists(s, ee), P_coarse)
    rv = stats(seeds, 0.005, s, ee, cand_lists(s, ee, skip_burst=True), P_coarse)
    ch = "burst" if rv['med'] > rb['med'] else "base"
    chosen[mon] = ch; train_info[mon] = (days[ee], rb['med'], rv['med'])
    print(f"TRAIN {mon} train={days[s]}..{days[ee]} base_med={rb['med']:.4f} burst_med={rv['med']:.4f} chosen={ch}")
print(f"CHOSEN counts base={list(chosen.values()).count('base')} burst={list(chosen.values()).count('burst')} months={len(months)} trials=2versions_x_{len(months)}selections")

# ---------- OOS连续组合 2023-01..2026-11 ----------
so = days.index(next(x for x in days if x >= '2023-01-01'))
print(f"OOS window {days[so]}..{days[e]} days={e-so+1}")
cands_ch = cand_lists(so, e, chosen=chosen)
for cost in (0.0025, 0.005, 0.01):
    r = stats(seeds, cost, so, e, cands_ch, P_coarse)
    print(f"OOS_COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
    if cost == 0.005: oos = r
fixed = {}
for lab, kw in [("fixed_base", {}), ("fixed_burst", dict(skip_burst=True)),
                ("random_chosen_shape", dict(random=True, chosen=chosen))]:
    fixed[lab] = stats(seeds, 0.005, so, e, cand_lists(so, e, **kw), P_coarse)
    r = fixed[lab]
    print(f"OOS_{lab} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")

# elig等权对照(粗复权, 同ref3071)
ew = np.zeros(T)
for t in range(so, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
ew_lvl = np.cumprod(1+ew)
print(f"OOS_EW_ELIG terminal={float(np.prod(1+ew[so:e+1])):.4f}")

# ---------- 逐月收益与累计 ----------
month_end = {}
for mon in months:
    month_end[mon] = max(i for i in range(so, e+1) if days[i][:7] == mon)
def monthly_median(curves):
    out = []; prev = None
    for mon in months:
        idx = month_end[mon]-so
        if prev is None: rets = curves[:, idx]/1.0-1
        else: rets = curves[:, idx]/curves[:, prev]-1
        out.append(float(np.median(rets))); prev = idx
    return np.array(out)
mm = monthly_median(oos['curves'])
mm_base = monthly_median(fixed['fixed_base']['curves'])
mm_burst = monthly_median(fixed['fixed_burst']['curves'])
mm_rand = monthly_median(fixed['random_chosen_shape']['curves'])
ew_mm = []; prev_i = so-1
for mon in months:
    idx = month_end[mon]; ew_mm.append(float(ew_lvl[idx]/ew_lvl[prev_i]-1)); prev_i = idx
ew_mm = np.array(ew_mm)
cum = np.cumprod(1+mm)
for i, mon in enumerate(months):
    print(f"MONTH {mon} chosen={chosen[mon]} ret_med={mm[i]:+.4f} cum={cum[i]:.4f} ew_ret={ew_mm[i]:+.4f} excess={mm[i]-ew_mm[i]:+.4f} fixed_base_ret={mm_base[i]:+.4f} fixed_burst_ret={mm_burst[i]:+.4f}")
def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float('nan')
print(f"MONTHLY n={len(mm)} mean={mm.mean():+.4f} median={np.median(mm):+.4f} sd={mm.std(ddof=1):.4f} t={tstat(mm):+.4f} pos_months={int((mm>0).sum())}/{len(mm)} cum_chained={cum[-1]:.4f} terminal_med={oos['med']:.4f}")
print(f"MONTHLY_EXCESS_vs_EW mean={float((mm-ew_mm).mean()):+.4f} t={tstat(mm-ew_mm):+.4f} ew_cum={float(np.prod(1+ew_mm)):.4f}")
print(f"MONTHLY_DIFF_vs_RANDOM mean={float((mm-mm_rand).mean()):+.4f} t={tstat(mm-mm_rand):+.4f} random_cum_chained={float(np.prod(1+mm_rand)):.4f}")
print(f"FIXED cum_chained base={float(np.prod(1+mm_base)):.4f} burst={float(np.prod(1+mm_burst)):.4f} monthly_t base={tstat(mm_base):+.4f} burst={tstat(mm_burst):+.4f}")
for lab, sel in [("2023", [i for i, x in enumerate(months) if x[:4] == '2023']),
                 ("2024-26", [i for i, x in enumerate(months) if x[:4] >= '2024'])] + \
                [(str(yy), [i for i, x in enumerate(months) if x[:4] == str(yy)]) for yy in range(2023, 2027)]:
    sub = mm[sel]
    print(f"SEG {lab} months={len(sub)} cum={float(np.prod(1+sub)):.4f} mean={sub.mean():+.4f} t={tstat(sub):+.4f} pos={int((sub>0).sum())}/{len(sub)} ew_cum={float(np.prod(1+ew_mm[sel])):.4f}")
# 按周等权t: 中位曲线周对数收益 vs elig等权(同5017口径)
med_curve = np.median(oos['curves'], axis=0)
def weekly(fn):
    wk = {}
    for t in range(so, e+1):
        wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]] = fn(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
w_s = weekly(lambda t: med_curve[t-so]); w_b = weekly(lambda t: ew_lvl[t]/ew_lvl[so-1])
nn = min(len(w_s), len(w_b)); diff = w_s[:nn]-w_b[:nn]
print(f"WEEKLY oos_vs_eligEW n={nn} excess_mean={diff.mean():.5f} t={tstat(diff):.4f}")
print("formal_pass=0")
