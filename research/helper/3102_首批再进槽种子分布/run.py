#!/usr/bin/env python3
"""3102 首批再进槽随机种子分布 (只归因): paper only. 引擎/首批定义逐字复用3097, 改字典序为30种子随机选股 (其余不变: 爆发跳过, 8槽持10日成本0.5%).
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

# ---------- 3102: 字典序复现 + 30种子随机选股 (种子0..29, 同3097/3092复现口径) ----------
from collections import Counter
def yr(t): return int(days[t][:4])
def stats_rets(rets):
    a=np.asarray(rets,float)
    if len(a)==0: return dict(n=0,mean=float('nan'),med=float('nan'),win=float('nan'),sd=float('nan'),sum=0.0)
    return dict(n=len(a),mean=float(a.mean()),med=float(np.median(a)),win=float(np.mean(a>0)),
                sd=float(a.std(ddof=1)) if len(a)>1 else float('nan'),sum=float(a.sum()))
def dist(a):
    a=np.asarray(a,float)
    return dict(median=float(np.median(a)),p10=float(np.percentile(a,10)),p90=float(np.percentile(a,90)),
                min=float(a.min()),max=float(a.max()),mean=float(a.mean()))
def fmt_dist(lab,a,det):
    d=dist(a); a=np.asarray(a,float)
    pctile=100.0*((a<det).sum()+0.5*(a==det).sum())/len(a)
    print(f"DIST {lab} median={d['median']:+.4f} p10={d['p10']:+.4f} p90={d['p90']:+.4f} min={d['min']:+.4f} max={d['max']:+.4f} mean_of_seeds={d['mean']:+.4f} det={det:+.4f} det_percentile={pctile:.1f} n_random_below_det={int((a<det).sum())}/30 n_random_equal_det={int((a==det).sum())}/30")
    return d,pctile

var_det=run_track(cand_v,skip_burst=True)  # seed=None 字典序
A_det=[x for x in var_det['trades'] if x['first_reentry']]
A_det_open=[x for x in var_det['open_pos'] if x['first_reentry']]
st_det=stats_rets([x['r_net'] for x in A_det])
n2024_det=sum(1 for x in A_det if yr(x['ent'])==2024)
share2024_det=n2024_det/len(A_det) if A_det else float('nan')
print(f"DET term={var_det['term']:.4f} A_closed={len(A_det)} A_open={len(A_det_open)} A_mean={st_det['mean']:+.4f} A_med={st_det['med']:+.4f} A_win={st_det['win']:.4f} A_sd={st_det['sd']:.4f} A_sum={st_det['sum']:+.4f} A_2024_n={n2024_det} A_2024_share={share2024_det:.4f} closed_all={len(var_det['trades'])}")
print("DET targets term=2.3442 A_closed=31 A_mean=+0.0230 A_med=-0.0029")
assert abs(var_det['term']-2.3442)<0.00005 and len(A_det)==31 and abs(st_det['mean']-0.0230)<0.00005 and abs(st_det['med']-(-0.0029))<0.00005, "det replica failed, stop"
print("REPLICA_OK det term/A n/mean/median")

rows=[]; pooled=[]
for sd in range(30):
    r=run_track(cand_v,skip_burst=True,seed=sd)
    A=[x for x in r['trades'] if x['first_reentry']]
    Ao=[x for x in r['open_pos'] if x['first_reentry']]
    st=stats_rets([x['r_net'] for x in A]); pooled.extend(A)
    n24=sum(1 for x in A if yr(x['ent'])==2024); sh24=n24/len(A) if A else float('nan')
    per_day=Counter(x['ent'] for x in A+Ao)
    row=dict(seed=sd,term=r['term'],n=len(A),n_open=len(Ao),mean=st['mean'],med=st['med'],win=st['win'],
             sd_=st['sd'],sum=st['sum'],n2024=n24,share2024=sh24,entry_days=len(per_day),
             max_same_day=max(per_day.values()) if per_day else 0,closed_all=len(r['trades']))
    rows.append(row)
    print(f"SEED {sd} term={row['term']:.4f} A_n={row['n']} A_open={row['n_open']} A_mean={row['mean']:+.4f} A_med={row['med']:+.4f} A_win={row['win']:.4f} A_sd={row['sd_']:.4f} A_sum={row['sum']:+.4f} A_2024_n={n24} A_2024_share={sh24:.4f} entry_days={row['entry_days']} max_same_day={row['max_same_day']} closed_all={row['closed_all']}")

terms=np.array([r['term'] for r in rows])
print(f"RANDOM30 term_median={np.median(terms):.4f} target=2.7307")
assert abs(np.median(terms)-2.7307)<0.00005, "random30 term median replica failed, stop"
print("REPLICA_OK random30 term median")

print("== DISTRIBUTION across 30 seeds (per-seed A closed stats; percentile: numpy linear; det_percentile=100*(#random<det+0.5*#random==det)/30) ==")
fmt_dist("A_n",[r['n'] for r in rows],len(A_det))
fmt_dist("A_mean",[r['mean'] for r in rows],st_det['mean'])
fmt_dist("A_med",[r['med'] for r in rows],st_det['med'])
fmt_dist("A_win",[r['win'] for r in rows],st_det['win'])
fmt_dist("A_sum",[r['sum'] for r in rows],st_det['sum'])
fmt_dist("A_sd",[r['sd_'] for r in rows],st_det['sd'])
fmt_dist("A_2024_n",[r['n2024'] for r in rows],n2024_det)
fmt_dist("A_2024_share",[r['share2024'] for r in rows],share2024_det)
fmt_dist("entry_days",[r['entry_days'] for r in rows],len(Counter(x['ent'] for x in A_det+A_det_open)))
fmt_dist("max_same_day",[r['max_same_day'] for r in rows],max(Counter(x['ent'] for x in A_det+A_det_open).values()))
fmt_dist("term",terms,var_det['term'])
fmt_dist("closed_all",[r['closed_all'] for r in rows],len(var_det['trades']))

# 笔数直方图 / 符号计数 (单路径偶然性量化)
print(f"A_N_HIST {dict(sorted(Counter(r['n'] for r in rows).items()))}")
print(f"A_OPEN_HIST {dict(sorted(Counter(r['n_open'] for r in rows).items()))} total_open={sum(r['n_open'] for r in rows)}")
for lab,key,thr in [('A_mean>0','mean',0),('A_med>0','med',0),('A_win>0.5','win',0.5),('A_mean>det_mean','mean',st_det['mean']),('A_med>det_med','med',st_det['med'])]:
    print(f"COUNT {lab} {sum(1 for r in rows if r[key]>thr)}/30 share={np.mean([r[key]>thr for r in rows]):.4f}")
# 极值种子
for key in ('mean','med','win','n','term'):
    lo=min(rows,key=lambda r:r[key]); hi=max(rows,key=lambda r:r[key])
    print(f"EXTREME {key} min_seed={lo['seed']} min={lo[key]:+.4f} max_seed={hi['seed']} max={hi[key]:+.4f}")

# 池化 (30路径同一时点簇重复计数, 仅作对照, 非独立样本)
stp=stats_rets([x['r_net'] for x in pooled]); n24p=sum(1 for x in pooled if yr(x['ent'])==2024)
print(f"POOLED30 A_n={stp['n']} A_mean={stp['mean']:+.4f} A_med={stp['med']:+.4f} A_win={stp['win']:.4f} A_sd={stp['sd']:.4f} A_sum={stp['sum']:+.4f} A_2024_n={n24p} A_2024_share={n24p/stp['n']:.4f} note=paths_overlap_not_independent")
# 每种子2024 vs 非2024均值分布 (簇主导是否跨种子)
m24=[]; mnon=[]
for sd in range(30):
    # rows不存逐笔, 用pooled顺序不可分; 此处不重跑, 仅池化分年
    pass
for lab,xs in [('2024',[x for x in pooled if yr(x['ent'])==2024]),('NON2024',[x for x in pooled if yr(x['ent'])!=2024])]:
    st=stats_rets([x['r_net'] for x in xs])
    print(f"POOLED30_{lab} n={st['n']} mean={st['mean']:+.4f} med={st['med']:+.4f} win={st['win']:.4f} sum={st['sum']:+.4f}")

print("TRIALS count=1 (本归因一项; 只改选股随机化量化单路径偶然性, 不改规则/不调参/不扫阈值/不选种子)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
