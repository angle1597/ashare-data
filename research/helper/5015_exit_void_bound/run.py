#!/usr/bin/env python3
"""5015 exit_void幸存者漏洞量化 (62冷票burst-day候选=HELPER3071变体).
问题: 5003发现篮子引擎 exit_void 整笔丢弃; 62聚合口径下该计数多少,
极端归零界对终值影响多大. paper only, formal_pass=0 (审计项, 无策略主张).

先读引擎代码结论 (ref3071/run.py run()): 62引擎无 exit_void 分支.
8槽等权持10日; 卖出条件 t>=exd 且 (traded且非封跌停) 或 t==e_(窗口末强平);
P_coarse 由 Rc 累乘, 消失后 Cf 前向填充=>R=0=>价格冻结于最后价.
故持有期消失的票不被丢弃, 而是: 槽位卡住(无法再部署, 机会成本已在引擎内)
+ 窗口末按冻结最后价计值(回收率假设=最后价全额, 这是待量化的界).
本脚本插桩复跑3071变体(信号层逐字复用), 计数:
 - delay_trades: exit>ent+10 的笔数及顺延天数分布(封跌停/停牌/消失混合)
 - cross_disappeared: 持有期穿过消失股最后交易日(ent<=last_idx<exit或窗口末仍持有)
   消失定义同5003: 最后有限收盘距面板末>60交易日
 - stuck_open_at_end: 窗口末未平仓中已消失/长期未交易者
极端界: 对受影响笔按 -100% / -53.02%(5003消失股最后60日中位) 替换其收益因子,
槽位终值按因子比缩放(-100%=>该槽归零且后续乘0), 重算每种子终值取中位.
另给假设敏感性表(void笔数=1/5/10, 标注假设非实测).
复现门: 变体0.5%终值中位须=2.7307, 不过停下.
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
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 信号层 (3071 verbatim) ----------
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

# 消失定义 (5003): 最后有限收盘距面板末 >60 交易日
finite = np.isfinite(C)
last_idx = np.where(finite.any(0), T-1-np.argmax(finite[::-1], axis=0), -1)
disappeared = (last_idx >= 0) & (last_idx < T-1-60)
print(f"DISAPPEARED n={int(disappeared.sum())} (5003 target 173)")

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")

def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat):
    """3071 run() + 插桩: 记录槽号/顺延/穿消失; 返回 eq, trades, open_pos, slot_terminal."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append(dict(slot=j, ent=int(ent[j]), exd=int(exd[j]), exit=t, sym=int(i),
                                   r=float(r), factor=float(1+r-cost), cap_ent=float(cap_ent[j]),
                                   delay=int(t-exd[j]),
                                   nottraded_in_delay=int((~traded[exd[j]:t, i]).sum()) if t > exd[j] else 0,
                                   dn_in_delay=int(dnS[exd[j]:t, i].sum()) if t > exd[j] else 0,
                                   cross_disappeared=bool(disappeared[i] and ent[j] <= last_idx[i] < t),
                                   forced_end=bool(t == e_ and not (traded[t, i] and not dnS[t, i]))))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            pick = []
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    # 窗口末: exd<=e_ 的持仓在 t==e_ 强平; exd>e_(近10日入场)仍持有,
    # eq[-1] 按 P[e_]/P[ent] 计市值(未扣成本). slot_eq 含该市值.
    open_pos = [dict(slot=j, ent=int(ent[j]), exd=int(exd[j]), sym=int(hold[j]),
                     r=float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1),
                     cross_disappeared=bool(disappeared[hold[j]] and ent[j] <= last_idx[hold[j]] < e_))
                for j in range(K) if hold[j] >= 0]
    slot_eq = cap.copy()
    for op in open_pos:
        slot_eq[op['slot']] = cap[op['slot']] * (1+op['r'])
    assert abs(slot_eq.sum() - eq[-1]) < 1e-9
    return eq, trades, open_pos, slot_eq

def stats(seeds, cost, s_, e_, cands):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _, _ = run(sd, cost, s_, e_, cands, P_coarse)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms)

seeds = list(range(30))
cand_v = cand_lists(s, e, skip_burst=True)
cand_b = cand_lists(s, e)

# ---------- 复现门 ----------
var = stats(seeds, 0.005, s, e, cand_v)
print(f"VARIANT_REPLICA med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} dd_med={var['dd']:.4f} trades_med={var['ntr']:.0f} target=2.7307")
assert abs(var['med'] - 2.7307) < 0.00005, "variant replica failed, stop"
for cost in (0.0025, 0.005, 0.01):
    rv = var if cost == 0.005 else stats(seeds, cost, s, e, cand_v)
    print(f"COST {cost:.4f} variant_med={rv['med']:.4f} p10={rv['p10']:.4f} p90={rv['p90']:.4f} dd={rv['dd']:.4f} trades_med={rv['ntr']:.0f}")

# ---------- exit_void 等价计数 (变体 + 基线对照) ----------
def audit(cands, label, cost=0.005):
    per = []
    all_tr = []
    for sd in seeds:
        eq, tr, op, slot_term = run(sd, cost, s, e, cands, P_coarse)
        cross = [x for x in tr if x['cross_disappeared']]
        delayed = [x for x in tr if x['delay'] > 0]
        long_delay = [x for x in tr if x['delay'] > 60]
        forced = [x for x in tr if x['forced_end']]
        # 极端界: 受影响笔 = cross_disappeared; 槽终值按因子比缩放
        cross_open = [x for x in op if x['cross_disappeared']]
        def bound(repl_r):
            slot = slot_term.copy()
            for x in cross:
                if repl_r <= -1.0:
                    slot[x['slot']] = 0.0
                else:
                    slot[x['slot']] *= (1+repl_r-cost)/x['factor']
            for x in cross_open:  # 未平仓: 市值因子=1+r(未扣成本), 替换为1+repl_r
                slot[x['slot']] = 0.0 if repl_r <= -1.0 else slot[x['slot']]*(1+repl_r)/(1+x['r'])
            return float(slot.sum())
        per.append(dict(seed=sd, term=float(eq[-1]), ntr=len(tr), n_cross=len(cross),
                        n_delayed=len(delayed), max_delay=max([x['delay'] for x in tr], default=0),
                        n_delay_gt60=len(long_delay), n_forced_end=len(forced),
                        n_open_end=len(op), n_cross_open=len(cross_open), open_exd_gt_end=sum(1 for x in op if x['exd']>e),
                        bound_zero=bound(-1.0), bound_m53=bound(-0.5302),
                        slot_term=slot_term))
        all_tr += [dict(x, seed=sd) for x in tr]
    def med(k): return float(np.median([p[k] for p in per]))
    print(f"AUDIT {label} term_med={med('term'):.4f} trades_med={med('ntr'):.0f} "
          f"cross_disappeared_med={med('n_cross'):.0f} cross_total_30seeds={sum(p['n_cross'] for p in per)} "
          f"delayed_med={med('n_delayed'):.0f} max_delay_med={med('max_delay'):.0f} "
          f"delay_gt60_total={sum(p['n_delay_gt60'] for p in per)} forced_end_med={med('n_forced_end'):.0f} "
          f"open_end_total={sum(p['n_open_end'] for p in per)} cross_open_total={sum(p['n_cross_open'] for p in per)} "
          f"open_all_exd_gt_end={sum(p['open_exd_gt_end'] for p in per)}")
    print(f"BOUND {label} zero_med={med('bound_zero'):.4f} m53_med={med('bound_m53'):.4f} "
          f"vs_term_med={med('term'):.4f} zero_ratio={med('bound_zero')/med('term'):.4f} m53_ratio={med('bound_m53')/med('term'):.4f}")
    delays = np.array([x['delay'] for x in all_tr if x['delay'] > 0])
    if len(delays):
        print(f"DELAY_DIST {label} n={len(delays)} median={np.median(delays):.0f} p90={np.percentile(delays,90):.0f} "
              f"max={delays.max()} gt10={int((delays>10).sum())} gt60={int((delays>60).sum())}")
    cross_all = [x for x in all_tr if x['cross_disappeared']]
    for x in cross_all[:20]:
        print(f"CROSS_EX seed={x['seed']} sym={syms[x['sym']]} ent={days[x['ent']]} exd={days[x['exd']]} "
              f"exit={days[x['exit']]} last_trade={days[last_idx[x['sym']]]} delay={x['delay']} r={x['r']:.4f}")
    # 顺延主因分解 (seed0)
    tr0 = [x for x in all_tr if x['seed'] == 0 and x['delay'] > 0]
    print(f"DELAY_CAUSE {label} seed0 delayed={len(tr0)} sum_nottraded_days={sum(x['nottraded_in_delay'] for x in tr0)} "
          f"sum_dnS_days={sum(x['dn_in_delay'] for x in tr0)}")
    return per

per_v = audit(cand_v, "variant_burst_skip")
per_b = audit(cand_b, "baseline对照")

# ---------- 假设敏感性表 (非实测): k笔void落在不同槽 ----------
# 假设: 8槽终值等份额(各=终值/8), void笔替换该槽一笔平均交易;
# -100%: 该槽归零; -53.02%: 槽终值 *= (1-0.5302-cost)/f_avg,
# f_avg = 每笔平均因子 = (终值中位)^(8/交易中位) (几何平均, 假设).
term_med, ntr_med, cost = var['med'], var['ntr'], 0.005
f_avg = term_med ** (8.0/ntr_med)
print(f"SENS_ASSUMPTION term_med={term_med:.4f} trades_med={ntr_med:.0f} f_avg_per_trade={f_avg:.5f} cost={cost}")
for k in (1, 5, 10):
    kk = min(k, 8)
    zero_t = term_med * (8-kk)/8
    ratio53 = (1-0.5302-cost)/f_avg
    m53_t = term_med * ((8-kk) + kk*ratio53)/8
    note = "k>8槽: 按8槽全中计(下限模型饱和)" if k > 8 else ""
    print(f"SENS k={k} distinct_slots={kk} zero_terminal={zero_t:.4f} ({zero_t/term_med-1:+.2%}) "
          f"m53_terminal={m53_t:.4f} ({m53_t/term_med-1:+.2%}) {note} [假设非实测]")

# ---------- 两段 / 分半 / 周t (P2表, 变体) ----------
def seg(a, b, univ=None, skip=True):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, univ=univ, skip_burst=skip)), ss, ee
for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
    rv, _, _ = seg(a, b)
    print(f"SEG {lab} variant_med={rv['med']:.4f} p10={rv['p10']:.4f} dd={rv['dd']:.4f} trades_med={rv['ntr']:.0f}")
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    rh = stats(seeds, 0.005, s, e, cand_lists(s, e, univ=univ, skip_burst=True))
    print(f"HALF {name} variant_med={rh['med']:.4f} p10={rh['p10']:.4f} dd={rh['dd']:.4f} trades_med={rh['ntr']:.0f}")
ew = np.zeros(T)
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
ew_full = float(np.prod(1+ew[s:e+1]))
def weekly_vals(fn, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = fn(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum_b = np.cumprod(1+ew)
w_b = weekly_vals(lambda t: cum_b[t]/cum_b[s-1], s, e)
w_s = weekly_vals(lambda t: var['curve'][t-s], s, e)
m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m))
print(f"EW_ELIG_COARSE terminal={ew_full:.4f} variant_excess_ratio={term_med/ew_full-1:+.4f}")
print(f"WEEKLY variant vs elig_coarseEW n={m} excess_mean={diff.mean():.5f} t={tstat:.4f} (3071 target t=1.3381)")

print("ENGINE_FACT exit_void_branch=ABSENT in 3071 run(): sell if t>=exd and (traded and not dnS) or t==e_; "
      "disappeared holding freezes at last price (Cf ffill, R=0), slot locked until resume or window end, "
      "forced sale at e_ at frozen price; no trade dropped, no 60d cap")
print("formal_pass=0 (审计项; 62候选本身样本内/周t不显著/无真OOS, 本项不升级)")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
