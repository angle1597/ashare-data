#!/usr/bin/env python3
"""5754 含退市样本专项:退市(代理)前60交易日持有62冻结策略的损失贡献单列。承5613审计:v2窗2021-01-04..2026-11-30内主板退市代理(末交易日在窗内且<样本末)数量、
末交易日前价格是否进入62回测、抽5只逐只核对。引擎逐字复用5601_task/run.py前段(62冻结规则/SHA门/
8槽/爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),不改规则;仅追加审计段。
退市代理=主板且末交易日(traded=收盘有限且量>0)落在[s,e);成因(退市/长期停牌/吸收合并)本地无字段,未核实。
formal_pass=0,不报过线。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)

# ================= 5613 delisted-coverage audit (appended; engine above verbatim) =================
import collections
# 末交易日(traded=收盘有限且量>0;全缓存口径,缓存至2026-12-08)
last = np.full(N, -1); first = np.full(N, -1)
for i in range(N):
    tt = np.where(traded[:, i])[0]
    if len(tt): first[i] = tt.min(); last[i] = tt.max()
gone = np.array([i for i in range(N) if main[i] and s <= last[i] < e])       # 窗内消失=退市代理
alive = np.array([i for i in range(N) if main[i] and last[i] >= e])          # 样本末仍在交易
never = np.array([i for i in range(N) if main[i] and last[i] < 0])           # 缓存内从未交易
pre = np.array([i for i in range(N) if main[i] and 0 <= last[i] < s])        # 窗前已消失
print(f'UNIVERSE main={int(main.sum())} N={N} cache {days[0]}..{days[-1]} window {days[s]}..{days[e]}', flush=True)
print(f'COVERAGE gone_in_window={len(gone)} alive_at_end={len(alive)} never_traded={len(never)} '
      f'pre_window_gone={len(pre)} sum_check={len(gone)+len(alive)+len(never)+len(pre)}', flush=True)
assert len(gone) + len(alive) + len(never) + len(pre) == int(main.sum())
by_year = collections.Counter(days[last[i]][:4] for i in gone)
print('GONE_BY_LAST_YEAR ' + ' '.join(f'{y}={by_year[y]}' for y in sorted(by_year)), flush=True)
for b in (20, 60, 120, 250):
    print(f'GONE_GAP_GE_{b}D {int(sum(1 for i in gone if e - last[i] >= b))}', flush=True)
lp = np.array([C[last[i], i] for i in gone])
print(f'LASTPRICE lt1={int((lp < 1).sum())} 1to3={int(((lp >= 1) & (lp < 3)).sum())} ge3={int((lp >= 3).sum())} '
      f'median={np.median(lp):.4f}', flush=True)
print(f'NEVER detail Cfinite_any={int(np.isfinite(C[:, never]).any(0).sum())} of {len(never)} '
      f'pre_window={[(syms[i], days[last[i]], float(C[last[i], i])) for i in pre]}', flush=True)

# 末交易日前价格是否进入回测:末日量价在册/末日前交易密度/末日后量价与引擎前填
assert all(np.isfinite(C[last[i], i]) and V[last[i], i] > 0 for i in gone)
tr20 = [int(traded[max(0, last[i]-19):last[i]+1, i].sum()) for i in gone]
v_after = sum(int((np.nan_to_num(V[last[i]+1:, i]) > 0).sum()) for i in gone)
cfin_after = sum(int(np.isfinite(C[last[i]+1:, i]).sum()) for i in gone)
cneq_after = sum(int((C[last[i]+1:, i][np.isfinite(C[last[i]+1:, i])] != C[last[i], i]).sum()) for i in gone)
print(f'PRICE_IN lastday_close_vol_ok={len(gone)}/{len(gone)} traded_in_last20d_med={np.median(tr20):.0f} '
      f'min={min(tr20)} vol_pos_after_last={v_after} Cfinite_after_last_cells={cfin_after} '
      f'Cfinite_neq_lastprice={cneq_after}', flush=True)
# 引擎口径:Cf前填至样本末=末价,R末日后=0;elig/mask要求traded,末日后不再入选
assert all(Cf[e, i] == C[last[i], i] for i in gone)
assert all(not elig_base[last[i]+1:e+1, i].any() and not mask_base[last[i]+1:e+1, i].any() for i in gone)
print(f'ENGINE_FILL Cf_at_end_eq_lastprice={len(gone)}/{len(gone)} elig_or_mask_after_last=0', flush=True)
ever_elig = [i for i in gone if elig_base[s:e+1, i].any()]
ever_mask = [i for i in gone if mask_base[s:e+1, i].any()]
print(f'GONE_FUNNEL ever_elig_base_in_window={len(ever_elig)} ever_mask_base={len(ever_mask)} of {len(gone)}', flush=True)

# 62池进池:候选笔/只、入场相对末交易日、30种子实际成交与截尾离场
cand_by_sym = collections.defaultdict(list)
for t, ii in cands_base.items():
    for i in ii: cand_by_sym[int(i)].append(t)
pool_gone = sorted([i for i in gone if i in cand_by_sym], key=lambda i: min(cand_by_sym[i]))
pool_cand_n = sum(len(cand_by_sym[i]) for i in pool_gone)
entry_gap = [int(last[i] - t) for i in pool_gone for t in cand_by_sym[i]]
print(f'POOL gone_symbols_in_pool={len(pool_gone)} gone_candidate_entries={pool_cand_n} '
      f'pool_total={pool_count(cands_base)} entry_to_last_traded_days_min={min(entry_gap) if entry_gap else -1} '
      f'entries_within10d_before_last={int(sum(1 for g in entry_gap if g <= 10))}', flush=True)
assert all(t <= last[i] for i in pool_gone for t in cand_by_sym[i])  # 入场日必为交易日,不晚于末交易日

terms_by_cost = {}; all_tr = None
for cost in COSTS:
    eqs = []; trs = []
    for sd in range(30):
        eq, trades = run62(sd, cands_base, cost); eqs.append(eq); trs.append(trades)
    terms = np.array([x[-1] for x in eqs]); terms_by_cost[cost] = terms
    print(f'COST {cost:.4f} terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
          f'p90={np.percentile(terms,90):.4f} trades_med={np.median([len(t) for t in trs]):.0f}', flush=True)
    if cost == 0.005: all_tr = trs
assert abs(float(np.median(terms_by_cost[0.005])) - 2.7307) < 5e-5
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)
gone_set = set(int(i) for i in gone)
g_trades = [(en, i, fac, ex) for tr in all_tr for en, i, fac, ex in tr if i in gone_set]
g_trunc = [x for x in g_trades if x[3] == e and x[0] + 10 < e]     # 持仓中消失,顺延至样本末按末价截尾
g_exit_after_last = [x for x in g_trades if x[3] > last[x[1]]]
print(f'TRADES_30SEEDS gone_trades_total={len(g_trades)} per_seed_med='
      f'{np.median([sum(1 for en,i,fac,ex in tr if i in gone_set) for tr in all_tr]):.0f} '
      f'exit_after_last_traded={len(g_exit_after_last)} truncated_at_sample_end={len(g_trunc)}', flush=True)
if g_trunc:
    print('TRUNCATED ' + ' '.join(f'{syms[i]} entry={days[en]} last={days[last[i]]} fac={fac:.4f}'
                                  for en, i, fac, ex in g_trunc), flush=True)


# ================= 5754 退市前60交易日持有损失贡献(单列;实际口径与假设口径分开) =================
# 定义:窗=[last-60,last](交易日索引,含两端共61个交易日格);实际口径只数62候选/30种子成交(@0.5%);
# 损失贡献=窗内成交的(fac-1)之和与负部之和(fac含0.5%成本,槽位资金演化未做归因分解——0笔时恒为0,不依赖归因法)
W60=60
cand60=[(t,i) for i in pool_gone for t in cand_by_sym[i] if last[i]-W60<=t<=last[i]]
tr60_entry=[x for x in g_trades if last[x[1]]-W60<=x[0]<=last[x[1]]]
tr60_overlap=[x for x in g_trades if x[0]<=last[x[1]] and x[3]>=last[x[1]]-W60]  # 持仓区间与窗相交
tr60_exit=[x for x in g_trades if last[x[1]]-W60<=x[3]<=last[x[1]]]
def contrib(trs):
    return (sum(fac-1 for _,_,fac,_ in trs), sum(min(fac-1,0.0) for _,_,fac,_ in trs))
c_all,c_neg=contrib(tr60_overlap)
per_seed60=[sum(1 for en,i,fac,ex in tr if i in gone_set and en<=last[i] and ex>=last[i]-W60) for tr in all_tr]
print(f'ACTUAL60 cand_entries_in_last60={len(cand60)} trades_entry_in_last60={len(tr60_entry)} '
      f'trades_hold_overlap_last60={len(tr60_overlap)} trades_exit_in_last60={len(tr60_exit)} '
      f'per_seed_overlap_med={np.median(per_seed60):.0f} per_seed_overlap_max={max(per_seed60)}',flush=True)
print(f'ACTUAL60_LOSS_CONTRIB sum_fac_minus1={c_all:.6f} sum_negative_part={c_neg:.6f} '
      f'slot_weighted_sum={(c_all/8):.6f} terminal_impact=0_if_no_trades',flush=True)
# 最近接近程度(证明0不是口径漏数):候选/成交入场与离场距末日最小交易日数
cand_gap_sorted=sorted((int(last[i]-t),syms[i],days[t],days[last[i]]) for i in pool_gone for t in cand_by_sym[i])
tr_entry_gap=sorted((int(last[i]-en),syms[i],days[en],days[ex],days[last[i]],round(fac,4)) for en,i,fac,ex in g_trades)
tr_exit_gap=sorted((int(last[i]-ex),syms[i],days[en],days[ex],days[last[i]],round(fac,4)) for en,i,fac,ex in g_trades)
print(f'NEAREST cand_entry_gap_min_td={cand_gap_sorted[0][0]} trade_entry_gap_min_td={tr_entry_gap[0][0]} '
      f'trade_exit_gap_min_td={tr_exit_gap[0][0]} cand_gap_le60={sum(1 for g in entry_gap if g<=60)} '
      f'cand_gap_le120={sum(1 for g in entry_gap if g<=120)} cand_gap_le250={sum(1 for g in entry_gap if g<=250)}',flush=True)
for g,sym,en,la in cand_gap_sorted[:5]: print(f'NEAREST_CAND {sym} entry={en} last={la} gap_td={g}',flush=True)
for g,sym,en,ex,la,fac in tr_exit_gap[:5]: print(f'NEAREST_TRADE_BY_EXIT {sym} entry={en} exit={ex} last={la} exit_gap_td={g} fac={fac}',flush=True)
# 窗内过滤漏斗:175只在各自[last-60,last]内曾elig/mask/进池只数
elig60=sum(1 for i in gone if elig_base[max(s,last[i]-W60):last[i]+1,i].any())
mask60=sum(1 for i in gone if mask_base[max(s,last[i]-W60):last[i]+1,i].any())
print(f'FUNNEL60 gone={len(gone)} ever_elig_in_last60={elig60} ever_mask_in_last60={mask60} '
      f'pool_symbols_with_entry_in_last60={len(set(i for _,i in cand60))}',flush=True)
# 假设口径(分开列,不计入62收益/终值):若在last-60收盘买入并持有至末价/至归零,175只与池内15只的收益分布
for label,subset in (('gone175',gone),('pool15',np.array(pool_gone))):
    rets=[];remain=[];excl=0;base_traded=0
    for i in subset:
        b=last[i]-W60
        if b<0 or not np.isfinite(Cf[b,i]) or Cf[b,i]<=0: excl+=1; continue
        base_traded+=int(traded[b,i])
        rets.append(C[last[i],i]/Cf[b,i]-1); remain.append(C[last[i],i]/Cf[b,i])
    rets=np.array(rets);remain=np.array(remain)
    print(f'HYPOTHETICAL_{label} n={len(rets)} excluded_no_base={excl} base_day_traded={base_traded}  hold_last60_to_lastprice med={np.median(rets):.4f} '
          f'mean={rets.mean():.4f} p10={np.percentile(rets,10):.4f} p90={np.percentile(rets,90):.4f} '
          f'share_neg={float((rets<0).mean()):.4f} worst={rets.min():.4f} '
          f'if_provision_to_zero_total=-1.0000 incremental_vs_lastprice_med={-np.median(remain):.4f} '
          f'incremental_mean={-remain.mean():.4f} NOTE=hypothetical_not_in_62_return',flush=True)
# 不计提归零边界(引擎事实复核):末日后R恒0/Cf=末价/截尾0笔
r_after_max=max((float(np.abs(R[last[i]+1:e+1,i]).max()) if last[i]<e else 0.0) for i in gone)
print(f'NO_ZERO_PROVISION Cf_at_end_eq_lastprice={sum(1 for i in gone if Cf[e,i]==C[last[i],i])}/{len(gone)} '
      f'max_abs_R_after_last={r_after_max:.6f} truncated={len(g_trunc)} exit_after_last={len(g_exit_after_last)} '
      f'boundary=hold_through_disappearance_books_lastprice_not_zero_recovery_unverified',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5754')
