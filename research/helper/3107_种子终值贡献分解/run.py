#!/usr/bin/env python3
"""3107 首批再进槽种子终值贡献分解 (只归因): paper only. 引擎/首批定义/30种子随机选股逐字复用3102 (其余不变: 爆发跳过, 8槽持10日成本0.5%). 本项只算30种子终值与首批sum/均值的分位与相关, 不选种子不改规则.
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


# ---------- 3107: 复现先行 (3102口径) + 30种子终值 vs 首批sum/均值分位与相关 (只归因) ----------
# 分位定义写死: pct(x_i)=100*(#{x_j<x_i}+0.5*#{x_j==x_i})/30 (同3102字典序分位口径), 全程一致.
# Spearman = 平均秩的Pearson; 因pct是平均秩的仿射变换, pct间Pearson恒等于Spearman (同一证据, 非两份).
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
print("DET targets term=2.3442 A_closed=31 A_mean=+0.0230 A_med=-0.0029 (3102 output)")
assert abs(var_det['term']-2.3442)<0.00005 and len(A_det)==31 and abs(st_det['mean']-0.0230)<0.00005 and abs(st_det['med']-(-0.0029))<0.00005, "det replica failed, stop"
print("REPLICA_OK det term/A n/mean/median")

rows=[]
for sd in range(30):
    r=run_track(cand_v,skip_burst=True,seed=sd)
    A=[x for x in r['trades'] if x['first_reentry']]
    Ao=[x for x in r['open_pos'] if x['first_reentry']]
    st=stats_rets([x['r_net'] for x in A])
    rows.append(dict(seed=sd,term=r['term'],n=len(A),n_open=len(Ao),mean=st['mean'],med=st['med'],
                     sum=st['sum'],closed_all=len(r['trades'])))
terms=np.array([r['term'] for r in rows]); sums=np.array([r['sum'] for r in rows])
means=np.array([r['mean'] for r in rows]); ns=np.array([r['n'] for r in rows],float)
closed=np.array([r['closed_all'] for r in rows],float)
print(f"RANDOM30 term_median={np.median(terms):.4f} target=2.7307 A_sum_median={np.median(sums):+.4f} A_mean_median={np.median(means):+.4f} A_n_median={np.median(ns):.4f} closed_all_median={np.median(closed):.4f}")
assert abs(np.median(terms)-2.7307)<0.00005, "random30 term median replica failed, stop"
# 3102逐种子终值/sum抽查 (首/中/末及极值种子, 以3102 output为准)
spot={0:(2.1677,0.1886),2:(4.1124,0.2285),16:(1.6762,0.1864),17:(1.9507,-0.1838),29:(2.4442,0.6487)}
for sd,(tt,ss) in spot.items():
    assert abs(rows[sd]['term']-tt)<0.00005 and abs(rows[sd]['sum']-ss)<0.00005, f"seed{sd} replica failed, stop"
print("REPLICA_OK random30 term median + spot seeds 0/2/16/17/29 term/A_sum")

p_term=pctiles(terms); p_sum=pctiles(sums); p_mean=pctiles(means); p_n=pctiles(ns)
print("== PER-SEED (pct=100*(#less+0.5*#equal)/30, 写死全程一致) ==")
for i,r in enumerate(rows):
    print(f"SEED {r['seed']} term={r['term']:.4f} term_pct={p_term[i]:.4f} A_sum={r['sum']:+.4f} A_sum_pct={p_sum[i]:.4f} A_mean={r['mean']:+.4f} A_mean_pct={p_mean[i]:.4f} A_n={r['n']} A_n_pct={p_n[i]:.4f} A_open={r['n_open']} closed_all={r['closed_all']}")

print("== CORRELATIONS across 30 seeds (paths overlap, not independent; no significance claim) ==")
print(f"CORR term_pct_vs_A_sum_pct pearson={pearson(p_term,p_sum):+.4f} spearman={spearman(p_term,p_sum):+.4f}")
print(f"CORR term_vs_A_sum_raw pearson={pearson(terms,sums):+.4f} spearman={spearman(terms,sums):+.4f}")
print(f"CORR term_vs_A_mean_raw pearson={pearson(terms,means):+.4f} spearman={spearman(terms,means):+.4f}")
print(f"CORR term_pct_vs_A_mean_pct pearson={pearson(p_term,p_mean):+.4f} spearman={spearman(p_term,p_mean):+.4f}")
print(f"CORR A_sum_vs_A_mean_raw pearson={pearson(sums,means):+.4f} spearman={spearman(sums,means):+.4f} note=sum~n*mean,n29-31")
print(f"CORR term_vs_A_n_raw pearson={pearson(terms,ns):+.4f} spearman={spearman(terms,ns):+.4f}")
# 线性回归量级 (描述性): term ~ A_sum 斜率/R2; log term ~ A_sum/8
for lab,y,x in [('term_on_A_sum',terms,sums),('logterm_on_A_sum_over8',np.log(terms),sums/8.0)]:
    b,a=np.polyfit(x,y,1); r=pearson(x,y)
    print(f"OLS_DESC {lab} slope={b:+.4f} intercept={a:+.4f} r={r:+.4f} r2={r*r:.4f} note=descriptive_only")

order=np.argsort(terms)  # 升序
bot=order[:5]; top=order[-5:][::-1]
for lab,idx in [('TOP5',top),('BOTTOM5',bot)]:
    print(f"{lab}_TERM seeds={','.join(str(rows[i]['seed']) for i in idx)} term_mean={terms[idx].mean():.4f} term_range={terms[idx].min():.4f}..{terms[idx].max():.4f} logterm_mean={np.log(terms[idx]).mean():+.4f} A_sum_mean={sums[idx].mean():+.4f} A_sum_pct_mean={p_sum[idx].mean():.4f} A_sum_pct_values={','.join(f'{p_sum[i]:.4f}' for i in idx)} A_mean_mean={means[idx].mean():+.4f} A_mean_pct_mean={p_mean[idx].mean():.4f} A_n_mean={ns[idx].mean():.4f} closed_all_mean={closed[idx].mean():.4f}")
print(f"TOP5_MINUS_BOTTOM5 logterm_mean_diff={np.log(terms[top]).mean()-np.log(terms[bot]).mean():+.4f} A_sum_mean_diff={sums[top].mean()-sums[bot].mean():+.4f} A_sum_mean_diff_over8={(sums[top].mean()-sums[bot].mean())/8.0:+.4f} ratio_over8_to_logdiff={((sums[top].mean()-sums[bot].mean())/8.0)/(np.log(terms[top]).mean()-np.log(terms[bot]).mean()):+.4f} A_sum_pct_mean_diff={p_sum[top].mean()-p_sum[bot].mean():+.4f} term_mean_ratio={terms[top].mean()/terms[bot].mean():.4f}")

print("== MAGNITUDE (量级说明, 非分解恒等式: 首批约30笔 vs 全组合约910笔, 8槽等权, sum/8只是粗略单槽权重换算, 忽略cap_ent时点/复利/后续路径依赖) ==")
print(f"MAG A_n median={np.median(ns):.4f} range={ns.min():.0f}..{ns.max():.0f} closed_all median={np.median(closed):.4f} range={closed.min():.0f}..{closed.max():.0f} A_share_of_closed_median={np.median(ns/closed):.4f}")
print(f"MAG term median={np.median(terms):.4f} min={terms.min():.4f} max={terms.max():.4f} logterm_sd={np.log(terms).std(ddof=1):.4f} logterm_range={np.log(terms.max())-np.log(terms.min()):.4f} logterm_iqr={np.percentile(np.log(terms),75)-np.percentile(np.log(terms),25):.4f}")
print(f"MAG A_sum median={np.median(sums):+.4f} mean={sums.mean():+.4f} sd={sums.std(ddof=1):.4f} range={sums.min():+.4f}..{sums.max():+.4f} range_width={sums.max()-sums.min():.4f} iqr={np.percentile(sums,75)-np.percentile(sums,25):.4f}")
print(f"MAG A_sum_over8 sd={ (sums/8.0).std(ddof=1):.4f} range_width={(sums.max()-sums.min())/8.0:.4f} iqr={(np.percentile(sums,75)-np.percentile(sums,25))/8.0:.4f} sd_ratio_to_logterm_sd={(sums/8.0).std(ddof=1)/np.log(terms).std(ddof=1):.4f} range_ratio_to_logterm_range={((sums.max()-sums.min())/8.0)/(np.log(terms.max())-np.log(terms.min())):.4f}")
print(f"MAG A_mean median={np.median(means):+.4f} sd={means.std(ddof=1):.4f} range={means.min():+.4f}..{means.max():+.4f}")

print("NOTE 30路径共用同一价格历史与同一爆发簇, 高度重叠非独立; 相关只作归因描述, 不作显著性断言, 不选种子不改规则")
print("TRIALS count=1 (本归因一项; 不改规则/不调参/不扫阈值/不选种子)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
