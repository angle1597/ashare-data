#!/usr/bin/env python3
"""3097 爆发跳过后首批再进槽笔质量 (只归因不改规则): paper only.
引擎逐字复用3093 (粗复权, 主板, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2; T日信号, T+1收盘买并复核资格/有成交/非封涨停,
8槽等权持10日收盘卖, 封跌停/停牌顺延, 成本0.5%, symbol字典序确定性选股).
变体=爆发日(信号日候选>20)不进槽; 基线=不跳过, 其余同引擎字典序.
窗口2021-01-04~2026-11-30. 试验计数=1, formal_pass=0.

定义 (写死, 全报):
- 被阻断槽 (沿用3092): 变体爆发入场日 t (信号日候选>20的次日, t<e) 退出后空槽中
  按基线规则本可进槽者 = free(槽号序)[:min(len(free), len(基线候选-已持仓))].
  每槽每日至多1个阻断事件; 同日多槽可同时被阻断, 各记一事件.
- 闲置区间 (沿用3092日终口径): 某槽连续日终未持仓的交易日串; 区间在该槽
  下次进槽日终结 (进槽日当日已持仓, 不计闲置). 含>=1个阻断日的区间终结时
  的那笔入场 = 「首批再进槽笔」. 一区间恰产生一笔; 同日多槽再进槽各记一笔.
  窗口末含阻断仍闲置的区间为删失, 无再进槽笔, 单独计数.
- 等待 (首批笔): wait_first = 入场日 - 区间内首个阻断日 (主分档口径);
  wait_last = 入场日 - 区间内末个阻断日; idle_len = 入场日 - 区间首个日终
  闲置日 (=区间长度); n_blocked = 区间内阻断日数. 事件级等待 (3092口径) =
  再进槽日 - 每个阻断日, 同区间多事件重叠不可加总.
- 对照 (同期定义写死): 主对照B = 基线已平仓入场笔中, 入场年月 (YYYY-MM)
  与任一首批再进槽笔入场年月相同的笔 (同入场年月池化); 第二对照C = 变体
  非首批已平仓入场笔; 附加对照B2 = 基线在爆发入场日当日的已平仓入场笔
  (变体被跳过那批时点的基线对应笔, 非逐笔配对).
- 收益 = 已平仓笔净收益 (粗复权持仓收益 - 0.5%往返成本), 逐笔等权;
  期末未平仓笔不进收益统计, 单独计数. 笔间相关 (同日/同簇/持仓重叠),
  不作显著性断言. 只归因, 不改规则/不调参/不扫阈值.
复现先行 (assert不过即停): 变体字典序终值2.3442, 入场sh占比0.7152 (n=913),
已平仓910; 记录版引擎与3093原引擎逐笔/终值精确一致; 3092等待分布以其
原口径 (随机30种子池化) 复现: 事件2593, 等待mean2.3452/中位2/p90 4/max6,
2024年事件2491 (占0.9607). 字典序单路径的事件等待另报, 不要求与池化相等.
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

# ---------- 组合引擎 (3093 verbatim) ----------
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

cand = cand_lists(s, e)                       # 基线候选 (不跳爆发日)
cand_v = cand_lists(s, e, skip_burst=True)    # 变体候选 (爆发日不进槽)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
burst_entry = [t + 1 for t in burst_sig]
burst_entry_set = set(burst_entry)
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))} entry_days={days[burst_entry[0]]}..{days[burst_entry[-1]]}")

# ---------- 记录版引擎: 决策与 run() 逐字一致, 仅多追踪槽位闲置区间/阻断事件 ----------
def run_track(cands_actual, skip_burst, seed=None):
    """seed=None 为字典序确定性; 否则随机选股 (3092复现用, RNG序同3092 run_record)."""
    rng = np.random.default_rng(seed) if seed is not None else None
    K, Hd, cost = 8, 10, 0.005
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K); eq = np.zeros(e-s+1)
    trades = []        # dict: ent, exit, stock, r_net, slot, first_reentry, wait_first, wait_last, idle_len, n_blocked
    entry_meta = {}    # (slot, ent_t) -> meta dict (入场时写, 平仓时并入trade)
    events = []        # [burst_entry_t, slot, wait_or_None]
    pending = {j: [] for j in range(K)}
    spell_start = [None]*K; spell_blocked = [[] for _ in range(K)]  # 区间内阻断日列表
    censored_blocked_spells = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                m = entry_meta.pop((j, int(ent[j])))
                trades.append(dict(ent=int(ent[j]), exit=t, stock=int(i), r_net=r-cost, slot=j, **m))
        free = [j for j in range(K) if hold[j] < 0]
        held = set(h for h in hold if h >= 0)
        is_burst = int(mask[t-1].sum()) > 20
        if skip_burst and is_burst and t < e:
            cl_base = [i for i in cand.get(t, []) if i not in held]
            blocked = free[:min(len(free), len(cl_base))]
            for j in blocked:
                ev = [t, j, None]; events.append(ev); pending[j].append(ev)
                spell_blocked[j].append(t)
        elif t < e and t in cands_actual:
            cl = [i for i in cands_actual[t] if i not in held]
            if free and cl:
                if seed is None:
                    pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
                    blk = spell_blocked[j]
                    entry_meta[(j, t)] = dict(
                        first_reentry=len(blk) > 0,
                        wait_first=(t - blk[0]) if blk else None,
                        wait_last=(t - blk[-1]) if blk else None,
                        idle_len=(t - spell_start[j]) if spell_start[j] is not None else 0,
                        n_blocked=len(blk),
                        first_blocked_day=blk[0] if blk else None)
                    spell_start[j] = None; spell_blocked[j] = []
                    for ev in pending[j]:
                        ev[2] = t - ev[0]
                    pending[j] = []
        for j in range(K):   # 日终闲置区间起点 (3092口径)
            if hold[j] < 0 and spell_start[j] is None:
                spell_start[j] = t
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    open_pos = []
    for j in range(K):
        if hold[j] >= 0:
            m = entry_meta[(j, int(ent[j]))]
            open_pos.append(dict(ent=int(ent[j]), stock=int(hold[j]), slot=j, **m))
        elif spell_blocked[j]:
            censored_blocked_spells += 1
    return dict(eq=eq, term=float(eq[-1]), trades=trades, open_pos=open_pos,
                events=events, censored_blocked_spells=censored_blocked_spells)

# ---------- 复现3093 (变体字典序) + 基线字典序 ----------
eq0, trades0, _, open0 = run(0, 0.005, s, e, cand_v, P_coarse, record=True, deterministic=True)
var = run_track(cand_v, skip_burst=True)
assert abs(var['term'] - float(eq0[-1])) < 1e-12
assert [(x['ent'], x['exit'], x['stock']) for x in var['trades']] == [(x[0], x[1], x[2]) for x in trades0]
assert all(abs(x['r_net'] - y[4]) < 1e-12 for x, y in zip(var['trades'], trades0))
entries_v = [(x['ent'], x['stock']) for x in var['trades']] + [(x['ent'], x['stock']) for x in var['open_pos']]
sh_share = float(np.mean([is_sh[i] for _, i in entries_v]))
dd_v = float(np.min(var['eq']/np.maximum.accumulate(var['eq'])-1))
print(f"DET_VARIANT term={var['term']:.4f} dd={dd_v:.4f} closed={len(var['trades'])} open_at_end={len(var['open_pos'])} entries={len(entries_v)} entry_sh_share={sh_share:.4f} target_term=2.3442 target_sh=0.7152 target_n=913 target_closed=910")
assert abs(var['term'] - 2.3442) < 0.00005 and abs(sh_share - 0.7152) < 0.00005 \
    and len(entries_v) == 913 and len(var['trades']) == 910, "3093 replica failed, stop"
print("REPLICA_OK 3093 det variant term/sh-share/entries/closed; record engine == plain engine trade-by-trade")

eqb0, tradesb0, _, openb0 = run(0, 0.005, s, e, cand, P_coarse, deterministic=True)
base = run_track(cand, skip_burst=False)
assert abs(base['term'] - float(eqb0[-1])) < 1e-12
assert [(x['ent'], x['exit'], x['stock']) for x in base['trades']] == [(x[0], x[1], x[2]) for x in tradesb0]
entries_b = [(x['ent'], x['stock']) for x in base['trades']] + [(x['ent'], x['stock']) for x in base['open_pos']]
dd_b = float(np.min(base['eq']/np.maximum.accumulate(base['eq'])-1))
print(f"DET_BASELINE term={base['term']:.4f} dd={dd_b:.4f} closed={len(base['trades'])} open_at_end={len(base['open_pos'])} entries={len(entries_b)} entry_sh_share={float(np.mean([is_sh[i] for _, i in entries_b])):.4f}")

# ---------- 复现3092等待分布 (其原口径: 随机30种子池化) ----------
ev_all, rnd_terms = [], []
for sd in range(30):
    r = run_track(cand_v, skip_burst=True, seed=sd)
    ev_all.extend(r['events']); rnd_terms.append(r['term'])
waits_r = np.array([ev[2] for ev in ev_all if ev[2] is not None], float)
n2024_r = sum(1 for ev in ev_all if days[ev[0]][:4] == '2024')
print(f"REPLICA3092 random30_pooled events={len(ev_all)} wait_mean={waits_r.mean():.4f} wait_median={np.median(waits_r):.1f} wait_p90={np.percentile(waits_r,90):.1f} wait_max={waits_r.max():.0f} events_2024={n2024_r} share2024={n2024_r/len(ev_all):.4f} censored={len(ev_all)-len(waits_r)} variant_term_median={np.median(rnd_terms):.4f}")
print("REPLICA3092 targets events=2593 wait_mean=2.3452 wait_median=2.0 wait_p90=4.0 wait_max=6 events_2024=2491 share2024=0.9607 censored=0 variant_term_median=2.7307")
assert len(ev_all) == 2593 and abs(waits_r.mean() - 2.3452) < 0.00005 and np.median(waits_r) == 2 \
    and np.percentile(waits_r, 90) == 4 and waits_r.max() == 6 and n2024_r == 2491 \
    and abs(n2024_r/len(ev_all) - 0.9607) < 0.00005 and len(waits_r) == len(ev_all) \
    and abs(np.median(rnd_terms) - 2.7307) < 0.00005, "3092 replica failed, stop"
print("REPLICA_OK 3092 pooled wait distribution (all key numbers match)")

# 字典序单路径事件等待 (不要求与30种子池化相等, 只对照)
ev_d = var['events']
waits_d = np.array([ev[2] for ev in ev_d if ev[2] is not None], float)
n2024_d = sum(1 for ev in ev_d if days[ev[0]][:4] == '2024')
print(f"DET_EVENTS events={len(ev_d)} wait_mean={waits_d.mean():.4f} wait_median={np.median(waits_d):.1f} wait_p90={np.percentile(waits_d,90):.1f} wait_max={waits_d.max():.0f} events_2024={n2024_d} share2024={n2024_d/len(ev_d):.4f} censored={len(ev_d)-len(waits_d)} censored_blocked_spells={var['censored_blocked_spells']}")

# ---------- 分组 ----------
def yr(t): return int(days[t][:4])
def ym(t): return days[t][:7]
A = [x for x in var['trades'] if x['first_reentry']]                    # 首批再进槽笔 (已平仓)
A_open = [x for x in var['open_pos'] if x['first_reentry']]
C = [x for x in var['trades'] if not x['first_reentry']]                # 变体非首批
months_A = sorted(set(ym(x['ent']) for x in A + A_open))
B = [x for x in base['trades'] if ym(x['ent']) in months_A]             # 基线同入场年月
B2 = [x for x in base['trades'] if x['ent'] in burst_entry_set]         # 基线爆发入场日笔
assert all(x['ent'] not in burst_entry_set for x in A + A_open)         # 首批笔入场日非爆发入场日
assert len(A) + len(C) == len(var['trades'])
print(f"GROUPS A_first_reentry_closed={len(A)} A_open_at_end={len(A_open)} C_variant_nonfirst={len(C)} B_baseline_same_month={len(B)} B2_baseline_burstday={len(B2)} months_A={','.join(months_A)}")
# 同日多槽再进槽
from collections import Counter
per_day_A = Counter(x['ent'] for x in A + A_open)
mult = Counter(per_day_A.values())
print(f"A_ENTRY_DAYS days={len(per_day_A)} trades_per_day_hist={dict(sorted(mult.items()))} max_same_day={max(per_day_A.values()) if per_day_A else 0}")
print("A_ENTRY_DAY_LIST " + " ".join(f"{days[t]}:n={per_day_A[t]}" for t in sorted(per_day_A)))

def grp_stats(rets):
    a = np.asarray(rets, float)
    if len(a) == 0: return dict(n=0, mean=float('nan'), med=float('nan'), win=float('nan'), sd=float('nan'), sum=0.0)
    return dict(n=len(a), mean=float(a.mean()), med=float(np.median(a)),
                win=float(np.mean(a > 0)), sd=float(a.std(ddof=1)) if len(a) > 1 else float('nan'),
                sum=float(a.sum()))
def fmt(st): return f"n={st['n']} mean={st['mean']:+.4f} med={st['med']:+.4f} win={st['win']:.4f} sd={st['sd']:.4f} sum={st['sum']:+.4f}"
def line(lab, xs):
    st = grp_stats([x['r_net'] for x in xs])
    sh = float(np.mean([is_sh[x['stock']] for x in xs])) if xs else float('nan')
    print(f"{lab} {fmt(st)} sh_share={sh:.4f}")
    return st

print("== OVERALL (已平仓净收益, 逐笔等权) ==")
stA = line("A_first_reentry", A)
stB = line("B_baseline_same_entry_month", B)
stB2 = line("B2_baseline_burst_entry_day", B2)
stC = line("C_variant_nonfirst", C)
line("VARIANT_ALL", var['trades'])
line("BASELINE_ALL", base['trades'])
print(f"DIFF A_minus_B mean={stA['mean']-stB['mean']:+.4f} med={stA['med']-stB['med']:+.4f} win={stA['win']-stB['win']:+.4f}")
print(f"DIFF A_minus_B2 mean={stA['mean']-stB2['mean']:+.4f} med={stA['med']-stB2['med']:+.4f} win={stA['win']-stB2['win']:+.4f}")
print(f"DIFF A_minus_C mean={stA['mean']-stC['mean']:+.4f} med={stA['med']-stC['med']:+.4f} win={stA['win']-stC['win']:+.4f}")

# 首批笔等待/阻断结构
for k in ('wait_first', 'wait_last', 'idle_len', 'n_blocked'):
    a = np.array([x[k] for x in A + A_open], float)
    print(f"A_STRUCT {k} n={len(a)} mean={a.mean():.4f} median={np.median(a):.1f} p90={np.percentile(a,90):.1f} max={a.max():.0f} min={a.min():.0f}")

print("== BY_YEAR (入场年; B为同年月口径故仅A有笔的年份有B) ==")
for y in range(2021, 2027):
    for lab, xs in [('A', A), ('B', B), ('B2', B2), ('C', C)]:
        sub = [x for x in xs if yr(x['ent']) == y]
        if sub: line(f"YEAR {y} {lab}", sub)
        else: print(f"YEAR {y} {lab} n=0")
print("== 2024 vs NON2024 ==")
for lab, xs in [('A', A), ('B', B), ('B2', B2), ('C', C)]:
    line(f"Y2024 {lab}", [x for x in xs if yr(x['ent']) == 2024])
    line(f"NON2024 {lab}", [x for x in xs if yr(x['ent']) != 2024])

print("== BY_MONTH_A (首批笔入场年月, 附同月B) ==")
for m in months_A:
    a_m = [x for x in A if ym(x['ent']) == m]
    b_m = [x for x in B if ym(x['ent']) == m]
    sa, sb = grp_stats([x['r_net'] for x in a_m]), grp_stats([x['r_net'] for x in b_m])
    print(f"MONTH {m} A {fmt(sa)} | B {fmt(sb)} | A_minus_B_mean={sa['mean']-sb['mean']:+.4f}")

print("== A BY WAIT_FIRST bin 1,2,3,4,5+ (写死) ==")
def wait_bin(w): return str(w) if w <= 4 else "5+"
for b in ['1', '2', '3', '4', '5+']:
    sub = [x for x in A if wait_bin(x['wait_first']) == b]
    if sub: line(f"WAIT_FIRST {b}", sub)
    else: print(f"WAIT_FIRST {b} n=0")
print("== A BY N_BLOCKED bin 1,2,3+ (写死) ==")
for b, f in [('1', lambda x: x['n_blocked'] == 1), ('2', lambda x: x['n_blocked'] == 2),
             ('3+', lambda x: x['n_blocked'] >= 3)]:
    sub = [x for x in A if f(x)]
    if sub: line(f"N_BLOCKED {b}", sub)
    else: print(f"N_BLOCKED {b} n=0")
print("== A BY WAIT_LAST bin 1,2,3+ (写死) ==")
for b, f in [('1', lambda x: x['wait_last'] == 1), ('2', lambda x: x['wait_last'] == 2),
             ('3+', lambda x: x['wait_last'] >= 3)]:
    sub = [x for x in A if f(x)]
    if sub: line(f"WAIT_LAST {b}", sub)
    else: print(f"WAIT_LAST {b} n=0")

# 首批笔逐笔清单 (可核对)
print("== A_TRADE_LIST (入场日 股 槽 wait_first wait_last idle_len n_blocked 首阻断日 净收益) ==")
for x in sorted(A + A_open, key=lambda z: (z['ent'], z['slot'])):
    r = f"{x['r_net']:+.4f}" if 'r_net' in x else "open"
    print(f"A_TRADE {days[x['ent']]} {syms[x['stock']]} slot={x['slot']} wait_first={x['wait_first']} wait_last={x['wait_last']} idle_len={x['idle_len']} n_blocked={x['n_blocked']} first_blocked={days[x['first_blocked_day']]} r_net={r}")

print("TRIALS count=1 (本归因一项; 不改规则/不调参/不扫阈值; 笔间相关不作显著性断言)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
