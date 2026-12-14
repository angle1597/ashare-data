#!/usr/bin/env python3
"""3109 极值顺序事前可知性审计 (只诊断不新增出场规则): paper only.
引擎/路径/MFE/MAE定义逐字复用3104 (粗复权P_coarse, 候选三因子门,
爆发日=信号日候选>20不进槽, symbol字典序确定性选股, 8槽等权持10日,
T+1收盘买/持10日收盘卖/封跌停停牌顺延, 成本0.5%; 路径=入场次日至出场日
收盘粗复权比-1, MFE=max, MAE=min, 到期毛收益=出场日路径值, 净=毛-0.005,
回吐=MFE-毛收益, 极值日=首次达到极值的持仓第几日). 窗口2021-01-04~2026-11-30.
复现assert先行 (不过停下, 以3104 output为准): 终值2.3442、回撤-0.3350、
已平仓910笔+期末未平仓3笔、入场sh占比0.7152 (n=913); 中位MFE=+0.0348、
MAE=-0.0283、回吐中位=+0.0314; 最终顺序MFE先行434笔净均-0.0471/中位-0.0407/
胜率0.1244, MAE先行476笔净均+0.0592/中位+0.0393/胜率0.8214, 同日0笔,
全组净均+0.0085/中位-0.0025/胜率0.4890, 出场日即MFE147笔/即MAE148笔.
本项定义写死全报: 持仓第k日 (k=3,5详报, 另k=1..9对照表全报不挑),
用截至k日路径前缀的运行MFE/运行MAE首次出现日判暂定顺序:
运行MFE日<运行MAE日=MFE暂先行, >为MAE暂先行, 同日/未分离单列.
报暂定vs最终顺序混淆矩阵与一致率 (已分离暂定中一致占比及全910占比,
及各暂定组纯度), 暂定两组到期净收益均值/中位/胜率,
最终MFE/MAE在k日后才首次出现的比例 (分别).
声明: 第k日暂定顺序虽事前可知 (只用截至k日信息), 本项不设计任何出场规则;
任何据此出场 (止盈/止损/顺序触发) 都是新试验, 须另登记计数+分半验证;
暂定组到期收益差含路径延续成分 (暂定分组已含前k日涨跌信息, 且到期收益
含前k日已实现段), 不构成预期收益证据.
试验计数=1 (本审计一项), formal_pass=0.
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
                     giveback=mfe-float(r_gross), path=path.copy(),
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

# ---------- 3104 复现 assert (以3104 output为准, 不过即停) ----------
def net_stats(sub):
    if not sub: return (float('nan'), float('nan'), float('nan'))
    return (float(np.mean([x['net'] for x in sub])),
            float(np.median([x['net'] for x in sub])),
            float(np.mean([x['net'] > 0 for x in sub])))
mf, af, sd = groups['mfe_first'], groups['mae_first'], groups['same_day']
mf_m, mf_md, mf_w = net_stats(mf); af_m, af_md, af_w = net_stats(af)
all_m, all_md, all_w = net_stats(recs)
exit_mfe_n = sum(x['mfe_day'] == x['hold_days'] for x in recs)
exit_mae_n = sum(x['mae_day'] == x['hold_days'] for x in recs)
print(f"REPLICA3104 term={term:.4f} dd={dd:.4f} closed={len(recs)} open_at_end={len(open_pos)} "
      f"mfe_first_n={len(mf)} net_mean={mf_m:+.4f} net_med={mf_md:+.4f} net_win={mf_w:.4f} "
      f"mae_first_n={len(af)} net_mean={af_m:+.4f} net_med={af_md:+.4f} net_win={af_w:.4f} "
      f"same_day_n={len(sd)} all_net_mean={all_m:+.4f} all_net_med={all_md:+.4f} all_net_win={all_w:.4f} "
      f"exit_is_mfe_n={exit_mfe_n} exit_is_mae_n={exit_mae_n}")
assert abs(term - 2.3442) < 0.00005 and abs(dd - (-0.3350)) < 0.00005
assert len(recs) == 910 and len(open_pos) == 3
assert len(mf) == 434 and abs(mf_m - (-0.0471)) < 0.00005 and abs(mf_md - (-0.0407)) < 0.00005 and abs(mf_w - 0.1244) < 0.00005
assert len(af) == 476 and abs(af_m - 0.0592) < 0.00005 and abs(af_md - 0.0393) < 0.00005 and abs(af_w - 0.8214) < 0.00005
assert len(sd) == 0
assert abs(all_m - 0.0085) < 0.00005 and abs(all_md - (-0.0025)) < 0.00005 and abs(all_w - 0.4890) < 0.00005
assert exit_mfe_n == 147 and exit_mae_n == 148
print("REPLICA3104_OK 终值2.3442 已平仓910 MFE先行434净均-0.0471 MAE先行476净均+0.0592 同日0")

# ---------- 3109: 第k日暂定顺序 (定义写死, k=1..9全报) ----------
# 暂定顺序只用截至k日路径前缀: 运行MFE/MAE首次出现日比较.
def tentative(x, k):
    pre = x['path'][:k]
    assert len(pre) == k  # hold_days>=10>k, 前缀完整
    rmfe_day = int(np.argmax(pre)) + 1
    rmae_day = int(np.argmin(pre)) + 1
    # 校验: 最终极值已在k日内出现 <=> 运行极值精确等于最终极值
    # (须精确相等: 存在近并列极值, 如前缀低点与最终MAE仅差1e-16但首次达到日在k日后)
    assert (x['mfe_day'] <= k) == (float(pre.max()) == x['mfe'])
    assert (x['mae_day'] <= k) == (float(pre.min()) == x['mae'])
    if rmfe_day < rmae_day: return 'mfe_tent'
    if rmfe_day > rmae_day: return 'mae_tent'
    return 'same_tent'  # 同日/未分离

def analyze_k(k, detail=False):
    tent = {t: [] for t in ('mfe_tent', 'mae_tent', 'same_tent')}
    for x in recs:
        tent[tentative(x, k)].append(x)
    assert sum(len(v) for v in tent.values()) == 910
    # 混淆矩阵: 行=暂定, 列=最终 (mfe_first/mae_first/same_day)
    cm = {t: {f: sum(1 for x in tent[t] if x['order'] == f)
              for f in ('mfe_first', 'mae_first', 'same_day')} for t in tent}
    assert cm['mfe_tent']['mfe_first'] + cm['mae_tent']['mfe_first'] + cm['same_tent']['mfe_first'] == 434
    assert cm['mfe_tent']['mae_first'] + cm['mae_tent']['mae_first'] + cm['same_tent']['mae_first'] == 476
    agree_n = cm['mfe_tent']['mfe_first'] + cm['mae_tent']['mae_first']
    sep_n = len(tent['mfe_tent']) + len(tent['mae_tent'])
    agree_sep = agree_n / sep_n if sep_n else float('nan')
    agree_all = agree_n / 910
    mfe_after_n = sum(1 for x in recs if x['mfe_day'] > k)
    mae_after_n = sum(1 for x in recs if x['mae_day'] > k)
    both_after_n = sum(1 for x in recs if x['mfe_day'] > k and x['mae_day'] > k)
    any_after_n = sum(1 for x in recs if x['mfe_day'] > k or x['mae_day'] > k)
    stats = {t: net_stats(tent[t]) for t in tent}
    purity_mfe = cm['mfe_tent']['mfe_first'] / len(tent['mfe_tent']) if tent['mfe_tent'] else float('nan')
    purity_mae = cm['mae_tent']['mae_first'] / len(tent['mae_tent']) if tent['mae_tent'] else float('nan')
    print(f"K k={k} mfe_tent_n={len(tent['mfe_tent'])} mfe_tent_share={len(tent['mfe_tent'])/910:.4f} "
          f"mae_tent_n={len(tent['mae_tent'])} mae_tent_share={len(tent['mae_tent'])/910:.4f} "
          f"same_tent_n={len(tent['same_tent'])} same_tent_share={len(tent['same_tent'])/910:.4f} "
          f"agree_n={agree_n} sep_n={sep_n} agree_rate_sep={agree_sep:.4f} agree_rate_all910={agree_all:.4f} "
          f"purity_mfe_tent={purity_mfe:.4f} purity_mae_tent={purity_mae:.4f} "
          f"mfe_after_k_n={mfe_after_n} mfe_after_k_share={mfe_after_n/910:.4f} "
          f"mae_after_k_n={mae_after_n} mae_after_k_share={mae_after_n/910:.4f} "
          f"both_after_k_n={both_after_n} both_after_k_share={both_after_n/910:.4f} "
          f"any_after_k_n={any_after_n} any_after_k_share={any_after_n/910:.4f} "
          f"net_mean_mfe_tent={stats['mfe_tent'][0]:+.4f} net_med_mfe_tent={stats['mfe_tent'][1]:+.4f} net_win_mfe_tent={stats['mfe_tent'][2]:.4f} "
          f"net_mean_mae_tent={stats['mae_tent'][0]:+.4f} net_med_mae_tent={stats['mae_tent'][1]:+.4f} net_win_mae_tent={stats['mae_tent'][2]:.4f} "
          f"net_mean_same_tent={stats['same_tent'][0]:+.4f} net_med_same_tent={stats['same_tent'][1]:+.4f} net_win_same_tent={stats['same_tent'][2]:.4f} "
          f"net_mean_diff_mae_minus_mfe_tent={stats['mae_tent'][0]-stats['mfe_tent'][0]:+.4f}")
    if detail:
        print(f"== CONFUSION k={k} 行=暂定顺序(截至第{k}日) 列=最终顺序 ==")
        for t in ('mfe_tent', 'mae_tent', 'same_tent'):
            print(f"CONFUSION k={k} tent={t} n={len(tent[t])} "
                  f"final_mfe_first={cm[t]['mfe_first']} final_mae_first={cm[t]['mae_first']} final_same_day={cm[t]['same_day']} "
                  f"final_mfe_first_share={cm[t]['mfe_first']/len(tent[t]) if tent[t] else float('nan'):.4f} "
                  f"final_mae_first_share={cm[t]['mae_first']/len(tent[t]) if tent[t] else float('nan'):.4f}")
        print(f"CONFUSION k={k} col_total final_mfe_first=434 final_mae_first=476 final_same_day=0 "
              f"agree_n={agree_n} sep_n={sep_n} agree_rate_sep={agree_sep:.4f} agree_rate_all910={agree_all:.4f}")
        for t in ('mfe_tent', 'mae_tent', 'same_tent'):
            m_, md_, w_ = stats[t]
            print(f"TENT_GROUP k={k} tent={t} n={len(tent[t])} share={len(tent[t])/910:.4f} "
                  f"net_mean={m_:+.4f} net_med={md_:+.4f} net_win={w_:.4f}")
        print(f"EXTREME_AFTER k={k} mfe_after_n={mfe_after_n} mfe_after_share={mfe_after_n/910:.4f} "
              f"mae_after_n={mae_after_n} mae_after_share={mae_after_n/910:.4f} "
              f"both_after_n={both_after_n} both_after_share={both_after_n/910:.4f} "
              f"any_after_n={any_after_n} any_after_share={any_after_n/910:.4f} "
              f"neither_after_n={910-any_after_n} neither_after_share={(910-any_after_n)/910:.4f}")
    return tent, cm

print("== K_DETAIL k=3,5 详报 ==")
for k in (3, 5):
    analyze_k(k, detail=True)
print("== K_TABLE k=1..9 对照表全报 (不挑; k=1时运行MFE/MAE日恒同为第1日, 全为同日/未分离) ==")
for k in range(1, 10):
    analyze_k(k, detail=False)

print("NOTE 第k日暂定顺序事前可知(只用截至k日路径), 但本项不设计任何出场规则; 任何据暂定顺序出场(止盈/止损/顺序触发)均为新试验, 须另登记计数并做代码末位奇偶分半验证. 暂定两组到期净收益差含路径延续成分: 暂定分组已含前k日涨跌信息, 到期收益含前k日已实现段, 且最终极值常在k日后才出现(见mfe/mae_after_k_share), 暂定顺序可被后续路径推翻; 该收益差不构成预期收益证据, 不可读作第k日出场/持有决策的预期收益.")
print("TRIALS count=1 (本极值顺序事前可知性审计一项; 不新增出场规则/不调参/不扫阈值, k=1..9全报不挑)")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
