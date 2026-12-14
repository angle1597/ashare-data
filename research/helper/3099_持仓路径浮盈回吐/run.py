#!/usr/bin/env python3
"""3099 冷门池持仓路径浮盈回吐 (只诊断不新增出场规则): paper only.
引擎逐字复用3093/3088/3081 (粗复权P_coarse, 候选三因子门, 爆发日=信号日候选>20
不进槽, symbol字典序确定性选股, 8槽等权持10日, T+1收盘买/持10日收盘卖/
封跌停停牌顺延, 成本0.5%). 窗口2021-01-04~2026-11-30.
复现assert (不过停下): 字典序终值2.3442、已平仓910笔、入场sh占比0.7152 (n=913).
本项分析 (写死、全报、只诊断): 已平仓910笔逐笔持仓路径, 入场日收盘粗复权价为基,
持仓期每日 (入场次日=第1日 .. 出场日, 含封跌停/停牌顺延日) 收盘粗复权价比-1:
 MFE=max(路径), MAE=min(路径), 到期毛收益=出场日路径值 (=引擎r_gross, assert),
 到期净收益=毛收益-0.005, 回吐=MFE-到期毛收益 (>=0),
 MFE/MAE出现日=首次达到极值的持仓第几日.
报: 分布分位数(p10/p25/中位/p75/p90)+均值; MFE分档(<=0/0-3%/3-6%/6-10%/>10%,
右闭)下到期净收益均值/中位/胜率与回吐均值; 到期毛收益>0与<=0两组MFE/MAE对照
(附净收益口径同表); MFE/MAE出现日分布; 顺延笔数; 逐年中位MFE/回吐.
声明: MFE事后可知, 回吐不等于可实现收益, 不据此设计出场规则 (任何止盈/止损规则
是新试验, 须另登记计数并做分半验证).
试验计数=1 (本诊断一项), formal_pass=0.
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

# ---------- 冷门引擎信号层 (3061/3081/3093 verbatim) ----------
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

# ---------- 组合引擎 (3081/3093 verbatim) ----------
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

# ---------- 复现 (assert) ----------
eq, trades, log, open_pos = run(0, 0.005, s, e, cand_v, P_coarse, record=True, deterministic=True)
term = float(eq[-1]); dd = float(np.min(eq/np.maximum.accumulate(eq)-1))
entries = [(x[0], x[2]) for x in trades] + [(x[0], x[1]) for x in open_pos]
sh_share = float(np.mean([is_sh[i] for _, i in entries]))
print(f"DET_FULL term={term:.4f} dd={dd:.4f} trades={len(trades)} open_at_end={len(open_pos)} entries={len(entries)} entry_sh_share={sh_share:.4f} target_term=2.3442 target_trades=910 target_sh=0.7152 target_n=913")
assert abs(term - 2.3442) < 0.00005 and len(trades) == 910 and abs(sh_share - 0.7152) < 0.00005 and len(entries) == 913, "replica failed, stop"
print("REPLICA_OK det term=2.3442 closed=910 entry_sh_share=0.7152 (n=913)")

# ---------- 3099: 逐笔持仓路径 ----------
recs = []
for (ent_t, exit_t, i, r_gross, r_net, cap_ent) in trades:
    path = P_coarse[ent_t+1:exit_t+1, i] / P_coarse[ent_t, i] - 1  # 第1日..出场日
    assert len(path) == exit_t - ent_t and len(path) >= 10
    assert abs(path[-1] - r_gross) < 1e-12
    mfe = float(path.max()); mae = float(path.min())
    recs.append(dict(ent=ent_t, exit=exit_t, i=i, year=int(days[ent_t][:4]),
                     hold_days=int(exit_t-ent_t), deferred=int(exit_t-ent_t > 10),
                     mfe=mfe, mae=mae, gross=float(r_gross), net=float(r_net),
                     giveback=mfe-float(r_gross),
                     mfe_day=int(np.argmax(path))+1, mae_day=int(np.argmin(path))+1))
assert len(recs) == 910
assert all(x['giveback'] >= -1e-12 for x in recs)
assert all(abs(x['net'] - (x['gross']-0.005)) < 1e-12 for x in recs)

def qs(a):
    a = np.asarray(a, float)
    return (float(np.mean(a)),) + tuple(float(np.quantile(a, q)) for q in (0.10, 0.25, 0.50, 0.75, 0.90))
def qfmt(lab, a):
    m, p10, p25, med, p75, p90 = qs(a)
    print(f"DIST {lab} n={len(a)} mean={m:+.4f} p10={p10:+.4f} p25={p25:+.4f} med={med:+.4f} p75={p75:+.4f} p90={p90:+.4f} min={min(a):+.4f} max={max(a):+.4f}")

print("== DISTRIBUTION 已平仓910笔 (路径=入场次日至出场日收盘粗复权比-1, 含顺延日) ==")
for k in ('mfe', 'mae', 'gross', 'net', 'giveback'):
    qfmt(k, [x[k] for x in recs])
# 附加诊断量 (写死同报): 浮盈曾为正占比 / 回吐占MFE (仅MFE>0笔)
pos_mfe = [x for x in recs if x['mfe'] > 0]
print(f"EXTRA mfe_gt0_n={len(pos_mfe)}/{len(recs)} share={len(pos_mfe)/len(recs):.4f} mae_lt0_n={sum(x['mae']<0 for x in recs)} share={np.mean([x['mae']<0 for x in recs]):.4f}")
for thr in (0.03, 0.06, 0.10):
    sub = [x for x in recs if x['mfe'] > thr]
    print(f"EXTRA mfe_gt_{thr:.2f} n={len(sub)} share={len(sub)/len(recs):.4f} of_these_gross_le0_n={sum(x['gross']<=0 for x in sub)} share={np.mean([x['gross']<=0 for x in sub]) if sub else float('nan'):.4f} net_mean={np.mean([x['net'] for x in sub]):+.4f} giveback_mean={np.mean([x['giveback'] for x in sub]):+.4f}")
def spearman(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])
for a, b in (('mfe', 'gross'), ('mfe', 'giveback'), ('mae', 'gross'), ('giveback', 'gross')):
    va = [x[a] for x in recs]; vb = [x[b] for x in recs]
    print(f"CORR {a}_vs_{b} pearson={np.corrcoef(va, vb)[0,1]:+.4f} spearman={spearman(va, vb):+.4f}")

print("== DEFERRED 顺延 (hold_days>10, 封跌停/停牌顺延卖) ==")
from collections import Counter
hc = Counter(x['hold_days'] for x in recs)
print("HOLD_DAYS " + " ".join(f"{k}d:n={hc[k]}" for k in sorted(hc)))
defr = [x for x in recs if x['deferred']]; norm = [x for x in recs if not x['deferred']]
for lab, sub in (('deferred', defr), ('normal10d', norm)):
    if sub:
        print(f"DEFERRED {lab} n={len(sub)} share={len(sub)/len(recs):.4f} mfe_med={np.median([x['mfe'] for x in sub]):+.4f} mae_med={np.median([x['mae'] for x in sub]):+.4f} gross_mean={np.mean([x['gross'] for x in sub]):+.4f} net_mean={np.mean([x['net'] for x in sub]):+.4f} giveback_mean={np.mean([x['giveback'] for x in sub]):+.4f} giveback_med={np.median([x['giveback'] for x in sub]):+.4f}")

print("== MFE_DAY / MAE_DAY 出现日分布 (持仓第几日, 首次达到; >10为顺延日) ==")
for k in ('mfe_day', 'mae_day'):
    c = Counter(x[k] for x in recs); tot = len(recs)
    print(f"{k.upper()} " + " ".join(f"d{day}:n={c.get(day,0)},share={c.get(day,0)/tot:.4f}" for day in range(1, max(c)+1)))
    v = [x[k] for x in recs]
    print(f"{k.upper()}_SUMMARY mean={np.mean(v):.4f} med={np.median(v):.1f} share_day_le3={np.mean([x<=3 for x in v]):.4f} share_day_ge8={np.mean([x>=8 for x in v]):.4f} share_day10={np.mean([x==10 for x in v]):.4f} share_deferred_day_gt10={np.mean([x>10 for x in v]):.4f}")

print("== MFE_BIN 分档 (写死, 右闭): <=0 / (0,3%] / (3%,6%] / (6%,10%] / >10% ==")
def mfe_bin(v):
    if v <= 0: return "<=0"
    if v <= 0.03: return "(0,3%]"
    if v <= 0.06: return "(3%,6%]"
    if v <= 0.10: return "(6%,10%]"
    return ">10%"
for b in ("<=0", "(0,3%]", "(3%,6%]", "(6%,10%]", ">10%"):
    sub = [x for x in recs if mfe_bin(x['mfe']) == b]
    if not sub:
        print(f"MFE_BIN {b} n=0"); continue
    print(f"MFE_BIN {b} n={len(sub)} share={len(sub)/len(recs):.4f} "
          f"net_mean={np.mean([x['net'] for x in sub]):+.4f} net_med={np.median([x['net'] for x in sub]):+.4f} "
          f"net_win={np.mean([x['net']>0 for x in sub]):.4f} gross_mean={np.mean([x['gross'] for x in sub]):+.4f} "
          f"giveback_mean={np.mean([x['giveback'] for x in sub]):+.4f} giveback_med={np.median([x['giveback'] for x in sub]):+.4f} "
          f"mfe_mean={np.mean([x['mfe'] for x in sub]):+.4f} mae_mean={np.mean([x['mae'] for x in sub]):+.4f} "
          f"mae_med={np.median([x['mae'] for x in sub]):+.4f} mfe_day_med={np.median([x['mfe_day'] for x in sub]):.1f}")

print("== OUTCOME_GROUP 到期收益>0 vs <=0 两组MFE/MAE对照 (主口径毛收益, 附净收益) ==")
for basis in ('gross', 'net'):
    for lab, sub in ((f"{basis}_gt0", [x for x in recs if x[basis] > 0]),
                     (f"{basis}_le0", [x for x in recs if x[basis] <= 0])):
        print(f"GROUP {lab} n={len(sub)} share={len(sub)/len(recs):.4f} "
              f"mfe_mean={np.mean([x['mfe'] for x in sub]):+.4f} mfe_med={np.median([x['mfe'] for x in sub]):+.4f} "
              f"mae_mean={np.mean([x['mae'] for x in sub]):+.4f} mae_med={np.median([x['mae'] for x in sub]):+.4f} "
              f"gross_mean={np.mean([x['gross'] for x in sub]):+.4f} gross_med={np.median([x['gross'] for x in sub]):+.4f} "
              f"net_mean={np.mean([x['net'] for x in sub]):+.4f} "
              f"giveback_mean={np.mean([x['giveback'] for x in sub]):+.4f} giveback_med={np.median([x['giveback'] for x in sub]):+.4f} "
              f"mfe_day_med={np.median([x['mfe_day'] for x in sub]):.1f} mae_day_med={np.median([x['mae_day'] for x in sub]):.1f}")

print("== BY_YEAR 入场年 (中位MFE/回吐为主, 附均值与到期) ==")
for y in range(2021, 2027):
    sub = [x for x in recs if x['year'] == y]
    if not sub:
        print(f"YEAR {y} n=0"); continue
    print(f"YEAR {y} n={len(sub)} mfe_med={np.median([x['mfe'] for x in sub]):+.4f} mfe_mean={np.mean([x['mfe'] for x in sub]):+.4f} "
          f"giveback_med={np.median([x['giveback'] for x in sub]):+.4f} giveback_mean={np.mean([x['giveback'] for x in sub]):+.4f} "
          f"mae_med={np.median([x['mae'] for x in sub]):+.4f} gross_mean={np.mean([x['gross'] for x in sub]):+.4f} "
          f"gross_med={np.median([x['gross'] for x in sub]):+.4f} net_mean={np.mean([x['net'] for x in sub]):+.4f} "
          f"net_win={np.mean([x['net']>0 for x in sub]):.4f} deferred_n={sum(x['deferred'] for x in sub)}")

print("NOTE MFE事后可知; 回吐=MFE-到期毛收益不等于可实现收益 (极值日收盘卖出需事前知道极值, 且未计额外成本/封板不可卖); 不据此设计出场规则, 任何止盈/止损规则是新试验须另登记计数并做分半验证.")
print("TRIALS count=1 (本持仓路径诊断一项; 不新增出场规则/不调参/不扫阈值)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
