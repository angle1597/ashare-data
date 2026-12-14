#!/usr/bin/env python3
"""3113 极端池友事前特征审计 (只归因不改选股): paper only.
引擎/口径逐字复用3108 (粗复权, 候选三因子门, 爆发日>20不进槽, 字典序,
 8槽持10日成本0.5%, lag_within=r-同日同交易所可选池假想净收益均值).
先复现3108关键数assert (终值2.3442; 镜像对82对净0; 2026极端落后占0.5123;
 spread>=0.3000全期23笔/2026年7笔), 不过即停.
分析写死全报: 极端笔(spread>=0.3000, 事后定义) vs 非极端笔, 入场前可知特征
 信号日候选数/pool_n/same_n/三因子原始分位(pr20/pamt20/poff60, 信号日)+原始值/价格;
 pooled+逐年 n/均值/中位/差, pooled与2026另报AUC(描述性, 不作显著性).
 另报非极端且same_n>=2对照(剔除same_n=1时spread恒0的结构性混杂).
只归因, 不改选股不新增过滤. 试验计数=1, formal_pass=0.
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

# ---------- 3113 审计: 先复现3108关键数 (assert不过即停) ----------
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
    x['spread'] = max(rs) - min(rs)          # 同所池假想净收益 max-min (事后)
    x['same_picked_n'] = int(sum(1 for _, _, pk in same if pk))
groups = defaultdict(list)
for x in recs: groups[(x['t'], x['ex'])].append(x)
for x in recs: x['entered_same_n'] = len(groups[(x['t'], x['ex'])])

# 镜像对82对净0 复现
pairs = []
for (t, ex), g in sorted(groups.items()):
    if g[0]['same_n'] == 2 and len(g) == 2:
        pairs.append(g)
mirror_net = sum(x['lag'] for g in pairs for x in g)
max_pair = max(abs(sum(x['lag'] for x in g)) for g in pairs)
print(f"REPLICA3108 mirror_pairs={len(pairs)} mirror_trades={2*len(pairs)} mirror_net={mirror_net:+.4f} max_abs_pair_lag_sum={max_pair:.4e}")
assert len(pairs) == 82 and abs(mirror_net) < 0.00005 and max_pair < 1e-12

# 极端定义与2026落后占0.5123 复现
ext_all = [x for x in recs if x['spread'] >= 0.30]
ext26 = [x for x in r26 if x['spread'] >= 0.30]
ext26_neg = [x for x in ext26 if x['lag'] < -1e-12]
share26 = sum(x['lag'] for x in ext26_neg) / sum_neg
print(f"REPLICA3108 extreme30_full_n={len(ext_all)} extreme30_2026_n={len(ext26)} extreme30_2026_neg_n={len(ext26_neg)} "
      f"extreme30_2026_neg_sum={sum(x['lag'] for x in ext26_neg):+.4f} share_of_2026_neg={share26:.4f} target=0.5123 "
      f"extreme30_full_neg_n={sum(1 for x in ext_all if x['lag']<-1e-12)} extreme30_full_neg_sum={sum(x['lag'] for x in ext_all if x['lag']<-1e-12):+.4f}")
assert len(ext_all) == 23 and len(ext26) == 7 and len(ext26_neg) == 6
assert abs(share26 - 0.5123) < 0.00005
assert abs(sum(x['lag'] for x in ext26_neg) - (-1.2739)) < 0.00005
print("REPLICA3108_OK mirror82_net0 / extreme30_23_7 / share2026_0.5123")

# ---------- 入场前可知特征 (信号日 t-1; same_n/pool_n 入场日可选池, 入场前可知) ----------
for x in recs:
    st, i = x['t'] - 1, x['i']
    x['sig_date'] = days[st]
    x['cand_sig'] = int(mask[st].sum())            # 信号日全市场候选数 (爆发日门同口径)
    x['pr20'] = float(pr20[st, i]); x['pamt20'] = float(pamt20[st, i]); x['poff60'] = float(poff60[st, i])
    x['r20_raw'] = float(r20[st, i]); x['amt20_log10'] = float(np.log10(amt20[st, i])); x['off60_raw'] = float(off60[st, i])
    x['price_sig'] = float(Cf[st, i]); x['price_ent'] = float(Cf[x['t'], i])
    assert np.isfinite([x['pr20'], x['pamt20'], x['poff60'], x['r20_raw'], x['off60_raw'], x['price_sig']]).all()
    # 候选门自检: 入场笔信号日必过三因子门
    assert x['pr20'] > 0.6 and x['pamt20'] <= 0.2 + 1e-12 and x['poff60'] <= 0.2 + 1e-12

FEATS = ['cand_sig', 'pool_n', 'same_n', 'pr20', 'pamt20', 'poff60',
         'r20_raw', 'amt20_log10', 'off60_raw', 'price_sig', 'price_ent']
print("FEAT_DEF cand_sig=信号日mask候选总数 pool_n=入场日可选池规模 same_n=同日同交易所池规模 "
      "pr20/pamt20/poff60=信号日三因子原始分位(门:pr20>0.6,pamt20<=0.2,poff60<=0.2; 强度=pr20/1-pamt20/1-poff60) "
      "r20_raw/amt20_log10/off60_raw=信号日原始值(amt取log10) price_sig=信号日收盘 price_ent=入场日收盘")

def auc(a, b):
    # P(ext > non) + 0.5*P(=), 描述性可分度; 0.5=不可分
    if not a or not b: return float('nan')
    s = 0.0
    for v in a:
        s += sum(1.0 if v > w else 0.5 if v == w else 0.0 for w in b)
    return s / (len(a) * len(b))

def compare(scope, sub_all, non_filter=None, with_auc=False):
    ext = [x for x in sub_all if x['spread'] >= 0.30]
    non = [x for x in sub_all if x['spread'] < 0.30]
    if non_filter is not None:
        non = [x for x in non if non_filter(x)]
    print(f"== COMPARE scope={scope} ext_n={len(ext)} non_n={len(non)} ext_share={(len(ext)/len(sub_all) if sub_all else 0):.4f} "
          f"ext_pools={len(set((x['t'],x['ex']) for x in ext))} ext_lag_sum={sum(x['lag'] for x in ext):+.4f} non_lag_sum={sum(x['lag'] for x in non):+.4f} ==")
    for f in FEATS:
        a = [x[f] for x in ext]; b = [x[f] for x in non]
        if not a or not b:
            print(f"FEAT scope={scope} feat={f} ext_n={len(a)} non_n={len(b)} NA"); continue
        ma, mb = float(np.mean(a)), float(np.mean(b))
        da, db = float(np.median(a)), float(np.median(b))
        line = (f"FEAT scope={scope} feat={f} ext_n={len(a)} ext_mean={ma:+.4f} ext_med={da:+.4f} "
                f"non_n={len(b)} non_mean={mb:+.4f} non_med={db:+.4f} diff_mean={ma-mb:+.4f} diff_med={da-db:+.4f}")
        if with_auc:
            # 标准化均值差 (pooled sd) 与 AUC, 仅描述
            va = np.var(a, ddof=1) if len(a) > 1 else 0.0; vb = np.var(b, ddof=1) if len(b) > 1 else 0.0
            psd = np.sqrt(((len(a)-1)*va + (len(b)-1)*vb) / max(len(a)+len(b)-2, 1))
            line += f" std_diff={((ma-mb)/psd if psd>0 else 0):+.4f} auc_ext_gt_non={auc(a,b):.4f}"
        print(line)
    return ext, non

compare("FULL", recs, with_auc=True)
compare("FULL_NON_SAMEGE2", recs, non_filter=lambda x: x['same_n'] >= 2, with_auc=True)
for yr in sorted(set(x['yr'] for x in recs)):
    compare(str(yr), [x for x in recs if x['yr'] == yr], with_auc=(yr == 2026))
compare("2026_NON_SAMEGE2", r26, non_filter=lambda x: x['same_n'] >= 2, with_auc=True)

# 极端笔逐笔清单 (事前特征, 按入场日)
print("== EXTREME30_TRADES ==")
for x in sorted(ext_all, key=lambda z: (z['date'], z['sym'])):
    print(f"EXT date={x['date']} sig={x['sig_date']} sym={x['sym']} spread={x['spread']:.4f} lag={x['lag']:+.4f} r={x['r']:+.4f} "
          f"cand_sig={x['cand_sig']} pool_n={x['pool_n']} same_n={x['same_n']} entered_same_n={x['entered_same_n']} "
          f"pr20={x['pr20']:.4f} pamt20={x['pamt20']:.4f} poff60={x['poff60']:.4f} r20_raw={x['r20_raw']:+.4f} "
          f"amt20_log10={x['amt20_log10']:.4f} off60_raw={x['off60_raw']:+.4f} price_sig={x['price_sig']:.4f} price_ent={x['price_ent']:.4f}")

# 结构核查: same_n=1 必非极端; 极端率随 same_n
print("== EXTREME_RATE_BY_SAME_N ==")
for sn in sorted(set(x['same_n'] for x in recs)):
    sub = [x for x in recs if x['same_n'] == sn]; ex = [x for x in sub if x['spread'] >= 0.30]
    print(f"RATE same_n={sn} n={len(sub)} ext_n={len(ex)} ext_rate={len(ex)/len(sub):.4f}")
for lo, hi, lab in ((0, 5, 'cand_sig<=5'), (6, 10, 'cand_sig_6_10'), (11, 20, 'cand_sig_11_20')):
    sub = [x for x in recs if lo <= x['cand_sig'] <= hi]; ex = [x for x in sub if x['spread'] >= 0.30]
    if sub: print(f"RATE {lab} n={len(sub)} ext_n={len(ex)} ext_rate={len(ex)/len(sub):.4f}")
print("TRIALS count=1 (本事前特征归因审计一项; 不改选股/不新增过滤/特征与分组写死全报)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
