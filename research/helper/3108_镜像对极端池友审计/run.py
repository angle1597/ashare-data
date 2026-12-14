#!/usr/bin/env python3
"""3108 2026落后镜像对与极端池友审计 (只归因不改选股): paper only.
引擎/同日同交易所可选池/lag_within定义逐字复用3103 (粗复权, 候选三因子门,
 爆发日=信号日候选>20不进槽, 字典序, 8槽持10日成本0.5%,
 lag_within=r-同日同交易所可选池假想净收益均值, 池含当日实际选入者).
复现assert先行: 终值2.3442; 2026入场127组内sum=-1.3375; 落后44 sum=-2.4865;
 领先32 sum=+1.1490; =0组51; 最落后2026-09-08 sh605399 lag=-0.4348 same_n=2.
分析(写死全报): 全期入场笔same_n分布; same_n=2且两只都入场(已平仓笔口径)
 镜像对频次/逐年/lag两笔和算术验证/|lag|分布/Top对; same_n=2仅1只入场对照;
 极端池友=同所池假想收益max-min>=0.30 (另报>=0.20/>=0.50)频次与对落后sum贡献
 (2026与全期分开); 2026镜像对占2026组内sum净贡献. 镜像相抵是定义算术, 不改选股.
试验计数=1, formal_pass=0.
"""
import sys, os, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
is_sh = np.array([s.startswith('sh') for s in syms])

# ---------- 冷门引擎信号层 (3093 verbatim, pct矩阵改存) ----------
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
pr20 = pct(r20); pamt20 = pct(amt20); poff60 = pct(off60)   # 改存, 口径不变
mask = elig & (pr20 > 0.6) & (pamt20 <= 0.2) & (poff60 <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} cand_total={int(cn.sum())}")

# ---------- 组合引擎 (3093 verbatim) ----------
def cand_lists(s_, e_, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(cost, s_, e_, cands, Pmat):
    K, Hd = 8, 10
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
                pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick),
                              tuple(int(i) for i in pick), tuple(sorted(int(h) for h in held))))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j])) for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

cand_v = cand_lists(s, e, skip_burst=True)
eq, trades, log, open_pos = run(0.005, s, e, cand_v, P_coarse)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} target_term=2.3442")
assert abs(term - 2.3442) < 0.00005, "3093 replica failed, stop"

# ---------- 同日可选池与逐笔落后 (3093 verbatim) ----------
pick_set = {(t, i) for (t, ncand, ncl, nfree, npick, picks, held) in log for i in picks}
log_by_t = {t: (ncl, nfree, picks, set(held)) for (t, ncand, ncl, nfree, npick, picks, held) in log}
def fwd_net(t, i):
    if t + 10 > e: return None
    x = t + 10
    while x < e and not (traded[x, i] and not dnS[x, i]): x += 1
    return float(P_coarse[x, i]/P_coarse[t, i] - 1 - 0.005)

pool_by_day = {}
for t, ii in cand_v.items():
    held = log_by_t.get(t, (0, 0, (), set()))[3]
    lst = []
    for i in ii:
        i = int(i)
        if (t, i) not in pick_set and i in held: continue
        r = fwd_net(t, i)
        if r is None: continue
        lst.append((i, r, (t, i) in pick_set))
    if lst: pool_by_day[t] = lst

# ---------- 逐笔记录 (3098 recs口径, 只留所需字段) ----------
recs = []
for (ent_t, exit_t, i, r_gross, r_net, cap_ent) in trades:
    lst = pool_by_day[ent_t]
    same = [(j, r) for j, r, _ in lst if is_sh[j] == is_sh[i]]
    assert abs(fwd_net(ent_t, i) - r_net) < 1e-12
    ncl, nfree, picks, held = log_by_t[ent_t]
    recs.append(dict(t=ent_t, i=i, sym=syms[i], date=days[ent_t], month=days[ent_t][:7],
                     yr=int(days[ent_t][:4]), r=r_net,
                     lag=r_net - float(np.mean([r for _, r in same])),
                     pool_n=len(lst), same_n=len(same), ratio=ncl / nfree))
assert len(recs) == 910
r26 = [x for x in recs if x['yr'] == 2026]
neg = sorted([x for x in r26 if x['lag'] < -1e-12], key=lambda x: x['lag'])
zero = [x for x in r26 if abs(x['lag']) <= 1e-12]
pos = sorted([x for x in r26 if x['lag'] > 1e-12], key=lambda x: -x['lag'])
sum26 = sum(x['lag'] for x in r26); sum_neg = sum(x['lag'] for x in neg)
sum_pos = sum(x['lag'] for x in pos); sum_zero = sum(x['lag'] for x in zero)
print(f"REPLICA n2026={len(r26)} sum2026={sum26:+.4f} target=-1.3375 neg_n={len(neg)} sum_neg={sum_neg:+.4f} target=-2.4865 "
      f"pos_n={len(pos)} sum_pos={sum_pos:+.4f} target=+1.1490 zero_n={len(zero)} sum_zero={sum_zero:+.4f} "
      f"check_neg_pos_zero={sum_neg+sum_pos+sum_zero:+.4f}")
assert len(r26) == 127 and abs(sum26 - (-1.3375)) < 0.00005
assert len(neg) == 44 and abs(sum_neg - (-2.4865)) < 0.00005
assert len(pos) == 32 and abs(sum_pos - 1.1490) < 0.00005
assert len(zero) == 51
print("REPLICA_OK 2026 sum / neg44 / pos32 / zero51")

# ---------- 3108 审计 (只归因; recs为已平仓入场笔口径, 同3103) ----------
assert neg[0]['date'] == '2026-09-08' and neg[0]['sym'] == 'sh605399' and neg[0]['same_n'] == 2
assert abs(neg[0]['lag'] - (-0.4348)) < 0.00005 and abs(neg[0]['r'] - (-0.0205)) < 0.00005
print(f"REPLICA_WORST date={neg[0]['date']} sym={neg[0]['sym']} lag={neg[0]['lag']:+.4f} r={neg[0]['r']:+.4f} same_n={neg[0]['same_n']} "
      f"pos1_date={pos[0]['date']} pos1_sym={pos[0]['sym']} pos1_lag={pos[0]['lag']:+.4f} pos1_r={pos[0]['r']:+.4f}")

from collections import Counter, defaultdict
for x in recs:
    lst = pool_by_day[x['t']]
    same = [(j, r, pk) for j, r, pk in lst if is_sh[j] == is_sh[x['i']]]
    assert len(same) == x['same_n']
    rs = [r for _, r, _ in same]
    x['ex'] = 'sh' if is_sh[x['i']] else 'sz'
    x['spread'] = max(rs) - min(rs)          # 同所池假想净收益 max-min
    x['pool_max'] = max(rs); x['pool_min'] = min(rs)
    x['same_picked_n'] = int(sum(1 for _, _, pk in same if pk))
groups = defaultdict(list)
for x in recs: groups[(x['t'], x['ex'])].append(x)
for x in recs: x['entered_same_n'] = len(groups[(x['t'], x['ex'])])
# picked(含期末未平仓)与已平仓入场口径差异核查
disc = [x for x in recs if x['same_n'] == 2 and x['same_picked_n'] != x['entered_same_n']]
print(f"PICKED_CHECK same_n2_recs={sum(1 for x in recs if x['same_n']==2)} picked_vs_closed_entered_discrepancy_n={len(disc)} "
      f"open_at_end={len(open_pos)}")

def qline(vals, label):
    v = np.array(vals, dtype=float)
    if len(v) == 0:
        print(f"QUANT {label} n=0"); return v
    qs = [0, .1, .25, .5, .75, .9, 1.0]; qv = np.quantile(v, qs)
    sd = v.std(ddof=1) if len(v) > 1 else 0.0
    print(f"QUANT {label} n={len(v)} mean={v.mean():+.4f} sd={sd:.4f} sum={v.sum():+.4f} "
          + " ".join(f"p{int(q*100)}={z:+.4f}" for q, z in zip(qs, qv)))
    return v

def sign_split(sub, label):
    n_ = [x for x in sub if x['lag'] < -1e-12]; p_ = [x for x in sub if x['lag'] > 1e-12]
    z_ = [x for x in sub if abs(x['lag']) <= 1e-12]
    print(f"SIGN {label} n={len(sub)} lag_sum={sum(x['lag'] for x in sub):+.4f} "
          f"neg_n={len(n_)} neg_sum={sum(x['lag'] for x in n_):+.4f} pos_n={len(p_)} pos_sum={sum(x['lag'] for x in p_):+.4f} "
          f"zero_n={len(z_)} mean_lag={(sum(x['lag'] for x in sub)/len(sub) if sub else 0):+.4f} "
          f"mean_abs_lag={(sum(abs(x['lag']) for x in sub)/len(sub) if sub else 0):.4f}")
    return n_, p_, z_

print("== 全期入场笔 same_n(同日同交易所可选池规模)分布 ==")
print(f"FULLREC n={len(recs)} lag_sum={sum(x['lag'] for x in recs):+.4f}")
sign_split(recs, "FULL_ALL")
for sn in sorted(set(x['same_n'] for x in recs)):
    sub = [x for x in recs if x['same_n'] == sn]
    print(f"SAME_N same_n={sn} n={len(sub)} share={len(sub)/len(recs):.4f} entered_same_n_dist={dict(sorted(Counter(x['entered_same_n'] for x in sub).items()))}")
    sign_split(sub, f"SAME_N_{sn}")
for yr in sorted(set(x['yr'] for x in recs)):
    sub = [x for x in recs if x['yr'] == yr]
    print(f"YEAR_ENTRY yr={yr} n={len(sub)} same_n_dist={dict(sorted(Counter(x['same_n'] for x in sub).items()))} "
          f"same2_n={sum(1 for x in sub if x['same_n']==2)} same2_share={sum(1 for x in sub if x['same_n']==2)/len(sub):.4f}")

# ---------- 镜像对: same_n=2 且两只都入场(已平仓笔) ----------
pairs = []
for (t, ex), g in sorted(groups.items()):
    if g[0]['same_n'] == 2 and len(g) == 2:
        g = sorted(g, key=lambda x: x['lag'])   # 落后者在前
        pairs.append(dict(t=t, ex=ex, date=g[0]['date'], yr=g[0]['yr'], a=g[0], b=g[1],
                          lag_sum=g[0]['lag'] + g[1]['lag'], abs_lag=abs(g[0]['lag'])))
pair_trades = [x for p in pairs for x in (p['a'], p['b'])]
single2 = [x for x in recs if x['same_n'] == 2 and x['entered_same_n'] == 1]
same2_all = [x for x in recs if x['same_n'] == 2]
print("== 镜像对 same_n=2 两只都入场 ==")
print(f"MIRROR pairs={len(pairs)} trades={len(pair_trades)} share_of_full_trades={len(pair_trades)/len(recs):.4f} "
      f"same2_trades={len(same2_all)} pair_trades_share_of_same2={len(pair_trades)/len(same2_all):.4f} single2_trades={len(single2)}")
sign_split(pair_trades, "MIRROR_TRADES_FULL")
maxabs = max((abs(p['lag_sum']) for p in pairs), default=0.0)
print(f"MIRROR_ARITH max_abs_pair_lag_sum={maxabs:.4e} mean_pair_lag_sum={np.mean([p['lag_sum'] for p in pairs]):+.4e} "
      f"pairs_abs_sum_gt_1e-12={sum(1 for p in pairs if abs(p['lag_sum'])>1e-12)} net_sum={sum(p['lag_sum'] for p in pairs):+.4f} "
      f"pair_abs_lag_sum={sum(p['abs_lag'] for p in pairs):.4f} gross_abs_trade_lag_sum={sum(abs(x['lag']) for x in pair_trades):.4f}")
assert maxabs < 1e-12, "mirror lag sum not zero"
for yr in sorted(set(x['yr'] for x in recs)):
    yp = [p for p in pairs if p['yr'] == yr]; ysub = [x for x in recs if x['yr'] == yr]
    yneg = sum(x['lag'] for x in pair_trades if x['yr'] == yr and x['lag'] < -1e-12)
    ypos = sum(x['lag'] for x in pair_trades if x['yr'] == yr and x['lag'] > 1e-12)
    print(f"MIRROR_YEAR yr={yr} pairs={len(yp)} trades={2*len(yp)} entry_n={len(ysub)} trade_share={2*len(yp)/len(ysub):.4f} "
          f"net_sum={sum(p['lag_sum'] for p in yp):+.4f} neg_sum={yneg:+.4f} pos_sum={ypos:+.4f} "
          f"pair_abs_lag_sum={sum(p['abs_lag'] for p in yp):.4f} max_abs_lag={(max((p['abs_lag'] for p in yp), default=0)):.4f}")
qline([p['abs_lag'] for p in pairs], "MIRROR_PAIR_ABS_LAG")
qline([x['lag'] for x in pair_trades], "MIRROR_TRADE_LAG_SIGNED")
tot_abs = sum(p['abs_lag'] for p in pairs)
for th in (0.02, 0.05, 0.10, 0.15, 0.20):
    sub = [p for p in pairs if p['abs_lag'] >= th]
    print(f"MIRROR_THRESH |lag|>={th:.2f} pairs={len(sub)} pair_share={len(sub)/len(pairs):.4f} "
          f"abs_lag_sum={sum(p['abs_lag'] for p in sub):.4f} abs_share={sum(p['abs_lag'] for p in sub)/tot_abs:.4f}")
for rank, p in enumerate(sorted(pairs, key=lambda z: -z['abs_lag'])[:10], 1):
    a, b = p['a'], p['b']
    print(f"MIRROR_TOP rank={rank} date={p['date']} ex={p['ex']} abs_lag={p['abs_lag']:.4f} spread={a['spread']:.4f} "
          f"neg_sym={a['sym']} neg_r={a['r']:+.4f} neg_lag={a['lag']:+.4f} pos_sym={b['sym']} pos_r={b['r']:+.4f} pos_lag={b['lag']:+.4f} lag_sum={p['lag_sum']:+.4f}")
pairs26 = [p for p in pairs if p['yr'] == 2026]
print(f"MIRROR_2026 pairs={len(pairs26)} trades={2*len(pairs26)} share_of_2026_trades={2*len(pairs26)/len(r26):.4f}")
for p in sorted(pairs26, key=lambda z: -z['abs_lag']):
    a, b = p['a'], p['b']
    print(f"MIRROR_2026_PAIR date={p['date']} ex={p['ex']} abs_lag={p['abs_lag']:.4f} neg_sym={a['sym']} neg_r={a['r']:+.4f} neg_lag={a['lag']:+.4f} "
          f"pos_sym={b['sym']} pos_r={b['r']:+.4f} pos_lag={b['lag']:+.4f} lag_sum={p['lag_sum']:+.4f}")
pt26 = [x for x in pair_trades if x['yr'] == 2026]
neg26_pt = sum(x['lag'] for x in pt26 if x['lag'] < -1e-12); pos26_pt = sum(x['lag'] for x in pt26 if x['lag'] > 1e-12)
net26_pt = sum(x['lag'] for x in pt26)
print(f"MIRROR_2026_CONTRIB net_sum={net26_pt:+.4f} share_of_2026_sum={net26_pt/sum26:.4f} neg_sum={neg26_pt:+.4f} "
      f"share_of_neg44_sum={neg26_pt/sum_neg:.4f} pos_sum={pos26_pt:+.4f} share_of_pos32_sum={pos26_pt/sum_pos:.4f} "
      f"gross_abs={sum(abs(x['lag']) for x in pt26):.4f} net2026_ex_mirror={sum26-net26_pt:+.4f} "
      f"neg44_ex_mirror={sum_neg-neg26_pt:+.4f} pos32_ex_mirror={sum_pos-pos26_pt:+.4f}")

# ---------- same_n=2 仅1只入场对照 ----------
print("== same_n=2 仅1只入场 ==")
sign_split(single2, "SINGLE2_FULL")
qline([x['lag'] for x in single2], "SINGLE2_LAG_SIGNED")
qline([abs(x['lag']) for x in single2], "SINGLE2_ABS_LAG")
for th in (0.02, 0.05, 0.10, 0.15, 0.20):
    sub = [x for x in single2 if abs(x['lag']) >= th]
    print(f"SINGLE2_THRESH |lag|>={th:.2f} n={len(sub)} share={len(sub)/len(single2):.4f} lag_sum={sum(x['lag'] for x in sub):+.4f}")
for yr in sorted(set(x['yr'] for x in recs)):
    sub = [x for x in single2 if x['yr'] == yr]
    print(f"SINGLE2_YEAR yr={yr} n={len(sub)} lag_sum={sum(x['lag'] for x in sub):+.4f} "
          f"neg_n={sum(1 for x in sub if x['lag']<-1e-12)} pos_n={sum(1 for x in sub if x['lag']>1e-12)}")
s26 = [x for x in single2 if x['yr'] == 2026]
sign_split(s26, "SINGLE2_2026")
qline([x['lag'] for x in s26], "SINGLE2_2026_LAG")
print(f"SAME2_2026 trades={sum(1 for x in r26 if x['same_n']==2)} mirror_trades={len(pt26)} single_trades={len(s26)} "
      f"same2_lag_sum={sum(x['lag'] for x in r26 if x['same_n']==2):+.4f} single_lag_sum={sum(x['lag'] for x in s26):+.4f}")

# ---------- 极端池友: 同所池假想收益 spread=max-min ----------
print("== 极端池友 spread=max-min(同所池假想净收益) ==")
qline([x['spread'] for x in recs], "SPREAD_FULL")
qline([x['spread'] for x in r26], "SPREAD_2026")
for scope, sub_all in (("FULL", recs), ("2026", r26)):
    neg_all = sum(x['lag'] for x in sub_all if x['lag'] < -1e-12)
    pos_all = sum(x['lag'] for x in sub_all if x['lag'] > 1e-12)
    print(f"EXTREME_BASE scope={scope} n={len(sub_all)} lag_sum={sum(x['lag'] for x in sub_all):+.4f} "
          f"neg_n={sum(1 for x in sub_all if x['lag']<-1e-12)} neg_sum={neg_all:+.4f} "
          f"pos_n={sum(1 for x in sub_all if x['lag']>1e-12)} pos_sum={pos_all:+.4f}")
    for th in (0.20, 0.30, 0.50):
        sub = [x for x in sub_all if x['spread'] >= th]
        sn = [x for x in sub if x['lag'] < -1e-12]; sp = [x for x in sub if x['lag'] > 1e-12]
        pools = len(set((x['t'], x['ex']) for x in sub))
        print(f"EXTREME scope={scope} th={th:.2f} n={len(sub)} share={len(sub)/len(sub_all):.4f} distinct_pools={pools} "
              f"lag_sum={sum(x['lag'] for x in sub):+.4f} mean_lag={(sum(x['lag'] for x in sub)/len(sub) if sub else 0):+.4f} "
              f"neg_n={len(sn)} neg_sum={sum(x['lag'] for x in sn):+.4f} share_of_scope_neg_sum={(sum(x['lag'] for x in sn)/neg_all if neg_all else 0):.4f} "
              f"pos_n={len(sp)} pos_sum={sum(x['lag'] for x in sp):+.4f} share_of_scope_pos_sum={(sum(x['lag'] for x in sp)/pos_all if pos_all else 0):.4f} "
              f"zero_n={len(sub)-len(sn)-len(sp)} same_n_dist={dict(sorted(Counter(x['same_n'] for x in sub).items()))}")
    # 主定义0.30: same_n=2 vs >2 拆分 + 非极端补集核对
    for lab, sub in (("EXT30_SAME2", [x for x in sub_all if x['spread'] >= 0.30 and x['same_n'] == 2]),
                     ("EXT30_SAME_GT2", [x for x in sub_all if x['spread'] >= 0.30 and x['same_n'] > 2]),
                     ("NONEXT30", [x for x in sub_all if x['spread'] < 0.30])):
        sn = [x for x in sub if x['lag'] < -1e-12]; sp = [x for x in sub if x['lag'] > 1e-12]
        print(f"EXTREME_SPLIT scope={scope} {lab} n={len(sub)} lag_sum={sum(x['lag'] for x in sub):+.4f} "
              f"neg_n={len(sn)} neg_sum={sum(x['lag'] for x in sn):+.4f} share_of_scope_neg_sum={(sum(x['lag'] for x in sn)/neg_all if neg_all else 0):.4f} "
              f"pos_n={len(sp)} pos_sum={sum(x['lag'] for x in sp):+.4f}")
print("TRIALS count=1 (本镜像对/极端池友审计一项; 不改选股/不调参/阈值三档写死全报)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
