#!/usr/bin/env python3
"""3103 2026组内落后个股集中度 (只归因不改选股): paper only.
引擎与同日可选池口径逐字复用3098/3093 (粗复权, 候选三因子门, 爆发日=信号日候选>20不进槽,
字典序, 8槽持10日成本0.5%, lag_within=r-同日同交易所可选池假想净收益均值).
复现assert: 终值2.3442; 2026组内sum=-1.3375 (n=127); 落后44笔sum=-2.4865;
 领先32笔sum=+1.1490; =0组51笔.
分析 (写死全报): 落后44笔lag_within排序分位数; Top1/3/5/10/20 sum及占2026组内sum
 与落后sum份额; 按入场月集中 (对照3093最差月2026-04/09/01); 领先32笔同口径对照.
 分位数=np.quantile线性插值. 份额=sum_top/分母 (分母为负时份额>1表示超过净额).
 只归因, 不改选股. 试验计数=1, formal_pass=0.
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

def quantiles(sub, label):
    v = np.array([x['lag'] for x in sub])
    qs = [0, .1, .25, .5, .75, .9, 1.0]
    qv = np.quantile(v, qs)
    print(f"QUANT {label} n={len(v)} mean={v.mean():+.4f} sd={v.std(ddof=1):.4f} sum={v.sum():+.4f} "
          + " ".join(f"p{int(q*100)}={x:+.4f}" for q, x in zip(qs, qv)))
    return v

def topk(sub_sorted, label, denom_group):
    for k in (1, 3, 5, 10, 20):
        kk = min(k, len(sub_sorted))
        s_top = sum(x['lag'] for x in sub_sorted[:kk])
        print(f"TOPK {label} k={k} sum={s_top:+.4f} mean={s_top/kk:+.4f} "
              f"share_of_group_sum={s_top/denom_group:.4f} share_of_2026_sum={s_top/sum26:.4f} "
              f"rest_sum={denom_group-s_top:+.4f} rest_n={len(sub_sorted)-kk}")
    # 阈值计数: 单笔lag绝对值分档
    v = np.array([abs(x['lag']) for x in sub_sorted])
    for th in (0.02, 0.05, 0.10, 0.15):
        print(f"THRESH {label} |lag|>={th:.2f} n={int((v>=th).sum())} sum_abs_share={v[v>=th].sum()/v.sum():.4f}")

print("== 落后44笔 (lag_within<0, 升序=最落后在前) ==")
quantiles(neg, "NEG44")
topk(neg, "NEG44", sum_neg)
print(f"CONC NEG44 top5_n_share={5/44:.4f} top10_n_share={10/44:.4f} top20_n_share={20/44:.4f} "
      f"neg_share_of_2026n={44/127:.4f} pos_offset_ratio={sum_pos/abs(sum_neg):.4f} "
      f"gross_abs_sum={abs(sum_neg)+sum_pos:.4f} net_over_gross={abs(sum26)/(abs(sum_neg)+sum_pos):.4f}")
for rank, x in enumerate(neg[:20], 1):
    cum = sum(y['lag'] for y in neg[:rank])
    print(f"NEGTOP rank={rank} date={x['date']} sym={x['sym']} lag={x['lag']:+.4f} r={x['r']:+.4f} "
          f"same_n={x['same_n']} pool_n={x['pool_n']} ratio={x['ratio']:.4f} cum_sum={cum:+.4f} cum_share_neg={cum/sum_neg:.4f}")
print(f"NEGTOP20 unique_syms={len(set(x['sym'] for x in neg[:20]))} unique_dates={len(set(x['date'] for x in neg[:20]))} "
      f"months={sorted(set(x['month'] for x in neg[:20]))}")
print(f"NEGTOP10 unique_syms={len(set(x['sym'] for x in neg[:10]))} unique_dates={len(set(x['date'] for x in neg[:10]))} "
      f"months={sorted(set(x['month'] for x in neg[:10]))}")
print(f"NEG44 unique_syms={len(set(x['sym'] for x in neg))} unique_dates={len(set(x['date'] for x in neg))}")

print("== 领先32笔同口径对照 (lag_within>0, 降序) ==")
quantiles(pos, "POS32")
topk(pos, "POS32", sum_pos)
for rank, x in enumerate(pos[:10], 1):
    cum = sum(y['lag'] for y in pos[:rank])
    print(f"POSTOP rank={rank} date={x['date']} sym={x['sym']} lag={x['lag']:+.4f} r={x['r']:+.4f} "
          f"same_n={x['same_n']} pool_n={x['pool_n']} ratio={x['ratio']:.4f} cum_sum={cum:+.4f} cum_share_pos={cum/sum_pos:.4f}")
print(f"POSTOP10 unique_syms={len(set(x['sym'] for x in pos[:10]))} unique_dates={len(set(x['date'] for x in pos[:10]))} "
      f"months={sorted(set(x['month'] for x in pos[:10]))}")

print("== 2026按入场月 (全月全报) ==")
months = sorted(set(x['month'] for x in r26))
mrows = []
for m in months:
    sub = [x for x in r26 if x['month'] == m]
    mn = [x for x in sub if x['lag'] < -1e-12]; mp = [x for x in sub if x['lag'] > 1e-12]
    mz = [x for x in sub if abs(x['lag']) <= 1e-12]
    s_net = sum(x['lag'] for x in sub); s_neg = sum(x['lag'] for x in mn); s_pos = sum(x['lag'] for x in mp)
    worst = min(sub, key=lambda x: x['lag'])
    mrows.append((m, len(sub), len(mn), len(mp), len(mz), s_neg, s_pos, s_net))
    print(f"MONTH {m} n={len(sub)} neg_n={len(mn)} pos_n={len(mp)} zero_n={len(mz)} "
          f"neg_sum={s_neg:+.4f} neg_share_of_neg44={s_neg/sum_neg:.4f} pos_sum={s_pos:+.4f} "
          f"net_sum={s_net:+.4f} net_share_of_2026={s_net/sum26:.4f} worst_lag={worst['lag']:+.4f} worst_date={worst['date']}")
by_neg = sorted(mrows, key=lambda z: z[5])
by_net = sorted(mrows, key=lambda z: z[7])
for k in (1, 2, 3, 5):
    print(f"MONTHCONC worst{k}_by_neg_sum months={[z[0] for z in by_neg[:k]]} neg_sum={sum(z[5] for z in by_neg[:k]):+.4f} "
          f"share_of_neg44={sum(z[5] for z in by_neg[:k])/sum_neg:.4f}")
    print(f"MONTHCONC worst{k}_by_net_sum months={[z[0] for z in by_net[:k]]} net_sum={sum(z[7] for z in by_net[:k]):+.4f} "
          f"share_of_2026={sum(z[7] for z in by_net[:k])/sum26:.4f}")
# 3093最差月对照 (2026-04 net=-0.5054, 2026-09 net=-0.3521, 2026-01 net=-0.2750)
for m, tgt in (("2026-04", -0.5054), ("2026-09", -0.3521), ("2026-01", -0.2750)):
    z = [r for r in mrows if r[0] == m][0]
    print(f"CHK3093 {m} net_sum={z[7]:+.4f} target={tgt:+.4f} neg_sum={z[5]:+.4f} pos_sum={z[6]:+.4f} neg_n={z[2]} pos_n={z[3]} zero_n={z[4]}")
    assert abs(z[7] - tgt) < 0.00005
# Top10/20落后笔落在3093最差三月的笔数与sum
worst3 = {"2026-04", "2026-09", "2026-01"}
for k in (5, 10, 20, 44):
    sub = [x for x in neg[:k] if x['month'] in worst3]
    print(f"TOPK_IN_WORST3MONTHS k={k} n_in={len(sub)} sum_in={sum(x['lag'] for x in sub):+.4f} "
          f"share_of_topk={(sum(x['lag'] for x in sub)/sum(x['lag'] for x in neg[:k])) if k else 0:.4f}")
for k in (1, 3, 5, 10, 20):
    print(f"NET_EX_NEGTOP k={k} net2026_ex={sum26-sum(x['lag'] for x in neg[:k]):+.4f}")
print(f"PAIR_TOP neg1_date={neg[0]['date']} pos1_date={pos[0]['date']} same_date={neg[0]['date']==pos[0]['date']} "
      f"lag_sum={neg[0]['lag']+pos[0]['lag']:+.4f} neg1_r={neg[0]['r']:+.4f} pos1_r={pos[0]['r']:+.4f} same_n={neg[0]['same_n']}")
print("TRIALS count=1 (本集中度归因一项; 不改选股/不调参/不试新排序)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
