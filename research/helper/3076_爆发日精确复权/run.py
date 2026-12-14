#!/usr/bin/env python3
"""3076 爆发日不进槽精确复权版: 3071一格 + 3061精确复权口径, 只换收益口径不调参. paper only.
3071一格: 信号日T候选数 mask[T].sum()>20 则入场日T+1全部信号不进槽
(空槽留现金, 已持仓照常持有/到期卖出, 不顺延补买; 全候选计数, 分半/分段/
逐年/随机对照均用同一全计数判定同一批42个爆发日).
3061精确复权口径: 持仓收益 r=close_bs/preclose-1 (daily_bs.parquet,
tradestatus==1, 3054/3056散射口径); 信号/资格/封板判定仍用cache粗复权不变;
入场日收益不计, 出场日计入; |R|>25%计0不变; 缺preclose格回退粗复权Rc
(计数打印, 回退量级未核实); 分红税/配股缴款未计, 毛复权上限.
其余引擎逐字复用3071/3061: 主板, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2; T日信号, T+1收盘买(复核资格/有成交/非封涨停),
8槽等权, 持10日收盘卖, 封跌停/停牌顺延, 成本固定往返比例, 30种子0-29.
先复现: 3071粗复权变体2.7307 与 3061精确复权基线2.5232, 对不上停下(assert).
再跑精确复权+爆发日不进槽全套: 终值/成本三列/两段/逐年/奇偶两半/五线/
随机同形对照/bootstrap/周t vs精确复权等权. 试验计数=1格+收益口径替换, 无扫描.
五线: 中位>1.44, 两段均>1, p10>1, 相对同形随机(同样跳爆发日)增量>0.2,
bootstrap p10>1. formal_pass=1 仅当全样本五线且代码末位奇偶两半各五线全过;
该规则由3068同一样本归因启发, 属样本内启发, 无真样本外(OOS)验证.
"""
import sys, os, math, datetime, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3061 verbatim) ----------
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
lastdigit = np.array([int(s[-1]) for s in syms])

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
# 信号日 = s..e-1 (入场 s+1..e), 与3061 cn口径一致
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())} cand_p90={np.percentile(cn,90):.1f} cand_p99={np.percentile(cn,99):.1f}")
print(f"REPLICA_CHECK cand_median_target=4.0 cand_mean_target=5.89 zero_target=203/1430")

# ---------- 精确复权收益层 (3061 verbatim, 3054/3056散射口径) ----------
import pandas as pd
df = pd.read_parquet(W/"18w-work/data/daily_bs.parquet",
                     columns=['date', 'code', 'close', 'preclose', 'tradestatus', 'pctChg'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms)) & (df.tradestatus == 1)]
didx = {x: i for i, x in enumerate(days)}; sidx = {x: i for i, x in enumerate(syms)}
ti = df['date'].map(didx).to_numpy(); si = df['code'].map(sidx).to_numpy()
def scatter(vals):
    M = np.full(C.shape, np.nan); M[ti, si] = vals; return M
Rr = scatter(df['close'].to_numpy(float)); Pp = scatter(df['preclose'].to_numpy(float))
r_true = Rr/Pp - 1
r_true[~(Pp > 0)] = np.nan
win = np.zeros(T, bool); win[s:e+1] = True
fin = np.isfinite(r_true)
fallback_mask = (~fin) & traded
clip_mask = fin & (np.abs(r_true) > 0.25)
r_ex = np.where(fin, r_true, Rc)
Rc_ex = np.where(np.abs(r_ex) > 0.25, 0.0, r_ex)
P_exact = np.cumprod(1+Rc_ex, axis=0)
print(f"EXACT_COVERAGE window_traded_cells={int((traded[win]).sum())} "
      f"missing_preclose_traded={int(fallback_mask[win].sum())} "
      f"({fallback_mask[win].sum()/max(traded[win].sum(),1)*100:.4f}% of traded, fallback=Rc coarse, magnitude unverified) "
      f"missing_preclose_nontraded={int(((~fin)&(~traded))[win].sum())} "
      f"exact_finite_cache_nontraded={int((fin&(~traded))[win].sum())} "
      f"clip_exact_|R|>25%={int(clip_mask[win].sum())} clip_cache_bad={int(bad[win].sum())} "
      f"clip_both={int((clip_mask&bad)[win].sum())}")
del df

# ---------- 精确复权等权锚 (3061 verbatim, 3054/3056复刻) ----------
ret_raw = np.full_like(C, np.nan); ret_raw[1:] = C[1:]/C[:-1]-1
idx = [i for i, x in enumerate(days) if "2021-01-04" <= x <= "2026-11-30"]
mask3039 = np.zeros_like(C, bool)
for i in idx: mask3039[i] = (~isST[i-1]) & (C[i-1] >= 3) & np.isfinite(ret_raw[i])
r_unadj = np.full_like(C, np.nan); r_unadj[1:] = Rr[1:]/Rr[:-1]-1
f = np.full_like(C, np.nan); f[1:] = Pp[1:]/Rr[:-1]
common = mask3039 & np.isfinite(r_true) & np.isfinite(r_unadj) & np.isfinite(f) & (Pp > 0)
print(f"BENCH_COVERAGE mask3039_cells={int(mask3039[idx].sum())} common_cells={int(common[idx].sum())} dropped={int(mask3039[idx].sum()-common[idx].sum())}")
ew_new = np.zeros(T); ew_new_n = np.zeros(T, int)
for i in idx:
    ew_new_n[i] = int(common[i].sum())
    ew_new[i] = np.nanmean(r_true[i, common[i]]) if ew_new_n[i] > 50 else 0.0
nav_new = np.cumprod(1+ew_new[idx]); mdd_new = (nav_new/np.maximum.accumulate(nav_new)-1).min()
print(f"BENCH_EXACT_EW terminal={nav_new[-1]:.4f} mdd={mdd_new:.4f} mean_daily%={ew_new[idx].mean()*100:.4f} n_med={int(np.median(ew_new_n[idx]))} target=1.4518")

# ---------- 组合引擎 (3061 verbatim + 归因记录) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue  # 3071唯一改动一格
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []; picks_log = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            pick = []
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _, _ = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))


seeds = list(range(30))
cand = cand_lists(s, e); cand_r = cand_lists(s, e, random=True)
cand_v = cand_lists(s, e, skip_burst=True); cand_vr = cand_lists(s, e, random=True, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))} skipped_entry_days_in_window={sum(1 for t in burst_sig if s < t+1 < e)}")
print("BURST_LIST " + " ".join(f"{days[t]}:{int(mask[t].sum())}" for t in burst_sig))

# ---------- 基线复现 (先行, 不过停下) ----------
base = stats(seeds, 0.005, s, e, cand, P_coarse)
print(f"BASELINE_REPLICA med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} dd_med={base['dd']:.4f} trades_med={base['ntr']:.0f} target=2.3811")
assert abs(base['med'] - 2.3811) < 0.00005, "baseline replica failed, stop"
base_half_med = {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    rh = stats(seeds, 0.005, s, e, cand_lists(s, e, univ=univ), P_coarse)
    base_half_med[name] = rh['med']
    print(f"BASELINE_HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} target={'1.8850' if name=='odd' else '2.1783'}")

# ---------- 复现二锚: 3071粗变体2.7307 + 3061精确基线2.5232 (不过停下) ----------
var_coarse = stats(seeds, 0.005, s, e, cand_v, P_coarse)
print(f"COARSE_VARIANT_REPLICA med={var_coarse['med']:.4f} p10={var_coarse['p10']:.4f} p90={var_coarse['p90']:.4f} dd_med={var_coarse['dd']:.4f} trades_med={var_coarse['ntr']:.0f} target=2.7307")
assert abs(var_coarse['med'] - 2.7307) < 0.00005, "3071 coarse variant replica failed, stop"
base_ex = stats(seeds, 0.005, s, e, cand, P_exact)
print(f"EXACT_BASELINE_REPLICA med={base_ex['med']:.4f} p10={base_ex['p10']:.4f} p90={base_ex['p90']:.4f} dd_med={base_ex['dd']:.4f} trades_med={base_ex['ntr']:.0f} target=2.5232")
assert abs(base_ex['med'] - 2.5232) < 0.00005, "3061 exact baseline replica failed, stop"
base_ex_half_med = {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    rh = stats(seeds, 0.005, s, e, cand_lists(s, e, univ=univ), P_exact)
    base_ex_half_med[name] = rh['med']
    print(f"EXACT_BASELINE_HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} trades_med={rh['ntr']:.0f} coarse_half_med={base_half_med[name]:.4f}")

# ---------- 精确复权变体全期 + 成本三列 ----------
var = stats(seeds, 0.005, s, e, cand_v, P_exact)
print(f"VARIANT_EXACT med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} dd_med={var['dd']:.4f} trades_med={var['ntr']:.0f} vs_exact_baseline_diff={var['med']-base_ex['med']:+.4f} ratio_vs_exact_baseline={var['med']/base_ex['med']:.4f} vs_coarse_variant_diff={var['med']-var_coarse['med']:+.4f} ratio_vs_coarse_variant={var['med']/var_coarse['med']:.4f}")
for cost in (0.0025, 0.005, 0.01):
    rb = base_ex if cost == 0.005 else stats(seeds, cost, s, e, cand, P_exact)
    rv = var if cost == 0.005 else stats(seeds, cost, s, e, cand_v, P_exact)
    print(f"COST_EXACT {cost:.4f} baseline_med={rb['med']:.4f} p10={rb['p10']:.4f} dd={rb['dd']:.4f} | variant_med={rv['med']:.4f} p10={rv['p10']:.4f} p90={rv['p90']:.4f} dd={rv['dd']:.4f} trades_med={rv['ntr']:.0f} diff={rv['med']-rb['med']:+.4f}")

def seg(a, b, univ=None, skip=False, random=False):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, univ=univ, random=random, skip_burst=skip), P_exact), ss, ee

# 两段
seg_b, seg_v = {}, {}
for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
    rb, _, _ = seg(a, b); rv, _, _ = seg(a, b, skip=True)
    seg_b[lab], seg_v[lab] = rb, rv
    print(f"SEG_EXACT {lab} baseline_med={rb['med']:.4f} p10={rb['p10']:.4f} dd={rb['dd']:.4f} | variant_med={rv['med']:.4f} p10={rv['p10']:.4f} dd={rv['dd']:.4f} diff={rv['med']-rb['med']:+.4f}")

# 逐年 + elig等权锚
ew = ew_new  # 精确复权等权锚 (3061), 逐年/周t同锚
years_v = {}
for y in range(2021, 2027):
    rb, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    rv, _, _ = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30', skip=True)
    years_v[y] = rv
    en = float(np.prod(1+ew[ss:ee+1]))
    nb = sum(1 for t in burst_sig if days[t][:4] == str(y))
    print(f"YEAR_EXACT {y} {days[ss]}..{days[ee]} burst_sig_days={nb} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} variant_p10={rv['p10']:.4f} variant_dd={rv['dd']:.4f} diff={rv['med']-rb['med']:+.4f} ew_exact={en:.4f} variant_excess_vs_ew={rv['med']/en-1:+.4f} win_vs_ew={int(rv['med']>en)}")
ew_full = float(np.prod(1+ew[s:e+1])); nav = np.cumprod(1+ew[s:e+1])
print(f"EW_EXACT terminal={ew_full:.4f} mdd={float((nav/np.maximum.accumulate(nav)-1).min()):.4f} variant_excess_ratio={var['med']/ew_full-1:+.4f} exact_baseline_excess_ratio={base_ex['med']/ew_full-1:+.4f}")

# 随机同形对照 (变体随机同样跳过爆发日)
rnd_b = stats(seeds, 0.005, s, e, cand_r, P_exact)
rnd_v = stats(seeds, 0.005, s, e, cand_vr, P_exact)
print(f"RANDOM_EXACT baseline_med={rnd_b['med']:.4f} p10={rnd_b['p10']:.4f} incr={base_ex['med']-rnd_b['med']:.4f} | variant_random_skip_med={rnd_v['med']:.4f} p10={rnd_v['p10']:.4f} variant_incr={var['med']-rnd_v['med']:.4f}")

# 周t vs 精确复权等权 (3061锚)
def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum_b = np.cumprod(1+ew)
w_b = weekly_vals(lambda t: cum_b[t]/cum_b[s-1], s, e)
for lab, cur in [('exact_baseline', base_ex['curve']), ('variant_exact', var['curve'])]:
    w_s = weekly_vals(lambda t, cur=cur: cur[t-s], s, e)
    m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY {lab} vs exactEW n={m} strat_mean={w_s[:m].mean():.5f} bench_mean={w_b[:m].mean():.5f} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")

# 变体逐笔校验: 爆发日信号进槽应为0
_, trv0, _, _ = run(0, 0.005, s, e, cand_v, P_exact)
_, trb0, _, _ = run(0, 0.005, s, e, cand, P_exact)
print(f"TRADE_CHECK seed0 baseline_trades={len(trb0)} baseline_burst_entry_trades={sum(1 for x in trb0 if int(mask[x[0]-1].sum())>20)} variant_trades={len(trv0)} variant_burst_entry_trades={sum(1 for x in trv0 if int(mask[x[0]-1].sum())>20)}")
boot_v = bootstrap_p10(trv0, 0.005); boot_b = bootstrap_p10(trb0, 0.005)
print(f"BOOTSTRAP_EXACT baseline_p10={boot_b:.4f} variant_p10={boot_v:.4f} seed0_variant_trades={len(trv0)}")
roll = [years_v[y]['med'] for y in range(2023, 2027)]
print(f"ROLL_EXACT variant fixed-param cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]}")

def five(med, a, b, p10, incr, bt): return [med > 1.44, a > 1 and b > 1, p10 > 1, incr > 0.2, bt > 1]
fl = five(var['med'], seg_v['2021-23']['med'], seg_v['2024-26']['med'], var['p10'], var['med']-rnd_v['med'], boot_v)
print(f"FIVE variant_exact lines={fl} score={sum(fl)}/5 (med>1.44, seg_both>1, p10>1, incr>0.2, boot_p10>1)")
fl_b = five(base_ex['med'], seg_b['2021-23']['med'], seg_b['2024-26']['med'], base_ex['p10'], base_ex['med']-rnd_b['med'], boot_b)
print(f"FIVE exact_baseline lines={fl_b} score={sum(fl_b)}/5")

# 代码末位奇偶两半 (爆发日仍按全候选计数>20判定)
half_lines, half_med = {}, {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    ch = cand_lists(s, e, univ=univ, skip_burst=True)
    chr_ = cand_lists(s, e, univ=univ, random=True, skip_burst=True)
    rh = stats(seeds, 0.005, s, e, ch, P_exact); rr = stats(seeds, 0.005, s, e, chr_, P_exact)
    h1, _, _ = seg('2021-01-04', '2023-12-31', univ=univ, skip=True)
    h2, _, _ = seg('2024-01-01', '2026-11-30', univ=univ, skip=True)
    _, trh, _, _ = run(0, 0.005, s, e, ch, P_exact); bh = bootstrap_p10(trh, 0.005)
    lh = five(rh['med'], h1['med'], h2['med'], rh['p10'], rh['med']-rr['med'], bh)
    half_med[name] = rh['med']; half_lines[name] = lh
    print(f"HALF_EXACT {name} variant_med={rh['med']:.4f} exact_baseline_half_med={base_ex_half_med[name]:.4f} diff={rh['med']-base_ex_half_med[name]:+.4f} coarse_variant_half_ref={'2.0166' if name=='odd' else '2.3861'} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random_skip={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")

formal = int(all(fl) and all(all(v) for v in half_lines.values()))
print(f"GATE variant_full_five={all(fl)} both_halves_five={all(all(v) for v in half_lines.values())} odd_med={half_med['odd']:.4f} even_med={half_med['even']:.4f} both_halves>=2:{all(v>=2 for v in half_med.values())}")
print("TRIALS configs=1 preregistered grid (skip burst>20 entries) + holding-return caliber swap to exact (3061); no threshold scan, no param change, all reported; in-sample-inspired rule, no true OOS")
print(f"formal_pass={formal}")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
