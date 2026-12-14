#!/usr/bin/env python3
"""3112 种子终值方差时段分解 (只归因): paper only. 引擎/30种子口径逐字复用3107 (其余不变: 爆发跳过, 8槽持10日成本0.5%). 本项只算30种子逐年log净值增量的跨种子方差与终值log方差的协方差分解贡献, 不选种子不调参.
3112定义 (写死, 全报): 净值序列=3107 run_track 的 eq (日终8槽市值和, eq[t-s], 起始1.0, 终值eq[-1]);
年增量_y = log(该年窗口内末个交易日净值) - log(上年末净值), 首年2021从1.0起 (log1.0=0);
2026年窗口止于2026-11-30, 其"年末"为该日 (非完整自然年). 六年增量和恒等于log终值.
跨种子方差/协方差用样本口径 ddof=1 (同3107 logterm_sd). 逐年贡献=Var_y+Cov(y,其他年合计)=Cov(y,log终值),
份额=贡献/Var(log终值); Var(sum)=sum Var_y+2*sum_{y<z}Cov(y,z) 恒等式核对. 只归因不选种子.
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


# ---------- 3112: 复现3107关键数 (assert不过即停) + 逐年log增量方差分解 (只归因) ----------
from collections import Counter
def yr(t): return int(days[t][:4])
def stats_rets(rets):
    a=np.asarray(rets,float)
    if len(a)==0: return dict(n=0,mean=float('nan'),med=float('nan'),win=float('nan'),sd=float('nan'),sum=0.0)
    return dict(n=len(a),mean=float(a.mean()),med=float(np.median(a)),win=float(np.mean(a>0)),
                sd=float(a.std(ddof=1)) if len(a)>1 else float('nan'),sum=float(a.sum()))
def pctiles(a):
    a=np.asarray(a,float); n=len(a)
    return np.array([100.0*((a<v).sum()+0.5*(a==v).sum())/n for v in a])
def avg_rank(a):
    a=np.asarray(a,float)
    return np.array([(a<v).sum()+( (a==v).sum()+1)/2.0 for v in a])
def pearson(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    return float(np.corrcoef(x,y)[0,1])
def spearman(x,y):
    return pearson(avg_rank(x),avg_rank(y))

var_det=run_track(cand_v,skip_burst=True)  # seed=None 字典序
A_det=[x for x in var_det['trades'] if x['first_reentry']]
A_det_open=[x for x in var_det['open_pos'] if x['first_reentry']]
st_det=stats_rets([x['r_net'] for x in A_det])
print(f"DET term={var_det['term']:.4f} A_closed={len(A_det)} A_open={len(A_det_open)} A_mean={st_det['mean']:+.4f} A_med={st_det['med']:+.4f} A_win={st_det['win']:.4f} A_sd={st_det['sd']:.4f} A_sum={st_det['sum']:+.4f} closed_all={len(var_det['trades'])}")
print("DET targets term=2.3442 A_closed=31 A_mean=+0.0230 A_med=-0.0029 (3107 output)")
assert abs(var_det['term']-2.3442)<0.00005 and len(A_det)==31 and abs(st_det['mean']-0.0230)<0.00005 and abs(st_det['med']-(-0.0029))<0.00005, "det replica failed, stop"
print("REPLICA_OK det term/A n/mean/median")

rows=[]; eqs=[]
for sd in range(30):
    r=run_track(cand_v,skip_burst=True,seed=sd)
    A=[x for x in r['trades'] if x['first_reentry']]
    Ao=[x for x in r['open_pos'] if x['first_reentry']]
    st=stats_rets([x['r_net'] for x in A])
    rows.append(dict(seed=sd,term=r['term'],n=len(A),n_open=len(Ao),mean=st['mean'],med=st['med'],
                     sum=st['sum'],closed_all=len(r['trades'])))
    eqs.append(np.asarray(r['eq'],float))
terms=np.array([r['term'] for r in rows]); sums=np.array([r['sum'] for r in rows])
means=np.array([r['mean'] for r in rows]); ns=np.array([r['n'] for r in rows],float)
closed=np.array([r['closed_all'] for r in rows],float)
print(f"RANDOM30 term_median={np.median(terms):.4f} target=2.7307 A_sum_median={np.median(sums):+.4f} A_mean_median={np.median(means):+.4f} A_n_median={np.median(ns):.4f} closed_all_median={np.median(closed):.4f}")
assert abs(np.median(terms)-2.7307)<0.00005, "random30 term median replica failed, stop"
spot={0:(2.1677,0.1886),2:(4.1124,0.2285),16:(1.6762,0.1864),17:(1.9507,-0.1838),29:(2.4442,0.6487)}
for sd,(tt,ss) in spot.items():
    assert abs(rows[sd]['term']-tt)<0.00005 and abs(rows[sd]['sum']-ss)<0.00005, f"seed{sd} replica failed, stop"
print("REPLICA_OK random30 term median + spot seeds 0/2/16/17/29 term/A_sum")

# 3107关键数复现: 终值分位 vs 首批sum分位相关 +0.0554; Top5-Bottom5量级占比 0.0279 等 (以3107 output.txt为准)
p_term=pctiles(terms); p_sum=pctiles(sums)
corr_pct=pearson(p_term,p_sum)
order=np.argsort(terms); bot=order[:5]; top=order[-5:][::-1]
logdiff=np.log(terms[top]).mean()-np.log(terms[bot]).mean()
ratio=((sums[top].mean()-sums[bot].mean())/8.0)/logdiff
print(f"REPLICA3107 corr_term_pct_A_sum_pct={corr_pct:+.4f} target=+0.0554 spearman={spearman(p_term,p_sum):+.4f}")
print(f"REPLICA3107 TOP5 seeds={','.join(str(rows[i]['seed']) for i in top)} BOTTOM5 seeds={','.join(str(rows[i]['seed']) for i in bot)} logterm_mean_diff={logdiff:+.4f} target=+0.6675 A_sum_mean_diff={sums[top].mean()-sums[bot].mean():+.4f} target=+0.1489 ratio_over8_to_logdiff={ratio:+.4f} target=+0.0279")
print(f"REPLICA3107 term_min={terms.min():.4f} term_max={terms.max():.4f} logterm_sd={np.log(terms).std(ddof=1):.4f} target_sd=0.2299 A_sum_pct_mean_top5={p_sum[top].mean():.4f} target=37.6667 A_sum_pct_mean_bottom5={p_sum[bot].mean():.4f} target=25.6667")
assert abs(corr_pct-0.0554)<0.00005 and abs(spearman(p_term,p_sum)-0.0554)<0.00005, "3107 corr replica failed, stop"
assert abs(logdiff-0.6675)<0.00005 and abs(ratio-0.0279)<0.00005, "3107 top-bottom magnitude replica failed, stop"
assert abs(np.log(terms).std(ddof=1)-0.2299)<0.00005 and abs(p_sum[top].mean()-37.6667)<0.00005 and abs(p_sum[bot].mean()-25.6667)<0.00005, "3107 sd/pct replica failed, stop"
print("REPLICA_OK 3107 corr +0.0554 / ratio 0.0279 / logdiff +0.6675 / logterm_sd 0.2299 / Top5-Bottom5 A_sum_pct means")

# ---------- 逐年log净值增量 ----------
# 净值序列口径复用3107: run_track eq = 日终8槽市值和 (持仓按粗复权价比计价, 空槽为现金cap), eq[t-s], 起始1.0, term=eq[-1].
years=list(range(2021,2027))
year_end_idx=[]; year_end_date=[]
for Y in years:
    tt=[t for t in range(s,e+1) if yr(t)==Y]
    assert tt, f"no trading day in {Y}"
    year_end_idx.append(tt[-1]); year_end_date.append(days[tt[-1]])
print("YEAR_END " + " ".join(f"{Y}={d}" for Y,d in zip(years,year_end_date)) + " note=2026止于窗口末2026-11-30非完整自然年; 首年2021从1.0起")
# 每种子年末净值 (30 x 6), 年增量 = log年末 - log上年末 (首年上年末=1.0)
eq_year_end=np.array([[eqs[i][t-s] for t in year_end_idx] for i in range(30)])  # 30x6
assert np.all(eq_year_end>0)
log_ye=np.log(eq_year_end)
prev=np.column_stack([np.zeros(30), log_ye[:,:-1]])  # log(1.0)=0
inc=log_ye-prev  # 30x6 逐年log增量
logterm=np.log(terms)
assert np.max(np.abs(inc.sum(axis=1)-logterm))<1e-9, "year increments do not sum to log term, stop"
assert np.max(np.abs(eq_year_end[:,-1]-terms))<1e-12, "2026 year-end eq != term, stop"
print(f"IDENTITY_CHECK max|sum_year_inc-logterm|={np.max(np.abs(inc.sum(axis=1)-logterm)):.3e} (六年增量和=log终值)")

print("== PER-SEED YEARLY LOG INCREMENTS (行=种子, 列=年增量; logterm=六年和) ==")
for i in range(30):
    print(f"SEED {i} term={terms[i]:.4f} logterm={logterm[i]:+.4f} " +
          " ".join(f"inc{Y}={inc[i,j]:+.4f}" for j,Y in enumerate(years)) +
          " " + " ".join(f"eq{Y}end={eq_year_end[i,j]:.4f}" for j,Y in enumerate(years)))

print("== YEARLY CROSS-SEED STATS (30种子, 方差/协方差样本口径ddof=1) ==")
var_y=inc.var(axis=0,ddof=1); sd_y=inc.std(axis=0,ddof=1)
for j,Y in enumerate(years):
    a=inc[:,j]
    print(f"YEAR {Y} end={year_end_date[j]} mean={a.mean():+.4f} median={np.median(a):+.4f} var={var_y[j]:.6f} sd={sd_y[j]:.4f} min={a.min():+.4f} max={a.max():+.4f} range={a.max()-a.min():.4f} min_seed={int(np.argmin(a))} max_seed={int(np.argmax(a))}")
print(f"LOGTERM mean={logterm.mean():+.4f} median={np.median(logterm):+.4f} var={logterm.var(ddof=1):.6f} sd={logterm.std(ddof=1):.4f} min={logterm.min():+.4f} max={logterm.max():+.4f} range={logterm.max()-logterm.min():.4f}")

# ---------- 协方差分解 ----------
C=np.cov(inc,rowvar=False,ddof=1)  # 6x6
var_total=float(logterm.var(ddof=1))
sum_var=float(var_y.sum())
pair_cov_sum=float(sum(C[a,b] for a in range(6) for b in range(a+1,6)))
print("== COVARIANCE MATRIX (ddof=1, 行列=2021..2026) ==")
for a,Y in enumerate(years):
    print(f"COVROW {Y} " + " ".join(f"{C[a,b]:+.6f}" for b in range(6)))
print(f"DECOMP Var_logterm={var_total:.6f} sum_Var_y={sum_var:.6f} sum_pairwise_Cov={pair_cov_sum:+.6f} two_sum_pairwise_Cov={2*pair_cov_sum:+.6f} sum_Var_plus_2sumCov={sum_var+2*pair_cov_sum:.6f} diff_vs_Var={sum_var+2*pair_cov_sum-var_total:+.3e}")
assert abs(sum_var+2*pair_cov_sum-var_total)<1e-9, "variance decomposition identity failed, stop"
# 逐年贡献 = Var_y + Cov(y, 其他年合计) = Cov(y, logterm); 份额 = 贡献/Var_total
contrib=np.array([C[j,j]+sum(C[j,k] for k in range(6) if k!=j) for j in range(6)])
cov_other=np.array([sum(C[j,k] for k in range(6) if k!=j) for j in range(6)])
share=contrib/var_total
assert abs(contrib.sum()-var_total)<1e-9 and abs(share.sum()-1.0)<1e-9, "contribution sum identity failed, stop"
print("== PER-YEAR CONTRIBUTION contrib=Var_y+Cov(y,其他年合计)=Cov(y,logterm), share=contrib/Var_logterm ==")
for j,Y in enumerate(years):
    print(f"CONTRIB {Y} var_y={var_y[j]:.6f} var_share_alone={var_y[j]/var_total:+.4f} cov_with_other_years={cov_other[j]:+.6f} contrib={contrib[j]:+.6f} share={share[j]:+.4f} share_pct={100*share[j]:+.2f}")
rank=np.argsort(-share)
print("RANK_BY_SHARE " + " > ".join(f"{years[j]}({share[j]:+.4f})" for j in rank))
print(f"DOMINANT_YEAR {years[int(rank[0])]} share={share[rank[0]]:+.4f} second={years[int(rank[1])]} share={share[rank[1]]:+.4f} top2_share_sum={share[rank[0]]+share[rank[1]]:+.4f}")
neg=[years[j] for j in range(6) if share[j]<0]
print(f"NEGATIVE_SHARE_YEARS {','.join(str(y) for y in neg) if neg else 'none'}")
# 逐年增量与log终值相关 (描述性, 与贡献同源: contrib=corr*sd_y*sd_total)
for j,Y in enumerate(years):
    print(f"CORR_YEAR_LOGTERM {Y} pearson={pearson(inc[:,j],logterm):+.4f} spearman={spearman(inc[:,j],logterm):+.4f}")
# 相邻年/跨年相关概览 (描述性)
print("== YEAR-YEAR CORRELATIONS (pearson, 描述性) ==")
for a in range(6):
    print(f"CORROW {years[a]} " + " ".join(f"{pearson(inc[:,a],inc[:,b]):+.4f}" for b in range(6)))

print("NOTE 30路径共用同一价格历史与同一爆发簇, 高度重叠非独立; 分解只量化同一历史上换选股的时段归因, 不作显著性断言, 不选种子不调参; 2026为截至2026-11-30的部分年")
print("TRIALS count=1 (本归因一项; 不改规则/不调参/不扫阈值/不选种子)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
