#!/usr/bin/env python3
"""5480 548枢纽介数构成审计(续5475): 介数合计20.0四枢纽逐笔构成与叶节点零介数, 只审计不立过滤.
只审计不立过滤, formal_pass=0.
口径完全复用5475/5470/5465/5460/5450/5445/5440/5435: 548全部可买事件153, 目标3笔全剔=余篮子150笔
(置现金不补位,每种子26笔), top3余笔再剔=其余147笔, 其中入场年=2026的33笔,
本项聚焦入场日=2026-11-02的11笔逆序图(8边)介数合计20.0的逐笔构成: 每枢纽介数的来源节点对逐对枚举(树上唯一最短路中间点计数)、删点分支大小两两乘积恒等式、端点类型(枢纽/叶)与距离构成、叶6笔与孤立笔零介数双重验证(逐对枚举+分支公式)、边介数对照、组分内归一化、三档成本介数向量不变性; 并保留5475割点4笔构成与5470逆序8对/牵连/分量/割点与5465翻转构成, 主口径=delta/30*psl, 协方差口径=delta/30*(psl-mean_psl), 差额=delta/30*mean_psl; 并保留5460全部锚点复现,
入选摊薄(实际入选 vs 同日11笔均匀入选30/11的描述性反事实), 与2026-10-26批次及
2026其余对照, 占正和/负和/毛额份额, 成本0.25/0.5/1%敏感.
净收益@0.5%=毛收益-0.005, 每笔平均log=入选种子数/30*log(1+f*净收益),
份额分母=30种子平均log余篮子+0.318015. 不扫阈值/不立过滤/不报过线."""
import datetime as dt, math
from collections import Counter
import numpy as np

def iso_week(s):
    y, w, _ = dt.date.fromisoformat(s).isocalendar(); return (y, w)

def ranks(a):
    a = np.asarray(a, float); order = np.argsort(a, kind='stable')
    r = np.empty(len(a), float); i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and a[order[j + 1]] == a[order[i]]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2.0 + 1.0; i = j + 1
    return r

src = open('/home/hatch/workspace/18w-work/548_qturn_lowcold.py').read()
g = {}; exec(src[:src.index('out=dict(funnel=funnel')], g)
days, syms = g['days'], g['syms']
by, sk = g['build'](5)
ev = [x for v in by.values() for x in v]
runs = [g['basket'](by, sd) for sd in range(30)]
base = np.array([r['terminal'] for r in runs])
assert len(ev) == 153
assert abs(float(np.median(base)) - 1.9259) < 5e-4, np.median(base)
evkey = {(int(x['en']), int(x['i'])): n for n, x in enumerate(ev)}

def basket_vals(drop_idx, cost=0.005):
    vals = []
    for run in runs:
        keep = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in drop_idx]
        vals.append(float(np.prod([1 + t['f']*(t['r']-cost) for t in keep])) if keep else 1.0)
    return np.array(vals)

tz = np.load('/home/hatch/workspace/18w-work/turn_aligned_v2.npz', allow_pickle=True)
TURN = tz['turn'].astype(float)
assert list(tz['days']) == days and list(tz['syms']) == syms
en = np.array([x['en'] for x in ev]); ii = np.array([x['i'] for x in ev])
r = np.array([x['r'] for x in ev]); net = r - 0.005
turn = TURN[en - 1, ii]; assert np.isfinite(turn).all()
thr = float(np.percentile(turn, 90)); hi = turn >= thr
assert int(hi.sum()) == 16 and abs(thr - 5.6304) < 5e-4

def find(date, sym):
    cand = [n for n, x in enumerate(ev) if x['date'] == date and syms[x['i']] == sym]
    assert len(cand) == 1, (date, sym, cand); return cand[0]

trio = [find('2026-08-03', 'sh600641'), find('2025-04-28', 'sh600678'), find('2024-04-26', 'sz002494')]
top3 = [find('2021-08-30', 'sh600604'), find('2022-05-05', 'sh600732'), find('2022-05-05', 'sz002933')]
rem = basket_vals(set(trio))
assert abs(float(np.median(rem)) - 1.3230) < 5e-4
assert abs(float(np.percentile(rem, 10)) - 1.2097) < 5e-4
assert abs(float(np.percentile(rem, 90)) - 1.6713) < 5e-4

incl = np.zeros(len(ev), int); logc = np.zeros(len(ev))
for run in runs:
    for t in run['trades']:
        n = evkey[(int(t['en']), int(t['i']))]
        incl[n] += 1; logc[n] += np.log(1 + t['f']*(t['r'] - 0.005))
logc_avg = logc / 30.0
mean_log_rem = float(np.log(rem).mean()); mean_log_base = float(np.log(base).mean())
rem_events = [n for n in range(len(ev)) if n not in trio]
ranked = sorted([n for n in rem_events if incl[n] > 0], key=lambda n: -logc_avg[n])
assert ranked[:3] == top3
top3_avg = float(logc_avg[top3].sum()); share3 = top3_avg / mean_log_rem
rest = [n for n in rem_events if n not in top3]
rest_avg = float(logc_avg[rest].sum()); rest_share = rest_avg / mean_log_rem
assert len(rest) == 147
assert abs(top3_avg - 0.297909) < 5e-6 and abs(rest_avg - 0.020106) < 5e-6
assert abs(mean_log_rem - 0.318015) < 5e-6
for n in rest:
    assert abs(logc_avg[n] - incl[n]/30.0*np.log(1 + ev[n]['f']*net[n])) < 1e-12
print(f"REPRO base_med={np.median(base):.4f} rem_med={np.median(rem):.4f} rem_p10={np.percentile(rem,10):.4f} "
      f"rem_p90={np.percentile(rem,90):.4f} mean_log_base={mean_log_base:+.6f} mean_log_rem={mean_log_rem:+.6f} "
      f"exp_mean_log_rem={np.exp(mean_log_rem):.4f} top3_avg_log={top3_avg:+.6f} top3_share={share3:+.4f} "
      f"rest147_avg_log={rest_avg:+.6f} rest_share={rest_share:+.4f} exp_rest={math.exp(rest_avg):.4f} thr%={thr:.4f} skips={sk}")

# ===== 5450锚点: 2026子集 + 11-02批次(本项) + 10-26批次(对照) =====
y26 = [n for n in rest if ev[n]['yr'] == 2026]
pos26 = [n for n in y26 if logc_avg[n] > 0]; neg26 = [n for n in y26 if logc_avg[n] < 0]
ever26 = [n for n in y26 if incl[n] > 0]; never26 = [n for n in y26 if incl[n] == 0]
pos26_sum = float(logc_avg[pos26].sum()); neg26_sum = float(logc_avg[neg26].sum())
net26 = pos26_sum + neg26_sum; gross26 = pos26_sum + abs(neg26_sum)
assert (len(y26), len(ever26), len(never26), len(pos26), len(neg26)) == (33, 19, 14, 11, 8)
assert abs(pos26_sum - 0.076314) < 5e-6 and abs(neg26_sum - (-0.076062)) < 5e-6
assert abs(net26 - 0.000251) < 5e-6 and abs(gross26 - 0.152376) < 5e-6

batch = [n for n in rest if ev[n]['date'] == '2026-11-02']
batch_all153 = [n for n in range(len(ev)) if ev[n]['date'] == '2026-11-02']
d1026 = [n for n in rest if ev[n]['date'] == '2026-10-26']
bpos = [n for n in batch if logc_avg[n] > 0]; bneg = [n for n in batch if logc_avg[n] < 0]
batch_pos = float(logc_avg[bpos].sum()); batch_neg = float(logc_avg[bneg].sum())
batch_net = batch_pos + batch_neg; batch_gross = batch_pos + abs(batch_neg)
assert len(batch) == 11 and len(batch_all153) == 11 and len(bpos) == 8 and len(bneg) == 3
assert abs(batch_pos - 0.051219) < 5e-6 and abs(batch_neg - (-0.007153)) < 5e-6
assert abs(batch_net - 0.044066) < 5e-6, batch_net
assert abs(batch_gross - 0.058372) < 5e-6
assert all(incl[n] > 0 for n in batch) and int(incl[batch].sum()) == 30
assert abs(float(logc_avg[d1026].sum()) - (-0.061381)) < 5e-6 and len(d1026) == 4
# 逐种子核: 30个种子在两批入场日各恰成交1笔且均为该批成员
for d, grp in (('2026-11-02', batch), ('2026-10-26', d1026)):
    per_seed = [len([t for t in run['trades'] if t['date'] == d]) for run in runs]
    assert per_seed == [1]*30, (d, per_seed)
    assert int(incl[grp].sum()) == 30
print(f"ANCHOR y26 events={len(y26)} ever={len(ever26)} never={len(never26)} pos_n={len(pos26)} pos={pos26_sum:+.6f} "
      f"neg_n={len(neg26)} neg={neg26_sum:+.6f} net={net26:+.6f} gross_abs={gross26:.6f} "
      f"batch1102_n={len(batch)} pos_n={len(bpos)} pos={batch_pos:+.6f} neg_n={len(bneg)} neg={batch_neg:+.6f} "
      f"batch_net={batch_net:+.6f} batch_gross={batch_gross:.6f} incl_sum={int(incl[batch].sum())} "
      f"d1026_n={len(d1026)} d1026_net={float(logc_avg[d1026].sum()):+.6f}")

def agg(tag, grp, lc=None):
    lc = logc_avg if lc is None else lc
    gp = [n for n in grp if lc[n] > 0]; gn = [n for n in grp if lc[n] < 0]
    ps = float(lc[gp].sum()) if gp else 0.0; ns = float(lc[gn].sum()) if gn else 0.0
    print(f"AGG {tag} events={len(grp)} ever={len([n for n in grp if incl[n]>0])} never={len([n for n in grp if incl[n]==0])} "
          f"pos_n={len(gp)} pos={ps:+.6f} neg_n={len(gn)} neg={ns:+.6f} net={ps+ns:+.6f} gross_abs={ps+abs(ns):.6f} "
          f"incl_sum={int(incl[grp].sum()) if grp else 0} incl_mean={incl[grp].mean() if grp else float('nan'):.4f} "
          f"incl_median={np.median(incl[grp]) if grp else float('nan'):.4f} "
          f"net_mean={net[grp].mean() if grp else float('nan'):+.6f} net_median={np.median(net[grp]) if grp else float('nan'):+.6f} "
          f"net_min={net[grp].min() if grp else float('nan'):+.6f} net_max={net[grp].max() if grp else float('nan'):+.6f} "
          f"gross_r_mean={r[grp].mean() if grp else float('nan'):+.6f} "
          f"turn_mean%={turn[grp].mean() if grp else float('nan'):.4f} turn_median%={np.median(turn[grp]) if grp else float('nan'):.4f} "
          f"turn_min%={turn[grp].min() if grp else float('nan'):.4f} turn_max%={turn[grp].max() if grp else float('nan'):.4f} "
          f"hi_n={int(hi[grp].sum()) if grp else 0} f_mean={np.mean([ev[n]['f'] for n in grp]) if grp else float('nan'):.6f}")
    return ps, ns

UNIFORM_INCL = 30.0 / len(batch)  # 同日11笔均匀抽选时期望入选种子数(描述性反事实)
def show(tag, n, gross_ref=None):
    gross_ref = batch_gross if gross_ref is None else gross_ref
    x = ev[n]; psl = float(np.log(1 + x['f']*net[n]))
    same_sign = pos26_sum if logc_avg[n] > 0 else abs(neg26_sum)
    print(f"{tag} {x['date']} {syms[x['i']]} exit_day={days[x['ex']]} hi={bool(hi[n])} "
          f"turn_en-1%={turn[n]:.4f} gross_r={x['r']:+.6f} net={net[n]:+.6f} f={x['f']:.6f} "
          f"per_seed_log={psl:+.6f} incl={incl[n]}/30 incl_rate={incl[n]/30:.4f} incl_vs_uniform={incl[n]-30.0/len(by[x['en']]):+.4f} "
          f"avg_log={logc_avg[n]:+.6f} uniform_avg_log={psl/len(by[x['en']]):+.6f} dilution_diff={logc_avg[n]-psl/len(by[x['en']]):+.6f} "
          f"share_of_ref_gross={abs(logc_avg[n])/gross_ref:.4f} "
          f"share_of_y26_same_sign={abs(logc_avg[n])/same_sign:.4f} share_of_y26_gross={abs(logc_avg[n])/gross26:.4f} "
          f"share_of_denominator={logc_avg[n]/mean_log_rem:+.4f} same_day_cands={len(by[x['en']])}")

# ===== 11-02批次逐笔(按平均log降序) =====
print("== BATCH 2026-11-02 per-trade ==")
batch_sorted = sorted(batch, key=lambda n: -logc_avg[n])
for k, n in enumerate(batch_sorted, 1): show(f"BATCH-{k}", n)
print(f"SAMEDAY date=2026-11-02 cands_all153={len(by[ev[batch[0]]['en']])} rest147_same_day={len(batch)} "
      f"trio_or_top3_same_day={len([n for n in batch_all153 if n in trio or n in top3])} "
      f"codes={','.join(sorted(syms[ev[n]['i']] for n in batch_all153))} "
      f"entry_day={days[ev[batch[0]]['en']]} exit_days={','.join(sorted({days[ev[n]['ex']] for n in batch}))} "
      f"is_last_entry_day={ev[batch[0]]['date'] == max(x['date'] for x in ev)}")
agg('batch1102', batch); agg('batch1102_pos8', bpos); agg('batch1102_neg3', bneg)
agg('batch1102_hi', [n for n in batch if hi[n]]); agg('batch1102_nonhi', [n for n in batch if not hi[n]])
# 集中度: 正贡献 top-k / 负贡献(按平均log升序) top-k
for k in (1, 2, 3, 5, 8):
    s = float(logc_avg[batch_sorted[:k]].sum())
    print(f"BATCH-CONC top{k}_sum={s:+.6f} share_of_batch_pos={s/batch_pos:.4f} share_of_batch_gross={s/batch_gross:.4f} "
          f"share_of_y26_pos={s/pos26_sum:.4f} incl_sum_top{k}={int(incl[batch_sorted[:k]].sum())}")
neg_sorted = sorted(bneg, key=lambda n: logc_avg[n])
for k in (1, 2, 3):
    s = float(logc_avg[neg_sorted[:k]].sum())
    print(f"BATCH-NEGCONC worst{k}_sum={s:+.6f} share_of_batch_absneg={abs(s)/abs(batch_neg):.4f} "
          f"share_of_batch_gross={abs(s)/batch_gross:.4f} incl_sum_worst{k}={int(incl[neg_sorted[:k]].sum())}")
# 入选摊薄分解: 实际 vs 均匀入选(每笔期望30/11) vs 等权单种子
psl = {n: float(np.log(1 + ev[n]['f']*net[n])) for n in batch}
uniform_net = float(np.mean(list(psl.values())))  # sum(psl/11)
assert abs(uniform_net - float(np.sum([psl[n]/len(batch) for n in batch]))) < 1e-12
incl_arr = incl[batch].astype(float); net_arr = net[batch]
psl_arr = np.array([psl[n] for n in batch])
print(f"BATCH-DILUTION incl_sum={int(incl[batch].sum())} incl_mean={incl[batch].mean():.4f} incl_median={np.median(incl[batch]):.4f} "
      f"incl_min={int(incl[batch].min())} incl_max={int(incl[batch].max())} incl_dist={dict(sorted(Counter(incl[batch].tolist()).items()))} "
      f"uniform_incl={UNIFORM_INCL:.4f} incl_sd={incl_arr.std(ddof=1):.4f} "
      f"actual_net={batch_net:+.6f} uniform_incl_net={uniform_net:+.6f} dilution_diff_actual_minus_uniform={batch_net-uniform_net:+.6f} "
      f"actual_over_uniform={batch_net/uniform_net:.4f} "
      f"equal_weight_per_seed_log_mean={uniform_net:+.6f} incl_weighted_per_seed_log={batch_net:+.6f} "
      f"net_equal_weight_mean={net_arr.mean():+.6f} net_incl_weighted_mean={float((incl_arr*net_arr).sum()/incl_arr.sum()):+.6f} "
      f"pos_incl_sum={int(incl[bpos].sum())} pos_incl_mean={incl[bpos].mean():.4f} neg_incl_sum={int(incl[bneg].sum())} neg_incl_mean={incl[bneg].mean():.4f} "
      f"pos_uniform_net={float(np.sum([psl[n]/len(batch) for n in bpos])):+.6f} neg_uniform_net={float(np.sum([psl[n]/len(batch) for n in bneg])):+.6f}")
print(f"BATCH-CORR corr_incl_net={np.corrcoef(incl_arr, net_arr)[0,1]:+.4f} corr_incl_per_seed_log={np.corrcoef(incl_arr, psl_arr)[0,1]:+.4f} "
      f"spearman_incl_net={np.corrcoef(ranks(incl_arr), ranks(net_arr))[0,1]:+.4f} "
      f"corr_incl_turn={np.corrcoef(incl_arr, turn[batch])[0,1]:+.4f} (11笔描述性, 非显著性检验)")
# 最强净收益笔的入选 vs 最重入选笔
by_net = sorted(batch, key=lambda n: -net[n])
print("BATCH-BYNET " + " ".join(f"{syms[ev[n]['i']]}:net{net[n]:+.6f}/incl{incl[n]}" for n in by_net))
print(f"BATCH-STRONG top3_net_incl_sum={int(incl[by_net[:3]].sum())} top3_net_avg_log={float(logc_avg[by_net[:3]].sum()):+.6f} "
      f"top3_net_uniform_avg_log={float(np.sum([psl[n]/len(batch) for n in by_net[:3]])):+.6f} "
      f"max_incl_trade={syms[ev[max(batch, key=lambda n: incl[n])]['i']]} incl={int(incl[batch].max())} "
      f"turn_equal_weight_mean%={turn[batch].mean():.4f} turn_incl_weighted_mean%={float((incl_arr*turn[batch]).sum()/incl_arr.sum()):.4f} thr%={thr:.4f}")
# 份额与剔除算术(描述性, 非过滤)
rest_gross = float(np.abs(logc_avg[rest]).sum())
rest_pos = float(logc_avg[[n for n in rest if logc_avg[n] > 0]].sum())
rest_neg = float(logc_avg[[n for n in rest if logc_avg[n] < 0]].sum())
print(f"BATCH-SHARES share_of_y26_pos={batch_pos/pos26_sum:.4f} share_of_y26_absneg={abs(batch_neg)/abs(neg26_sum):.4f} "
      f"share_of_y26_gross={batch_gross/gross26:.4f} batch_net_over_y26_net={batch_net/net26:.4f} "
      f"share_of_rest147_gross={batch_gross/rest_gross:.4f} share_of_rest147_pos={batch_pos/rest_pos:.4f} "
      f"share_of_denominator={batch_net/mean_log_rem:+.4f} share_of_rest147_net={batch_net/rest_avg:+.4f} "
      f"rest147_gross={rest_gross:.6f} rest147_pos={rest_pos:+.6f} rest147_neg={rest_neg:+.6f} "
      f"events_share_y26={len(batch)/len(y26):.4f} events_share_rest147={len(batch)/len(rest):.4f} "
      f"pos_events_share_y26={len(bpos)/len(pos26):.4f} neg_events_share_y26={len(bneg)/len(neg26):.4f}")
print(f"BATCH-EXCL y26_ex_batch_net={net26-batch_net:+.6f} y26_ex_batch_gross={gross26-batch_gross:.6f} "
      f"y26_ex_batch_pos={pos26_sum-batch_pos:+.6f} y26_ex_batch_neg={neg26_sum-batch_neg:+.6f} "
      f"rest147_ex_batch_net={rest_avg-batch_net:+.6f} (arithmetic only)")


# ===== 5460 摊薄差逐笔分解: diff = sum((incl-30/11)/30 * psl) =====
diff_total = batch_net - uniform_net
assert abs(uniform_net - 0.055293) < 5e-6 and abs(diff_total - (-0.011227)) < 5e-6, (uniform_net, diff_total)
mean_psl = uniform_net; mean_incl = 30.0/len(batch)
dil = {n: (incl[n]-mean_incl)/30.0*psl[n] for n in batch}
# 恒等式1: 逐笔摊薄差 = 实际平均log - 均匀平均log; 恒等式2: 因sum(delta_incl)=0, =delta/30*(psl-mean_psl)
for n in batch:
    assert abs(dil[n] - (logc_avg[n] - psl[n]/len(batch))) < 1e-12
dil_cov = {n: (incl[n]-mean_incl)/30.0*(psl[n]-mean_psl) for n in batch}
assert abs(sum(dil.values()) - diff_total) < 1e-12
assert abs(sum(dil_cov.values()) - diff_total) < 1e-12  # 两分配逐笔不同(sum(delta)=0使合计相同)
dil_sorted = sorted(batch, key=lambda n: dil[n])
cum = 0.0
for k, n in enumerate(dil_sorted, 1):
    cum += dil[n]
    print(f"DILUTION-TRADE rank{k} {syms[ev[n]['i']]} incl={incl[n]}/30 delta_incl={incl[n]-mean_incl:+.4f} "
          f"net={net[n]:+.6f} f={ev[n]['f']:.6f} per_seed_log={psl[n]:+.6f} psl_minus_mean={psl[n]-mean_psl:+.6f} "
          f"actual_avg_log={logc_avg[n]:+.6f} uniform_avg_log={psl[n]/len(batch):+.6f} dilution_diff={dil[n]:+.6f} "
          f"share_of_net_diff={dil[n]/diff_total:+.4f} share_of_abs_diff={abs(dil[n])/sum(abs(v) for v in dil.values()):.4f} "
          f"cum_diff_sorted={cum:+.6f} cov_alloc_diff={dil_cov[n]:+.6f} alloc_gap={dil[n]-dil_cov[n]:+.6f} diff_ex_this_trade_arith={diff_total-dil[n]:+.6f} turn_en-1%={turn[n]:.4f} hi={bool(hi[n])}")
pos_dil = [n for n in batch if dil[n] > 0]; neg_dil = [n for n in batch if dil[n] < 0]
print(f"DILUTION-SUM uniform={uniform_net:+.6f} actual={batch_net:+.6f} diff={diff_total:+.6f} actual_over_uniform={batch_net/uniform_net:.4f} "
      f"neg_diff_n={len(neg_dil)} neg_diff_sum={sum(dil[n] for n in neg_dil):+.6f} pos_diff_n={len(pos_dil)} pos_diff_sum={sum(dil[n] for n in pos_dil):+.6f} "
      f"gross_abs_diff={sum(abs(v) for v in dil.values()):.6f} net_over_gross_abs={diff_total/sum(abs(v) for v in dil.values()):+.4f} "
      f"pos_offset_ratio={sum(dil[n] for n in pos_dil)/abs(sum(dil[n] for n in neg_dil)):.4f}")
for k in (1,2,3,4,5):
    s = float(sum(dil[n] for n in dil_sorted[:k]))
    print(f"DILUTION-CONC worst{k}_diff_sum={s:+.6f} share_of_net_diff={s/diff_total:.4f} codes={','.join(syms[ev[n]['i']] for n in dil_sorted[:k])} "
          f"incl_sum={int(incl[dil_sorted[:k]].sum())} uniform_incl_expect={k*mean_incl:.4f}")
    s2 = float(sum(dil[n] for n in dil_sorted[-k:]))
    print(f"DILUTION-OFFSET best{k}_diff_sum={s2:+.6f} share_of_net_diff={s2/diff_total:+.4f} codes={','.join(syms[ev[n]['i']] for n in dil_sorted[-k:])} "
          f"incl_sum={int(incl[dil_sorted[-k:]].sum())} uniform_incl_expect={k*mean_incl:.4f}")
# 象限: 入选高于/低于均匀期望 x 单笔强度高于/低于均值 (delta_incl符号 x psl偏离符号决定diff符号)
for tag, grp in (('incl_above_psl_above', [n for n in batch if incl[n]>mean_incl and psl[n]>mean_psl]),
                 ('incl_above_psl_below', [n for n in batch if incl[n]>mean_incl and psl[n]<=mean_psl]),
                 ('incl_below_psl_above', [n for n in batch if incl[n]<mean_incl and psl[n]>mean_psl]),
                 ('incl_below_psl_below', [n for n in batch if incl[n]<mean_incl and psl[n]<=mean_psl])):
    print(f"DILUTION-QUADRANT {tag} n={len(grp)} codes={','.join(syms[ev[n]['i']] for n in grp)} incl_sum={int(incl[grp].sum()) if grp else 0} "
          f"diff_sum={sum(dil[n] for n in grp):+.6f} cov_alloc_diff_sum={sum(dil_cov[n] for n in grp):+.6f} actual_sum={float(logc_avg[grp].sum()) if grp else 0.0:+.6f} "
          f"uniform_sum={sum(psl[n]/len(batch) for n in grp):+.6f}")
for v in sorted(set(incl[batch].tolist())):
    grp = [n for n in batch if incl[n]==v]
    print(f"DILUTION-INCLBUCKET incl={v} n={len(grp)} codes={','.join(syms[ev[n]['i']] for n in grp)} diff_sum={sum(dil[n] for n in grp):+.6f} "
          f"actual_sum={float(logc_avg[grp].sum()):+.6f} uniform_sum={sum(psl[n]/len(batch) for n in grp):+.6f} "
          f"net_mean={net[grp].mean():+.6f} psl_mean={np.mean([psl[n] for n in grp]):+.6f}")
for tag, grp in (('net_top4', by_net[:4]), ('net_mid4', by_net[4:8]), ('net_bottom3', by_net[8:])):
    print(f"DILUTION-STRENGTH {tag} n={len(grp)} codes={','.join(syms[ev[n]['i']] for n in grp)} incl_sum={int(incl[grp].sum())} "
          f"uniform_incl_expect={len(grp)*mean_incl:.4f} diff_sum={sum(dil[n] for n in grp):+.6f} "
          f"actual_sum={float(logc_avg[grp].sum()):+.6f} uniform_sum={sum(psl[n]/len(batch) for n in grp):+.6f} net_mean={net[grp].mean():+.6f}")
for tag, grp in (('pos8', bpos), ('neg3', bneg), ('hi4', [n for n in batch if hi[n]]), ('nonhi7', [n for n in batch if not hi[n]])):
    print(f"DILUTION-GROUP {tag} n={len(grp)} incl_sum={int(incl[grp].sum())} uniform_incl_expect={len(grp)*mean_incl:.4f} "
          f"diff_sum={sum(dil[n] for n in grp):+.6f} share_of_net_diff={sum(dil[n] for n in grp)/diff_total:+.4f} "
          f"actual_sum={float(logc_avg[grp].sum()):+.6f} uniform_sum={sum(psl[n]/len(batch) for n in grp):+.6f}")
# 协方差恒等式与随机抽选尺度: 30种子各自均匀抽1/11时 actual=30次抽样均值, sd=sd_pop(psl)/sqrt(30)
cov_pop = float(np.mean((incl_arr-mean_incl)*(psl_arr-mean_psl)))
sd_psl_pop = float(psl_arr.std(ddof=0)); sd_incl_pop = float(incl_arr.std(ddof=0))
draw_sd = sd_psl_pop/math.sqrt(30)
chi2 = float(np.sum((incl_arr-mean_incl)**2/mean_incl))
print(f"DILUTION-COV cov_pop_incl_psl={cov_pop:+.6f} identity_11cov_over_30={11*cov_pop/30:+.6f} diff={diff_total:+.6f} "
      f"sd_incl_pop={sd_incl_pop:.4f} sd_psl_pop={sd_psl_pop:.6f} corr_incl_psl={np.corrcoef(incl_arr,psl_arr)[0,1]:+.4f} "
      f"multinomial_draw_sd_of_actual={draw_sd:.6f} diff_over_draw_sd={diff_total/draw_sd:+.4f} "
      f"incl_chi2_vs_uniform={chi2:.4f} df=10 expected_incl_per_trade={mean_incl:.4f} (descriptive scale only, no significance claim, no filter)")
# f/log效应: 同入选权重下净收益线性版与f=1 log版的摊薄差对照
diff_linear_net = float((incl_arr*net_arr).sum()/30 - net_arr.mean())
psl_f1 = np.array([math.log(1+net[n]) for n in batch])
diff_f1 = float((incl_arr*psl_f1).sum()/30 - psl_f1.mean())
print(f"DILUTION-FLOG diff_log_f={diff_total:+.6f} diff_linear_net={diff_linear_net:+.6f} log_f_minus_linear={diff_total-diff_linear_net:+.6f} "
      f"uniform_log_f1={psl_f1.mean():+.6f} actual_log_f1={float((incl_arr*psl_f1).sum()/30):+.6f} diff_log_f1={diff_f1:+.6f} "
      f"f_effect_on_diff={diff_total-diff_f1:+.6f} f_mean={np.mean([ev[n]['f'] for n in batch]):.6f} "
      f"f_incl_weighted_mean={float((incl_arr*np.array([ev[n]['f'] for n in batch])).sum()/30):.6f}")


# ===== 5465 分配口径翻转构成: 主口径 dil vs 协方差口径 dil_cov =====
# 代数: dil=delta/30*psl, dil_cov=delta/30*(psl-mean_psl), gap=dil-dil_cov=delta/30*mean_psl
# mean_psl>0时符号翻转 <=> psl与psl-mean_psl异号 <=> 0<psl<mean_psl (delta!=0; 本批delta全非零)
assert mean_psl > 0 and all(incl[n] != mean_incl for n in batch)
for n in batch:
    assert abs((dil[n]-dil_cov[n]) - (incl[n]-mean_incl)/30.0*mean_psl) < 1e-12
    flip_pred = (0 < psl[n] < mean_psl)
    flip_real = (dil[n] > 0) != (dil_cov[n] > 0)
    assert flip_pred == flip_real, (syms[ev[n]['i']], psl[n], dil[n], dil_cov[n])
main_rank = {n: k for k, n in enumerate(sorted(batch, key=lambda n: dil[n]), 1)}      # 1=最负
cov_rank = {n: k for k, n in enumerate(sorted(batch, key=lambda n: dil_cov[n]), 1)}
main_abs_rank = {n: k for k, n in enumerate(sorted(batch, key=lambda n: -abs(dil[n])), 1)}
cov_abs_rank = {n: k for k, n in enumerate(sorted(batch, key=lambda n: -abs(dil_cov[n])), 1)}
flips = [n for n in batch if (dil[n] > 0) != (dil_cov[n] > 0)]
same_sign = [n for n in batch if n not in flips]
assert [syms[ev[n]['i']] for n in sorted(flips, key=lambda n: dil[n])] == ['sh603709', 'sh600202']
gross_main = sum(abs(v) for v in dil.values()); gross_cov = sum(abs(v) for v in dil_cov.values())
neg_main = sum(v for v in dil.values() if v < 0); pos_main = sum(v for v in dil.values() if v > 0)
neg_cov = sum(v for v in dil_cov.values() if v < 0); pos_cov = sum(v for v in dil_cov.values() if v > 0)
print(f"FLIP-SUM mean_psl={mean_psl:+.6f} diff_total={diff_total:+.6f} main_neg_n={sum(1 for v in dil.values() if v<0)} main_neg={neg_main:+.6f} main_pos_n={sum(1 for v in dil.values() if v>0)} main_pos={pos_main:+.6f} main_gross_abs={gross_main:.6f} cov_neg_n={sum(1 for v in dil_cov.values() if v<0)} cov_neg={neg_cov:+.6f} cov_pos_n={sum(1 for v in dil_cov.values() if v>0)} cov_pos={pos_cov:+.6f} cov_gross_abs={gross_cov:.6f} gross_cov_over_main={gross_cov/gross_main:.4f} net_over_gross_main={diff_total/gross_main:+.4f} net_over_gross_cov={diff_total/gross_cov:+.4f} sign_flip_n={len(flips)} same_sign_n={len(same_sign)} flip_codes={','.join(syms[ev[n]['i']] for n in sorted(flips, key=lambda n: dil[n]))}")
for n in sorted(batch, key=lambda n: dil[n]):
    ratio = dil_cov[n]/dil[n] if dil[n] != 0 else float('nan')
    print(f"FLIP-TRADE {syms[ev[n]['i']]} incl={incl[n]}/30 delta_incl={incl[n]-mean_incl:+.4f} per_seed_log={psl[n]:+.6f} psl_minus_mean={psl[n]-mean_psl:+.6f} in_flip_interval_0_mean={bool(0 < psl[n] < mean_psl)} main_diff={dil[n]:+.6f} cov_diff={dil_cov[n]:+.6f} gap_main_minus_cov={dil[n]-dil_cov[n]:+.6f} sign_flip={bool(n in flips)} cov_over_main_ratio={ratio:+.4f} abs_cov_over_abs_main={abs(dil_cov[n])/abs(dil[n]):.4f} main_rank_asc={main_rank[n]} cov_rank_asc={cov_rank[n]} rank_shift_cov_minus_main={cov_rank[n]-main_rank[n]:+d} main_abs_rank={main_abs_rank[n]} cov_abs_rank={cov_abs_rank[n]} abs_rank_shift={cov_abs_rank[n]-main_abs_rank[n]:+d} share_net_main={dil[n]/diff_total:+.4f} share_net_cov={dil_cov[n]/diff_total:+.4f} share_gross_main={abs(dil[n])/gross_main:.4f} share_gross_cov={abs(dil_cov[n])/gross_cov:.4f}")
# 翻转组 vs 非翻转组构成
for tag, grp in (('sign_flip2', flips), ('same_sign9', same_sign),
                 ('psl_above_mean', [n for n in batch if psl[n] > mean_psl]),
                 ('psl_0_to_mean', [n for n in batch if 0 < psl[n] < mean_psl]),
                 ('psl_below_0', [n for n in batch if psl[n] < 0])):
    print(f"FLIP-GROUP {tag} n={len(grp)} codes={','.join(syms[ev[n]['i']] for n in sorted(grp, key=lambda n: dil[n]))} incl_sum={int(incl[grp].sum()) if grp else 0} main_sum={sum(dil[n] for n in grp):+.6f} cov_sum={sum(dil_cov[n] for n in grp):+.6f} gap_sum={sum(dil[n]-dil_cov[n] for n in grp):+.6f} main_gross_abs={sum(abs(dil[n]) for n in grp):.6f} cov_gross_abs={sum(abs(dil_cov[n]) for n in grp):.6f}")
# 名次翻转: 成对逆序 / Kendall tau / Spearman / 绝对值名次
pairs = [(a, b) for i, a in enumerate(batch) for b in batch[i+1:]]
inversions = [(a, b) for a, b in pairs if (dil[a]-dil[b])*(dil_cov[a]-dil_cov[b]) < 0]
concordant = len(pairs) - len(inversions)
tau = (concordant - len(inversions)) / len(pairs)
spear = float(np.corrcoef(ranks([dil[n] for n in batch]), ranks([dil_cov[n] for n in batch]))[0, 1])
spear_abs = float(np.corrcoef(ranks([abs(dil[n]) for n in batch]), ranks([abs(dil_cov[n]) for n in batch]))[0, 1])
pearson_alloc = float(np.corrcoef([dil[n] for n in batch], [dil_cov[n] for n in batch])[0, 1])
print(f"FLIP-RANK pairs={len(pairs)} concordant={concordant} inversions={len(inversions)} kendall_tau={tau:+.4f} spearman_main_cov={spear:+.4f} spearman_abs={spear_abs:+.4f} pearson_main_cov={pearson_alloc:+.4f} max_abs_rank_shift={max(abs(cov_rank[n]-main_rank[n]) for n in batch)} mean_abs_rank_shift={np.mean([abs(cov_rank[n]-main_rank[n]) for n in batch]):.4f} rank_unchanged_n={sum(1 for n in batch if cov_rank[n]==main_rank[n])} abs_rank_unchanged_n={sum(1 for n in batch if cov_abs_rank[n]==main_abs_rank[n])}")
for a, b in sorted(inversions, key=lambda ab: dil[ab[0]]):
    print(f"FLIP-INVERSION {syms[ev[a]['i']]}(main_rank{main_rank[a]}->cov_rank{cov_rank[a]},main{dil[a]:+.6f},cov{dil_cov[a]:+.6f}) vs {syms[ev[b]['i']]}(main_rank{main_rank[b]}->cov_rank{cov_rank[b]},main{dil[b]:+.6f},cov{dil_cov[b]:+.6f})")
# 头部/尾部集合迁移与集中度 (按升序最负k / 降序最正k / 绝对值k)
for k in (1, 2, 3, 5):
    m_neg = sorted(batch, key=lambda n: dil[n])[:k]; c_neg = sorted(batch, key=lambda n: dil_cov[n])[:k]
    m_pos = sorted(batch, key=lambda n: -dil[n])[:k]; c_pos = sorted(batch, key=lambda n: -dil_cov[n])[:k]
    m_abs = sorted(batch, key=lambda n: -abs(dil[n]))[:k]; c_abs = sorted(batch, key=lambda n: -abs(dil_cov[n]))[:k]
    print(f"FLIP-HEAD k={k} main_neg_codes={','.join(syms[ev[n]['i']] for n in m_neg)} main_neg_sum={sum(dil[n] for n in m_neg):+.6f} cov_neg_codes={','.join(syms[ev[n]['i']] for n in c_neg)} cov_neg_sum={sum(dil_cov[n] for n in c_neg):+.6f} neg_overlap={len(set(m_neg)&set(c_neg))}/{k} main_pos_codes={','.join(syms[ev[n]['i']] for n in m_pos)} main_pos_sum={sum(dil[n] for n in m_pos):+.6f} cov_pos_codes={','.join(syms[ev[n]['i']] for n in c_pos)} cov_pos_sum={sum(dil_cov[n] for n in c_pos):+.6f} pos_overlap={len(set(m_pos)&set(c_pos))}/{k} main_abs_codes={','.join(syms[ev[n]['i']] for n in m_abs)} main_abs_sum={sum(abs(dil[n]) for n in m_abs):.6f} main_abs_share_gross={sum(abs(dil[n]) for n in m_abs)/gross_main:.4f} cov_abs_codes={','.join(syms[ev[n]['i']] for n in c_abs)} cov_abs_sum={sum(abs(dil_cov[n]) for n in c_abs):.6f} cov_abs_share_gross={sum(abs(dil_cov[n]) for n in c_abs)/gross_cov:.4f} abs_overlap={len(set(m_abs)&set(c_abs))}/{k}")
# 量级放大/收缩: |cov|>|main| <=> |psl-mean|>|psl| <=> psl<mean/2 (mean>0)
half = mean_psl/2
amp = [n for n in batch if abs(dil_cov[n]) > abs(dil[n])]; shr = [n for n in batch if abs(dil_cov[n]) < abs(dil[n])]
for n in batch:
    assert (abs(dil_cov[n]) > abs(dil[n])) == (psl[n] < half)
print(f"FLIP-MAGNITUDE mean_psl_half={half:+.6f} amplified_n={len(amp)} amplified_codes={','.join(syms[ev[n]['i']] for n in sorted(amp, key=lambda n: dil[n]))} shrunk_n={len(shr)} shrunk_codes={','.join(syms[ev[n]['i']] for n in sorted(shr, key=lambda n: dil[n]))} max_abs_ratio_code={syms[ev[max(batch, key=lambda n: abs(dil_cov[n])/abs(dil[n]))]['i']]} max_abs_ratio={max(abs(dil_cov[n])/abs(dil[n]) for n in batch):.4f} min_abs_ratio_code={syms[ev[min(batch, key=lambda n: abs(dil_cov[n])/abs(dil[n]))]['i']]} min_abs_ratio={min(abs(dil_cov[n])/abs(dil[n]) for n in batch):.4f} gap_abs_sum={sum(abs(dil[n]-dil_cov[n]) for n in batch):.6f} gap_pos_sum={sum(dil[n]-dil_cov[n] for n in batch if dil[n]>dil_cov[n]):+.6f} gap_neg_sum={sum(dil[n]-dil_cov[n] for n in batch if dil[n]<dil_cov[n]):+.6f}")
# gap 只由 delta 决定: 同 incl 档 gap 相同 (记账平移构成)
for v in sorted(set(incl[batch].tolist())):
    grp = [n for n in batch if incl[n] == v]
    gaps = [dil[n]-dil_cov[n] for n in grp]
    assert max(gaps) - min(gaps) < 1e-12
    print(f"FLIP-GAPBYINCL incl={v} n={len(grp)} codes={','.join(syms[ev[n]['i']] for n in grp)} gap_per_trade={gaps[0]:+.6f} gap_sum={sum(gaps):+.6f} main_sum={sum(dil[n] for n in grp):+.6f} cov_sum={sum(dil_cov[n] for n in grp):+.6f} sign_flip_n={sum(1 for n in grp if n in flips)}")
# 成本档翻转集稳定性 (0.25/0.5/1%, 同公式重算, 非阈值扫描)
for c in (0.0025, 0.005, 0.01):
    psl_c = {n: float(np.log(1 + ev[n]['f']*(r[n]-c))) for n in batch}
    mean_c = float(np.mean(list(psl_c.values())))
    dil_c = {n: (incl[n]-mean_incl)/30.0*psl_c[n] for n in batch}
    cov_c = {n: (incl[n]-mean_incl)/30.0*(psl_c[n]-mean_c) for n in batch}
    flips_c = [n for n in batch if (dil_c[n] > 0) != (cov_c[n] > 0)]
    assert abs(sum(dil_c.values()) - sum(cov_c.values())) < 1e-12
    for n in batch:
        assert ((dil_c[n] > 0) != (cov_c[n] > 0)) == (0 < psl_c[n] < mean_c)
    mr = {n: k for k, n in enumerate(sorted(batch, key=lambda n: dil_c[n]), 1)}
    cr = {n: k for k, n in enumerate(sorted(batch, key=lambda n: cov_c[n]), 1)}
    inv_c = sum(1 for a, b in pairs if (dil_c[a]-dil_c[b])*(cov_c[a]-cov_c[b]) < 0)
    print(f"FLIP-COST cost{c*100:.2f}% mean_psl={mean_c:+.6f} diff={sum(dil_c.values()):+.6f} main_neg_n={sum(1 for v in dil_c.values() if v<0)} main_pos_n={sum(1 for v in dil_c.values() if v>0)} cov_neg_n={sum(1 for v in cov_c.values() if v<0)} cov_pos_n={sum(1 for v in cov_c.values() if v>0)} sign_flip_n={len(flips_c)} flip_codes={','.join(syms[ev[n]['i']] for n in sorted(flips_c, key=lambda n: dil_c[n]))} main_gross_abs={sum(abs(v) for v in dil_c.values()):.6f} cov_gross_abs={sum(abs(v) for v in cov_c.values()):.6f} inversions={inv_c}/{len(pairs)} kendall_tau={(len(pairs)-2*inv_c)/len(pairs):+.4f} main_worst={syms[ev[min(batch, key=lambda n: dil_c[n])]['i']]} cov_worst={syms[ev[min(batch, key=lambda n: cov_c[n])]['i']]} main_best={syms[ev[max(batch, key=lambda n: dil_c[n])]['i']]} cov_best={syms[ev[max(batch, key=lambda n: cov_c[n])]['i']]}")
    for n in sorted(flips_c, key=lambda n: dil_c[n]):
        print(f"FLIP-COST-TRADE cost{c*100:.2f}% {syms[ev[n]['i']]} per_seed_log={psl_c[n]:+.6f} psl_minus_mean={psl_c[n]-mean_c:+.6f} main_diff={dil_c[n]:+.6f} cov_diff={cov_c[n]:+.6f} main_rank={mr[n]} cov_rank={cr[n]}")
print("FLIP-NOTE allocation is bookkeeping of same total; sign flip interval 0<psl<mean_psl is algebra, not a filter/threshold rule; no selection")


# ===== 5470 逆序8对逐对构成与翻转笔牵连 (续5465, 只审计不立过滤) =====
# 5465关键数断言复现: 逆序8/55, tau+0.7091, 符号翻转2笔, 合计-0.011227, 毛差0.039395/0.027222
assert len(inversions) == 8 and len(pairs) == 55 and abs(tau - 0.7091) < 5e-5
assert len(flips) == 2 and abs(diff_total - (-0.011227)) < 5e-6
assert abs(gross_main - 0.039395) < 5e-6 and abs(gross_cov - 0.027222) < 5e-6
def seg_of(n):
    return 'above_mean' if psl[n] > mean_psl else ('0_to_mean' if psl[n] > 0 else 'below_0')
def delta_sign(n):
    return 'incl_above_uniform' if incl[n] > mean_incl else 'incl_below_uniform'
# 逐对定向: a=主口径更负(主名次小), b=主口径更正; 逆序 <=> main_diff<0<cov_diff
inv_oriented = []
for a, b in inversions:
    if main_rank[a] > main_rank[b]:
        a, b = b, a
    md, cd = dil[a]-dil[b], dil_cov[a]-dil_cov[b]
    gd = (incl[a]-incl[b])/30.0*mean_psl  # gap_a-gap_b, delta差/30*mean_psl
    assert md < 0 < cd and abs((md-cd) - gd) < 1e-12
    assert abs(gd) > abs(cd) and (gd < 0)  # md=cd+gd<0<cd, gap差为负且量级超过cov差才翻转次序
    inv_oriented.append((a, b))
inv_oriented.sort(key=lambda ab: (main_rank[ab[0]], main_rank[ab[1]]))
for k, (a, b) in enumerate(inv_oriented, 1):
    md, cd = dil[a]-dil[b], dil_cov[a]-dil_cov[b]
    gd = (incl[a]-incl[b])/30.0*mean_psl
    print(f"INV-PAIR {k}/8 {syms[ev[a]['i']]}(main_rank{main_rank[a]}->cov_rank{cov_rank[a]},incl{incl[a]},seg={seg_of(a)},flip={bool(a in flips)},main{dil[a]:+.6f},cov{dil_cov[a]:+.6f}) vs "
          f"{syms[ev[b]['i']]}(main_rank{main_rank[b]}->cov_rank{cov_rank[b]},incl{incl[b]},seg={seg_of(b)},flip={bool(b in flips)},main{dil[b]:+.6f},cov{dil_cov[b]:+.6f}) "
          f"main_diff_a_minus_b={md:+.6f} cov_diff_a_minus_b={cd:+.6f} gap_diff={gd:+.6f} incl_diff_a_minus_b={incl[a]-incl[b]:+d} "
          f"main_rank_dist={main_rank[b]-main_rank[a]} cov_rank_dist={cov_rank[a]-cov_rank[b]} "
          f"min_abs_diff={min(abs(md),abs(cd)):.6f} max_abs_diff={max(abs(md),abs(cd)):.6f} abs_gap_over_abs_cov={abs(gd)/abs(cd):.4f} "
          f"flip_involved_n={int(a in flips)+int(b in flips)} delta_pair={delta_sign(a)}/{delta_sign(b)} seg_pair={seg_of(a)}/{seg_of(b)} hi_pair={bool(hi[a])}/{bool(hi[b])}")
# 逐笔牵连度 (degree) 与名次位移对照
deg = {n: 0 for n in batch}
for a, b in inv_oriented:
    deg[a] += 1; deg[b] += 1
assert sum(deg.values()) == 16
for n in sorted(batch, key=lambda n: (-deg[n], main_rank[n])):
    partners = [syms[ev[b if a == n else a]['i']] for a, b in inv_oriented if n in (a, b)]
    print(f"INV-DEGREE {syms[ev[n]['i']]} degree={deg[n]}/8 partners={','.join(partners) if partners else 'none'} "
          f"main_rank={main_rank[n]} cov_rank={cov_rank[n]} rank_shift={cov_rank[n]-main_rank[n]:+d} abs_rank_shift={abs(cov_rank[n]-main_rank[n])} "
          f"incl={incl[n]}/30 seg={seg_of(n)} sign_flip={bool(n in flips)} main_diff={dil[n]:+.6f} cov_diff={dil_cov[n]:+.6f} hi={bool(hi[n])}")
deg_dist = Counter(deg.values())
involved = [n for n in batch if deg[n] > 0]; isolated = [n for n in batch if deg[n] == 0]
print(f"INV-DEGREE-SUM involved_n={len(involved)}/11 isolated_n={len(isolated)} isolated_codes={','.join(syms[ev[n]['i']] for n in isolated)} "
      f"degree_dist={dict(sorted(deg_dist.items()))} degree_ge2_n={sum(1 for n in batch if deg[n]>=2)} degree_ge2_codes={','.join(syms[ev[n]['i']] for n in sorted(batch, key=lambda n: main_rank[n]) if deg[n]>=2)} "
      f"degree_ge2_incidence={sum(deg[n] for n in batch if deg[n]>=2)}/16 leaf_degree1_n={sum(1 for n in batch if deg[n]==1)} "
      f"footrule_sum_abs_rank_shift={sum(abs(cov_rank[n]-main_rank[n]) for n in batch)} pos_shift_sum={sum(cov_rank[n]-main_rank[n] for n in batch if cov_rank[n]>main_rank[n])} "
      f"neg_shift_sum={sum(cov_rank[n]-main_rank[n] for n in batch if cov_rank[n]<main_rank[n])} up_n={sum(1 for n in batch if cov_rank[n]<main_rank[n])} down_n={sum(1 for n in batch if cov_rank[n]>main_rank[n])} unchanged_n={sum(1 for n in batch if cov_rank[n]==main_rank[n])}")
# 连通分量与割点 (逆序图, 11节点8边)
adj = {n: set() for n in batch}
for a, b in inv_oriented:
    adj[a].add(b); adj[b].add(a)
def components(nodes, adjm):
    seen, comps = set(), []
    for n in nodes:
        if n in seen: continue
        stack, comp = [n], []
        while stack:
            x = stack.pop()
            if x in seen: continue
            seen.add(x); comp.append(x); stack.extend(adjm[x]-seen)
        comps.append(comp)
    return comps
comps = components(batch, adj)
comps_sorted = sorted(comps, key=lambda c: (-len(c), min(main_rank[n] for n in c)))
for ci, comp in enumerate(comps_sorted, 1):
    e = sum(1 for a, b in inv_oriented if a in comp)
    print(f"INV-COMPONENT {ci} size={len(comp)} edges={e} codes_by_main_rank={','.join(syms[ev[n]['i']] for n in sorted(comp, key=lambda n: main_rank[n]))} "
          f"flip_n={sum(1 for n in comp if n in flips)} degree_sum={sum(deg[n] for n in comp)}")
articulation = []
for n in involved:
    rest_nodes = [x for x in batch if x != n]
    sub_adj = {x: (adj[x]-{n}) for x in rest_nodes}
    if len(components(rest_nodes, sub_adj)) > len(comps):
        articulation.append(n)
print(f"INV-ARTICULATION n={len(articulation)} codes={','.join(syms[ev[n]['i']] for n in sorted(articulation, key=lambda n: main_rank[n]))} "
      f"(removing it increases component count; descriptive graph only)")
# 翻转笔牵连构成: 含翻转笔的逆序对 vs 非翻转-非翻转
flip_pairs = [(a, b) for a, b in inv_oriented if a in flips or b in flips]
both_flip = [(a, b) for a, b in inv_oriented if a in flips and b in flips]
one_flip = [(a, b) for a, b in inv_oriented if (a in flips) != (b in flips)]
no_flip = [(a, b) for a, b in inv_oriented if a not in flips and b not in flips]
print(f"INV-FLIP-INVOLVE pairs_with_flip={len(flip_pairs)}/8 both_flip={len(both_flip)}/8 one_flip={len(one_flip)}/8 no_flip={len(no_flip)}/8 "
      f"flip_degree_sum={sum(deg[n] for n in flips)}/16 flip_codes={','.join(syms[ev[n]['i']] for n in sorted(flips, key=lambda n: main_rank[n]))} "
      f"flip_degrees={','.join(str(deg[n]) for n in sorted(flips, key=lambda n: main_rank[n]))} "
      f"both_flip_pair={','.join(syms[ev[a]['i']]+'-'+syms[ev[b]['i']] for a, b in both_flip)} "
      f"no_flip_pairs={','.join(syms[ev[a]['i']]+'-'+syms[ev[b]['i']] for a, b in no_flip)}")
for n in sorted(flips, key=lambda n: main_rank[n]):
    partners = [(b if a == n else a) for a, b in inv_oriented if n in (a, b)]
    print(f"INV-FLIP-TRADE {syms[ev[n]['i']]} degree={deg[n]} partners={','.join(syms[ev[x]['i']] for x in partners)} "
          f"partner_flip_n={sum(1 for x in partners if x in flips)} main_rank={main_rank[n]}->{cov_rank[n]} main_diff={dil[n]:+.6f} cov_diff={dil_cov[n]:+.6f}")
# 构成分类: delta符号对 / psl段对 / incl档差 / 主名次距离
for label, keyfn in (('delta_pair', lambda a, b: '/'.join(sorted([delta_sign(a), delta_sign(b)]))),
                     ('seg_pair', lambda a, b: '/'.join(sorted([seg_of(a), seg_of(b)]))),
                     ('incl_diff_abs', lambda a, b: str(abs(incl[a]-incl[b]))),
                     ('main_rank_dist', lambda a, b: str(main_rank[b]-main_rank[a])),
                     ('cov_rank_dist', lambda a, b: str(cov_rank[a]-cov_rank[b]))):
    cnt = Counter(keyfn(a, b) for a, b in inv_oriented)
    print(f"INV-CLASS {label} {dict(sorted(cnt.items()))}")
# 间隔量级: 逆序对 vs 同序对的最小间隔 (描述性, 非阈值)
def pair_stats(plist):
    mds = [abs(dil[a]-dil[b]) for a, b in plist]; cds = [abs(dil_cov[a]-dil_cov[b]) for a, b in plist]
    mins = [min(abs(dil[a]-dil[b]), abs(dil_cov[a]-dil_cov[b])) for a, b in plist]
    return mds, cds, mins
conc_pairs = [(a, b) for a, b in pairs if (dil[a]-dil[b])*(dil_cov[a]-dil_cov[b]) > 0]
for tag, plist in (('inversions8', inv_oriented), ('concordant47', conc_pairs)):
    mds, cds, mins = pair_stats(plist)
    print(f"INV-MARGIN {tag} n={len(plist)} main_absdiff_min={min(mds):.6f} main_absdiff_median={np.median(mds):.6f} main_absdiff_max={max(mds):.6f} "
          f"cov_absdiff_min={min(cds):.6f} cov_absdiff_median={np.median(cds):.6f} cov_absdiff_max={max(cds):.6f} "
          f"min_absdiff_min={min(mins):.6f} min_absdiff_median={np.median(mins):.6f} min_absdiff_max={max(mins):.6f}")
near = sorted(conc_pairs, key=lambda ab: min(abs(dil[ab[0]]-dil[ab[1]]), abs(dil_cov[ab[0]]-dil_cov[ab[1]])))[:3]
for a, b in near:
    if main_rank[a] > main_rank[b]: a, b = b, a
    print(f"INV-NEAR-CONCORDANT {syms[ev[a]['i']]}(main_rank{main_rank[a]}->cov_rank{cov_rank[a]}) vs {syms[ev[b]['i']]}(main_rank{main_rank[b]}->cov_rank{cov_rank[b]}) "
          f"main_diff={dil[a]-dil[b]:+.6f} cov_diff={dil_cov[a]-dil_cov[b]:+.6f} min_abs_diff={min(abs(dil[a]-dil[b]),abs(dil_cov[a]-dil_cov[b])):.6f}")
# 成本档逆序集逐对稳定性 (同公式重算, 非阈值扫描)
base_inv_set = {frozenset((syms[ev[a]['i']], syms[ev[b]['i']])) for a, b in inv_oriented}
for c in (0.0025, 0.005, 0.01):
    psl_c = {n: float(np.log(1 + ev[n]['f']*(r[n]-c))) for n in batch}
    mean_c = float(np.mean(list(psl_c.values())))
    dil_c = {n: (incl[n]-mean_incl)/30.0*psl_c[n] for n in batch}
    cov_c = {n: (incl[n]-mean_incl)/30.0*(psl_c[n]-mean_c) for n in batch}
    inv_c = [(a, b) for a, b in pairs if (dil_c[a]-dil_c[b])*(cov_c[a]-cov_c[b]) < 0]
    set_c = {frozenset((syms[ev[a]['i']], syms[ev[b]['i']])) for a, b in inv_c}
    deg_c = Counter()
    for a, b in inv_c: deg_c[syms[ev[a]['i']]] += 1; deg_c[syms[ev[b]['i']]] += 1
    print(f"INV-COST cost{c*100:.2f}% inversions={len(inv_c)}/55 set_equal_to_0.50pct={set_c==base_inv_set} overlap={len(set_c&base_inv_set)}/8 "
          f"degree_ge2_codes={','.join(sorted([k for k, v in deg_c.items() if v>=2]))} isolated={','.join(sorted(set(syms[ev[n]['i']] for n in batch)-set(deg_c)))}")
    assert set_c == base_inv_set
print("INV-NOTE inversion graph/degree/component is bookkeeping description of same total; no filter/threshold/selection rule")

# ===== 5475 割点4笔逐笔构成 (续5470, 只审计不立过滤) =====
# 5470锚点断言: 牵连度>=2的4笔恰为全部割点, 逆序8/55, tau+0.7091, 合计-0.011227
hubs = sorted(articulation, key=lambda n: main_rank[n])
hub_codes = [syms[ev[n]['i']] for n in hubs]
assert hub_codes == ['sh603135', 'sh603709', 'sh603042', 'sh600202'], hub_codes
assert set(hubs) == {n for n in batch if deg[n] >= 2} and len(hubs) == 4
assert len(inversions) == 8 and abs(tau - 0.7091) < 5e-5 and abs(diff_total - (-0.011227)) < 5e-6
leaves = sorted([n for n in batch if deg[n] == 1], key=lambda n: main_rank[n])
assert len(leaves) == 6 and [syms[ev[n]['i']] for n in isolated] == ['sh600540']
# 边型构成: 枢纽-枢纽 / 枢纽-叶 / 叶-叶; 桥边(删边分量数增加)
hh = [(a, b) for a, b in inv_oriented if a in hubs and b in hubs]
hl = [(a, b) for a, b in inv_oriented if (a in hubs) != (b in hubs)]
ll = [(a, b) for a, b in inv_oriented if a not in hubs and b not in hubs]
bridges = []
for a, b in inv_oriented:
    sub = {x: set(adj[x]) for x in batch}
    sub[a].discard(b); sub[b].discard(a)
    if len(components(batch, sub)) > len(comps):
        bridges.append((a, b))
assert (len(hh), len(hl), len(ll), len(bridges)) == (2, 6, 0, 8)
print(f"ART-SUM hubs={','.join(hub_codes)} hub_degrees={','.join(str(deg[n]) for n in hubs)} "
      f"degree_ge2_incidence={sum(deg[n] for n in hubs)}/16 leaves_n={len(leaves)} leaf_codes={','.join(syms[ev[n]['i']] for n in leaves)} "
      f"isolated={','.join(syms[ev[n]['i']] for n in isolated)} hub_hub_edges={len(hh)}/8 "
      f"hub_hub_pairs={','.join(syms[ev[a]['i']]+'-'+syms[ev[b]['i']] for a, b in hh)} hub_leaf_edges={len(hl)}/8 leaf_leaf_edges={len(ll)}/8 "
      f"bridges={len(bridges)}/8 components={len(comps)} comp_sizes={','.join(str(len(c)) for c in comps_sorted)} "
      f"(both nontrivial components are trees: edges=size-1)")
# 介数(无向无权, 不计端点, 无序对计数; 树上=各分支大小两两乘积和)
def betweenness(nodes, adjm):
    bet = {n: 0.0 for n in nodes}
    for s in nodes:
        stack, pred = [], {n: [] for n in nodes}
        sigma = {n: 0.0 for n in nodes}; sigma[s] = 1.0
        dist = {n: -1 for n in nodes}; dist[s] = 0
        queue = [s]
        while queue:
            v = queue.pop(0); stack.append(v)
            for w in adjm[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1; queue.append(w)
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]; pred[w].append(v)
        delta = {n: 0.0 for n in nodes}
        while stack:
            w = stack.pop()
            for v in pred[w]:
                delta[v] += (sigma[v]/sigma[w])*(1.0 + delta[w])
            if w != s:
                bet[w] += delta[w]
    return {n: bet[n]/2.0 for n in nodes}  # 无序对
bet = betweenness(batch, adj)
assert abs(sum(bet.values()) - 20.0) < 1e-9, bet
for n in sorted(batch, key=lambda n: (-bet[n], main_rank[n])):
    print(f"ART-BETWEENNESS {syms[ev[n]['i']]} betweenness={bet[n]:.1f} share_of_total20={bet[n]/20.0:.4f} degree={deg[n]} "
          f"is_hub={bool(n in hubs)} main_rank={main_rank[n]}->{cov_rank[n]}")
# 逐枢纽: 本体构成 + 伙伴构成 + 入射边差额 + 删点效应
for n in hubs:
    partners = [(b if a == n else a) for a, b in inv_oriented if n in (a, b)]
    as_a = sum(1 for a, b in inv_oriented if a == n); as_b = sum(1 for a, b in inv_oriented if b == n)
    # 入射边枢纽中心差: hub-partner (主/协/gap), 逆序保证两者异号或一侧为枢纽越过方向
    md_h = [dil[n]-dil[x] for x in partners]; cd_h = [dil_cov[n]-dil_cov[x] for x in partners]
    gd_h = [(incl[n]-incl[x])/30.0*mean_psl for x in partners]
    for m_, c_, g_ in zip(md_h, cd_h, gd_h):
        assert abs((m_-c_) - g_) < 1e-12 and m_*c_ < 0
    rest_nodes = [x for x in batch if x != n]
    sub_adj = {x: (adj[x]-{n}) for x in rest_nodes}
    comps_after = sorted(components(rest_nodes, sub_adj), key=lambda c: (-len(c), min(main_rank[x] for x in c)))
    edges_after = sum(1 for a, b in inv_oriented if a != n and b != n)
    iso_after = [c[0] for c in comps_after if len(c) == 1]
    new_iso = [x for x in iso_after if deg[x] > 0]
    inv_left = 8 - deg[n]; pairs_left = 45  # 余10笔成对
    tau_left = (pairs_left - 2*inv_left)/pairs_left
    comp_of = next(c for c in comps if n in c)
    print(f"ART-HUB {syms[ev[n]['i']]} degree={deg[n]}/8 incidence_share={deg[n]/16:.4f} betweenness={bet[n]:.1f} "
          f"partners={','.join(syms[ev[x]['i']] for x in partners)} partner_hub_n={sum(1 for x in partners if x in hubs)} "
          f"partner_leaf_n={sum(1 for x in partners if x in leaves)} partner_flip_n={sum(1 for x in partners if x in flips)} "
          f"as_a_lower_main_rank={as_a} as_b_higher_main_rank={as_b} component_size={len(comp_of)} "
          f"main_rank={main_rank[n]}->{cov_rank[n]} rank_shift={cov_rank[n]-main_rank[n]:+d} incl={incl[n]}/30 delta_incl={incl[n]-mean_incl:+.4f} "
          f"seg={seg_of(n)} sign_flip={bool(n in flips)} net={net[n]:+.6f} per_seed_log={psl[n]:+.6f} psl_minus_mean={psl[n]-mean_psl:+.6f} "
          f"f={ev[n]['f']:.6f} turn_en-1%={turn[n]:.4f} hi={bool(hi[n])} "
          f"main_diff={dil[n]:+.6f} cov_diff={dil_cov[n]:+.6f} gap={dil[n]-dil_cov[n]:+.6f} "
          f"share_net_main={dil[n]/diff_total:+.4f} share_net_cov={dil_cov[n]/diff_total:+.4f} "
          f"share_gross_main={abs(dil[n])/gross_main:.4f} share_gross_cov={abs(dil_cov[n])/gross_cov:.4f} "
          f"abs_cov_over_abs_main={abs(dil_cov[n])/abs(dil[n]):.4f}")
    print(f"ART-HUB-EDGES {syms[ev[n]['i']]} partner_incl={','.join(str(incl[x]) for x in partners)} "
          f"incl_diff_hub_minus_partner={','.join(f'{incl[n]-incl[x]:+d}' for x in partners)} "
          f"partner_segs={','.join(seg_of(x) for x in partners)} partner_main_ranks={','.join(str(main_rank[x]) for x in partners)} "
          f"partner_cov_ranks={','.join(str(cov_rank[x]) for x in partners)} "
          f"main_diff_hub_minus_partner_sum={sum(md_h):+.6f} cov_diff_hub_minus_partner_sum={sum(cd_h):+.6f} "
          f"gap_diff_hub_minus_partner_sum={sum(gd_h):+.6f} "
          f"min_abs_main_edge_diff={min(abs(v) for v in md_h):.6f} max_abs_main_edge_diff={max(abs(v) for v in md_h):.6f} "
          f"min_abs_cov_edge_diff={min(abs(v) for v in cd_h):.6f} max_abs_cov_edge_diff={max(abs(v) for v in cd_h):.6f} "
          f"min_min_abs_edge_diff={min(min(abs(m_), abs(c_)) for m_, c_ in zip(md_h, cd_h)):.6f} "
          f"abs_gap_over_abs_cov_range={min(abs(g_)/abs(c_) for g_, c_ in zip(gd_h, cd_h)):.4f}..{max(abs(g_)/abs(c_) for g_, c_ in zip(gd_h, cd_h)):.4f}")
    print(f"ART-HUB-REMOVE {syms[ev[n]['i']]} components_before={len(comps)} components_after={len(comps_after)} "
          f"delta_components={len(comps_after)-len(comps):+d} comp_sizes_after={','.join(str(len(c)) for c in comps_after)} "
          f"comps_after={';'.join(','.join(syms[ev[x]['i']] for x in sorted(c, key=lambda x: main_rank[x])) for c in comps_after)} "
          f"edges_after={edges_after}/8 isolated_after_n={len(iso_after)} new_isolated={','.join(syms[ev[x]['i']] for x in new_iso) if new_iso else 'none'} "
          f"inversions_left={inv_left}/45 tau_left_10trades={tau_left:+.4f} (arithmetic on remaining pairs, descriptive)")
# 枢纽组 vs 叶组 vs 孤立笔构成
for tag, grp in (('hubs4', hubs), ('leaves6', leaves), ('isolated1', isolated)):
    print(f"ART-GROUP {tag} n={len(grp)} codes={','.join(syms[ev[n]['i']] for n in grp)} degree_sum={sum(deg[n] for n in grp)} "
          f"betweenness_sum={sum(bet[n] for n in grp):.1f} incl_sum={int(incl[grp].sum())} incl_mean={incl[grp].mean():.4f} "
          f"flip_n={sum(1 for n in grp if n in flips)} hi_n={int(hi[grp].sum())} "
          f"seg_counts={dict(sorted(Counter(seg_of(n) for n in grp).items()))} "
          f"main_sum={sum(dil[n] for n in grp):+.6f} cov_sum={sum(dil_cov[n] for n in grp):+.6f} "
          f"gap_sum={sum(dil[n]-dil_cov[n] for n in grp):+.6f} main_gross_abs={sum(abs(dil[n]) for n in grp):.6f} "
          f"cov_gross_abs={sum(abs(dil_cov[n]) for n in grp):.6f} "
          f"share_gross_main={sum(abs(dil[n]) for n in grp)/gross_main:.4f} share_gross_cov={sum(abs(dil_cov[n]) for n in grp)/gross_cov:.4f} "
          f"net_mean={net[grp].mean():+.6f} turn_median%={np.median(turn[grp]):.4f} "
          f"rank_shift_sum={sum(cov_rank[n]-main_rank[n] for n in grp):+d} abs_rank_shift_sum={sum(abs(cov_rank[n]-main_rank[n]) for n in grp)}")
# 累计删枢纽(按主名次序, 描述性): 边与分量如何塌缩
removed = []
for n in hubs + [None]:
    keep = [x for x in batch if x not in removed]
    keep_adj = {x: (adj[x]-set(removed)) for x in keep}
    kc = components(keep, keep_adj)
    ke = sum(1 for a, b in inv_oriented if a in keep and b in keep)
    print(f"ART-CUMREMOVE removed_n={len(removed)} removed={','.join(syms[ev[x]['i']] for x in removed) if removed else 'none'} "
          f"keep_n={len(keep)} edges_left={ke}/8 components={len(kc)} comp_sizes={','.join(str(len(c)) for c in sorted(kc, key=len, reverse=True))} "
          f"isolated_n={sum(1 for c in kc if len(c)==1)}")
    if n is not None:
        removed.append(n)
# 三档成本: 割点集/枢纽集逐笔稳定性 (同公式重算, 非阈值扫描)
for c in (0.0025, 0.005, 0.01):
    psl_c = {n: float(np.log(1 + ev[n]['f']*(r[n]-c))) for n in batch}
    mean_c = float(np.mean(list(psl_c.values())))
    dil_c = {n: (incl[n]-mean_incl)/30.0*psl_c[n] for n in batch}
    cov_c = {n: (incl[n]-mean_incl)/30.0*(psl_c[n]-mean_c) for n in batch}
    inv_c = [(a, b) for a, b in pairs if (dil_c[a]-dil_c[b])*(cov_c[a]-cov_c[b]) < 0]
    adj_c = {n: set() for n in batch}
    for a, b in inv_c:
        adj_c[a].add(b); adj_c[b].add(a)
    comps_c = components(batch, adj_c)
    art_c = [n for n in batch if len(components([x for x in batch if x != n],
             {x: (adj_c[x]-{n}) for x in batch if x != n})) > len(comps_c)]
    deg_c = {n: len(adj_c[n]) for n in batch}
    assert set(art_c) == set(hubs) and {n for n in batch if deg_c[n] >= 2} == set(hubs)
    print(f"ART-COST cost{c*100:.2f}% inversions={len(inv_c)}/55 articulation_codes={','.join(sorted(syms[ev[n]['i']] for n in art_c))} "
          f"articulation_equal_hubs={set(art_c)==set(hubs)} degree_ge2_equal_hubs={ {n for n in batch if deg_c[n]>=2}==set(hubs) } "
          f"hub_degrees={','.join(str(deg_c[n]) for n in hubs)} components={len(comps_c)}")
print("ART-NOTE articulation/hub/betweenness is bookkeeping graph description of same -0.011227 total; no filter/threshold/selection rule")

# ===== 5480 枢纽介数构成审计 (续5475, 只审计不立过滤) =====
# 5475锚点断言: 介数合计20.0全归4枢纽(7.0/6.0/4.0/3.0), 叶6笔+孤立笔为0, 逆序8/55, 合计-0.011227
assert abs(sum(bet.values()) - 20.0) < 1e-9
assert [bet[n] for n in hubs] == [3.0, 6.0, 7.0, 4.0]  # sh603135,sh603709,sh603042,sh600202
assert all(bet[n] == 0.0 for n in leaves + isolated)
assert len(inversions) == 8 and abs(diff_total - (-0.011227)) < 5e-6
def code(n): return syms[ev[n]['i']]
def role(n): return 'hub' if n in hubs else ('leaf' if n in leaves else 'isolated')
# 树上唯一最短路(BFS父指针回溯); 两非平凡分量均为树, 路径唯一
def shortest_path(s, t, adjm):
    if s == t: return [s]
    par = {s: None}; queue = [s]
    while queue:
        v = queue.pop(0)
        for w in sorted(adjm[v], key=lambda x: main_rank[x]):
            if w not in par:
                par[w] = v; queue.append(w)
    if t not in par: return None
    path, x = [], t
    while x is not None:
        path.append(x); x = par[x]
    return path[::-1]
# 全部无序对55: 连通对/距离分布/中间点贡献逐对枚举(与Brandes介数互验)
all_pairs = [(a, b) for i, a in enumerate(sorted(batch, key=lambda n: main_rank[n]))
             for b in sorted(batch, key=lambda n: main_rank[n])[i+1:]]
pair_path = {}; dist_dist = Counter(); bet_enum = {n: 0.0 for n in batch}
for a, b in all_pairs:
    p = shortest_path(a, b, adj); pair_path[(a, b)] = p
    dist_dist['unreachable' if p is None else str(len(p)-1)] += 1
    if p is not None:
        for x in p[1:-1]:
            bet_enum[x] += 1.0
assert bet_enum == bet, (bet_enum, bet)  # 逐对枚举 == Brandes
conn_pairs = [(a, b) for a, b in all_pairs if pair_path[(a, b)] is not None]
contrib_pairs = [(a, b) for a, b in conn_pairs if len(pair_path[(a, b)]) >= 3]  # 距离>=2才有中间点
sum_dist = sum(len(pair_path[p])-1 for p in conn_pairs)
# 恒等式: sum介数 = sum_连通对(距离-1); 边介数合计 = sum_连通对距离
assert abs(sum(bet.values()) - (sum_dist - len(conn_pairs))) < 1e-9
print(f"BET-SUM total_betweenness={sum(bet.values()):.1f} hubs_sum={sum(bet[n] for n in hubs):.1f} "
      f"leaves6_sum={sum(bet[n] for n in leaves):.1f} isolated_sum={sum(bet[n] for n in isolated):.1f} "
      f"all_pairs={len(all_pairs)} connected_pairs={len(conn_pairs)} unreachable_pairs={len(all_pairs)-len(conn_pairs)} "
      f"dist_dist={dict(sorted(dist_dist.items()))} contributing_pairs_dist_ge2={len(contrib_pairs)} "
      f"sum_dist_connected={sum_dist} identity_sum_dist_minus_conn={sum_dist-len(conn_pairs)} "
      f"enum_equals_brandes={bet_enum==bet} hub_shares={','.join(f'{code(n)}:{bet[n]/20.0:.4f}' for n in sorted(hubs, key=lambda n: -bet[n]))}")
# 逐对贡献明细: 13个距离>=2的连通对, 中间点逐个+1 (这些对本身都不是逆序边)
inv_set = {frozenset((a, b)) for a, b in inv_oriented}
for k, (a, b) in enumerate(sorted(contrib_pairs, key=lambda ab: (-(len(pair_path[ab])-1), main_rank[ab[0]], main_rank[ab[1]])), 1):
    p = pair_path[(a, b)]
    assert frozenset((a, b)) not in inv_set  # 贡献对非逆序对(逆序=边=距离1)
    print(f"BET-PAIR {k}/{len(contrib_pairs)} {code(a)}({role(a)},main_rank{main_rank[a]})-{code(b)}({role(b)},main_rank{main_rank[b]}) "
          f"dist={len(p)-1} path={'>'.join(code(x) for x in p)} intermediates={','.join(code(x) for x in p[1:-1])} "
          f"n_intermediates={len(p)-2} endpoint_roles={'/'.join(sorted([role(a), role(b)]))} "
          f"endpoint_flip_n={int(a in flips)+int(b in flips)} is_inversion_pair=False")
# 每枢纽: 来源对构成(端点类型/距离/翻转) + 删点分支乘积恒等式 + 归一化
for n in sorted(hubs, key=lambda n: -bet[n]):
    src_pairs = [(a, b) for a, b in contrib_pairs if n in pair_path[(a, b)][1:-1]]
    assert len(src_pairs) == int(bet[n])
    type_cnt = Counter('/'.join(sorted([role(a), role(b)])) for a, b in src_pairs)
    dist_cnt = Counter(len(pair_path[p])-1 for p in src_pairs)
    flip_cnt = Counter(int(a in flips)+int(b in flips) for a, b in src_pairs)
    seg_cnt = Counter('/'.join(sorted([seg_of(a), seg_of(b)])) for a, b in src_pairs)
    # 分支: 删n后其所在分量裂成的各分支(不含其它分量与孤立点); 介数=sum分支大小两两乘积
    comp_of = next(c for c in comps if n in c)
    rest_comp = [x for x in comp_of if x != n]
    branches = components(rest_comp, {x: (adj[x]-{n}) for x in rest_comp})
    branches = sorted(branches, key=lambda c: (-len(c), min(main_rank[x] for x in c)))
    prods = [len(branches[i])*len(branches[j]) for i in range(len(branches)) for j in range(i+1, len(branches))]
    assert sum(prods) == int(bet[n]), (code(n), prods, bet[n])
    comp_size = len(comp_of)
    print(f"BET-HUB {code(n)} betweenness={bet[n]:.1f} share_of_total20={bet[n]/20.0:.4f} degree={deg[n]} "
          f"component_size={comp_size} branch_sizes={','.join(str(len(c)) for c in branches)} "
          f"branch_products={'+'.join(str(v) for v in prods)}={sum(prods)} "
          f"branches={';'.join(','.join(code(x) for x in sorted(c, key=lambda x: main_rank[x])) for c in branches)} "
          f"norm_global_11nodes={bet[n]/45.0:.4f} norm_within_component={bet[n]/((comp_size-1)*(comp_size-2)/2):.4f} "
          f"source_pairs={len(src_pairs)} endpoint_type_counts={dict(sorted(type_cnt.items()))} "
          f"dist_counts={dict(sorted(dist_cnt.items()))} endpoint_flip_counts={dict(sorted(flip_cnt.items()))} "
          f"endpoint_seg_counts={dict(sorted(seg_cnt.items()))} main_rank={main_rank[n]}->{cov_rank[n]} "
          f"main_diff={dil[n]:+.6f} cov_diff={dil_cov[n]:+.6f}")
    print(f"BET-HUB-PAIRS {code(n)} pairs={';'.join(code(a)+'-'+code(b)+'(d'+str(len(pair_path[(a,b)])-1)+')' for a, b in sorted(src_pairs, key=lambda ab: (main_rank[ab[0]], main_rank[ab[1]])))}")
# 叶/孤立零介数双重验证: (1)逐对枚举无一对以其为中间点 (2)删点后所在分量只剩单分支->乘积和为空=0
for n in leaves + isolated:
    as_mid = [(a, b) for a, b in contrib_pairs if n in pair_path[(a, b)][1:-1]]
    comp_of = next(c for c in comps if n in c)
    rest_comp = [x for x in comp_of if x != n]
    branches = components(rest_comp, {x: (adj[x]-{n}) for x in rest_comp}) if rest_comp else []
    assert len(as_mid) == 0 and bet[n] == 0.0 and len(branches) <= 1
    print(f"BET-ZERO {code(n)} role={role(n)} degree={deg[n]} betweenness={bet[n]:.1f} pairs_as_intermediate={len(as_mid)} "
          f"branches_after_removal_in_component={len(branches)} branch_sizes={','.join(str(len(c)) for c in branches) if branches else 'none'} "
          f"partner={','.join(code(x) for x in sorted(adj[n], key=lambda x: main_rank[x])) if adj[n] else 'none'} "
          f"main_rank={main_rank[n]}->{cov_rank[n]} main_diff={dil[n]:+.6f} cov_diff={dil_cov[n]:+.6f} "
          f"(degree<=1: no shortest path can pass through, endpoints excluded by definition)")
# 边介数对照: 桥边删边两侧大小乘积; 合计=sum距离; 枢纽入射边介数和 vs 点介数
edge_bet = {}
for a, b in inv_oriented:
    sub = {x: set(adj[x]) for x in batch}; sub[a].discard(b); sub[b].discard(a)
    side = next(c for c in components(batch, sub) if a in c)
    comp_size = len(next(c for c in comps if a in c))
    edge_bet[(a, b)] = len(side)*(comp_size-len(side))
assert sum(edge_bet.values()) == sum_dist
for (a, b), v in sorted(edge_bet.items(), key=lambda kv: -kv[1]):
    print(f"BET-EDGE {code(a)}-{code(b)} edge_betweenness={v} share_of_sum_dist{sum_dist}={v/sum_dist:.4f} "
          f"endpoint_roles={role(a)}/{role(b)}")
for n in sorted(hubs, key=lambda n: -bet[n]):
    inc_eb = [v for (a, b), v in edge_bet.items() if n in (a, b)]
    print(f"BET-HUB-EDGE-SUM {code(n)} node_betweenness={bet[n]:.1f} incident_edge_betweenness={','.join(str(v) for v in sorted(inc_eb, reverse=True))} "
          f"incident_sum={sum(inc_eb)} (edge sum counts paths starting/ending at the hub too; node betweenness excludes endpoints)")
# 构成对照: 介数序 vs 牵连度序 vs 名次位移/金额序 (4枢纽描述性, 非显著性)
hub_by_bet = sorted(hubs, key=lambda n: -bet[n])
print(f"BET-ORDER by_betweenness={','.join(code(n)+':'+format(bet[n],'.1f') for n in hub_by_bet)} "
      f"by_degree={','.join(code(n)+':'+str(deg[n]) for n in sorted(hubs, key=lambda n: (-deg[n], main_rank[n])))} "
      f"by_abs_rank_shift={','.join(code(n)+':'+str(abs(cov_rank[n]-main_rank[n])) for n in sorted(hubs, key=lambda n: (-abs(cov_rank[n]-main_rank[n]), main_rank[n])))} "
      f"by_abs_main_diff={','.join(code(n)+':'+format(abs(dil[n]),'.6f') for n in sorted(hubs, key=lambda n: -abs(dil[n])))} "
      f"by_abs_cov_diff={','.join(code(n)+':'+format(abs(dil_cov[n]),'.6f') for n in sorted(hubs, key=lambda n: -abs(dil_cov[n])))} "
      f"top2_betweenness_share={sum(bet[n] for n in hub_by_bet[:2])/20.0:.4f} top1_share={bet[hub_by_bet[0]]/20.0:.4f} "
      f"hub_betweenness_mean={np.mean([bet[n] for n in hubs]):.4f} hub_betweenness_median={np.median([bet[n] for n in hubs]):.4f}")
# 三档成本: 逆序图逐对相同(5475已断言) -> 介数向量逐笔相同, 叶/孤立仍为0
for c in (0.0025, 0.005, 0.01):
    psl_c = {n: float(np.log(1 + ev[n]['f']*(r[n]-c))) for n in batch}
    mean_c = float(np.mean(list(psl_c.values())))
    dil_c = {n: (incl[n]-mean_incl)/30.0*psl_c[n] for n in batch}
    cov_c = {n: (incl[n]-mean_incl)/30.0*(psl_c[n]-mean_c) for n in batch}
    inv_c = [(a, b) for a, b in pairs if (dil_c[a]-dil_c[b])*(cov_c[a]-cov_c[b]) < 0]
    adj_c = {n: set() for n in batch}
    for a, b in inv_c:
        adj_c[a].add(b); adj_c[b].add(a)
    bet_c = betweenness(batch, adj_c)
    assert bet_c == bet and abs(sum(bet_c.values()) - 20.0) < 1e-9
    assert all(bet_c[n] == 0.0 for n in leaves + isolated)
    print(f"BET-COST cost{c*100:.2f}% inversions={len(inv_c)}/55 total_betweenness={sum(bet_c.values()):.1f} "
          f"hub_betweenness={','.join(code(n)+':'+format(bet_c[n],'.1f') for n in hubs)} "
          f"leaf_isolated_all_zero={all(bet_c[n]==0.0 for n in leaves+isolated)} vector_equal_to_0.50pct={bet_c==bet}")
for label, keyfn in (('endpoint_type', lambda a, b: '/'.join(sorted([role(a), role(b)]))),
                     ('distance', lambda a, b: str(len(pair_path[(a, b)])-1)),
                     ('component_size', lambda a, b: str(len(next(c for c in comps if a in c))))):
    agg_pairs = Counter(keyfn(a, b) for a, b in contrib_pairs)
    agg_contrib = Counter()
    for a, b in contrib_pairs:
        agg_contrib[keyfn(a, b)] += len(pair_path[(a, b)]) - 2
    assert sum(agg_contrib.values()) == 20
    print(f"BET-CLASS {label} pairs={dict(sorted(agg_pairs.items()))} contributions={dict(sorted(agg_contrib.items()))} "
          f"contribution_shares={ {k: round(v/20.0, 4) for k, v in sorted(agg_contrib.items())} }")
print("BET-NOTE betweenness composition is bookkeeping graph description of same -0.011227 total; contributing pairs are non-inversion pairs by construction (inversions are the 8 edges, distance1, no intermediates); no filter/threshold/selection rule")

# ===== 对照: 10-26批次 / 2026剔本批 / 11-02前 / 2026全体 =====
print("== COMPARE ==")
y26_ex_batch = [n for n in y26 if n not in batch]
pre1102 = [n for n in y26 if ev[n]['date'] < '2026-11-02']
agg('batch1102', batch); agg('batch1026', d1026); agg('y26_ex_batch1102', y26_ex_batch)
agg('y26_pre1102', pre1102); agg('y26_all33', y26)
agg('y26_pos11', pos26); agg('y26_pos_ex_batch', [n for n in pos26 if n not in batch])
for k, n in enumerate(sorted(d1026, key=lambda n: logc_avg[n]), 1): show(f"D1026-{k}", n, float(np.abs(logc_avg[d1026]).sum()))
print(f"COMPARE-RATIO batch_gross_over_1026_absnet={batch_gross/abs(float(logc_avg[d1026].sum())):.4f} "
      f"batch_net_plus_1026_net={batch_net+float(logc_avg[d1026].sum()):+.6f} "
      f"two_dates_gross_share_y26={(batch_gross+float(np.abs(logc_avg[d1026]).sum()))/gross26:.4f} "
      f"batch_incl_mean={incl[batch].mean():.4f} d1026_incl_mean={incl[d1026].mean():.4f} "
      f"batch_net_mean={net[batch].mean():+.6f} d1026_net_mean={net[d1026].mean():+.6f} "
      f"batch_turn_median%={np.median(turn[batch]):.4f} d1026_turn_median%={np.median(turn[d1026]):.4f} "
      f"y26_ex_batch_turn_median%={np.median(turn[y26_ex_batch]):.4f} "
      f"batch_uniform_net={uniform_net:+.6f} d1026_equal_weight_per_seed_log_mean="
      f"{float(np.mean([np.log(1+ev[n]['f']*net[n]) for n in d1026])):+.6f}")
# 持仓占用: 本批为末个入场日, 持仓期内无后续事件; 入场前各种子上一笔离场日
ex_day = max(ev[n]['ex'] for n in batch)
hold_window = [n for n in rest if ev[batch[0]]['en'] < ev[n]['en'] <= ex_day]
prev_exit = []
for run in runs:
    prev = [t for t in run['trades'] if t['date'] < '2026-11-02']
    prev_exit.append(max(days[t['ex']] for t in prev) if prev else None)
print(f"HOLD-WINDOW entry=2026-11-02 exit={days[ex_day]} rest_events_during_hold={len(hold_window)} "
      f"prev_trade_exit_dist={dict(sorted(Counter(prev_exit).items()))} "
      f"seeds_free_before_entry={sum(1 for d in prev_exit if d is not None and d < '2026-11-02')}/30")

# ===== 成本敏感 0.25/0.5/1% =====
print("== COST sensitivity ==")
expected_batch = {0.0025: 0.046363, 0.005: 0.044066, 0.01: 0.039455}
expected_1026 = {0.0025: -0.058847, 0.005: -0.061381, 0.01: -0.066469}
for c in (0.0025, 0.005, 0.01):
    v = basket_vals(set(trio), c)
    lc = np.zeros(len(ev))
    for run in runs:
        for t in run['trades']:
            lc[evkey[(int(t['en']), int(t['i']))]] += np.log(1 + t['f']*(t['r'] - c))
    lc /= 30.0
    denom = float(np.log(v).mean())
    def s(grp):
        gp = [n for n in grp if lc[n] > 0]; gn = [n for n in grp if lc[n] < 0]
        ps = float(lc[gp].sum()) if gp else 0.0; ns = float(lc[gn].sum()) if gn else 0.0
        return len(gp), ps, len(gn), ns, ps+ns, ps+abs(ns)
    bp, bps, bn, bns, bnet, bgross = s(batch)
    yp, yps, yn, yns, ynet, ygross = s(y26)
    dp, dps, dn, dns, dnet, dgross = s(d1026)
    ep, eps, en_, ens, enet, egross = s(y26_ex_batch)
    assert abs(bnet - expected_batch[c]) < 5e-6 and abs(dnet - expected_1026[c]) < 5e-6
    assert (bp, bn) == (8, 3)
    print(f"COST cost{c*100:.2f}% rem_med={np.median(v):.4f} rem_mean_log={denom:+.6f} "
          f"rest147_avg_log={lc[rest].sum():+.6f} rest_share={lc[rest].sum()/denom:+.4f} "
          f"batch_pos_n={bp} batch_pos={bps:+.6f} batch_neg_n={bn} batch_neg={bns:+.6f} batch_net={bnet:+.6f} batch_gross={bgross:.6f} "
          f"batch_share_y26_pos={bps/yps:.4f} batch_share_y26_absneg={abs(bns)/abs(yns):.4f} batch_share_y26_gross={bgross/ygross:.4f} "
          f"batch_share_denominator={bnet/denom:+.4f} "
          f"d1026_pos_n={dp} d1026_neg_n={dn} d1026_net={dnet:+.6f} d1026_gross={dgross:.6f} "
          f"y26_pos_n={yp} y26_pos={yps:+.6f} y26_neg_n={yn} y26_neg={yns:+.6f} y26_net={ynet:+.6f} y26_gross={ygross:.6f} "
          f"y26_net_over_gross={ynet/ygross:+.4f} y26_ex_batch_net={enet:+.6f} y26_ex_batch_gross={egross:.6f}")
    psl_c = {n: float(np.log(1 + ev[n]['f']*(r[n]-c))) for n in batch}
    uniform_c = float(np.mean(list(psl_c.values())))
    print(f"COST-DILUTION cost{c*100:.2f}% uniform={uniform_c:+.6f} actual={bnet:+.6f} diff={bnet-uniform_c:+.6f} "
          f"actual_over_uniform={bnet/uniform_c:.4f} pos_diff_sum={sum((incl[n]-30/len(batch))/30*psl_c[n] for n in batch if (incl[n]-30/len(batch))*psl_c[n]>0):+.6f} "
          f"neg_diff_sum={sum((incl[n]-30/len(batch))/30*psl_c[n] for n in batch if (incl[n]-30/len(batch))*psl_c[n]<0):+.6f}")
    for n in sorted(batch, key=lambda n: (incl[n]-30/len(batch))/30*psl_c[n]):
        print(f"COST-TRADE cost{c*100:.2f}% {syms[ev[n]['i']]} net_at_cost={r[n]-c:+.6f} incl={incl[n]}/30 avg_log={lc[n]:+.6f} "
              f"uniform_avg_log={psl_c[n]/len(batch):+.6f} dilution_diff={(incl[n]-30/len(batch))/30*psl_c[n]:+.6f}")

# ===== P2辅助(沿5450) =====
v_ex = basket_vals(set(trio) | set(top3))
print(f"DROP-TOP3 med={np.median(v_ex):.4f} p10={np.percentile(v_ex,10):.4f} p90={np.percentile(v_ex,90):.4f} "
      f"mean_log={np.log(v_ex).mean():+.6f} seeds_above1={int((v_ex>1).sum())}/30 seeds_below1={int((v_ex<1).sum())}/30")
dds = []
for run in runs:
    kt = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in trio]
    eq = np.concatenate([[1.0], np.cumprod([1 + t['f']*(t['r']-0.005) for t in kt])])
    dds.append(float(np.min(eq/np.maximum.accumulate(eq) - 1)))
print(f"P2 rem_maxdd_per_seed med={np.median(dds):.4f} min={min(dds):.4f} max={max(dds):.4f} (trade-point equity only)")
wk = {}
for n in rem_events: wk.setdefault(iso_week(ev[n]['date']), []).append(net[n])
wk_mean = np.array([np.mean(v) for v in wk.values()])
print(f"P2 rem_weekly_eq weeks={len(wk_mean)} week_mean_net={wk_mean.mean():+.6f} week_sd={wk_mean.std(ddof=1):.6f} "
      f"t={wk_mean.mean()/(wk_mean.std(ddof=1)/np.sqrt(len(wk_mean))):+.4f} (150 remaining events, descriptive)")
wk26 = {}
for n in y26: wk26.setdefault(iso_week(ev[n]['date']), []).append(net[n])
wk26_mean = np.array([np.mean(v) for v in wk26.values()])
print(f"P2 y26_weekly_eq weeks={len(wk26_mean)} week_mean_net={wk26_mean.mean():+.6f} week_sd={wk26_mean.std(ddof=1):.6f} "
      f"t={wk26_mean.mean()/(wk26_mean.std(ddof=1)/np.sqrt(len(wk26_mean))):+.4f} (33 events, descriptive)")
for name, m in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    vals = []
    for run in runs:
        kt = [t for t in run['trades'] if evkey[(int(t['en']), int(t['i']))] not in trio and m(t['yr'])]
        vals.append(float(np.prod([1+t['f']*(t['r']-0.005) for t in kt])) if kt else np.nan)
    grp = [n for n in rest if m(ev[n]['yr'])]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"P2 segment {name} rem_subprod_med={np.nanmedian(vals):.4f} p10={np.nanpercentile(vals,10):.4f} p90={np.nanpercentile(vals,90):.4f} "
          f"rest_events={len(grp)} rest_pos_n={len(gp)} rest_pos={logc_avg[gp].sum():+.6f} rest_neg_n={len(gn)} "
          f"rest_neg={logc_avg[gn].sum():+.6f} rest_net={logc_avg[grp].sum():+.6f}")
for y in sorted({ev[n]['yr'] for n in rest}):
    grp = [n for n in rest if ev[n]['yr'] == y]
    gp = [n for n in grp if logc_avg[n] > 0]; gn = [n for n in grp if logc_avg[n] < 0]
    print(f"P2 year {y} rest_events={len(grp)} ever={len([n for n in grp if incl[n]>0])} pos_n={len(gp)} "
          f"pos={float(logc_avg[gp].sum()) if gp else 0.0:+.6f} neg_n={len(gn)} neg={float(logc_avg[gn].sum()) if gn else 0.0:+.6f} "
          f"net={float(logc_avg[grp].sum()):+.6f} gross_abs={float(np.abs(logc_avg[grp]).sum()):.6f}")
print(f"P2 rem_events={len(rem_events)} rest_events={len(rest)} entry_days={len(by)} entry_iso_weeks={len({iso_week(x['date']) for x in ev})} "
      f"rem_iso_weeks={len(wk)} entry_range={min(x['date'] for x in ev)}..{max(x['date'] for x in ev)} "
      f"rest_entry_range={min(ev[n]['date'] for n in rest)}..{max(ev[n]['date'] for n in rest)} trades_per_seed_rem=26 "
      f"batch_iso_week={iso_week('2026-11-02')} d1026_iso_week={iso_week('2026-10-26')}")
print("TRIALS: 0 new parameter sets (descriptive hub-betweenness composition audit only, total 20.0 across 4 hubs in 8-edge inversion graph of same -0.011227, batch inherited ex-post, no selection/threshold scan); cumulative historical trials unverified")
print("formal_pass=0 (548 hub-betweenness composition audit only, no filter, freeze unchanged, no pass report)")
