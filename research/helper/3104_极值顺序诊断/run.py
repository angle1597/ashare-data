#!/usr/bin/env python3
"""3104 持仓路径极值顺序诊断 (只诊断不新增出场规则): paper only.
引擎/路径口径逐字复用3099 (粗复权P_coarse, 候选三因子门, 爆发日=信号日候选>20
不进槽, symbol字典序确定性选股, 8槽等权持10日, T+1收盘买/持10日收盘卖/
封跌停停牌顺延, 成本0.5%; 路径=入场次日至出场日收盘粗复权比-1, MFE=max,
MAE=min, 到期毛收益=出场日路径值, 净=毛-0.005, 回吐=MFE-毛收益,
极值日=首次达到极值的持仓第几日). 窗口2021-01-04~2026-11-30.
复现assert (不过停下): 字典序终值2.3442、已平仓910笔、入场sh占比0.7152 (n=913);
中位MFE=+0.0348、中位MAE=-0.0283、中位回吐=+0.0314.
本项定义写死: MFE日<MAE日=MFE先行, MFE日>MAE日=MAE先行, 相等=同日.
报三组n/占比/到期净均值中位胜率/MFE与MAE均值中位/回吐均值中位/极值日中位/
出场日即极值占比; 逐年MFE先行占比与净均值 (全组及分组).
声明: 极值顺序整段持仓走完后才可知、含定义性成分 (出场日为MFE则必MAE先行或同日,
出场日为MAE则必MFE先行或同日), 不据此设计任何出场规则.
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

# ---------- 3104: 极值顺序 (定义写死) ----------
med_mfe = float(np.median([x['mfe'] for x in recs]))
med_mae = float(np.median([x['mae'] for x in recs]))
med_gb = float(np.median([x['giveback'] for x in recs]))
print(f"REPLICA3099 n={len(recs)} mfe_med={med_mfe:+.4f} mae_med={med_mae:+.4f} giveback_med={med_gb:+.4f} target_mfe_med=+0.0348 target_mae_med=-0.0283 target_giveback_med=+0.0314")
assert len(recs) == 910 and abs(med_mfe - 0.0348) < 0.00005 and abs(med_mae - (-0.0283)) < 0.00005 and abs(med_gb - 0.0314) < 0.00005, "3099 replica failed, stop"
print("REPLICA3099_OK 910笔 中位MFE=+0.0348 MAE=-0.0283 回吐中位=+0.0314")

def order_of(x):
    if x['mfe_day'] < x['mae_day']: return 'mfe_first'
    if x['mfe_day'] > x['mae_day']: return 'mae_first'
    return 'same_day'
for x in recs:
    x['order'] = order_of(x)
    x['gap'] = x['mae_day'] - x['mfe_day']  # >0 MFE先行
groups = {k: [x for x in recs if x['order'] == k] for k in ('mfe_first', 'mae_first', 'same_day')}
assert sum(len(v) for v in groups.values()) == 910
# 同日逻辑校验: 同日意味着该日收盘同时为全路径max与min => 路径恒定
for x in groups['same_day']:
    assert abs(x['mfe'] - x['mae']) < 1e-12

def stat(sub, k, fn):
    return fn([x[k] for x in sub]) if sub else float('nan')

print("== ORDER_GROUP 极值顺序三组 (MFE日<MAE日=MFE先行 / >为MAE先行 / =同日; 极值日=首次达到) ==")
for k in ('mfe_first', 'mae_first', 'same_day'):
    sub = groups[k]
    if not sub:
        print(f"ORDER {k} n=0 share=0.0000 (无样本, 统计量不定义)")
        continue
    print(f"ORDER {k} n={len(sub)} share={len(sub)/len(recs):.4f} "
          f"net_mean={stat(sub,'net',np.mean):+.4f} net_med={stat(sub,'net',np.median):+.4f} "
          f"net_win={np.mean([x['net']>0 for x in sub]):.4f} "
          f"gross_mean={stat(sub,'gross',np.mean):+.4f} gross_med={stat(sub,'gross',np.median):+.4f} "
          f"mfe_mean={stat(sub,'mfe',np.mean):+.4f} mfe_med={stat(sub,'mfe',np.median):+.4f} "
          f"mae_mean={stat(sub,'mae',np.mean):+.4f} mae_med={stat(sub,'mae',np.median):+.4f} "
          f"giveback_mean={stat(sub,'giveback',np.mean):+.4f} giveback_med={stat(sub,'giveback',np.median):+.4f} "
          f"mfe_day_med={stat(sub,'mfe_day',np.median):.1f} mae_day_med={stat(sub,'mae_day',np.median):.1f} "
          f"gap_med={stat(sub,'gap',np.median):+.1f} gap_mean={stat(sub,'gap',np.mean):+.4f} "
          f"exit_is_mfe_share={np.mean([x['mfe_day']==x['hold_days'] for x in sub]):.4f} "
          f"exit_is_mae_share={np.mean([x['mae_day']==x['hold_days'] for x in sub]):.4f} "
          f"deferred_n={sum(x['deferred'] for x in sub)}")
print(f"ORDER_ALL n={len(recs)} net_mean={np.mean([x['net'] for x in recs]):+.4f} net_med={np.median([x['net'] for x in recs]):+.4f} net_win={np.mean([x['net']>0 for x in recs]):.4f} exit_is_mfe_n={sum(x['mfe_day']==x['hold_days'] for x in recs)} exit_is_mae_n={sum(x['mae_day']==x['hold_days'] for x in recs)}")

print("== BY_YEAR 入场年: MFE先行占比与净均值 (全组及分组) ==")
for y in range(2021, 2027):
    sub = [x for x in recs if x['year'] == y]
    mf = [x for x in sub if x['order'] == 'mfe_first']
    af = [x for x in sub if x['order'] == 'mae_first']
    sd = [x for x in sub if x['order'] == 'same_day']
    print(f"YEAR {y} n={len(sub)} mfe_first_n={len(mf)} mfe_first_share={len(mf)/len(sub):.4f} "
          f"mae_first_n={len(af)} mae_first_share={len(af)/len(sub):.4f} same_day_n={len(sd)} "
          f"net_mean_all={np.mean([x['net'] for x in sub]):+.4f} "
          f"net_mean_mfe_first={stat(mf,'net',np.mean):+.4f} net_med_mfe_first={stat(mf,'net',np.median):+.4f} net_win_mfe_first={np.mean([x['net']>0 for x in mf]) if mf else float('nan'):.4f} "
          f"net_mean_mae_first={stat(af,'net',np.mean):+.4f} net_med_mae_first={stat(af,'net',np.median):+.4f} net_win_mae_first={np.mean([x['net']>0 for x in af]) if af else float('nan'):.4f}")

print("NOTE 极值顺序事后可知: MFE/MAE及其出现日须整段持仓走完才确定, 持仓中途无法知道当前高/低点是否即最终极值; 含定义性成分: 出场日收盘为全程最高(MFE日=出场日)则必MAE先行或同日且回吐=0, 出场日为全程最低(MAE日=出场日)则必MFE先行或同日, 分组与到期收益的关联部分由此机械产生. 不据此设计任何出场规则 (止盈/止损/顺序触发出场均为新试验, 须另登记计数并做分半验证).")
print("TRIALS count=1 (本极值顺序诊断一项; 不新增出场规则/不调参/不扫阈值)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
