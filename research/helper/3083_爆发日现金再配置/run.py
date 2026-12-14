#!/usr/bin/env python3
"""3083 冷门爆发日现金再配置归因: 只归因, 不改规则不扫阈值, paper only.
引擎逐字复用3071 (爆发日>20不进槽版): 主板前缀, 上市>=120日, 价>=3, PIT逐日isST剔除,
近60日无|单日收益|>25%, 候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+
相对60日高回撤分位<=0.2; T日信号, T+1收盘买(复核资格/有成交/非封涨停),
8槽等权, 持10日收盘卖, 封跌停/停牌顺延, 成本0.5%往返, 30种子0-29.
唯一规则差: 信号日T候选数 mask[T].sum()>20 则入场日T+1全部信号不进槽(空槽现金).
先复现基线med=2.3811与变体med=2.7307 (assert, 不过停下).
归因口径: 30种子全样本池化分布 + 逐种子中位; 分解表用逐种子均值(可加总),
中位数不可加总仅作分布参考. 插桩不消耗随机数, 与3071逐笔同序.
定义:
- 跳过日=爆发信号日的下一交易日(入场日); 空槽/现金占比在当日退出后、入场前(收盘)计量,
  现金=sum(空槽cap), 占比=现金/当日权益(持仓按当日收盘标记).
- 爆发阻断空槽spell: 某槽在跳过日为空槽起, 至该槽下一次进槽止(连续跳过日合并为一spell);
  等待天数=下一次进槽日-首个跳过日(交易日); 亦报距末个跳过日、距槽变空日.
- 后续进槽交易(再配置交易)=结束一个spell的那笔进槽交易; 非爆发相关=变体其余已平仓交易
  (操作性定义, 仍受资本/RNG路径分叉的间接影响).
- 反事实被跳过交易=同种子基线中在爆发入场日进槽的交易; 现金收益=0,
  缓冲收益(毛)=-其cap加权净损益; 再配置贡献(毛)=后续进槽交易cap加权净损益.
- 恒等式: 终值-1 = sum(已平仓 cap_ent*净收益) + sum(未平仓 cap_ent*浮动收益), 逐种子校验.
formal_pass=0 (只归因, 不作过线判定).
"""
import sys, os, math, time, collections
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

# ---------- 冷门引擎信号层 (3071 verbatim) ----------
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
sig = list(range(s, e))
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
burst_entry = set(t+1 for t in burst_sig)
print(f"FULL window {days[s]}..{days[e]} days={e-s+1} burst_sig_days={len(burst_sig)} burst_entry_days={len(burst_entry)}")
print("BURST_LIST " + " ".join(f"{days[t]}:{int(mask[t].sum())}" for t in burst_sig))

# elig等权粗复权日收益 (现金拖累的假想市场对照)
ew = np.zeros(T)
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
ew_cum = np.cumprod(1+ew)

def cand_lists(skip_burst=False):
    out = {}
    for t in range(s, e):
        if skip_burst and int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, cands, variant):
    """3071 run() + 归因插桩 (不消耗RNG). 返回终值/交易(带槽号)/日快照/spells/未平仓."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K); free_since = np.full(K, s, int)
    spell = [None]*K          # dict(first_skip,last_skip,free_since,cap) 进行中
    spells = []               # 已结束/截尾spell: dict(slot,first_skip,last_skip,free_since,cap,entry or None)
    repl_keys = set()         # (slot, entry_t) 后续进槽交易
    eq = np.zeros(e-s+1); trades = []; daily = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                free_since[j] = t
                trades.append(dict(slot=j, ent=int(ent[j]), ex=int(t), sym=int(i), r=float(r),
                                   net=float(r-cost), cap_ent=float(cap_ent[j])))
        # 入场前快照 (退出后, 收盘)
        free_pre = [j for j in range(K) if hold[j] < 0]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq_pre = float(v.sum()); cash_pre = float(sum(cap[j] for j in free_pre))
        is_skip = variant and (t in burst_entry)
        if is_skip:
            for j in free_pre:
                if spell[j] is None:
                    spell[j] = dict(slot=j, first_skip=t, last_skip=t,
                                    free_since=int(free_since[j]), cap=float(cap[j]))
                else:
                    spell[j]['last_skip'] = t
        n_pick = 0
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                n_pick = len(pick)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
                    if spell[j] is not None:
                        sp = spell[j]; sp['entry'] = t; spells.append(sp); spell[j] = None
                        repl_keys.add((j, t))
        free_post = [j for j in range(K) if hold[j] < 0]
        cash_post = float(sum(cap[j] for j in free_post))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
        daily.append(dict(t=t, free_pre=len(free_pre), cash_pre=cash_pre, eq_pre=eq_pre,
                          cash_share_pre=cash_pre/eq_pre if eq_pre > 0 else 0.0,
                          free_post=len(free_post), cash_share_post=cash_post/float(v.sum()),
                          is_skip=bool(is_skip), n_pick=n_pick))
    for j in range(K):
        if spell[j] is not None:
            sp = spell[j]; sp['entry'] = None; spells.append(sp)
    open_pos = [dict(slot=j, ent=int(ent[j]), sym=int(hold[j]), cap_ent=float(cap_ent[j]),
                     r=float(P_coarse[e, hold[j]]/P_coarse[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    for tr in trades: tr['repl'] = (tr['slot'], tr['ent']) in repl_keys
    for op in open_pos: op['repl'] = (op['slot'], op['ent']) in repl_keys
    return dict(seed=seed, eq=eq, term=float(eq[-1]), trades=trades, daily=daily,
                spells=spells, open=open_pos)

cost = 0.005; seeds = list(range(30))
cand_b, cand_v = cand_lists(False), cand_lists(True)
base = [run(sd, cost, cand_b, False) for sd in seeds]
var = [run(sd, cost, cand_v, True) for sd in seeds]
bmed = float(np.median([x['term'] for x in base])); vmed = float(np.median([x['term'] for x in var]))
print(f"REPLICA baseline_med={bmed:.4f} target=2.3811 variant_med={vmed:.4f} target=2.7307 "
      f"paired_diff_med={float(np.median([v['term']-b['term'] for v,b in zip(var,base)])):+.4f} "
      f"paired_diff_mean={float(np.mean([v['term']-b['term'] for v,b in zip(var,base)])):+.4f} "
      f"paired_win_seeds={sum(1 for v,b in zip(var,base) if v['term']>b['term'])}/30")
assert abs(bmed-2.3811) < 0.00005 and abs(vmed-2.7307) < 0.00005, "replica failed, stop"
# 恒等式校验
for x in base+var:
    lhs = x['term']-1
    rhs = sum(tr['cap_ent']*tr['net'] for tr in x['trades']) + sum(op['cap_ent']*op['r'] for op in x['open'])
    assert abs(lhs-rhs) < 1e-9, (x['seed'], lhs, rhs)
print("IDENTITY_CHECK term-1 == closed_pnl + open_mark_pnl  all 60 runs OK")

def q(a, ps=(10,25,50,75,90)):
    a = np.array(a, float)
    return " ".join(f"p{p}={np.percentile(a,p):.4f}" for p in ps) if len(a) else "n=0"
def ret_stats(label, trs, per_seed_counts):
    if not trs:
        print(f"{label} n_pooled=0"); return
    net = np.array([t['net'] for t in trs]); capw = np.array([t['cap_ent'] for t in trs])
    print(f"{label} n_pooled={len(trs)} n_per_seed_med={np.median(per_seed_counts):.1f} "
          f"net_mean={net.mean():+.4f} net_med={np.median(net):+.4f} win={np.mean(net>0):.4f} "
          f"capw_mean={np.sum(capw*net)/np.sum(capw):+.4f} {q(net)} "
          f"gross_pnl_per_seed_med={np.median([sum(t['cap_ent']*t['net'] for t in trs if t['seed']==sd) for sd in seeds]):+.4f} "
          f"gross_pnl_per_seed_mean={np.mean([sum(t['cap_ent']*t['net'] for t in trs if t['seed']==sd) for sd in seeds]):+.4f}")

# 给交易打seed标签
for x in base:
    for tr in x['trades']: tr['seed'] = x['seed']
for x in var:
    for tr in x['trades']: tr['seed'] = x['seed']
    for sp in x['spells']: sp['seed'] = x['seed']

# ---------- 1. 跳过日空槽/现金占比时序 ----------
skip_daily = [d for x in var for d in x['daily'] if d['is_skip']]
base_same = [d for x in base for d in x['daily'] if d['t'] in burst_entry]
print(f"SKIP_DAY pooled_seed_days={len(skip_daily)} unique_days={len(burst_entry)} "
      f"free_pre_mean={np.mean([d['free_pre'] for d in skip_daily]):.4f} free_pre_med={np.median([d['free_pre'] for d in skip_daily]):.1f} "
      f"{q([d['free_pre'] for d in skip_daily])} "
      f"cash_share_pre_mean={np.mean([d['cash_share_pre'] for d in skip_daily]):.4f} cash_share_pre_med={np.median([d['cash_share_pre'] for d in skip_daily]):.4f} "
      f"{q([d['cash_share_pre'] for d in skip_daily])} "
      f"zero_free_share={np.mean([d['free_pre']==0 for d in skip_daily]):.4f}")
print(f"SKIP_DAY_BASELINE_SAME_DAYS free_pre_mean={np.mean([d['free_pre'] for d in base_same]):.4f} "
      f"cash_share_pre_mean={np.mean([d['cash_share_pre'] for d in base_same]):.4f} "
      f"picks_per_day_mean={np.mean([d['n_pick'] for d in base_same]):.4f}")
# 全部日子入场后现金占比 (现金拖累的常态水平)
for lab, runs in [('variant', var), ('baseline', base)]:
    all_d = [d for x in runs for d in x['daily']]
    print(f"CASH_POST_ALLDAYS {lab} mean_cash_share={np.mean([d['cash_share_post'] for d in all_d]):.4f} "
          f"med={np.median([d['cash_share_post'] for d in all_d]):.4f} mean_free_post={np.mean([d['free_post'] for d in all_d]):.4f} "
          f"zero_free_share={np.mean([d['free_post']==0 for d in all_d]):.4f}")
# 跳过日逐年时序
for y in range(2021, 2027):
    sd_ = [d for d in skip_daily if days[d['t']][:4] == str(y)]
    nd = len([t for t in burst_entry if days[t][:4] == str(y)])
    if nd == 0:
        print(f"SKIP_YEAR {y} skip_entry_days=0"); continue
    print(f"SKIP_YEAR {y} skip_entry_days={nd} free_pre_mean={np.mean([d['free_pre'] for d in sd_]):.4f} "
          f"cash_share_pre_mean={np.mean([d['cash_share_pre'] for d in sd_]):.4f} "
          f"cash_share_pre_med={np.median([d['cash_share_pre'] for d in sd_]):.4f} "
          f"zero_free_share={np.mean([d['free_pre']==0 for d in sd_]):.4f} "
          f"cash_share_days_per_seed={np.mean([sum(d['cash_share_pre'] for d in x['daily'] if d['is_skip'] and days[d['t']][:4]==str(y)) for x in var]):.4f}")
# 2024簇逐月
for ym in sorted(set(days[t][:7] for t in burst_entry if days[t][:4] == '2024')):
    sd_ = [d for d in skip_daily if days[d['t']][:7] == ym]
    nd = len([t for t in burst_entry if days[t][:7] == ym])
    print(f"SKIP_2024_MONTH {ym} skip_entry_days={nd} free_pre_mean={np.mean([d['free_pre'] for d in sd_]):.4f} "
          f"cash_share_pre_mean={np.mean([d['cash_share_pre'] for d in sd_]):.4f}")

# ---------- 2. 等待天数分布 ----------
spells = [sp for x in var for sp in x['spells']]
done = [sp for sp in spells if sp['entry'] is not None]
cens = [sp for sp in spells if sp['entry'] is None]
wait_first = [sp['entry']-sp['first_skip'] for sp in done]
wait_last = [sp['entry']-sp['last_skip'] for sp in done]
idle_total = [sp['entry']-sp['free_since'] for sp in done]
print(f"SPELLS pooled={len(spells)} completed={len(done)} censored_at_end={len(cens)} "
      f"per_seed_med={np.median([len(x['spells']) for x in var]):.1f} completed_per_seed_med={np.median([sum(1 for sp in x['spells'] if sp['entry'] is not None) for x in var]):.1f}")
print(f"WAIT_FROM_FIRST_SKIP mean={np.mean(wait_first):.4f} med={np.median(wait_first):.1f} {q(wait_first)} max={max(wait_first)} "
      f"share_wait1={np.mean([w==1 for w in wait_first]):.4f} share_wait_le3={np.mean([w<=3 for w in wait_first]):.4f} share_wait_ge10={np.mean([w>=10 for w in wait_first]):.4f}")
print(f"WAIT_FROM_LAST_SKIP mean={np.mean(wait_last):.4f} med={np.median(wait_last):.1f} {q(wait_last)} max={max(wait_last)}")
print(f"IDLE_TOTAL_FROM_FREE mean={np.mean(idle_total):.4f} med={np.median(idle_total):.1f} {q(idle_total)} max={max(idle_total)}")
print("WAIT_HIST " + " ".join(f"{w}:{c}" for w, c in sorted(collections.Counter(wait_first).items())))
# 空槽现金-日暴露: spell cap * 等待 (初始资本=1单位)
exp_first = [sum(sp['cap']*(sp['entry']-sp['first_skip']) for sp in x['spells'] if sp['entry'] is not None) for x in var]
print(f"CASH_DAY_EXPOSURE per_seed_med={np.median(exp_first):.4f} per_seed_mean={np.mean(exp_first):.4f} "
      f"(cap*wait_days, initial capital=1; avg_cash_share_over_window_med={np.median(exp_first)/(e-s+1):.6f})")
# 等待期假想市场收益 (elig等权, 首跳过日收盘->进槽日收盘) = 现金相对市场的拖累/缓冲
mkt_wait = []
for sp in done:
    mkt_wait.append(sp['cap']*(ew_cum[sp['entry']]/ew_cum[sp['first_skip']]-1))
print(f"WAIT_MARKET_HYPOTHETICAL eligEW_return_over_wait capw_mean={np.sum(mkt_wait)/np.sum([sp['cap'] for sp in done]):+.4f} "
      f"pnl_per_seed_mean={np.mean([sum(sp['cap']*(ew_cum[sp['entry']]/ew_cum[sp['first_skip']]-1) for sp in x['spells'] if sp['entry'] is not None) for x in var]):+.4f} "
      f"pnl_per_seed_med={np.median([sum(sp['cap']*(ew_cum[sp['entry']]/ew_cum[sp['first_skip']]-1) for sp in x['spells'] if sp['entry'] is not None) for x in var]):+.4f}")

# ---------- 3. 后续进槽 vs 非爆发相关 vs 被跳过反事实 ----------
repl = [tr for x in var for tr in x['trades'] if tr['repl']]
nonrepl = [tr for x in var for tr in x['trades'] if not tr['repl']]
avoided = [tr for x in base for tr in x['trades'] if tr['ent'] in burst_entry]
base_other = [tr for x in base for tr in x['trades'] if tr['ent'] not in burst_entry]
repl_open = [op for x in var for op in x['open'] if op['repl']]
print(f"REPL_OPEN_AT_END pooled={len(repl_open)} (未平仓后续进槽, 不入已平仓收益统计)")
ret_stats("REPL_TRADES", repl, [sum(1 for tr in x['trades'] if tr['repl']) for x in var])
ret_stats("NONREPL_TRADES", nonrepl, [sum(1 for tr in x['trades'] if not tr['repl']) for x in var])
ret_stats("AVOIDED_BASELINE_BURST_TRADES", avoided, [sum(1 for tr in x['trades'] if tr['ent'] in burst_entry) for x in base])
ret_stats("BASELINE_OTHER_TRADES", base_other, [sum(1 for tr in x['trades'] if tr['ent'] not in burst_entry) for x in base])
# 按等待长度分后续进槽收益
sp_by_key = {(sp['seed'], sp['slot'], sp['entry']): sp for sp in done}
for lab, lo, hi in [('wait1',1,1),('wait2-3',2,3),('wait4-9',4,9),('wait>=10',10,10**9)]:
    sub = [tr for tr in repl if lo <= sp_by_key[(tr['seed'],tr['slot'],tr['ent'])]['entry']-sp_by_key[(tr['seed'],tr['slot'],tr['ent'])]['first_skip'] <= hi]
    if sub:
        net = np.array([t['net'] for t in sub])
        print(f"REPL_BY_WAIT {lab} n={len(sub)} net_mean={net.mean():+.4f} net_med={np.median(net):+.4f} win={np.mean(net>0):.4f}")

# ---------- 4. 现金拖累/缓冲分解 (逐种子均值, 可加总) ----------
def comp(runs, pred):
    return float(np.mean([sum(tr['cap_ent']*tr['net'] for tr in x['trades'] if pred(tr)) for x in runs]))
def comp_med(runs, pred):
    return float(np.median([sum(tr['cap_ent']*tr['net'] for tr in x['trades'] if pred(tr)) for x in runs]))
open_v = float(np.mean([sum(op['cap_ent']*op['r'] for op in x['open']) for x in var]))
open_b = float(np.mean([sum(op['cap_ent']*op['r'] for op in x['open']) for x in base]))
c_repl, c_nonrepl = comp(var, lambda tr: tr['repl']), comp(var, lambda tr: not tr['repl'])
c_avoid, c_bother = comp(base, lambda tr: tr['ent'] in burst_entry), comp(base, lambda tr: tr['ent'] not in burst_entry)
term_v_mean = float(np.mean([x['term'] for x in var])); term_b_mean = float(np.mean([x['term'] for x in base]))
print(f"DECOMP_MEAN variant_term_mean={term_v_mean:.4f} = 1 + repl_pnl{c_repl:+.4f} + nonrepl_pnl{c_nonrepl:+.4f} + open_mark{open_v:+.4f} "
      f"(check={1+c_repl+c_nonrepl+open_v:.4f})")
print(f"DECOMP_MEAN baseline_term_mean={term_b_mean:.4f} = 1 + avoided_burst_pnl{c_avoid:+.4f} + other_pnl{c_bother:+.4f} + open_mark{open_b:+.4f} "
      f"(check={1+c_avoid+c_bother+open_b:.4f})")
print(f"DECOMP_DIFF_MEAN total{term_v_mean-term_b_mean:+.4f} = buffer_gross(-avoided){-c_avoid:+.4f} + repl_gross{c_repl:+.4f} "
      f"+ (nonrepl-other){c_nonrepl-c_bother:+.4f} + open_diff{open_v-open_b:+.4f} (check={-c_avoid+c_repl+(c_nonrepl-c_bother)+(open_v-open_b):+.4f})")
print(f"DECOMP_MEDIAN repl_pnl_med={comp_med(var, lambda tr: tr['repl']):+.4f} avoided_pnl_med={comp_med(base, lambda tr: tr['ent'] in burst_entry):+.4f} "
      f"buffer_gross_med={-comp_med(base, lambda tr: tr['ent'] in burst_entry):+.4f} (中位不可加总)")

# ---------- 5. 逐年分解 (按进槽年/spell首跳过年) ----------
for y in range(2021, 2027):
    ys = str(y)
    sp_y = [sp for sp in done if days[sp['first_skip']][:4] == ys]
    repl_y = [tr for tr in repl if days[tr['ent']][:4] == ys]
    av_y = [tr for tr in avoided if days[tr['ent']][:4] == ys]
    def per_seed_mean(trs): return float(np.mean([sum(t['cap_ent']*t['net'] for t in trs if t['seed']==sd) for sd in seeds])) if trs else 0.0
    print(f"YEAR {y} burst_sig_days={len([t for t in burst_sig if days[t][:4]==ys])} "
          f"spells_completed_pooled={len(sp_y)} wait_med={np.median([sp['entry']-sp['first_skip'] for sp in sp_y]) if sp_y else float('nan'):.1f} "
          f"repl_n_pooled={len(repl_y)} repl_net_mean={np.mean([t['net'] for t in repl_y]) if repl_y else float('nan'):+.4f} "
          f"repl_pnl_per_seed_mean={per_seed_mean(repl_y):+.4f} "
          f"avoided_n_pooled={len(av_y)} avoided_net_mean={np.mean([t['net'] for t in av_y]) if av_y else float('nan'):+.4f} "
          f"avoided_pnl_per_seed_mean={per_seed_mean(av_y):+.4f} buffer_gross={-per_seed_mean(av_y):+.4f}")
# 2024簇占比
for lab, trs in [('repl', repl), ('avoided', avoided)]:
    tot = float(np.mean([sum(t['cap_ent']*t['net'] for t in trs if t['seed']==sd) for sd in seeds]))
    y24 = float(np.mean([sum(t['cap_ent']*t['net'] for t in trs if t['seed']==sd and days[t['ent']][:4]=='2024') for sd in seeds]))
    print(f"CLUSTER2024 {lab} pnl_per_seed_mean_total={tot:+.4f} in2024={y24:+.4f} share={y24/tot if tot!=0 else float('nan'):.4f}")

print("NOTE 只归因: 未改规则未扫阈值; 分解为毛贡献会计, 非爆发相关项含资本/RNG路径分叉, 不作因果增量断言")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
