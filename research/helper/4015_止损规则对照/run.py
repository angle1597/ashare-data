#!/usr/bin/env python3
"""4015 冷门池止损规则对照: 无止损 / -8% / -10% / -15% (paper only, 只写本地).

机制一句: 止损可能截断"逻辑已坏/持续恶化"的左尾并提前腾槽给新候选, 但冷门池的
假设边际正是深跌忽视后的反弹, -8%/-10% 可能卖在投降点、错过反弹, 且多付一轮
换手成本, 次日跳空/封跌停还会让实际卖价劣于名义阈值.

冻结基底 = 3071 变体 (候选数>20 爆发日不进槽), 引擎逐字参考
helper-0517-1215/ref3071/run.py 与 4002/run.py: 主板前缀, 上市>=120日, 价>=3,
PIT 逐日 isST 剔除, 近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6 +
20日均成交额分位<=0.2 + 相对60日高回撤分位<=0.2; T日信号, T+1收盘买
(复核资格/有成交/非封涨停), 8槽等权, 持10日收盘卖, 封跌停/停牌顺延,
成本固定往返比例, 30种子0-29, 粗复权 P_coarse.
唯一改动 = 止损离场一格, 三档全报不挑最优、不扫更多阈值. 试验计数=3档
(+无止损对照1档).

止损定义写死 (T+1 可执行, 禁同日收盘卖):
- 持仓期每个有成交的交易日 t (t>入场日, 且 t<原定离场日 exd; 已到/过 exd
  正顺延待卖的不再触发, 继续尽快卖), 以收盘浮亏 P[t]/P[入场]-1 <= -阈值
  判定触发 (价格浮亏, 不含成本; 停牌日无真实收盘不判定).
- 触发后次一交易日收盘卖: exd 改为 min(原 exd, t+1); 若该日封跌停
  (dnS) 或停牌 (无成交), 顺延到下一可卖日收盘卖, 不回退到原 exd.
  窗口末日 e 强制按当日价结算 (冻结引擎原口径, 计数单列).
- 止损腾出的槽位在卖出日收盘可按原规则买入新候选 (冻结引擎原顺序:
  先离场后进场, 同日收盘), 额外换手成本经往返成本比例计入.
无止损档须复现 3071 变体中位 2.7307 (0.5%成本), 复现不了停下 (assert).
formal_pass=0 (本项: 即使某档好看也不报过线, 不做五线/分半判定).
"""
import sys, os, math, datetime, time, hashlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
for p in [W/"18w-work/data/cache_full5_v2.npz", W/"18w-work/bs_aligned_v2.npz"]:
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    print(f"INPUT {p.relative_to(W)} sha256={h} bytes={p.stat().st_size}")
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3071/4002 verbatim) ----------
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
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} (3071变体: 爆发日信号入场日不进槽)")

# ---------- 组合引擎 (3071 verbatim + 止损一格) ----------
def cand_lists(s_, e_):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue  # 3071 爆发日不进槽
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, stop=None):
    """stop=None 无止损; stop=0.08/0.10/0.15 阈值 (收盘浮亏<=-stop 触发, 次日收盘卖)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    orig_exd = np.zeros(K, int); trig = np.full(K, -1, int); intended = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        # 1) 离场: 到/过 exd 且可卖 (有成交且非封跌停), 或窗口末日强制结算
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; cap[j] *= (1+r-cost)
                reason = 'stop' if trig[j] >= 0 else ('end_forced' if t == e_ and t < orig_exd[j] else 'sched')
                # 反事实: 若不止损, 原定 exd 起首个可卖日 (或末日) 的毛收益
                cf_r = r
                if trig[j] >= 0:
                    tt = orig_exd[j]
                    while tt < e_ and not (traded[tt, i] and not dnS[tt, i]): tt += 1
                    cf_r = P_coarse[min(tt, e_), i]/P_coarse[ent[j], i]-1
                trades.append(dict(ent=int(ent[j]), exit=t, i=int(i), r=float(r), r_net=float(r-cost),
                                   reason=reason, trig=int(trig[j]), intended=int(intended[j]),
                                   orig_exd=int(orig_exd[j]), hold_days=t-int(ent[j]),
                                   deferred=t-int(intended[j]), cf_r=float(cf_r),
                                   end_forced=int(t == e_ and not (traded[t, i] and not dnS[t, i]))))
                hold[j] = -1; trig[j] = -1
        # 2) 止损判定: 收盘浮亏触发 -> 次日收盘卖 (绝不同日卖)
        if stop is not None:
            for j in range(K):
                i = hold[j]
                if i >= 0 and trig[j] < 0 and ent[j] < t < exd[j] and traded[t, i]:
                    if P_coarse[t, i]/P_coarse[ent[j], i]-1 <= -stop:
                        trig[j] = t; exd[j] = min(exd[j], t+1); intended[j] = exd[j]
        # 3) 进场: 冻结引擎原顺序 (离场后同日收盘可补槽)
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; orig_exd[j] = t+Hd
                    intended[j] = t+Hd; trig[j] = -1; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = int(sum(1 for j in range(K) if hold[j] >= 0))
    return eq, trades, open_pos

def stats(seeds, cost, s_, e_, cands, stop=None):
    terms, dds, curves, all_trades, ntr, opens = [], [], [], [], [], []
    for sd in seeds:
        eq, tr, op = run(sd, cost, s_, e_, cands, stop)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr)); all_trades += tr; opens.append(op)
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms); curve = np.median(curves, axis=0)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd_seedmed=float(np.median(dds)),
                curve_dd=float(np.min(curve/np.maximum.accumulate(curve)-1)),
                ntr_med=float(np.median(ntr)), open_med=float(np.median(opens)), curve=curve, terms=terms, trades=all_trades)

seeds = list(range(30))
cand = cand_lists(s, e)
STOPS = [('none', None), ('stop08', 0.08), ('stop10', 0.10), ('stop15', 0.15)]

# ---------- 复现先行: 无止损 = 3071 变体 ----------
base = stats(seeds, 0.005, s, e, cand, None)
print(f"REPLICA none med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} dd_seedmed={base['dd_seedmed']:.4f} curve_dd={base['curve_dd']:.4f} trades_med={base['ntr_med']:.0f} target=2.7307")
assert abs(base['med'] - 2.7307) < 0.00005, "3071 variant (no-stop) replica failed, stop"
print("REPLICA_OK none=2.7307")

# ---------- 全期: 四档 x 成本三列 ----------
full = {}
for lab, stop in STOPS:
    for cost in (0.0025, 0.005, 0.01):
        r = base if (stop is None and cost == 0.005) else stats(seeds, cost, s, e, cand, stop)
        full[(lab, cost)] = r
        print(f"FULL {lab} cost={cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
              f"curve_dd={r['curve_dd']:.4f} dd_seedmed={r['dd_seedmed']:.4f} trades_med={r['ntr_med']:.0f} open_end_med={r['open_med']:.0f} "
              f"diff_vs_none_med={r['med']-full[('none', cost)]['med']:+.4f}" if lab != 'none' else
              f"FULL {lab} cost={cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
              f"curve_dd={r['curve_dd']:.4f} dd_seedmed={r['dd_seedmed']:.4f} trades_med={r['ntr_med']:.0f} open_end_med={r['open_med']:.0f} diff_vs_none_med=+0.0000")

# 种子配对差 (0.5%): 同种子止损终值 - 无止损终值
for lab, stop in STOPS[1:]:
    diff = full[(lab, 0.005)]['terms'] - base['terms']
    ratio = full[(lab, 0.005)]['terms'] / base['terms']
    print(f"PAIRED {lab} cost=0.0050 seed_diff_med={np.median(diff):+.4f} seed_diff_p10={np.percentile(diff,10):+.4f} "
          f"seed_diff_p90={np.percentile(diff,90):+.4f} ratio_med={np.median(ratio):.4f} seeds_better={int((diff>0).sum())}/30")

# ---------- 止损执行审计 (0.5%, 30种子合并逐笔; 种子间交易重叠, 仅作执行描述) ----------
for lab, stop in STOPS:
    tr = full[(lab, 0.005)]['trades']
    st = [x for x in tr if x['reason'] == 'stop']
    sched = [x for x in tr if x['reason'] == 'sched']
    r_all = np.array([x['r'] for x in tr]); hd = np.array([x['hold_days'] for x in tr])
    line = (f"AUDIT {lab} pooled_trades={len(tr)} trades_med={full[(lab,0.005)]['ntr_med']:.0f} "
            f"sched={len(sched)} stop_exits={len(st)} stop_share={len(st)/len(tr):.4f} "
            f"end_forced_unsellable={sum(x['end_forced'] for x in tr)} "
            f"hold_days_med={np.median(hd):.1f} trade_r_med={np.median(r_all):+.4f} "
            f"trade_r_p5={np.percentile(r_all,5):+.4f} trade_r_min={r_all.min():+.4f} "
            f"deferred_exits={sum(1 for x in tr if x['deferred']>0)} deferred_share={np.mean([x['deferred']>0 for x in tr]):.4f}")
    if st:
        rs = np.array([x['r'] for x in st]); cf = np.array([x['cf_r'] for x in st])
        trig_r = np.array([P_coarse[x['trig'], x['i']]/P_coarse[x['ent'], x['i']]-1 for x in st])
        line += (f" | stop_r_med={np.median(rs):+.4f} stop_r_p10={np.percentile(rs,10):+.4f} stop_r_min={rs.min():+.4f} "
                 f"trig_close_r_med={np.median(trig_r):+.4f} stop_hold_days_med={np.median([x['hold_days'] for x in st]):.1f} "
                 f"stop_deferred={sum(1 for x in st if x['deferred']>0)}/{len(st)} "
                 f"stop_deferred_days_med={np.median([x['deferred'] for x in st]):.1f} "
                 f"cf_hold_r_med={np.median(cf):+.4f} cf_minus_stop_med={np.median(cf-rs):+.4f} "
                 f"cf_minus_stop_mean={np.mean(cf-rs):+.4f} cf_better_share={np.mean(cf>rs):.4f}")
    print(line)

# ---------- 两段 + 逐年 (0.5%, 每段/每年独立重启资本=1, 3071 口径) ----------
def seg(a, b, stop):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee), stop), ss, ee
for lab_seg, a, b in [('2021-23', '2021-01-04', '2023-12-31'), ('2024-26', '2024-01-01', '2026-11-30')]:
    rn, ss, ee = seg(a, b, None)
    print(f"SEG {lab_seg} {days[ss]}..{days[ee]} none_med={rn['med']:.4f} none_p10={rn['p10']:.4f} none_curve_dd={rn['curve_dd']:.4f}")
    for lab, stop in STOPS[1:]:
        r, _, _ = seg(a, b, stop)
        print(f"SEG {lab_seg} {lab} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} curve_dd={r['curve_dd']:.4f} diff_vs_none={r['med']-rn['med']:+.4f} trades_med={r['ntr_med']:.0f}")
for y in range(2021, 2027):
    a, b = f'{y}-01-01', (f'{y}-12-31' if y < 2026 else '2026-11-30')
    rn, ss, ee = seg(a, b, None)
    parts = [f"YEAR {y} {days[ss]}..{days[ee]} none_med={rn['med']:.4f} none_curve_dd={rn['curve_dd']:.4f}"]
    for lab, stop in STOPS[1:]:
        r, _, _ = seg(a, b, stop)
        parts.append(f"{lab}_med={r['med']:.4f} {lab}_diff={r['med']-rn['med']:+.4f} {lab}_curve_dd={r['curve_dd']:.4f}")
    print(" ".join(parts))

# ---------- 等权对照 + 周 t (中位曲线, ISO周末对数收益) ----------
ew_d = np.zeros(e-s+1)
for k, t in enumerate(range(s, e+1)):
    ii = np.where(elig[t])[0]; ew_d[k] = Rc[t, ii].mean() if len(ii) else 0.0
ew_nav = np.cumprod(1+ew_d)
print(f"EW_ELIG terminal={ew_nav[-1]:.4f} curve_dd={float((ew_nav/np.maximum.accumulate(ew_nav)-1).min()):.4f}")
def weekly_logrets(curve):
    wk = {}
    for k in range(len(curve)):
        key = datetime.date.fromisoformat(days[s+k]).isocalendar()[:2]; wk[key] = curve[k]
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
w_ew = weekly_logrets(ew_nav); w_none = weekly_logrets(base['curve'])
for lab, stop in STOPS:
    w = weekly_logrets(full[(lab, 0.005)]['curve'])
    m = min(len(w), len(w_ew)); diff = w[:m]-w_ew[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    line = (f"WEEKLY {lab} cost=0.0050 vs_ew_elig n={m} excess_mean={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")
    if lab != 'none':
        m2 = min(len(w), len(w_none)); d2 = w[:m2]-w_none[:m2]
        t2 = d2.mean()/(d2.std(ddof=1)/math.sqrt(m2)); p2 = math.erfc(abs(t2)/math.sqrt(2))
        line += f" | vs_none_paired excess_mean={d2.mean():.5f} diff_t={t2:.4f} p~{p2:.4f}"
    print(line)

for lab, stop in STOPS[1:]:
    st = [x for x in full[(lab, 0.005)]['trades'] if x['reason'] == 'stop']
    viol = sum(1 for x in st if not (x['ent'] < x['trig'] < x['exit'] and x['exit'] >= x['trig']+1 and x['intended'] == min(x['orig_exd'], x['trig']+1)))
    print(f"STOP_LOGIC {lab} stop_exits={len(st)} violations={viol} (须 exit>=trig+1, 禁触发日同日卖)")
    assert viol == 0
print("NOTE in_sample=1 true_oos=0 rolling_oos=not_done (三档阈值今日预注册于同一样本, 样本内滚动不构成真样本外; 两段/逐年仅作稳定性描述)")
print("TRIALS configs=3 stop thresholds (-8/-10/-15%) + 1 no-stop control; all reported, no threshold scan")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
