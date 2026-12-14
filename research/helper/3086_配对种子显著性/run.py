#!/usr/bin/env python3
# 3086 3071候选配对种子显著性: 同seed变体-基线30个配对终值差分布/符号检验/三口径对照, 只检验不调参, formal_pass=0.
# 引擎逐字复用3071 (下方原docstring为其口径说明); stats仅多返回dds/curves供配对与周t, 不改任何计算/RNG序.
"""3071 冷门爆发日不进槽反事实一格 (预注册): paper only.
引擎逐字复用3068/3061粗复权口径: 主板前缀, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2; T日信号, T+1收盘买(复核资格/有成交/非封涨停),
8槽等权, 持10日收盘卖, 封跌停/停牌顺延, 成本固定往返比例, 30种子.
唯一改动一格: 信号日T候选数 mask[T].sum()>20 (3068冻结爆发日定义, 全候选计数,
分半/分段/逐年/随机对照均用同一全计数判定同一批爆发日) 则入场日T+1全部信号
不进槽 (空槽留现金, 已持仓照常持有/到期卖出, 不顺延补买); 其余与基线完全一致.
先复现基线2.3811, 复现不了停下 (assert). 全报不挑不扫阈值, 试验计数=1.
五线: 中位>1.44, 两段均>1, p10>1, 相对同形随机(同样跳过爆发日)增量>0.2,
bootstrap p10>1; formal_pass仅当全样本五线且代码末位奇偶两半各五线全过.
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
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms, dds=np.array(dds), curves=curves)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))



# ---------- 3086 配对种子显著性 (只检验不调参) ----------
from scipy import stats as st
seeds = list(range(30))
cand = cand_lists(s, e); cand_v = cand_lists(s, e, skip_burst=True)
cand_vr = cand_lists(s, e, random=True, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))}")

base = stats(seeds, 0.005, s, e, cand, P_coarse)
var = stats(seeds, 0.005, s, e, cand_v, P_coarse)
print(f"REPLICA baseline_med={base['med']:.4f} target=2.3811 variant_med={var['med']:.4f} target=2.7307")
assert abs(base['med'] - 2.3811) < 0.00005 and abs(var['med'] - 2.7307) < 0.00005, "replica failed, stop"
print(f"TERMS baseline med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} mean={base['terms'].mean():.4f} dd_med={base['dd']:.4f} trades_med={base['ntr']:.0f}")
print(f"TERMS variant  med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} mean={var['terms'].mean():.4f} dd_med={var['dd']:.4f} trades_med={var['ntr']:.0f}")

bt, vt = base['terms'], var['terms']; diff = vt - bt; lr = np.log(vt / bt)
for sd in seeds:
    print(f"PAIR seed={sd} baseline={bt[sd]:.4f} variant={vt[sd]:.4f} diff={diff[sd]:+.4f} ratio={vt[sd]/bt[sd]:.4f} logratio={lr[sd]:+.4f} win={int(diff[sd]>0)}")
wins = int((diff > 0).sum()); losses = int((diff < 0).sum()); ties = int((diff == 0).sum())
def q(a, p): return float(np.percentile(a, p))
print(f"DIFF n=30 mean={diff.mean():+.4f} median={np.median(diff):+.4f} sd={diff.std(ddof=1):.4f} se_mean={diff.std(ddof=1)/math.sqrt(30):.4f} "
      f"p10={q(diff,10):+.4f} p25={q(diff,25):+.4f} p75={q(diff,75):+.4f} p90={q(diff,90):+.4f} min={diff.min():+.4f} max={diff.max():+.4f} wins={wins}/30 losses={losses} ties={ties}")
print(f"DIFF_SORTED " + " ".join(f"{x:+.4f}" for x in np.sort(diff)))
print(f"LOGRATIO mean={lr.mean():+.4f} median={np.median(lr):+.4f} sd={lr.std(ddof=1):.4f} p10={q(lr,10):+.4f} p90={q(lr,90):+.4f} min={lr.min():+.4f} max={lr.max():+.4f} exp_mean={math.exp(lr.mean()):.4f} exp_median={math.exp(np.median(lr)):.4f}")
print(f"CORR pearson_terms={np.corrcoef(bt, vt)[0,1]:.4f} spearman_terms={st.spearmanr(bt, vt).statistic:.4f} pearson_base_vs_diff={np.corrcoef(bt, diff)[0,1]:.4f}")

# 三口径: 中位之差 / 差的中位 / Hodges-Lehmann中位差(+均值差, 恒等=均值之差)
walsh = np.array([(diff[i] + diff[j]) / 2 for i in range(30) for j in range(i, 30)])
print(f"CALIBERS median_of_variant_minus_median_of_baseline={var['med']-base['med']:+.4f} median_of_paired_diff={np.median(diff):+.4f} "
      f"hodges_lehmann_median_diff={np.median(walsh):+.4f} mean_diff={diff.mean():+.4f} mean_of_variant_minus_mean_of_baseline={vt.mean()-bt.mean():+.4f} "
      f"median_ratio={np.median(vt/bt):.4f} ratio_of_medians={var['med']/base['med']:.4f}")
print(f"CHECK3083 paired_median_target=-0.0182 got={np.median(diff):+.4f} paired_mean_target=+0.3505 got={diff.mean():+.4f} wins_target=15/30 got={wins}/30")
assert abs(np.median(diff) + 0.0182) < 0.00005 and abs(diff.mean() - 0.3505) < 0.00005 and wins == 15

# 符号检验 (精确二项, 双侧) + 配对t + Wilcoxon (差与对数比)
n_nz = wins + losses
p_sign = st.binomtest(wins, n_nz, 0.5, alternative='two-sided').pvalue
p_sign_1 = st.binomtest(wins, n_nz, 0.5, alternative='greater').pvalue
print(f"SIGN_TEST wins={wins} n_nonzero={n_nz} p_two_sided_exact={p_sign:.4f} p_one_sided_greater={p_sign_1:.4f}")
for lab, a in [('diff', diff), ('logratio', lr)]:
    tt = st.ttest_1samp(a, 0.0)
    wz = st.wilcoxon(a, alternative='two-sided', method='exact')
    print(f"PAIRED_TEST {lab} t={tt.statistic:+.4f} df=29 p_two_sided={tt.pvalue:.4f} wilcoxon_W={wz.statistic:.1f} p_two_sided_exact={wz.pvalue:.4f} "
          f"mean_ci95=[{a.mean()-st.t.ppf(0.975,29)*a.std(ddof=1)/math.sqrt(30):+.4f},{a.mean()+st.t.ppf(0.975,29)*a.std(ddof=1)/math.sqrt(30):+.4f}]")

# 种子重抽样bootstrap CI (仅量化选股RNG不确定性, 非市场样本外)
rng = np.random.default_rng(7); B = 20000
idx = rng.integers(0, 30, size=(B, 30)); samp = diff[idx]
for lab, vals in [('mean_diff', samp.mean(1)), ('median_diff', np.median(samp, 1)), ('win_share', (samp > 0).mean(1))]:
    print(f"BOOT_SEED {lab} ci95=[{q(vals,2.5):+.4f},{q(vals,97.5):+.4f}] share_le0={float((vals<=0).mean()):.4f} B={B}")

# 右尾集中度: 最大几个正差占净均值差
pos = np.sort(diff[diff > 0])[::-1]; neg = np.sort(diff[diff < 0])
print(f"TAIL pos_sum={pos.sum():+.4f} neg_sum={neg.sum():+.4f} net_sum={diff.sum():+.4f} top1={pos[0]:+.4f} top3_sum={pos[:3].sum():+.4f} top5_sum={pos[:5].sum():+.4f} "
      f"mean_diff_ex_top1={(diff.sum()-pos[0])/29:+.4f} mean_diff_ex_top3={(diff.sum()-pos[:3].sum())/27:+.4f} median_diff_ex_top3={np.median(np.sort(diff)[:-3]):+.4f}")

# 成本三列配对 (0.25%/0.5%/1%): 同种子差随成本
for cost in (0.0025, 0.005, 0.01):
    rb = base if cost == 0.005 else stats(seeds, cost, s, e, cand, P_coarse)
    rv = var if cost == 0.005 else stats(seeds, cost, s, e, cand_v, P_coarse)
    dd_ = rv['terms'] - rb['terms']
    print(f"COST {cost:.4f} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} medians_diff={rv['med']-rb['med']:+.4f} paired_median={np.median(dd_):+.4f} paired_mean={dd_.mean():+.4f} wins={int((dd_>0).sum())}/30 sign_p={st.binomtest(int((dd_>0).sum()),30,0.5).pvalue:.4f}")

def seg(a, b, skip=False, random=False):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, random=random, skip_burst=skip), P_coarse), ss, ee

for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
    rb, _, _ = seg(a, b); rv, _, _ = seg(a, b, skip=True); dd_ = rv['terms'] - rb['terms']
    print(f"SEG {lab} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} variant_p10={rv['p10']:.4f} variant_p90={rv['p90']:.4f} variant_dd={rv['dd']:.4f} "
          f"medians_diff={rv['med']-rb['med']:+.4f} paired_median={np.median(dd_):+.4f} paired_mean={dd_.mean():+.4f} wins={int((dd_>0).sum())}/30 sign_p={st.binomtest(int((dd_>0).sum()),30,0.5).pvalue:.4f}")

ew = np.zeros(T)
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
years_v = {}
for y in range(2021, 2027):
    rb, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    rv, _, _ = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30', skip=True)
    years_v[y] = rv; dd_ = rv['terms'] - rb['terms']
    en = float(np.prod(1+ew[ss:ee+1])); nb = sum(1 for t in burst_sig if days[t][:4] == str(y))
    print(f"YEAR {y} {days[ss]}..{days[ee]} burst_sig_days={nb} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} variant_p10={rv['p10']:.4f} variant_p90={rv['p90']:.4f} variant_dd={rv['dd']:.4f} "
          f"medians_diff={rv['med']-rb['med']:+.4f} paired_median={np.median(dd_):+.4f} paired_mean={dd_.mean():+.4f} wins={int((dd_>0).sum())}/30 ew_elig_coarse={en:.4f}")
ew_full = float(np.prod(1+ew[s:e+1]))
print(f"EW_ELIG_COARSE terminal={ew_full:.4f} variant_excess_ratio={var['med']/ew_full-1:+.4f} baseline_excess_ratio={base['med']/ew_full-1:+.4f}")
roll = [years_v[y]['med'] for y in range(2023, 2027)]
print(f"ROLL variant fixed-param cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]} (逐年独立重跑连乘, 非真OOS)")

rnd_v = stats(seeds, 0.005, s, e, cand_vr, P_coarse)
print(f"RANDOM_CONTROL variant_random_skip_med={rnd_v['med']:.4f} p10={rnd_v['p10']:.4f} variant_incr_vs_random={var['med']-rnd_v['med']:.4f}")

def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum_b = np.cumprod(1+ew)
w_b = weekly_vals(lambda t: cum_b[t]/cum_b[s-1], s, e)
for lab, cur in [('baseline', base['curve']), ('variant', var['curve'])]:
    w_s = weekly_vals(lambda t, cur=cur: cur[t-s], s, e)
    m = min(len(w_s), len(w_b)); dff = w_s[:m]-w_b[:m]
    tstat = dff.mean()/(dff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY {lab} vs elig_coarseEW n={m} excess={dff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
# 配对周差: 逐种子变体-基线周对数收益差的t分布 (中位曲线非可实现路径, 逐种子更诚实)
wts = []
for sd in seeds:
    wv = weekly_vals(lambda t, sd=sd: var['curves'][sd][t-s], s, e)
    wb = weekly_vals(lambda t, sd=sd: base['curves'][sd][t-s], s, e)
    m = min(len(wv), len(wb)); dff = wv[:m]-wb[:m]
    wts.append(dff.mean()/(dff.std(ddof=1)/math.sqrt(m)))
wts = np.array(wts)
print(f"WEEKLY_PAIRED per-seed variant-minus-baseline weekly logret t: median={np.median(wts):+.4f} p10={q(wts,10):+.4f} p90={q(wts,90):+.4f} min={wts.min():+.4f} max={wts.max():+.4f} share_|t|>1.96={float((np.abs(wts)>1.96).mean()):.4f}")

print("TRIALS configs=1 (3071冻结规则的配对检验); no threshold scan, no parameter tuning, all reported")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
