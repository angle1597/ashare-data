#!/usr/bin/env python3
"""K1 — 10日+50% 随机命中率：v2 宇宙重算 + 与旧数 0.217% 的差异分解。

口径（与 29_volume_attention.py / 30_target_10d50.py 的 BASE 面板完全一致）：
- 数据：data/cache_full5_v2.npz (1500, 3446) + bs_aligned_v2.npz（真实时点 isST），
  SHA 在运行中断言；粗调收盘 Cf（缺失前向填充，first-loop convention），
  R[t] = Cf[t]/Cf[t-1]-1。
- 入场：周五收盘 t；离场：t+10 收盘。事件 = Cf[t+10]/Cf[t]-1 >= +50%。
- 可买：C[t] 与 C[t+10] 有限、C[t] >= 3、入场日真实非 ST（~isST[t]）、入场日不涨停
  （R[t] < 0.095）。主板：v2 全部 3446 只均为 600/601/603/605/000/001/002/003
  前缀（脚本内断言），含退市（不剔退市股；isST 只按入场日时点剔）。
- 主面板（v2 BASE）：t>=250 且 t+20<T（与 29/30 轮一致：t>=250 保证 lu40 等
  40 日特征有定义；t+20<T 保证 t+20 均值可算）。入场 2021-10-15..2026-11-06。
- 本脚本同时跑分解桥（同一定义，只改一个旋钮）：旧面板 t>=60/t+10、
  只改阈值 t>=250/t+10、只改 horizon t>=60/t+20、主面板 t>=250/t+20。
- 旧数 0.217% 不用已覆写的旧面板文件重算（旧 N=3223 的 cache_full5.npz /
  bs_aligned.npz 已在 v2 重建时被同名文件覆盖，磁盘上已无旧版可核）；
  改为对 15 轮保存的 10d_50pct_summary.csv 按周求和核对（分子/分母/周均值）。
- K1 是收盘价基准概率，不是可执行交易：周五收盘入场本身不可执行；
  另算 T+1 开盘买入敏感性（次日开盘 O[t+1] 买、t+10 收盘卖）供对照。
- 无种子、无优化、无调参。纸面计算，不动真钱。
"""
import hashlib
import json
import numpy as np
import pandas as pd
from datetime import datetime

WORK = '/home/hatch/workspace/18w-work'
DATA = WORK + '/data'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605', 'cache v2 sha mismatch'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf', 'bs v2 sha mismatch'
print('DATA SHA OK: cache_full5_v2 d302e4b9... / bs_aligned_v2 9da1f181...', flush=True)

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
print(f'v2 universe T={T} N={N} {days[0]}..{days[-1]}', flush=True)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
isST = b['isST']
assert b['days'].tolist() == days and b['syms'].tolist() == syms
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
assert main.all(), 'not all main-board prefixes'
print('main-board prefix check: all 3446 pass', flush=True)

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N))
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0

fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]


def panel(t_min, horizon):
    entries = [t for t in fri if t >= t_min and t + horizon < T]
    ent = np.array(entries)
    ex = ent + 10
    ret10 = Cf[ex, :] / Cf[ent, :] - 1
    ret10[~np.isfinite(ret10)] = np.nan
    buy = np.zeros((len(entries), N), dtype=bool)
    for w in range(len(entries)):
        f, g = entries[w], ex[w]
        buy[w] = (np.isfinite(C[f]) & np.isfinite(C[g]) & (C[f] >= 3)
                  & (~isST[f]) & (R[f] < 0.095))
    hit = buy & (ret10 >= 0.5)
    hit[~np.isfinite(ret10)] = False
    n = int(buy.sum())
    nh = int(hit.sum())
    share = np.where(buy.sum(axis=1) > 0, hit.sum(axis=1) / np.maximum(buy.sum(axis=1), 1), np.nan)
    yrs = np.array([int(days[t][:4] for t in entries) for t in entries]) if False else np.array([int(days[t][:4]) for t in entries])
    out = dict(t_min=t_min, horizon=horizon, W=len(entries),
               entry_range=f'{days[entries[0]]}..{days[entries[-1]]}',
               exit_range=f'{days[ex[0]]}..{days[ex[-1]]}',
               n=n, hit=nh, hit_pct=nh / max(n, 1) * 100,
               pooled_pct=nh / max(n, 1) * 100,
               weekly_mean_pct=float(np.nanmean(share)) * 100,
               weekly_median_pct=float(np.nanmedian(share)) * 100,
               weekly_std_pct=float(np.nanstd(share, ddof=1)) * 100,
               weeks_with_ge1=int((hit.sum(axis=1) > 0).sum()),
               events_per_week_mean=float(hit.sum(axis=1).mean()),
               unique_stocks=int((hit.sum(axis=0) > 0).sum()))
    # t-stat of weekly share mean vs 0
    s = share[np.isfinite(share)]
    out['weekly_t_vs_0'] = float(np.mean(s) / (np.std(s, ddof=1) / np.sqrt(len(s)))) if len(s) > 1 else float('nan')
    # segments by entry year
    for lab, msk in (('2021-23', yrs <= 2023), ('2024-26', yrs >= 2024)):
        out[f'seg_{lab}'] = dict(n=int(buy[msk].sum()), hit=int(hit[msk].sum()),
                                 hit_pct=float(hit[msk].sum() / max(buy[msk].sum(), 1)) * 100)
    # by year
    out['by_year'] = {str(y): dict(n=int(buy[yrs == y].sum()), hit=int(hit[yrs == y].sum()),
                                   hit_pct=float(hit[yrs == y].sum() / max(buy[yrs == y].sum(), 1)) * 100)
                      for y in sorted(set(yrs.tolist()))}
    # de-overlapped: every 2nd Friday
    deov = np.zeros(len(entries), dtype=bool)
    deov[::2] = True
    out['deov'] = dict(n=int(buy[deov].sum()), hit=int(hit[deov].sum()),
                       hit_pct=float(hit[deov].sum() / max(buy[deov].sum(), 1)) * 100,
                       blocks=int(deov.sum()))
    # cost thresholds: gross return needed to clear round-trip cost and still be >=+50%
    for cost in (0.005, 0.007, 0.01):
        h = buy & (ret10 >= 0.5 + cost)
        h[~np.isfinite(ret10)] = False
        out[f'hit_after_cost_{cost}'] = dict(n=int(h.sum()),
                                             hit_pct=float(h.sum() / max(n, 1)) * 100)
    out['_share'] = share
    out['_buy'] = buy
    out['_hit'] = hit
    out['_ret10'] = ret10
    out['_entries'] = entries
    return out


def show(name, p):
    print(f"{name}: W={p['W']} entries {p['entry_range']} exits {p['exit_range']}", flush=True)
    print(f"  n={p['n']} hit={p['hit']} pooled={p['pooled_pct']:.4f}% "
          f"weekly_mean={p['weekly_mean_pct']:.4f}% weekly_median={p['weekly_median_pct']:.4f}% "
          f"weekly_std={p['weekly_std_pct']:.4f}% weekly_t_vs_0={p['weekly_t_vs_0']:.2f}", flush=True)
    print(f"  weeks_with_ge1={p['weeks_with_ge1']}/{p['W']} events/week mean={p['events_per_week_mean']:.2f} "
          f"unique_stocks={p['unique_stocks']}", flush=True)
    print(f"  seg 2021-23 n={p['seg_2021-23']['n']} hit={p['seg_2021-23']['hit']} {p['seg_2021-23']['hit_pct']:.3f}% | "
          f"2024-26 n={p['seg_2024-26']['n']} hit={p['seg_2024-26']['hit']} {p['seg_2024-26']['hit_pct']:.3f}% | "
          f"deov n={p['deov']['n']} hit={p['deov']['hit']} {p['deov']['hit_pct']:.3f}% blocks={p['deov']['blocks']}", flush=True)
    print(f"  by_year: " + " ".join(f"{y}:n={v['n']},hit={v['hit']},{v['hit_pct']:.3f}%"
                                    for y, v in p['by_year'].items()), flush=True)
    print(f"  after_cost: " + " ".join(f"{c}:hit={p[f'hit_after_cost_{c}']['n']} "
                                       f"({p[f'hit_after_cost_{c}']['hit_pct']:.4f}%)"
                                       for c in (0.005, 0.007, 0.01)), flush=True)


# ---- decomposition bridge: change one knob at a time, all on v2 data ----
p_old_panel_v2 = panel(60, 10)    # D1: old panel definition, v2 universe
p_thr_only = panel(250, 10)       # D2: only t>=250 changed
p_hor_only = panel(60, 20)        # D3: only t+20<T changed
p_main = panel(250, 20)           # D4: v2 BASE (29/30 轮)
show('D1 old-panel(t>=60,t+10) on v2', p_old_panel_v2)
show('D2 thr-only(t>=250,t+10) on v2', p_thr_only)
show('D3 hor-only(t>=60,t+20) on v2', p_hor_only)
show('D4 MAIN v2-BASE(t>=250,t+20) on v2', p_main)

# ---- old headline, verified from the saved 15-round weekly summary (not a rerun) ----
summ = pd.read_csv(f'{WORK}/10d_50pct_summary.csv')
old_n = int(summ['n_buy'].sum())
old_hit = int(summ['n_ge50'].sum())
old_pooled = old_hit / old_n * 100
old_wmean = float(summ['share_ge50'].mean()) * 100
old_wmed = float(summ['share_ge50'].median()) * 100
print(f"OLD 15-round (saved 10d_50pct_summary.csv, 283 weeks 2021-01-08..2026-11-20, N=3223): "
      f"n={old_n} hit={old_hit} pooled={old_pooled:.4f}% weekly_mean={old_wmean:.4f}% weekly_median={old_wmed:.4f}%", flush=True)
print(f"OLD manifest mean_share_ge50_pct=0.21717782495032084 (15_10d_50pct.py log: mean share +50% 0.217%)", flush=True)

# ---- bridge arithmetic (numbers, not narrative) ----
print(f"BRIDGE n: old {old_n} -> D1 v2-old-panel {p_old_panel_v2['n']} (delta {p_old_panel_v2['n'] - old_n:+d}) "
      f"-> D4 v2-BASE {p_main['n']} (delta {p_main['n'] - p_old_panel_v2['n']:+d})", flush=True)
print(f"BRIDGE hit: old {old_hit} -> D1 {p_old_panel_v2['hit']} (delta {p_old_panel_v2['hit'] - old_hit:+d}) "
      f"-> D4 {p_main['hit']} (delta {p_main['hit'] - p_old_panel_v2['hit']:+d})", flush=True)
print(f"BRIDGE pooled%: old {old_pooled:.4f}% -> D1 {p_old_panel_v2['pooled_pct']:.4f}% "
      f"(delta {p_old_panel_v2['pooled_pct'] - old_pooled:+.4f}pp) -> D4 {p_main['pooled_pct']:.4f}% "
      f"(delta {p_main['pooled_pct'] - p_old_panel_v2['pooled_pct']:+.4f}pp)", flush=True)
print(f"BRIDGE panel-only effect on v2 (D1->D4): n {p_old_panel_v2['n']}->{p_main['n']}, "
      f"hit {p_old_panel_v2['hit']}->{p_main['hit']}, pooled {p_old_panel_v2['pooled_pct']:.4f}%->{p_main['pooled_pct']:.4f}%", flush=True)
print(f"BRIDGE thr-only D2: n={p_thr_only['n']} hit={p_thr_only['hit']} {p_thr_only['pooled_pct']:.4f}% ; "
      f"hor-only D3: n={p_hor_only['n']} hit={p_hor_only['hit']} {p_hor_only['pooled_pct']:.4f}%", flush=True)
# Welch two-sample t: v2 MAIN weekly shares vs old weekly shares (saved csv)
s_new = p_main['_share'][np.isfinite(p_main['_share'])]
s_old = summ['share_ge50'].values.astype(float)
m1, m2 = s_new.mean(), s_old.mean()
v1, v2v = s_new.var(ddof=1) / len(s_new), s_old.var(ddof=1) / len(s_old)
t_welch = (m1 - m2) / np.sqrt(v1 + v2v)
print(f"WELCH t weekly-share v2-MAIN vs old-15: mean {m1*100:.4f}% vs {m2*100:.4f}% "
      f"diff {(m1-m2)*100:+.4f}pp t={t_welch:.2f} (n {len(s_new)} vs {len(s_old)} weeks)", flush=True)

# ---- T+1-open sensitivity on MAIN panel (executable version) ----
ent = np.array(p_main['_entries'])
ex10 = ent + 10
o_next = O[ent + 1, :]
ret_open = np.where(np.isfinite(o_next) & (o_next > 0),
                    Cf[ex10, :] / np.where(o_next > 0, o_next, np.nan) - 1, np.nan)
buy = p_main['_buy']
sel_open = buy & np.isfinite(o_next) & (o_next > 0)
h_open = sel_open & (ret_open >= 0.5)
h_open[~np.isfinite(ret_open)] = False
sealed = sel_open & (o_next / Cf[ent, :] - 1 >= 0.095)
print(f"T+1-OPEN sensitivity (MAIN panel, buy O[t+1], exit C[t+10]): n_finite_open={int(sel_open.sum())} "
      f"hit={int(h_open.sum())} ({float(h_open.sum() / max(sel_open.sum(), 1)) * 100:.4f}% of finite-open) "
      f"sealed_open_ge9.5pct={int(sealed.sum())} ({float(sealed.sum() / max(sel_open.sum(), 1)) * 100:.2f}%) "
      f"missing_open={int(buy.sum() - sel_open.sum())}", flush=True)

# ---- save machine-readable summary (strip private arrays) ----
def pub(p):
    q = {k: v for k, v in p.items() if not k.startswith('_')}
    return q

out = dict(meta=dict(data='cache_full5_v2.npz (1500,3446) sha d302e4b9... + bs_aligned_v2.npz sha 9da1f181...',
                     window='2021-01-04..2026-11-30 (panel entries within window; MAIN entries 2021-10-15..2026-11-06)',
                     event='Cf[t+10]/Cf[t]-1 >= +50%, Friday close t to t+10 close',
                     buyable='finite C[t],C[t+10]; C[t]>=3; ~isST[t]; R[t]<0.095; all-main incl delisted'),
           main=pub(p_main), D1_old_panel_on_v2=pub(p_old_panel_v2),
           D2_thr_only=pub(p_thr_only), D3_hor_only=pub(p_hor_only),
           old_15_from_saved_csv=dict(n=old_n, hit=old_hit, pooled_pct=old_pooled,
                                      weekly_mean_pct=old_wmean, weekly_median_pct=old_wmed,
                                      weeks=len(summ), entry_range='2021-01-08..2026-11-20', N=3223),
           welch_t_weekly_share_v2main_vs_old15=round(float(t_welch), 2),
           t1_open=dict(n_finite_open=int(sel_open.sum()), hit=int(h_open.sum()),
                        hit_pct=float(h_open.sum() / max(sel_open.sum(), 1)) * 100,
                        sealed=int(sealed.sum()), missing_open=int(buy.sum() - sel_open.sum())))
print(json.dumps(out, ensure_ascii=False, indent=1)[:2000], flush=True)
print('K1 DONE', flush=True)
