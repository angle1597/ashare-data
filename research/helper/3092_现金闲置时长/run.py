#!/usr/bin/env python3
# 3092 爆发日跳过现金闲置时长分布: 空槽闲置区间/跳过后持续与再进槽等待/闲置槽日占比, 只归因不调参, formal_pass=0.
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



# ---------- 3092 现金闲置时长 (只归因: 记录不改变任何决策/RNG序) ----------
# 口径定义 (先写清):
# 槽日 = 8槽 x 窗口每个交易日 s..e (1431日), 以当日退出+入场处理完后的日终状态计:
#   日终 hold<0 记1个闲置槽日。闲置区间(spell)=某槽连续日终闲置的交易日串,
#   长度=日终闲置日数; 次日进槽则区间在进槽日前一日结束。窗口末仍闲置=右删失(长度为下界)。
# 爆发入场日 = 信号日 mask[t-1].sum()>20 的入场日 t (变体该日不进槽)。
# 被阻断槽(blocked) = 爆发入场日退出后空槽中、按基线规则本可进槽者:
#   free(槽号序)[:min(len(free), len(基线候选-已持仓))] (与基线 zip(free,pick) 填槽序一致)。
#   该槽当日记1个「爆发阻断闲置槽日」; 同日其余空槽本就无候选可填, 记「爆发日无候选可填」。
# 非爆发日闲置分: 无候选(cl=0) / 候选不足(0<cl<free, 槽序靠后未填)。
# 再进槽等待 = 被阻断槽下次实际进槽日 - 爆发入场日 (交易日); 它同时等于跳过后
#   该槽继续日终闲置的日数 (入场日当日已持仓不计闲置)。窗口内未再进槽=右删失。
# 成本不影响入场/离场决策 (cap不进任何判定), 故闲置分布与成本档无关; 脚本内跨成本档assert验证。
seeds = list(range(30))
cand = cand_lists(s, e); cand_v = cand_lists(s, e, skip_burst=True)
cand_vr = cand_lists(s, e, random=True, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
burst_entry = [t + 1 for t in burst_sig]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))} entry_days={days[burst_entry[0]]}..{days[burst_entry[-1]]}")

base = stats(seeds, 0.005, s, e, cand, P_coarse)
var = stats(seeds, 0.005, s, e, cand_v, P_coarse)
print(f"REPLICA baseline_med={base['med']:.4f} target=2.3811 variant_med={var['med']:.4f} target=2.7307")
assert abs(base['med'] - 2.3811) < 0.00005 and abs(var['med'] - 2.7307) < 0.00005, "replica failed, stop"
print(f"TERMS baseline med={base['med']:.4f} p10={base['p10']:.4f} p90={base['p90']:.4f} mean={base['terms'].mean():.4f} dd_med={base['dd']:.4f} trades_med={base['ntr']:.0f}")
print(f"TERMS variant  med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} mean={var['terms'].mean():.4f} dd_med={var['dd']:.4f} trades_med={var['ntr']:.0f}")
for cost in (0.0025, 0.005, 0.01):
    rb = base if cost == 0.005 else stats(seeds, cost, s, e, cand, P_coarse)
    rv = var if cost == 0.005 else stats(seeds, cost, s, e, cand_v, P_coarse)
    print(f"COST {cost:.4f} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} medians_diff={rv['med']-rb['med']:+.4f}")

def run_record(seed, cost, cands_actual, skip_burst):
    """与 run() 逐字相同的决策/RNG序, 仅多记录闲置区间/阻断事件/槽日分类。"""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1)
    spells = []          # (start_t, length_obs, censored, n_blocked_days, initial)
    events = []          # [burst_entry_t, slot, wait_or_None, pre_idle_days, spell_start]
    pending = {j: [] for j in range(K)}
    spell_start = [None]*K; spell_blocked = [0]*K; spell_first_blk = [None]*K
    cat = dict(burst_blocked=0, burst_unfillable=0, no_cand=0, cand_short=0)
    idle_by_year = {}; tot_by_year = {}; blocked_by_year = {}
    cash_share = []; blocked_cash_share = []
    free_on_burst = []; blocked_on_burst = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
        free = [j for j in range(K) if hold[j] < 0]
        held = set(h for h in hold if h >= 0)
        cl_base = [i for i in cand.get(t, []) if i not in held]
        is_burst = int(mask[t-1].sum()) > 20
        blocked = []
        if skip_burst and is_burst and t < e:
            blocked = free[:min(len(free), len(cl_base))]
            free_on_burst.append(len(free)); blocked_on_burst.append(len(blocked))
            for j in blocked:
                pre = (t - spell_start[j]) if spell_start[j] is not None else 0
                ev = [t, j, None, pre, spell_start[j] if spell_start[j] is not None else t]
                events.append(ev); pending[j].append(ev)
        elif t < e and t in cands_actual:
            cl = [i for i in cands_actual[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                    if spell_start[j] is not None:
                        spells.append((spell_start[j], t-spell_start[j], 0, spell_blocked[j],
                                       1 if spell_start[j] == s else 0, spell_first_blk[j]))
                        spell_start[j] = None; spell_blocked[j] = 0; spell_first_blk[j] = None
                    for ev in pending[j]:
                        ev[2] = t - ev[0]
                    pending[j] = []
        # 日终闲置分类
        y = days[t][:4]
        tot_by_year[y] = tot_by_year.get(y, 0) + K
        idle_now = [j for j in range(K) if hold[j] < 0]
        idle_by_year[y] = idle_by_year.get(y, 0) + len(idle_now)
        blocked_by_year[y] = blocked_by_year.get(y, 0) + len(blocked)
        for j in idle_now:
            if spell_start[j] is None:
                spell_start[j] = t; spell_blocked[j] = 0; spell_first_blk[j] = None
            if j in blocked:
                cat['burst_blocked'] += 1; spell_blocked[j] += 1
                if spell_first_blk[j] is None: spell_first_blk[j] = t - spell_start[j]
            elif is_burst and skip_burst:
                cat['burst_unfillable'] += 1
            elif len(cl_base) == 0:
                cat['no_cand'] += 1
            else:
                cat['cand_short'] += 1
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
        cash_share.append(float(sum(cap[j] for j in idle_now)/eq[t-s]) if eq[t-s] > 0 else 0.0)
        if blocked:
            blocked_cash_share.append(float(sum(cap[j] for j in blocked)/eq[t-s]))
    for j in range(K):
        if spell_start[j] is not None:
            spells.append((spell_start[j], e-spell_start[j]+1, 1, spell_blocked[j],
                           1 if spell_start[j] == s else 0, spell_first_blk[j]))
    return dict(term=float(eq[-1]), spells=spells, events=events, cat=cat,
                idle_by_year=idle_by_year, tot_by_year=tot_by_year,
                blocked_by_year=blocked_by_year, cash_share=np.array(cash_share),
                blocked_cash_share=np.array(blocked_cash_share),
                free_on_burst=free_on_burst, blocked_on_burst=blocked_on_burst)

rec_v = [run_record(sd, 0.005, cand_v, True) for sd in seeds]
rec_b = [run_record(sd, 0.005, cand, False) for sd in seeds]
assert all(abs(rec_v[i]['term']-var['terms'][i]) < 1e-12 for i in range(30)), "record variant path diverged"
assert all(abs(rec_b[i]['term']-base['terms'][i]) < 1e-12 for i in range(30)), "record baseline path diverged"
print("RECORD_CHECK instrumented terminals == engine terminals for all 30 seeds, both arms (exact)")
# 闲置与成本无关: 0.25%/1% 下逐种子闲置签名须与0.5%一致
for cost in (0.0025, 0.01):
    for sd in seeds:
        r = run_record(sd, cost, cand_v, True)
        assert r['cat'] == rec_v[sd]['cat'] and len(r['spells']) == len(rec_v[sd]['spells']) \
            and [ev[2] for ev in r['events']] == [ev[2] for ev in rec_v[sd]['events']]
print("COST_INVARIANCE idle signature identical at cost 0.25%/0.5%/1% for all 30 seeds (decisions do not depend on cap)")

def q(a, p): return float(np.percentile(a, p))
def dist_line(lab, a):
    a = np.asarray(a, float)
    print(f"{lab} n={len(a)} mean={a.mean():.4f} median={np.median(a):.4f} p75={q(a,75):.4f} p90={q(a,90):.4f} p99={q(a,99):.4f} max={a.max():.0f} min={a.min():.0f}")

TOTAL_SLOTDAYS = 30*8*(e-s+1)
for lab, rec in [('variant', rec_v), ('baseline', rec_b)]:
    idle_tot = sum(sum(r['idle_by_year'].values()) for r in rec)
    cats = {k: sum(r['cat'][k] for r in rec) for k in rec[0]['cat']}
    per_seed_share = np.array([sum(r['idle_by_year'].values())/(8*(e-s+1)) for r in rec])
    print(f"IDLE_TOTAL {lab} idle_slotdays={idle_tot} total_slotdays={TOTAL_SLOTDAYS} idle_share={idle_tot/TOTAL_SLOTDAYS:.4f} "
          f"per_seed_idle_share median={np.median(per_seed_share):.4f} p10={q(per_seed_share,10):.4f} p90={q(per_seed_share,90):.4f} "
          f"cat={cats} cat_share_of_idle={ {k: round(v/idle_tot,4) for k,v in cats.items()} }")
    sp = [x for r in rec for x in r['spells']]
    done = [x[1] for x in sp if not x[2]]; cens = [x for x in sp if x[2]]
    print(f"SPELLS {lab} n_spells={len(sp)} completed={len(done)} censored_at_end={len(cens)} initial_spells={sum(x[4] for x in sp)} "
          f"spells_per_seed_median={np.median([len(r['spells']) for r in rec]):.1f}")
    dist_line(f"SPELL_LEN_COMPLETED {lab}", done)
    print(f"SPELL_LEN_COMPLETED {lab} share_len1={float((np.array(done)==1).mean()):.4f} share_le2={float((np.array(done)<=2).mean()):.4f} "
          f"share_le5={float((np.array(done)<=5).mean()):.4f} share_gt10={float((np.array(done)>10).mean()):.4f} share_gt20={float((np.array(done)>20).mean()):.4f}")
    cs = np.concatenate([r['cash_share'] for r in rec])
    print(f"CASH_SHARE {lab} daily_idle_cap_over_equity mean={cs.mean():.4f} median={np.median(cs):.4f} p90={q(cs,90):.4f} max={cs.max():.4f} share_days_any_idle={float((cs>0).mean()):.4f} share_days_all_cash={float((cs>=0.9999).mean()):.4f}")

# ---- 变体: 被阻断事件 / 再进槽等待 / 含阻断区间 ----
ev_all = [ev for r in rec_v for ev in r['events']]
waits = [ev[2] for ev in ev_all if ev[2] is not None]
cens_ev = [ev for ev in ev_all if ev[2] is None]
per_seed_ev = np.array([len(r['events']) for r in rec_v])
print(f"BLOCKED_EVENTS total={len(ev_all)} per_seed median={np.median(per_seed_ev):.1f} min={per_seed_ev.min()} max={per_seed_ev.max()} "
      f"burst_entry_days={len(burst_entry)} blocked_slotdays={sum(r['cat']['burst_blocked'] for r in rec_v)} "
      f"share_of_total_slotdays={sum(r['cat']['burst_blocked'] for r in rec_v)/TOTAL_SLOTDAYS:.4f} "
      f"share_of_idle_slotdays={sum(r['cat']['burst_blocked'] for r in rec_v)/sum(sum(r['idle_by_year'].values()) for r in rec_v):.4f}")
fb = np.array([x for r in rec_v for x in r['free_on_burst']]); bb = np.array([x for r in rec_v for x in r['blocked_on_burst']])
print(f"BURST_DAY_STATE seed_days={len(fb)} free_slots median={np.median(fb):.1f} mean={fb.mean():.4f} share_zero_free={float((fb==0).mean()):.4f} "
      f"blocked_slots median={np.median(bb):.1f} mean={bb.mean():.4f} share_day_any_blocked={float((bb>0).mean()):.4f}")
dist_line("REENTRY_WAIT completed_events", waits)
wa = np.array(waits, float)
print(f"REENTRY_WAIT share_wait1={float((wa==1).mean()):.4f} share_le2={float((wa<=2).mean()):.4f} share_le5={float((wa<=5).mean()):.4f} "
      f"share_gt10={float((wa>10).mean()):.4f} share_gt20={float((wa>20).mean()):.4f} censored_events={len(cens_ev)} "
      f"censored_lower_bound_waits={[int(e-ev[0]+1) for ev in cens_ev]}")
bins = [(1,1),(2,2),(3,3),(4,4),(5,5),(6,10),(11,20),(21,10**9)]
print("REENTRY_WAIT_HIST " + " ".join(f"{a}-{b if b<10**9 else '+'}:{int(((wa>=a)&(wa<=b)).sum())}({float(((wa>=a)&(wa<=b)).mean()):.4f})" for a,b in bins))
dist_line("ALREADY_IDLE_DAYS before_each_blocked_event_incl_earlier_blocked_days", [ev[3] for ev in ev_all])
dist_line("FIRST_BLOCKED_OFFSET days_idle_before_first_blocked_day_of_spell", [x[5] for x in [y for r in rec_v for y in r['spells']] if x[3]>0])
sp_v = [x for r in rec_v for x in r['spells']]
sp_blk = [x for x in sp_v if x[3] > 0]; sp_blk_done = [x[1] for x in sp_blk if not x[2]]
sp_noblk_done = [x[1] for x in sp_v if x[3] == 0 and not x[2]]
print(f"SPELLS_WITH_BLOCKED n={len(sp_blk)} completed={len(sp_blk_done)} censored={len(sp_blk)-len(sp_blk_done)} "
      f"blocked_days_per_such_spell median={np.median([x[3] for x in sp_blk]):.1f} max={max(x[3] for x in sp_blk)} "
      f"share_of_variant_spells={len(sp_blk)/len(sp_v):.4f}")
dist_line("SPELL_LEN with_blocked_completed", sp_blk_done)
dist_line("SPELL_LEN without_blocked_completed_variant", sp_noblk_done)
bcs = np.concatenate([r['blocked_cash_share'] for r in rec_v])
print(f"BLOCKED_CASH_SHARE on_burst_days_with_blocked seed_days={len(bcs)} blocked_cap_over_equity mean={bcs.mean():.4f} median={np.median(bcs):.4f} p90={q(bcs,90):.4f} max={bcs.max():.4f} share_eq1={float((bcs>=0.9999).mean()):.4f} share_ge0.5={float((bcs>=0.5).mean()):.4f}")
# 阻断事件的后续闲置槽日归因: 每个完成事件的wait即其后闲置日数(含阻断日), 但同区间多事件重叠, 不可加总;
# 不重叠口径 = 含阻断区间的总闲置日数 (含阻断前已闲置日)
blk_spell_days = sum(x[1] for x in sp_blk)
print(f"BLOCKED_SPELL_NONBLOCKED_DAYS total={blk_spell_days - sum(x[3] for x in sp_blk)} (含阻断区间内非阻断闲置日, 对比阻断日2593量级)")
print(f"BLOCKED_SPELL_IDLE_DAYS total_obs={blk_spell_days} share_of_variant_idle={blk_spell_days/sum(sum(r['idle_by_year'].values()) for r in rec_v):.4f} "
      f"note=includes_pre_block_idle_and_censored_lower_bounds; event_waits_overlap_within_spell_not_additive")

# ---- 逐年 ----
for y in range(2021, 2027):
    ys = str(y)
    row = {}
    for lab, rec in [('variant', rec_v), ('baseline', rec_b)]:
        tot = sum(r['tot_by_year'].get(ys, 0) for r in rec)
        idl = sum(r['idle_by_year'].get(ys, 0) for r in rec)
        blk = sum(r['blocked_by_year'].get(ys, 0) for r in rec)
        row[lab] = (tot, idl, blk)
    ev_y = [ev for ev in ev_all if days[ev[0]][:4] == ys]
    w_y = [ev[2] for ev in ev_y if ev[2] is not None]
    nb = sum(1 for t in burst_sig if days[t][:4] == ys)
    print(f"YEAR_IDLE {y} burst_sig_days={nb} variant_idle={row['variant'][1]}/{row['variant'][0]} share={row['variant'][1]/row['variant'][0]:.4f} "
          f"baseline_idle={row['baseline'][1]}/{row['baseline'][0]} share={row['baseline'][1]/row['baseline'][0]:.4f} "
          f"blocked_slotdays={row['variant'][2]} blocked_share_of_variant_idle={(row['variant'][2]/row['variant'][1] if row['variant'][1] else 0):.4f} "
          f"events={len(ev_y)} wait_median={(f'{np.median(w_y):.1f}' if w_y else 'na')} wait_p90={(f'{q(w_y,90):.1f}' if w_y else 'na')} wait_max={(max(w_y) if w_y else 'na')} censored={len(ev_y)-len(w_y)}")

# ---- 固定表头所需对照数 (与3086同口径重算, 供report复制) ----
def seg(a, b, skip=False, random=False):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, random=random, skip_burst=skip), P_coarse), ss, ee

for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
    rb, _, _ = seg(a, b); rv, _, _ = seg(a, b, skip=True)
    print(f"SEG {lab} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} variant_p10={rv['p10']:.4f} variant_p90={rv['p90']:.4f} variant_dd={rv['dd']:.4f}")

ew = np.zeros(T)
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
years_v = {}
for y in range(2021, 2027):
    rb, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    rv, _, _ = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30', skip=True)
    years_v[y] = rv
    en = float(np.prod(1+ew[ss:ee+1])); nb = sum(1 for t in burst_sig if days[t][:4] == str(y))
    print(f"YEAR {y} {days[ss]}..{days[ee]} burst_sig_days={nb} baseline_med={rb['med']:.4f} variant_med={rv['med']:.4f} variant_p10={rv['p10']:.4f} variant_p90={rv['p90']:.4f} variant_dd={rv['dd']:.4f} ew_elig_coarse={en:.4f}")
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

print("TRIALS configs=1 (3071冻结规则的闲置归因); no threshold scan, no parameter tuning, all reported")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
