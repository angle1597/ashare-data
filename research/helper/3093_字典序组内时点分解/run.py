#!/usr/bin/env python3
"""3093 字典序组内落后时点分解 (只归因不改选股): paper only.
引擎逐字复用3088/3081 (粗复权, 爆发日=信号日候选>20不进槽, 字典序确定性选股,
8槽等权持10日, 成本0.5%, T+1收盘买/持10日收盘卖/封跌停停牌顺延).
先复现3088关键数字 (assert, 不过停下): 字典序终值2.3442、入场sh占比0.7152 (n=913);
随机30种子终值中位2.7307、入场sh占比中位0.5720; 可选池n=3965/sh占比0.4931;
Oaxaca vs随机 构成-0.0004/组内-0.0018, vs可选候选池 构成-0.0007/组内-0.0049.
组内落后定义 (沿用3088可选池假想前向口径, 细化到同日):
 每笔已平仓入场 (n=910) 的净收益 r, 对照入场当日可选池 (可用候选剔当日已持仓、
 剔期末未到期; 假想同日收盘买持10日卖扣0.5%) 池均值:
  lag_total  = r - 同日可选池均值          (同日随机期望落后)
  lag_within = r - 同日同交易所可选池均值  (组内落后, 主口径)
  lag_comp   = 同日同交易所池均值 - 同日可选池均值 (当日构成项)
  lag_total = lag_within + lag_comp (逐笔恒等式, assert).
 注: 池含当日实际选入者本身, 故池均值即当日随机抽选的期望均值 (3088口径);
 与3088全期Oaxaca组内效应区别: 本项对照同日池 (控制入场时点), 3088对照全期
 参照池均值 (含时点构成差), 两者数值不要求相等, 只要求方向可对照.
分解 (预先写死, 全报不挑): (1) 入场年 + 入场年月 (全部月份);
 (2) 竞争日强度 = 当日可选候选数/空槽数 分档: <=1, (1,2], (2,4], >4;
 (3) 年 x 竞争档交叉; (4) 按交易所. 只归因不改选股不调参.
试验计数=1 (本分解一项), formal_pass=0.
"""
import sys, os, math, time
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
is_sh = np.array([s.startswith('sh') for s in syms])

# ---------- 冷门引擎信号层 (3061/3081 verbatim) ----------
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
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())}")

# ---------- 组合引擎 (3081 verbatim) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False, deterministic=False):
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
                if deterministic:
                    pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick),
                                  tuple(int(i) for i in pick), tuple(sorted(int(h) for h in held))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

cand_v = cand_lists(s, e, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))}")

# ---------- 复现3081 ----------
eq, trades, log, open_pos = run(0, 0.005, s, e, cand_v, P_coarse, record=True, deterministic=True)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
entries = [(x[0], x[2]) for x in trades] + [(x[0], x[1]) for x in open_pos]  # (入场日, 股)
sh_share = float(np.mean([is_sh[i] for _, i in entries]))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} entries={len(entries)} entry_sh_share={sh_share:.4f} target_term=2.3442 target_sh=0.7152 target_n=913")
assert abs(term - 2.3442) < 0.00005 and abs(sh_share - 0.7152) < 0.00005 and len(entries) == 913, "3081 replica failed, stop"

rnd_terms, rnd_sh_median_list, rnd_trades_all = [], [], []
for sd in range(30):
    eqr, trr, _, opr = run(sd, 0.005, s, e, cand_v, P_coarse)
    rnd_terms.append(float(eqr[-1]))
    ent_r = [(x[0], x[2]) for x in trr] + [(x[0], x[1]) for x in opr]
    rnd_sh_median_list.append(float(np.mean([is_sh[i] for _, i in ent_r])))
    rnd_trades_all.extend(trr)  # 已平仓笔池化
rnd_med = float(np.median(rnd_terms)); rnd_sh_med = float(np.median(rnd_sh_median_list))
print(f"RANDOM30 term_median={rnd_med:.4f} entry_sh_share_median={rnd_sh_med:.4f} pooled_closed_trades={len(rnd_trades_all)} target_med=2.7307 target_sh_med=0.5720")
assert abs(rnd_med - 2.7307) < 0.00005 and abs(rnd_sh_med - 0.5720) < 0.00005, "3081 random replica failed, stop"
print("REPLICA_OK 3081 det term/sh-share + random30 medians")


# ---------- 3093: 同日可选池与逐笔落后 ----------
def yr(t): return int(days[t][:4])
def ym(t): return days[t][:7]
def grp_stats(rets):
    a = np.asarray(rets, float)
    if len(a) == 0: return dict(n=0, mean=float('nan'), med=float('nan'), win=float('nan'), sd=float('nan'), sum=0.0)
    return dict(n=len(a), mean=float(a.mean()), med=float(np.median(a)),
                win=float(np.mean(a > 0)), sd=float(a.std(ddof=1)) if len(a) > 1 else float('nan'),
                sum=float(a.sum()))
def fmt(st): return f"n={st['n']} mean={st['mean']:+.4f} med={st['med']:+.4f} win={st['win']:.4f} sd={st['sd']:.4f} sum={st['sum']:+.4f}"

pick_set = {(t, i) for (t, ncand, ncl, nfree, npick, picks, held) in log for i in picks}
log_by_t = {t: (ncl, nfree, picks, set(held)) for (t, ncand, ncl, nfree, npick, picks, held) in log}
def fwd_net(t, i):
    """t收盘买, t+10起首个可卖日(有成交且非封跌停)收盘卖, 扣0.5%; t+10>e返回None(未到期). 同3088."""
    if t + 10 > e: return None
    x = t + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return float(P_coarse[x, i]/P_coarse[t, i] - 1 - 0.005)

pool_by_day = {}   # t -> list of (stock, fwd_net, entered)
n_immature = 0; n_held_excl = 0
for t, ii in cand_v.items():
    held = log_by_t.get(t, (0, 0, (), set()))[3]
    lst = []
    for i in ii:
        i = int(i)
        if (t, i) not in pick_set and i in held:
            n_held_excl += 1; continue
        r = fwd_net(t, i)
        if r is None: n_immature += 1; continue
        lst.append((i, r, (t, i) in pick_set))
    if lst: pool_by_day[t] = lst
pool_all = [(t, i, r, en) for t, lst in pool_by_day.items() for (i, r, en) in lst]
sel_n = len(pool_all); sel_sh = sum(1 for _, i, _, _ in pool_all if is_sh[i])
ent_pool = [r for _, _, r, en in pool_all if en]
not_pool = [r for _, _, r, en in pool_all if not en]
print(f"POOL selectable_matured n={sel_n} sh={sel_sh} sh_share={sel_sh/sel_n:.4f} excluded_held={n_held_excl} excluded_immature={n_immature} target_n=3965 target_sh_share=0.4931")
print(f"POOL entered {fmt(grp_stats(ent_pool))} target n=910 mean=+0.0085")
print(f"POOL not_entered {fmt(grp_stats(not_pool))} target n=3055 mean=+0.0158")
assert sel_n == 3965 and abs(sel_sh/sel_n - 0.4931) < 0.00005
assert len(ent_pool) == 910 and abs(np.mean(ent_pool) - 0.0085) < 0.00005
assert len(not_pool) == 3055 and abs(np.mean(not_pool) - 0.0158) < 0.00005

# 3088 Oaxaca 复现 (入场笔等权)
def oaxaca(det_by_g, ref_by_g):
    nd = sum(len(v) for v in det_by_g.values()); nr = sum(len(v) for v in ref_by_g.values())
    mu_d = sum(sum(v) for v in det_by_g.values())/nd
    mu_r = sum(sum(v) for v in ref_by_g.values())/nr
    comp = within = 0.0
    for g in (True, False):
        wd = len(det_by_g[g])/nd; wr = len(ref_by_g[g])/nr
        comp += (wd - wr)*np.mean(ref_by_g[g]); within += wd*(np.mean(det_by_g[g]) - np.mean(ref_by_g[g]))
    return mu_d - mu_r, comp, within
det_by = {g: [x[4] for x in trades if is_sh[x[2]] == g] for g in (True, False)}
rnd_by = {g: [x[4] for x in rnd_trades_all if is_sh[x[2]] == g] for g in (True, False)}
cand_by = {g: [r for _, i, r, _ in pool_all if is_sh[i] == g] for g in (True, False)}
for lab, ref, tgt in [("vs_random30_pooled", rnd_by, (-0.0022, -0.0004, -0.0018)),
                      ("vs_candidate_pool", cand_by, (-0.0056, -0.0007, -0.0049))]:
    diff, comp, within = oaxaca(det_by, ref)
    print(f"REPLICA3088_OAXACA {lab} diff={diff:+.4f} composition={comp:+.4f} within={within:+.4f} target_diff={tgt[0]:+.4f} target_comp={tgt[1]:+.4f} target_within={tgt[2]:+.4f}")
    assert abs(diff - tgt[0]) < 0.00005 and abs(comp - tgt[1]) < 0.00005 and abs(within - tgt[2]) < 0.00005, f"3088 oaxaca replica failed {lab}"
print("REPLICA_OK 3088 selectable pool + oaxaca composition/within")

# 逐笔记录 (已平仓910笔; 实际净收益应与假想前向逐笔相等, 3088已核对均值, 此处逐笔assert)
recs = []
for (ent_t, exit_t, i, r_gross, r_net, cap_ent) in trades:
    lst = pool_by_day[ent_t]
    pool_mean = float(np.mean([r for _, r, _ in lst]))
    same = [r for j, r, _ in lst if is_sh[j] == is_sh[i]]
    same_mean = float(np.mean(same))
    assert abs(fwd_net(ent_t, i) - r_net) < 1e-12
    ncl, nfree, picks, held = log_by_t[ent_t]
    assert nfree > 0
    ratio = ncl / nfree
    recs.append(dict(t=ent_t, i=i, sh=bool(is_sh[i]), r=r_net, pool=pool_mean, same=same_mean,
                     pool_n=len(lst), same_n=len(same), ncl=ncl, nfree=nfree, ratio=ratio,
                     lag_total=r_net - pool_mean, lag_within=r_net - same_mean,
                     lag_comp=same_mean - pool_mean))
assert len(recs) == 910
assert max(abs(x['lag_total'] - x['lag_within'] - x['lag_comp']) for x in recs) < 1e-12
for k in ('r', 'pool', 'same', 'lag_total', 'lag_within', 'lag_comp'):
    print(f"OVERALL {k} {fmt(grp_stats([x[k] for x in recs]))}")
tot_within = sum(x['lag_within'] for x in recs)
tot_total = sum(x['lag_total'] for x in recs)
print(f"OVERALL lag_within_share_of_lag_total_sum={tot_within/tot_total:.4f} entries_sh_share_closed={np.mean([x['sh'] for x in recs]):.4f}")
for lab, flag in [('sh', True), ('sz', False)]:
    sub = [x for x in recs if x['sh'] == flag]
    for k in ('lag_total', 'lag_within', 'lag_comp'):
        print(f"OVERALL_EXCH {lab} {k} {fmt(grp_stats([x[k] for x in sub]))}")

def share(part, total): return part/total if total != 0 else float('nan')

# ---------- 分解1: 入场年 ----------
print("== BY_YEAR (share = 该年lag sum / 全期lag sum) ==")
for y in range(2021, 2027):
    sub = [x for x in recs if yr(x['t']) == y]
    print(f"YEAR {y} n={len(sub)} sh_share={np.mean([x['sh'] for x in sub]):.4f} "
          f"r_mean={np.mean([x['r'] for x in sub]):+.4f} pool_mean={np.mean([x['pool'] for x in sub]):+.4f} same_mean={np.mean([x['same'] for x in sub]):+.4f} "
          f"lag_total_mean={np.mean([x['lag_total'] for x in sub]):+.4f} lag_total_sum={sum(x['lag_total'] for x in sub):+.4f} lag_total_share={share(sum(x['lag_total'] for x in sub), tot_total):.4f} "
          f"lag_within_mean={np.mean([x['lag_within'] for x in sub]):+.4f} lag_within_med={np.median([x['lag_within'] for x in sub]):+.4f} lag_within_sum={sum(x['lag_within'] for x in sub):+.4f} lag_within_share={share(sum(x['lag_within'] for x in sub), tot_within):.4f} "
          f"lag_comp_mean={np.mean([x['lag_comp'] for x in sub]):+.4f}")

# ---------- 分解1b: 入场年月 (全部月份全报) ----------
print("== BY_MONTH (全部有入场月份) ==")
months = sorted(set(ym(x['t']) for x in recs))
month_rows = []
for m in months:
    sub = [x for x in recs if ym(x['t']) == m]
    row = (m, len(sub), float(np.mean([x['lag_total'] for x in sub])), float(sum(x['lag_total'] for x in sub)),
           float(np.mean([x['lag_within'] for x in sub])), float(sum(x['lag_within'] for x in sub)),
           float(np.mean([x['lag_comp'] for x in sub])))
    month_rows.append(row)
    print(f"MONTH {m} n={row[1]} lag_total_mean={row[2]:+.4f} lag_total_sum={row[3]:+.4f} "
          f"lag_within_mean={row[4]:+.4f} lag_within_sum={row[5]:+.4f} lag_within_share={share(row[5], tot_within):.4f} lag_comp_mean={row[6]:+.4f}")
neg_months = [r for r in month_rows if r[5] < 0]; pos_months = [r for r in month_rows if r[5] > 0]
print(f"MONTH_SUMMARY months={len(month_rows)} lag_within_sum_negative_months={len(neg_months)} positive_months={len(pos_months)}")
worst = sorted(month_rows, key=lambda r: r[5])
best = sorted(month_rows, key=lambda r: -r[5])
for k in (3, 5, 10):
    print(f"MONTH_CONCENTRATION worst{k}_lag_within_sum={sum(r[5] for r in worst[:k]):+.4f} share_of_total_lag_within_sum={share(sum(r[5] for r in worst[:k]), tot_within):.4f} months={','.join(r[0] for r in worst[:k])}")
print("MONTH_WORST10 " + " ".join(f"{r[0]}:n={r[1]},within_sum={r[5]:+.4f},within_mean={r[4]:+.4f}" for r in worst[:10]))
print("MONTH_BEST5 " + " ".join(f"{r[0]}:n={r[1]},within_sum={r[5]:+.4f},within_mean={r[4]:+.4f}" for r in best[:5]))

# ---------- 分解2: 竞争日强度 (预先写死分档) ----------
print("== BY_COMPETITION ratio=可选候选数/空槽数 分档 <=1,(1,2],(2,4],>4 ==")
def bin_of(ratio):
    if ratio <= 1: return "<=1"
    if ratio <= 2: return "(1,2]"
    if ratio <= 4: return "(2,4]"
    return ">4"
BINS = ["<=1", "(1,2]", "(2,4]", ">4"]
for b in BINS:
    sub = [x for x in recs if bin_of(x['ratio']) == b]
    days_b = len(set(x['t'] for x in sub))
    if not sub:
        print(f"COMP_BIN {b} n=0"); continue
    print(f"COMP_BIN {b} n={len(sub)} entry_days={days_b} ratio_mean={np.mean([x['ratio'] for x in sub]):.4f} "
          f"ncl_mean={np.mean([x['ncl'] for x in sub]):.4f} nfree_mean={np.mean([x['nfree'] for x in sub]):.4f} pool_n_mean={np.mean([x['pool_n'] for x in sub]):.4f} "
          f"sh_share={np.mean([x['sh'] for x in sub]):.4f} r_mean={np.mean([x['r'] for x in sub]):+.4f} pool_mean={np.mean([x['pool'] for x in sub]):+.4f} "
          f"lag_total_mean={np.mean([x['lag_total'] for x in sub]):+.4f} lag_total_sum={sum(x['lag_total'] for x in sub):+.4f} lag_total_share={share(sum(x['lag_total'] for x in sub), tot_total):.4f} "
          f"lag_within_mean={np.mean([x['lag_within'] for x in sub]):+.4f} lag_within_med={np.median([x['lag_within'] for x in sub]):+.4f} lag_within_sum={sum(x['lag_within'] for x in sub):+.4f} lag_within_share={share(sum(x['lag_within'] for x in sub), tot_within):.4f} "
          f"lag_comp_mean={np.mean([x['lag_comp'] for x in sub]):+.4f} lag_within_win={np.mean([x['lag_within'] > 0 for x in sub]):.4f}")
# 无竞争档恒等式校验: 可选<=空槽时全部可选被选入, lag逐日求和应为0
nc = [x for x in recs if x['ratio'] <= 1]
print(f"COMP_BIN_CHECK ratio<=1 lag_total_sum={sum(x['lag_total'] for x in nc):+.6f} lag_within_sum={sum(x['lag_within'] for x in nc):+.6f} (应≈0: 全部可选被选入)")
assert abs(sum(x['lag_total'] for x in nc)) < 1e-9 and abs(sum(x['lag_within'] for x in nc)) < 1e-9

# ---------- 分解3: 年 x 竞争档 (lag_within) ----------
print("== YEAR_X_COMP lag_within n/mean/sum ==")
for y in range(2021, 2027):
    parts = []
    for b in BINS:
        sub = [x for x in recs if yr(x['t']) == y and bin_of(x['ratio']) == b]
        if sub:
            parts.append(f"{b}:n={len(sub)},mean={np.mean([x['lag_within'] for x in sub]):+.4f},sum={sum(x['lag_within'] for x in sub):+.4f}")
        else:
            parts.append(f"{b}:n=0")
    print(f"YEAR_X_COMP {y} " + " ".join(parts))

# 零落后诊断: 同日同所可选池只有被选入者本身/同所可选全被选入时组内落后逐日求和为0
z_within = sum(1 for x in recs if abs(x['lag_within']) < 1e-12)
z_total = sum(1 for x in recs if abs(x['lag_total']) < 1e-12)
sole_same = sum(1 for x in recs if x['same_n'] == 1)
sole_pool = sum(1 for x in recs if x['pool_n'] == 1)
print(f"ZERO_LAG lag_within_zero_n={z_within}/{len(recs)} lag_total_zero_n={z_total}/{len(recs)} sole_same_exchange_pool_n={sole_same} sole_pool_n={sole_pool}")
exp_months = [f"{y}-{m:02d}" for y in range(2021, 2027) for m in range(1, 13) if (y, m) <= (2026, 11)]
print(f"MONTH_COVERAGE expected_months={len(exp_months)} with_entries={len(months)} missing={','.join(m for m in exp_months if m not in months)}")
print("TRIALS count=1 (本时点/竞争强度归因分解一项; 不改选股/不调参/不试新排序)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
