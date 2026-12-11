#!/usr/bin/env python3
"""31 — lucky-origin team 2: pre-entry signals for 10d +50% (prereg 31_lucky_origin2_prereg.md, frozen).
Panel = 30号轮: Friday entries, t>=250, t+20<T, v2 universe, BASE entry not limit-up.
Signals use entry-day and earlier data only. Paper only, no network, read-only.
"""
import json
import numpy as np
from datetime import datetime

WORK = '/home/hatch/workspace/18w-work'
DATA = WORK + '/data'
d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
print(f'v2 universe T={T} N={N} {days[0]}..{days[-1]}', flush=True)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
isST = b['isST']
assert b['days'].tolist() == days and b['syms'].tolist() == syms
tu = np.load(f'{WORK}/turn_aligned_v2.npz', allow_pickle=False)
TURN = tu['turn'].astype(float)
assert tu['days'].tolist() == days and tu['syms'].tolist() == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0

fri = [t for t, x in enumerate(days) if datetime.strptime(x, '%Y-%m-%d').weekday() == 4]
entries = [t for t in fri if t >= 250 and t + 20 < T]
exits10 = [t + 10 for t in entries]
W = len(entries)
print(f'entries W={W} {days[entries[0]]}..{days[entries[-1]]}', flush=True)
ent = np.array(entries)
ret10 = Cf[exits10, :] / Cf[ent, :] - 1
ret10[~np.isfinite(ret10)] = np.nan

# pre-entry features only
lu40 = np.zeros((W, N), dtype=np.int32)
ret20 = np.full((W, N), np.nan)
vr20 = np.full((W, N), np.nan)
turn_t = np.full((W, N), np.nan)
for w in range(W):
    f = entries[w]
    s = R[f - 40:f, :]
    thr = np.where(isST[f - 40:f, :], 0.048, 0.095)
    lu40[w] = (s >= thr).sum(axis=0)
    ret20[w] = Cf[f] / Cf[f - 20] - 1
    vr20[w] = V[f] / np.nanmean(V[f - 20:f, :], axis=0)
    turn_t[w] = TURN[f]
print(f"turn percentiles (finite): {np.nanpercentile(turn_t, [50, 75, 90, 95, 99])}", flush=True)
print(f"vr20 percentiles (finite): {np.nanpercentile(vr20, [50, 75, 90, 95, 99])}", flush=True)
print(f"ret20 percentiles (finite): {np.nanpercentile(ret20, [50, 75, 90, 95, 99])}", flush=True)

buyable = np.zeros((W, N), dtype=bool)
for w in range(W):
    f, g = entries[w], exits10[w]
    buyable[w] = (np.isfinite(C[f]) & np.isfinite(C[g]) & (C[f] >= 3) & (~isST[f]))
BASE = buyable & (R[ent, :] < 0.095)
C3 = buyable & (R[ent, :] >= 0.095)

# S4: ret20 top quintile within each week's buyable pool
ret20_q80 = np.full((W, N), False)
for w in range(W):
    pool = BASE[w] & np.isfinite(ret20[w])
    if pool.sum() >= 100:
        q = np.nanquantile(ret20[w][pool], 0.8)
        ret20_q80[w] = pool & (ret20[w] >= q)

groups = {
    'BASE': BASE,
    'C3_all': C3,
    'S1_lu40ge6': BASE & (lu40 >= 6),
    'S2_lu40ge11': BASE & (lu40 >= 11),
    'S3_ret20ge10': BASE & np.isfinite(ret20) & (ret20 >= 0.10),
    'S4_ret20_topQ': BASE & ret20_q80,
    'S5_turn_ge3': BASE & np.isfinite(turn_t) & (turn_t >= 3),
    'S6_turn_ge5': BASE & np.isfinite(turn_t) & (turn_t >= 5),
    'S7_vr20ge2': BASE & np.isfinite(vr20) & (vr20 >= 2),
    'S8_vr20ge3': BASE & np.isfinite(vr20) & (vr20 >= 3),
    'S9_lu6_ret20ge0': BASE & (lu40 >= 6) & np.isfinite(ret20) & (ret20 >= 0),
    'S10_lu6_vr2': BASE & (lu40 >= 6) & np.isfinite(vr20) & (vr20 >= 2),
    'S11_ret10_turn3': BASE & np.isfinite(ret20) & (ret20 >= 0.10) & np.isfinite(turn_t) & (turn_t >= 3),
    'S12_ret20ge20': BASE & np.isfinite(ret20) & (ret20 >= 0.20),
}

years = np.array([int(days[t][:4]) for t in entries])
seg_a = years <= 2023
seg_b = years >= 2024
deov = np.zeros(W, dtype=bool); deov[::2] = True

out = {}
for name, sel in groups.items():
    h = sel & (ret10 >= 0.5)
    h[~np.isfinite(ret10)] = False
    n = int(sel.sum()); nh = int(h.sum())
    def rate(mask_w):
        s = sel[mask_w]; hh = h[mask_w]
        return (int(s.sum()), int(hh.sum()),
                float(hh.sum() / max(s.sum(), 1)) * 100 if s.sum() else float('nan'))
    na, ha, ra = rate(seg_a); nb_, hb, rb = rate(seg_b)
    nd, hd, rd = rate(deov)
    mean10 = float(np.nanmean(ret10[sel])) * 100 if n else float('nan')
    med10 = float(np.nanmedian(ret10[sel])) * 100 if n else float('nan')
    # binomial SE on hit rate (pp)
    p = nh / max(n, 1)
    se = float(np.sqrt(p * (1 - p) / max(n, 1)) * 100) if n else float('nan')
    print(f"{name}: n={n} hit={nh} ({nh/max(n,1)*100:.3f}% +- {se:.3f}pp) mean10={mean10:.2f}% "
          f"(net {mean10-0.5:.2f}%) med={med10:.2f}% | 21-23 n={na} hit={ra:.3f}% | "
          f"24-26 n={nb_} hit={rb:.3f}% | deov n={nd} hit={rd:.3f}%", flush=True)
    out[name] = dict(n=n, hit=nh, hit_pct=nh / max(n, 1) * 100, hit_se_pp=se,
                     mean10_pct=mean10, mean10_net_pct=mean10 - 0.5, med10_pct=med10,
                     seg_a=dict(n=na, hit=ha, hit_pct=ra),
                     seg_b=dict(n=nb_, hit=hb, hit_pct=rb),
                     deov=dict(n=nd, hit=hd, hit_pct=rd))

base_hit = out['BASE']['hit_pct']
def verdict(name):
    g = out[name]
    checks = {
        'hit_gt_1pct': bool(g['hit_pct'] > 1.0),
        'n_ge_1000': bool(g['n'] >= 1000),
        'seg_a_above_base': bool(g['seg_a']['hit_pct'] > base_hit),
        'seg_b_above_base': bool(g['seg_b']['hit_pct'] > base_hit),
        'deov_above_base': bool(g['deov']['hit_pct'] > base_hit),
        'mean10_net_positive': bool(g['mean10_net_pct'] > 0),
        'median_nonnegative': bool(g['med10_pct'] >= 0),
    }
    checks['BASIS'] = bool(all(checks.values()))
    # partial labels
    hit_only = checks['hit_gt_1pct'] and checks['n_ge_1000'] and checks['seg_a_above_base'] \
        and checks['seg_b_above_base'] and checks['deov_above_base']
    checks['label'] = ('BASIS' if checks['BASIS'] else
                       'HIT-TRUE_MONEY-FALSE' if hit_only else
                       'SINGLE-SEGMENT_OR_WEAK')
    return checks

for name in [k for k in groups if k.startswith('S')]:
    v = verdict(name)
    out[name]['verdict'] = v
    print(f"{name} vs BASE {base_hit:.3f}%: {v}", flush=True)

json.dump(dict(task='lucky-origin team 2: pre-entry signals for 10d +50%',
               date='2026-12-11', script='31_lucky_origin2.py',
               prereg='31_lucky_origin2_prereg.md',
               universe='v2 1500x3446 2020-09-28..2026-12-08',
               entries=W, entry_range=f'{days[entries[0]]}..{days[entries[-1]]}',
               cost_pct=0.5, trials='12 new signal cells + 2 control reproductions; no optimisation',
               groups=out),
          open(f'{WORK}/31_lucky_origin2.json', 'w'), indent=2, ensure_ascii=False)
print('WROTE 31_lucky_origin2.json', flush=True)
